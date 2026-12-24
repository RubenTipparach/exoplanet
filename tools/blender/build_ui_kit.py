"""Exoplanet's console kit: every interface piece modelled as a solid and rendered face on (openspec change ui-kit).

It owns docs/mockups/ui/*.png, docs/mockups/ui/<faction>/*.png and docs/mockups/ui/kit.json (each piece's size and 9-slice margins).
All of it is one family: thick cast metal worn bright at its edges, stepped down to a dark screen set deep (owner, 2026-12-22: "take
inspiration from that pre-rendered ui"). The plain kit serves the screens that belong to nobody. Each faction rebuilt it its own way
(SKINS): its own corner, bands, fittings, tint of metal and color of light. `deck` is the console slab across the game screen.
A 9-slice piece has its detail in its corners only; tools/ui_post.py then makes every stretched row and column exactly
uniform, so no seam shows at any size.

Run: /opt/blender/blender -b --factory-startup -P tools/blender/build_ui_kit.py -- [skin or piece ...]   (skins: ship and the fourteen factions)
"""
import json, math, os, sys
import bpy, bmesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "mockups", "ui")
PX = 100.0  # pixels per Blender unit


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.63, 0.72, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.20
    for rot, e, c, a in [((-0.80, -0.62, 0), 4.2, (1, .95, .86), 0.12), ((0.8, 0.8, 0), 0.9, (.6, .8, 1), 0.5)]:
        l = bpy.data.lights.new("sun", "SUN"); l.energy = e; l.color = c; l.angle = a
        o = bpy.data.objects.new("sun", l); o.rotation_euler = rot; sc.collection.objects.link(o)
    return sc


def material(name, base, rough, metal=0.0, wear=None, emit=0.0, grain=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*base, 1); b.inputs["Emission Strength"].default_value = emit
    if wear:  # handling stains: two scales of noise, no geometry in it, so a round piece wears as evenly as a flat one
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.6; n.inputs["Detail"].default_value = 9
        n.inputs["Roughness"].default_value = .68
        r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
        e[0].position = .30; e[1].position = .56; k = .75 if metal else .38; e[0].color = (*[b0*(1-k)+w0*k for b0, w0 in zip(base, wear)], 1); e[1].color = (*[min(1, c*(1.18 if metal else 1)) for c in base], 1)
        nt.links.new(n.outputs["Fac"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    if metal and wear is not None and not emit:  # the finish is rubbed off wherever an edge turns, and pitted where it is not
        g = nt.nodes.new("ShaderNodeNewGeometry"); v = nt.nodes.new("ShaderNodeBevel"); v.samples = 6; v.inputs["Radius"].default_value = .035; d = nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; nt.links.new(v.outputs[0], d.inputs[0]); nt.links.new(g.outputs["Normal"], d.inputs[1])
        q = nt.nodes.new("ShaderNodeMapRange"); q.inputs[1].default_value = .992; q.inputs[2].default_value = .90; q.inputs[3].default_value = 0; q.inputs[4].default_value = .8; nt.links.new(d.outputs["Value"], q.inputs[0]); x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; src = b.inputs["Base Color"].links[0].from_socket; nt.links.new(q.outputs[0], x.inputs[0]); nt.links.new(src, x.inputs[6]); x.inputs[7].default_value = (*[min(1, c*2.4+.16) for c in base], 1); ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 6; ao.inputs["Distance"].default_value = .22; r2 = nt.nodes.new("ShaderNodeMapRange"); r2.inputs[1].default_value = .25; r2.inputs[2].default_value = .95; r2.inputs[3].default_value = .25; nt.links.new(ao.outputs["AO"], r2.inputs[0]); y = nt.nodes.new("ShaderNodeVectorMath"); y.operation = "SCALE"; nt.links.new(x.outputs[2], y.inputs[0]); nt.links.new(r2.outputs[0], y.inputs["Scale"]); nt.links.new(y.outputs[0], b.inputs["Base Color"])      # grime in every corner
    if grain:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 60; bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = grain; bp.inputs["Distance"].default_value = 0.02
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


CORNER = "two"  # how a corner turns: two (the ship's: two of four chamfered), round, cut, scallop


def outline(w, h, r, cut, n=10):
    """A rounded rectangle; `cut` chamfers the top-right and bottom-left corners instead, the kit's own silhouette."""
    if CORNER in ("cut", "scallop"):
        pts = []
        for cx, cy in [(w/2, h/2), (-w/2, h/2), (-w/2, -h/2), (w/2, -h/2)]:
            sx, sy = math.copysign(1, cx), math.copysign(1, cy); rr = max(.004, min(r, w/2, h/2)); a, b = (cx, cy-sy*rr), (cx-sx*rr, cy)
            if sx*sy < 0: a, b = b, a
            for i in range(n+1):
                t = i/n; u, v = (1-t, t) if CORNER == "cut" else (math.cos(math.pi/2*t), math.sin(math.pi/2*t)); o = (0, 0) if CORNER == "cut" else (cx*(1-u-v), cy*(1-u-v)); pts.append((a[0]*u+b[0]*v+o[0], a[1]*u+b[1]*v+o[1]))
        return pts
    if abs(w-h) < 1e-6 and r > w*.49: n = 48  # a circle
    pts = []
    for cx, cy, a0, ch in [(w/2, h/2, 0, True), (-w/2, h/2, 90, False), (-w/2, -h/2, 180, True), (w/2, -h/2, 270, False)]:
        sx, sy = math.copysign(1, cx), math.copysign(1, cy)
        rr = max(0.002, min(r + (cut if ch else 0), w/2, h/2))
        ox, oy = cx - sx*rr, cy - sy*rr
        for i in range(n+1):
            a = math.radians(a0 + 90*i/n)
            if ch and cut:  # a straight chamfer with softened ends
                t = i/n; c0 = (ox + rr*math.cos(math.radians(a0)), oy + rr*math.sin(math.radians(a0)))
                c1 = (ox + rr*math.cos(math.radians(a0+90)), oy + rr*math.sin(math.radians(a0+90)))
                k = 0.18*math.sin(math.pi*t)
                pts.append((c0[0]*(1-t)+c1[0]*t + sx*k*rr*0.35, c0[1]*(1-t)+c1[1]*t + sy*k*rr*0.35))
            else:
                pts.append((ox + rr*math.cos(a), oy + rr*math.sin(a)))
    return pts


def sweep(name, w, h, r, profile, mat, cut=0.0, cap=True, at=(0, 0), hole=False, smooth=True):
    """Loft a profile [(inset, z), ...] round the outline: one closed body, never stacked boxes."""
    bm = bmesh.new(); loops = []
    for inset, z in profile:
        o = outline(w-2*inset, h-2*inset, max(0.002, r-inset if CORNER in ("two", "round") else r-inset*.586 if CORNER == "cut" else r), max(0, cut-inset*0.6))
        loops.append([bm.verts.new((x+at[0], y+at[1], z)) for x, y in o])
    for a, b in zip(loops, loops[1:]):
        for i in range(len(a)):
            j = (i+1) % len(a); bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap and not hole: bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if smooth:
        for p in me.polygons: p.use_smooth = len(p.vertices) == 4
        me.set_sharp_from_angle(angle=math.radians(50))
    return ob


def rounded(i0, z0, i1, z1, n=6):
    """A quarter-round edge between two profile points."""
    return [(i0 + (i1-i0)*(1-math.cos(math.pi/2*t/n)), z0 + (z1-z0)*math.sin(math.pi/2*t/n)) for t in range(n+1)]


def screw(x, y, z, mat, dark, s=0.075, turn=0.6):
    sweep("screw", 2*s, 2*s, s, [(0, z-.02)] + rounded(0, z, s*.35, z+.03), mat, at=(x, y))
    o = sweep("slot", s*1.25, s*.24, .004, [(0, z+.028), (0, z+.0315)], dark); o.location = (x, y, 0); o.rotation_euler[2] = turn


def mats():
    return {
        "shell": material("shell", (.115, .125, .118), .44, metal=.45, wear=(.045, .038, .03), grain=.22),
        "dark": material("dark", (.018, .022, .024), .5, metal=.3, wear=(.01, .01, .01), grain=.12),
        "glass": material("glass", (.006, .020, .022), .2),
        "steel": material("steel", (.42, .44, .45), .3, metal=.9),
        "slot": material("slot", (.006, .006, .006), .8),
        "key": material("key", (.085, .095, .098), .42, metal=.45, wear=(.03, .03, .028), grain=.2),
        "keylit": material("keylit", (.15, .175, .178), .4, metal=.45, wear=(.06, .06, .055), grain=.2),
        "keyon": material("keyon", (.16, .62, .56), .4, wear=(.10, .42, .40), emit=.45),
        "lamp": material("lamp", (.30, .85, .78), .4, emit=1.6),
        "go": material("go", (.62, .13, .03), .34, wear=(.40, .07, .02), grain=.06, coat=.5, emit=.12),
    }


def panel(m, w, h):
    sweep("bezel", w-.06, h-.06, .30, [(0, -.1)] + rounded(0, .06, .10, .18) + [(.26, .185)] + [(.30, .165), (.325, .06), (.335, .0)], m["shell"], cut=.22, cap=False, hole=True)
    sweep("gasket", w-.66, h-.66, .10, [(0, .0), (.0, .05)] + rounded(0, .05, .03, .07) + [(.055, .05), (.06, -.02)], m["dark"], cut=.10, cap=False, hole=True)
    sweep("glass", w-.76, h-.76, .06, [(0, -.03), (.02, -.02)], m["glass"], cut=.07)
    for sx, sy in [(-1, 1), (1, -1)]:
        screw(sx*(w/2-.235), sy*(h/2-.235), .183, m["steel"], m["slot"], turn=.5+sx*.4)


def plate(m, w, h):  # a title plate: a bar of shell with a dark engraved field
    sweep("body", w-.04, h-.04, .12, [(0, -.1)] + rounded(0, .05, .07, .13) + [(.12, .13), (.135, .10), (.14, .08)], m["shell"], cut=.16, cap=False, hole=True)
    sweep("field", w-.30, h-.30, .04, [(0, .04), (.0, .075), (.015, .08)], m["dark"], cut=.09)


def key(m, w, h, face, z=.17, on=False):
    sweep("well", w-.02, h-.02, .13, [(0, -.1), (0, .02), (.02, .035), (.05, .0), (.055, -.06)], m["dark"], cut=.10, cap=True)
    sweep("cap", w-.15, h-.15, .09, [(0, -.05)] + rounded(0, z-.07, .06, z) + [(.10, z-.006)], m[face], cut=.075)
    if on:
        sweep("lamp", .34, .035, .016, [(0, z-.01), (0, z+.004)], m["lamp"], at=(-w/2+.48, h/2-.165))


def tray(m, w, h):  # a recessed readout with no frame of its own
    sweep("lip", w-.02, h-.02, .08, [(0, -.1)] + rounded(0, .01, .03, .04) + [(.055, .02), (.06, -.05)], m["key"], cap=False, hole=True)
    sweep("glass", w-.12, h-.12, .04, [(0, -.05), (.01, -.045)], m["glass"])


def bezel(m, w, h):  # the round instrument housing, a hero piece; its middle is open for a live view
    r = w/2-.06
    sweep("ring", 2*r, 2*r, r, [(0, -.1)] + rounded(0, .10, .16, .26) + [(.34, .265), (.40, .22), (.46, .06), (.47, -.05)], m["shell"], cap=False, hole=True)
    sweep("gasket", 2*r-.92, 2*r-.92, r-.46, [(0, -.05), (0, .03)] + rounded(0, .03, .05, .07) + [(.09, .03), (.10, -.05)], m["dark"], cap=False, hole=True)
    for i in range(6):
        a = math.radians(30+60*i); screw(math.cos(a)*(r-.25), math.sin(a)*(r-.25), .262, m["steel"], m["slot"], .085, a)


def endturn(m, w, h, down=False):
    r = w/2-.05; d = -.07 if down else 0
    sweep("ring", 2*r, 2*r, r, [(0, -.1)] + rounded(0, .10, .12, .22) + [(.24, .22), (.29, .17), (.32, -.05)], m["shell"], cap=False, hole=True)
    sweep("well", 2*r-.5, 2*r-.5, r-.25, [(0, -.12), (.02, -.1)], m["slot"])
    sweep("cap", 2*r-.76, 2*r-.76, r-.38, [(0, -.1), (.0, .10+d)] + rounded(0, .12+d, .22, .30+d) + [(.40, .285+d), (.62, .25+d), (.86, .235+d)], m["go"])
    for i in range(24):  # grip flutes round the ring's shoulder
        a = math.radians(15*i)
        o = sweep("flute", .035, .12, .015, [(0, .215), (.004, .226)], m["slot"]); o.location = (math.cos(a)*(r-.17), math.sin(a)*(r-.17), 0); o.rotation_euler[2] = a+math.pi/2


# ---- The faction skins. `bands` run from the outside in: (from, to, height, material, edge). `ink` names are read by lib/ui.css.
def rgb(h): return tuple(((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 if int(h[i:i+2], 16) > 10 else int(h[i:i+2], 16)/255/12.92 for i in (1, 3, 5))


def kit(metal_, dark, mid, light, paint):
    """A maker's materials: three depths of the same cast metal, one painted part, one light."""
    return dict(deck=(dark, .55, .35, "#0a0908", 0), cast=(metal_, .46, .5, "#17130f", 0), deep=(dark, .5, .4, "#0a0908", 0), cap=(mid, .44, .5, "#14110f", 0), cap2=(light, .42, .5, "#2a2622", 0), paint=(paint, .5, .25, "#241c16", .1))


SKINS = {
    # blue steel turned on a lathe; a lit ring in a disc at each corner
    "charter": dict(corner="round", r=.30, bands=[(0, .15, .24, "cast", .05), (.14, .22, .13, "deep", .02), (.21, .235, .14, "lamp", .006), (.235, .31, .20, "cast", .03)], key="cap", lit="cap2", on="lit", glass="#04101c", go="go",
                    mats=dict(**kit("#55606c", "#252e38", "#3a4c62", "#54708f", "#c99a3e"), lamp=("#5cc0ff", .4, 0, None, 0, 1.5), lit=("#e2b04a", .4, 0, "#b8862c", .2, .35), go=("#d9a441", .36, 0, "#9c6c1c", .4, .15))),
    # olive bronze ribs, three glass pods of growth where they meet
    "understory": dict(corner="round", r=.46, bands=[(0, .10, .19, "cast", .05), (.09, .19, .26, "cast", .05), (.185, .205, .12, "lamp", .006), (.205, .30, .17, "cast", .045)], key="cap", lit="cap2", on="lit", glass="#06130a", go="go",
                       mats=dict(**kit("#5f6748", "#2a3020", "#37442a", "#566b3c", "#b55a2e"), lamp=("#9fe85a", .4, 0, None, 0, 1.4), lit=("#a9d850", .45, 0, "#7ba332", .2, .35), go=("#c8562a", .4, 0, "#7c2f14", .4, .15))),
    # foundry iron and worn orange paint, a hex bolt on every corner
    "halden": dict(corner="cut", r=.42, bands=[(0, .13, .27, "cast", .03), (.12, .23, .16, "paint", .02), (.22, .31, .24, "cast", .025)], key="cap", lit="cap2", on="lit", glass="#120a04", go="paint2",
                   mats=dict(**kit("#66615a", "#2c2825", "#453f3a", "#6a6058", "#c2571d"), lamp=("#ff9a2e", .4, 0, None, 0, 1.6), lit=("#f0a02c", .45, 0, "#b8681a", .1, .35), paint2=("#d2601f", .42, 0, "#7a3414", .3, .12))),
    # one dark facet, one groove, one red lamp
    "watch": dict(corner="cut", r=.34, bands=[(0, .21, .22, "cast", .10), (.20, .235, .08, "deep", .008), (.23, .30, .15, "cast", .02)], key="cap", lit="cap2", on="lit", glass="#050810", go="go",
                  mats=dict(**kit("#454d62", "#1c212e", "#2c3346", "#465069", "#9aa2b4"), lamp=("#ff3a22", .4, 0, None, 0, 2.2), lit=("#c9d2e4", .4, 0, "#98a2b8", 0, .25), go=("#cf2a18", .34, 0, "#7c140a", .5, .15))),
    # dark bronze, a memory core socketed in each corner
    "archive": dict(corner="scallop", r=.30, bands=[(0, .12, .24, "cast", .04), (.11, .21, .14, "paint", .03), (.20, .30, .21, "cast", .03)], key="cap", lit="cap2", on="lit", glass="#120813", go="go",
                    mats=dict(**kit("#7a6248", "#33281f", "#53384a", "#775069", "#5d2f49"), lamp=("#5fe8d4", .4, 0, None, 0, 1.7), lit=("#7fd8c8", .4, 0, "#4fa596", .2, .3), go=("#3f9e90", .38, 0, "#22655c", .4, .15))),
    # a pressure pipe clamped to a sea-green plate
    "tidewright": dict(corner="round", r=.32, bands=[(0, .10, .15, "cast", .03), (.10, .23, .27, "pipe", .063), (.23, .31, .15, "cast", .03)], key="cap", lit="cap2", on="lit", glass="#03151a", go="go",
                       mats=dict(**kit("#4a6664", "#1f302f", "#22504f", "#34726f", "#d2682a"), pipe=("#8a8f86", .34, .6, "#3f3a30", 0), lamp=("#ffb04a", .4, 0, None, 0, 1.6), lit=("#5fe0cc", .4, 0, "#35a898", .2, .3), go=("#e76a28", .36, 0, "#a04014", .5, .15))),
    # pale titanium, a light all the way round the seam
    "quorum": dict(corner="round", r=.58, bands=[(0, .17, .23, "cast", .09), (.165, .195, .14, "lamp", .008), (.195, .29, .18, "cast", .035)], key="cap", lit="cap2", on="lit", glass="#0b0820", go="go",
                   mats=dict(**kit("#8d8aa4", "#37344a", "#4a4076", "#6d5fa8", "#b9b2dc"), lamp=("#7ff0d8", .4, 0, None, 0, 1.6), lit=("#93ecd8", .4, 0, "#5cbcaa", .2, .35), go=("#6f5cc0", .34, 0, "#443680", .5, .2))),
    # bare aluminum tube and a taut cable, turnbuckles at the corners
    "loft": dict(corner="round", r=.40, bands=[(0, .075, .20, "pipe", .037), (.075, .20, .09, "deep", .02), (.13, .165, .19, "cap2", .017), (.20, .29, .20, "cast", .044)], key="cap", lit="cap2", on="lit", glass="#07101a", go="go",
                 mats=dict(**kit("#7e8b98", "#2a3743", "#3c4f60", "#8fa3b5", "#ff7a4d"), pipe=("#b4c0ca", .30, .7, "#4a5662", 0), lamp=("#ff8a5c", .4, 0, None, 0, 1.6), lit=("#c9dcec", .4, 0, "#9fb6c9", .2, .3), go=("#ee6a3c", .36, 0, "#a8431f", .4, .15))),
    # thick frosted ceramic off a berth lid, warm light under its rim
    "wakened": dict(corner="round", r=.52, bands=[(0, .20, .27, "cast", .10), (.195, .225, .13, "lamp", .008), (.225, .30, .17, "deep", .03)], key="cap", lit="cap2", on="lit", glass="#06141a", go="go",
                    mats=dict(**kit("#7d989f", "#263b43", "#3a5862", "#6f97a2", "#cfe4ea"), lamp=("#ffb27a", .4, 0, None, 0, 1.5), lit=("#d6eef4", .4, 0, "#9cc6d2", .3, .3), go=("#e08a4c", .38, 0, "#9c5426", .4, .18))),
    # ivory plates grown over a seam, knuckled at each corner
    "remade": dict(corner="round", r=.60, bands=[(0, .13, .25, "shell_", .063), (.12, .155, .13, "lamp", .008), (.155, .30, .19, "cast", .06)], key="cap", lit="cap2", on="lit", glass="#120a12", go="go",
                   mats=dict(**kit("#7c5058", "#33202c", "#553645", "#8a5a62", "#c98f86"), shell_=("#b5a898", .46, .1, "#6b5a50", .2), lamp=("#6ff0c0", .4, 0, None, 0, 1.6), lit=("#8ff0cc", .4, 0, "#58b894", .2, .3), go=("#c25f58", .38, 0, "#7c322e", .4, .15))),
    # a stacking frame: folded mustard steel and the slotted corner of a box
    "carriers": dict(corner="cut", r=.16, bands=[(0, .11, .26, "paint", .018), (.11, .20, .15, "deep", .012), (.20, .31, .22, "cast", .018)], key="cap", lit="cap2", on="lit", glass="#05111a", go="paint2",
                     mats=dict(**kit("#4e525a", "#1f2228", "#363a43", "#5c626e", "#a8861f"), lamp=("#38c6e0", .4, 0, None, 0, 1.7), lit=("#5bd0e6", .4, 0, "#2f93a8", .1, .3), paint2=("#c9a227", .42, 0, "#7d6212", .2, .12))),
    # white launch paint over navy, checks round the turn
    "outbound": dict(corner="round", r=.34, bands=[(0, .19, .23, "white", .03), (.185, .215, .12, "lamp", .008), (.215, .31, .18, "deep", .03)], key="cap", lit="cap2", on="lit", glass="#060b18", go="go",
                     mats=dict(**kit("#5d6678", "#1f2a44", "#2c3a5c", "#4c5f8c", "#1b243c"), white=("#c9c7c0", .46, .1, "#6e6a62", .2), lamp=("#ff7a38", .4, 0, None, 0, 1.6), lit=("#f0ede6", .4, 0, "#b8b4aa", .2, .22), go=("#ee5a22", .36, 0, "#9c3410", .4, .18))),
    # white enamel off the ship's own galley, one blue eye watching two corners
    "attendants": dict(corner="round", r=.42, bands=[(0, .22, .22, "enamel", .09), (.215, .30, .13, "deep", .03)], key="cap", lit="cap2", on="lit", glass="#050d16", go="go",
                       mats=dict(**kit("#7d878f", "#2b333a", "#465059", "#74828d", "#59636d"), enamel=("#b9c0c4", .32, .05, "#7f888d", .5), lamp=("#4aa3ff", .4, 0, None, 0, 1.8), lit=("#a9d4ff", .4, 0, "#6ea6dc", .3, .3), go=("#2f7fd8", .34, 0, "#17498a", .5, .2))),
    # scorched plate cut by hand and welded back, one amber lamp
    "sixth": dict(corner="cut", r=.30, bands=[(0, .15, .25, "rust", .02), (.14, .20, .27, "bead", .03), (.20, .30, .17, "cast", .02)], key="cap", lit="cap2", on="lit", glass="#120906", go="go",
                  mats=dict(**kit("#4a403c", "#1d1614", "#3a2c28", "#6a4c42", "#5a2a22"), rust=("#6a3226", .55, .35, "#2a120c", 0), bead=("#8a817a", .36, .8, "#3a3029", 0), lamp=("#ffb000", .4, 0, None, 0, 1.8), lit=("#ffc13a", .45, 0, "#b87a12", .1, .35), go=("#b8401c", .42, 0, "#641c0a", .3, .15))),
}


def skin_mats(S):
    m = mats(); m["glass"] = material("glass", rgb(S["glass"]), .35)
    for k, v in S["mats"].items(): m[k] = material(k, rgb(v[0]), v[1], v[2], wear=rgb(v[3]) if v[3] else None, coat=v[4], grain=.05, emit=v[5] if len(v) > 5 else 0)
    return m


def ring(m, w, h, r, bands, lift=0, at=(0, 0)):
    """The skin's bands round one outline, each a closed moulding."""
    for i0, i1, z, mat, e in bands:
        z += lift; sweep(mat, w, h, r, [(i0, -.1)] + rounded(i0, z-e, i0+e, z) + [(i1-e+e*math.sin(a*math.pi/12), z-e+e*math.cos(a*math.pi/12)) for a in range(1, 7)] + [(i1, -.1)], m[mat], cap=False, hole=True, at=at)


def boss(m, mat, x, y, z, s, flat=.6):
    global CORNER; c, CORNER = CORNER, "round"; o = sweep("boss", 2*s, 2*s, s, [(0, z-.1), (0, z)] + rounded(0, z, s*.98, z+s*flat, 8), m[mat], at=(x, y)); CORNER = c; return o


def blade(m, mat, x, y, z, a, L, W):
    """A leaf: a closed blade with a raised rib."""
    bm = bmesh.new(); N = 14; rows = []
    for i in range(N+1):
        t = i/N; hw = W*math.sin(math.pi*min(1, t*.97+.02)**.8)+.002; d = t*L; c, s_ = math.cos(a), math.sin(a); lift = z+.05*math.sin(t*math.pi)
        rows.append([bm.verts.new((x+c*d-s_*k*hw, y+s_*d+c*k*hw, lift+q)) for k, q in [(-1, 0), (-.5, .022), (0, .012), (.5, .022), (1, 0), (0, -.05)]])
    for A, B in zip(rows, rows[1:]):
        for i in range(6): bm.faces.new((A[i], A[(i+1) % 6], B[(i+1) % 6], B[i]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("leaf"); bm.to_mesh(me); bm.free(); me.materials.append(m[mat]); o = bpy.data.objects.new("leaf", me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True


def bolt(m, x, y, z, s, turn):
    """A hex bolt on its washer."""
    global CORNER; boss(m, "deep", x, y, z, s*1.35, .12); c, CORNER = CORNER, "cut"; o = sweep("nut", s*1.7, s*1.7, s*.49, [(0, z-.05)] + rounded(0, z+s*.55, s*.18, z+s*.72), m["cast"]); o.location = (x, y, 0); o.rotation_euler[2] = turn; CORNER = c


def lit_ring(m, x, y, z, s):
    """A turned disc with a ring of light let into it."""
    global CORNER; c, CORNER = CORNER, "round"; sweep("disc", 2*s, 2*s, s, [(0, z-.15)] + rounded(0, z, s*.18, z+s*.22) + [(s*.36, z+s*.22), (s*.40, z+s*.06), (s*.56, z+s*.06), (s*.60, z+s*.24), (s*.80, z+s*.27)], m["cast"], at=(x, y)); sweep("glow", 2*s*.62, 2*s*.62, s*.62, [(0, z+s*.05), (0, z+s*.10), (s*.20, z+s*.10), (s*.20, z)], m["lamp"], at=(x, y), cap=False, hole=True); CORNER = c


def slot_lamp(m, x, y, z, a, L, W):
    """A lamp behind a slot in a raised housing."""
    o = sweep("house", L+.09, W+.09, .03, [(0, z-.12)] + rounded(0, z+.02, .025, z+.05) + [(.036, z+.05), (.042, z+.01)], m["cast"], cap=False, hole=True); q = sweep("lamp", L, W, .015, [(0, z-.02), (.004, z+.02)], m["lamp"])
    for k in (o, q): k.location = (x, y, 0); k.rotation_euler[2] = a


def casting(m, x, y, z, s, a):
    """The slotted corner block two boxes lock together by."""
    global CORNER; c, CORNER = CORNER, "round"; o = sweep("block", 2*s, 2*s, s*.28, [(0, z-.2)] + rounded(0, z, s*.14, z+s*.16), m["cast"]); q = sweep("slot", s*1.15, s*.62, s*.31, [(0, z+s*.10), (0, z+s*.175)], m["slot"]); g = sweep("lip", s*1.35, s*.82, s*.41, [(0, z+s*.10)] + rounded(0, z+s*.20, s*.06, z+s*.25) + [(s*.10, z+s*.12)], m["paint"], cap=False, hole=True); CORNER = c
    for i in (o, q, g): i.location = (x, y, 0); i.rotation_euler[2] = a


def bead(m, x, y, z, a, L, s):
    """A run of weld: ripples laid one over the next."""
    n = int(L/(s*.62)); [boss(m, "bead", x+math.cos(a)*(i-(n-1)/2)*s*.62, y+math.sin(a)*(i-(n-1)/2)*s*.62, z+.004*(i % 2), s*(1+.10*math.sin(i*2.3)), .5) for i in range(n)]


def corners(m, id, w, h, k=1.0):
    """What each side bolts on where its frame turns. All of it stays inside the 9-slice corner."""
    for n, (sx, sy) in enumerate([(-1, 1), (1, 1), (1, -1), (-1, -1)]):
        X, Y = sx*w/2, sy*h/2; at = lambda i, j=None: (X-sx*i*k, Y-sy*(i if j is None else j)*k); d = math.atan2(-sy, -sx)
        if id == "charter": lit_ring(m, *at(.225), .17, .215*k); [bolt(m, *at(*q), .23, .035*k, .4*n) for q in ((.075, .58), (.58, .075))]
        if id == "understory":
            x, y = at(.50); [(boss(m, "deep", x+math.cos(d+math.pi+a)*.385*k, y+math.sin(d+math.pi+a)*.385*k, .20, .105*k, .25), boss(m, "lamp" if a == 0 else "cap2", x+math.cos(d+math.pi+a)*.385*k, y+math.sin(d+math.pi+a)*.385*k, .22, (.078 if a == 0 else .066)*k, .9)) for a in (-.62, 0, .62)]
        if id == "halden": bolt(m, *at(.235), .20, .115*k, .3+n); [bolt(m, *at(*q), .25, .034*k, n) for q in ((.065, .52), (.52, .065))]
        if id == "watch":
            if n in (0, 2): slot_lamp(m, *at(.195), .16, d+math.pi/2, .22*k, .045*k)
            else: bolt(m, *at(.19), .17, .05*k, .8)
        if id == "archive": x, y = at(.125); boss(m, "deep", x, y, .16, .135*k, .2); lit_ring(m, x, y, .16, .105*k); boss(m, "lamp", x, y, .18, .035*k, .5)
        if id == "tidewright":
            for along in (0, 1):
                q = .47*k; o = sweep("clamp", .13*k, .27*k, .03*k, [(0, .05)] + rounded(0, .30, .03*k, .325), m["cast"]); x, y = (X-sx*q, Y-sy*.165*k) if along else (X-sx*.165*k, Y-sy*q); o.location = (x, y, 0); o.rotation_euler[2] = 0 if along else math.pi/2
                for e in (-1, 1): boss(m, "deep", x+(0 if along else e*.10*k), y+(e*.10*k if along else 0), .325, .028*k, .5)
            if n in (0, 2): slot_lamp(m, *at(.36), .13, d+math.pi/2, .11*k, .04*k)
        if id == "quorum":
            for i, s_ in [(-.42, .030), (0, .055), (.42, .030)]: a = d+math.pi+i; x, y = X-sx*.58*k+math.cos(a)*.485*k, Y-sy*.58*k+math.sin(a)*.485*k; boss(m, "lamp" if i == 0 else "deep", x, y, .22, s_*k, .6)
        if id == "loft":
            x, y = at(.26); boss(m, "cast", x, y, .19, .085*k, .5); boss(m, "lamp", x, y, .235, .034*k, .6)
            for q, t in ((at(.10, .50), math.pi/2), (at(.50, .10), 0)): o = sweep("buckle", .24*k, .085*k, .04*k, [(0, .10)] + rounded(0, .24, .03*k, .27) + [(.045*k, .26)], m["cap2"]); o.location = (*q, 0); o.rotation_euler[2] = t
        if id == "wakened": slot_lamp(m, *at(.265), .21, d+math.pi/2, .20*k, .055*k); [boss(m, "deep", *at(*q), .265, .040*k, .35) for q in ((.10, .60), (.60, .10))]
        if id == "remade":
            for i, s_ in [(-.62, .075), (-.33, .100), (0, .125), (.33, .100), (.62, .075)]: a = d+math.pi+i; x, y = X-sx*.60*k+math.cos(a)*.52*k, Y-sy*.60*k+math.sin(a)*.52*k; boss(m, "shell_", x, y, .20+s_*.3, s_*k, .75)
            x, y = X-sx*.60*k+math.cos(d+math.pi)*.33*k, Y-sy*.60*k+math.sin(d+math.pi)*.33*k; boss(m, "lamp", x, y, .20, .038*k, .6)
        if id == "carriers": casting(m, *at(.215), .24, .165*k, 0 if n % 2 else math.pi/2); n in (0, 2) and slot_lamp(m, *at(.50, .155), .16, 0, .16*k, .035*k)
        if id == "outbound":
            for i in range(5):  # checks round the turn, two rows
                for j in (0, 1):
                    if (i+j) % 2: continue
                    a = d+math.pi+(i-2)*.34; q = (.315-j*.085)*k; x, y = X-sx*.34*k+math.cos(a)*q, Y-sy*.34*k+math.sin(a)*q; o = sweep("check", .080*k, (.105-j*.030)*k, .006, [(0, .20), (0, .234), (.004, .237)], m["paint"]); o.location = (x, y, 0); o.rotation_euler[2] = a
            [bolt(m, *at(*q), .225, .030*k, n) for q in ((.10, .60), (.60, .10))]
        if id == "attendants":
            if n in (0, 2): lit_ring(m, *at(.225), .20, .165*k)
            else: boss(m, "deep", *at(.20), .215, .085*k, .25); bolt(m, *at(.20), .22, .035*k, .5)
        if id == "sixth": bead(m, *at(.19), .235, d+math.pi/2, .30*k, .034*k); n in (0, 2) and slot_lamp(m, *at(.35), .15, d+math.pi/2, .12*k, .045*k); [bolt(m, *at(*q), .245, .034*k, n*.7) for q in ((.075, .55), (.55, .075))]


def s_panel(m, id, S, w, h):
    g = S["bands"][-1][1]; sweep("glass", w-.10-2*g+.04, h-.10-2*g+.04, max(.05, S["r"]-g if CORNER == "round" else S["r"]-g*.586-.03 if CORNER == "cut" else S["r"]-.03), [(0, -.09), (.02, -.08)], m["glass"]); ring(m, w-.10, h-.10, S["r"], S["bands"]); corners(m, id, w-.10, h-.10)


def s_plate(m, id, S, w, h):
    k = .52; B = [(a*k, b*k, z*.8, q, e*k) for a, b, z, q, e in S["bands"]]; sweep("field", w-.06-2*B[-1][1]+.02, h-.06-2*B[-1][1]+.02, S["r"]*k*.6, [(0, -.06), (.01, -.05)], m["glass"]); ring(m, w-.06, h-.06, S["r"]*k, B)


def s_key(m, id, S, w, h, face, z=.19):
    r = min(S["r"], .30)*.62; sweep("well", w-.02, h-.02, r+.03, [(0, -.1), (0, .05)] + rounded(0, .05, .03, .08) + [(.055, .08), (.075, -.02), (.08, -.06)], m["cast"], cap=True)
    sweep("cap", w-.20, h-.20, max(.01, r-.03), [(0, -.05)] + rounded(0, z-.05, .05, z) + [(.10, z-.012)], m[face]); face == S["on"] or sweep("led", .16, .026, .010, [(0, z-.03), (0, z-.004)], m["lamp"], at=(-w/2+.36, -h/2+.175))


def s_tray(m, id, S, w, h):
    sweep("lip", w-.02, h-.02, .10, [(0, -.1)] + rounded(0, .01, .03, .04) + [(.055, .02), (.06, -.05)], m[S["bands"][-1][3]], cap=False, hole=True); sweep("glass", w-.12, h-.12, .05, [(0, -.05), (.01, -.045)], m["glass"])


def disc(id, w): return {"halden": w*.293, "watch": w*.293, "archive": w*.16, "carriers": w*.293, "sixth": w*.293}.get(id, w/2)


def s_bezel(m, id, S, w, h):
    B = [(a*1.7, b*1.7, z*1.6, q, e*1.6) for a, b, z, q, e in S["bands"]]; ring(m, w-.14, h-.14, disc(id, w-.14), B); around(m, id, (w-.14)/2-.25, 1.35, .10)


def around(m, id, R, k, up=0):
    """The corner's fittings, set round a circle."""
    n = {"charter": 8, "understory": 6, "halden": 8, "watch": 4, "archive": 4, "tidewright": 6, "quorum": 12, "loft": 12, "wakened": 6, "remade": 14, "carriers": 8, "outbound": 24, "attendants": 4, "sixth": 8}[id]
    for i in range(n):
        a = 2*math.pi*(i+.5)/n; x, y = math.cos(a)*R, math.sin(a)*R
        if id == "charter": bolt(m, x, y, .30+up, .045*k, a)
        if id == "understory": boss(m, "deep", x, y, .26+up, .105*k, .2); boss(m, "lamp" if i % 3 == 0 else "cap2", x, y, .28+up, .072*k, .8)
        if id == "halden": bolt(m, x*.985, y*.985, .34+up, .055*k, a)
        if id == "watch": a -= math.pi/4; slot_lamp(m, math.cos(a)*(R+.02), math.sin(a)*(R+.02), .26+up, a+math.pi/2, .20*k, .05*k)
        if id == "archive": q = R*1.414-.19; lit_ring(m, math.cos(a)*q, math.sin(a)*q, .22+up, .17*k)
        if id == "tidewright": o = sweep("clamp", .30*k, .17*k, .03, [(0, .05)] + rounded(0, .385+up, .03, .42+up), m["cast"]); o.location = (math.cos(a)*(R-.03), math.sin(a)*(R-.03), 0); o.rotation_euler[2] = a; [boss(m, "deep", math.cos(a)*(R-.03+e*.09*k), math.sin(a)*(R-.03+e*.09*k), .42+up, .03*k, .5) for e in (-1, 1)]
        if id == "quorum": boss(m, "lamp" if i % 3 == 0 else "deep", x, y, .295+up, (.05 if i % 3 == 0 else .028)*k, .7)
        if id == "loft": o = sweep("buckle", .10*k, .26*k, .04*k, [(0, .10)] + rounded(0, .33+up, .03, .36+up) + [(.045, .35+up)], m["cap2"]); o.location = (x, y, 0); o.rotation_euler[2] = a; i % 3 or boss(m, "lamp", x, y, .36+up, .030*k, .6)
        if id == "wakened": slot_lamp(m, x, y, .36+up, a+math.pi/2, .30*k, .06*k)
        if id == "remade": boss(m, "lamp" if i % 7 == 0 else "shell_", x, y, .33+up, (.055 if i % 7 == 0 else .115)*k, .7)
        if id == "carriers": casting(m, x*.99, y*.99, .34+up, .12*k, a)
        if id == "outbound" and i % 2: o = sweep("check", .15*k, .19*k, .006, [(0, .30), (0, .372+up), (.004, .376+up)], m["paint"]); o.location = (x*1.03, y*1.03, 0); o.rotation_euler[2] = a
        if id == "attendants": lit_ring(m, x, y, .30+up, .15*k)
        if id == "sixth": bead(m, x*.985, y*.985, .37+up, a+math.pi/2, .34*k, .045*k); i % 4 == 0 and boss(m, "lamp", x*.93, y*.93, .30+up, .045*k, .6)


def s_deck(m, id, S, w, h):
    """The console slab: a plate with a heavy top rail, a groove under it, and the maker's fittings in its two upper corners."""
    sweep("slab", w-.04, h+.6, .10, [(0, -.2)] + rounded(0, .02, .05, .06), m["deck"], at=(0, -.32)); r = min(S["r"], .34)
    B = [(a*.8, b*.8, z*.9, q, e*.8) for a, b, z, q, e in S["bands"]]; ring(m, w-.04, h+.6, r, B, .06, (0, -.32))
    for x in (-w/2+.52, w/2-.52): sweep("bay", .30, .60, .05, [(0, .04)] + rounded(0, .10, .02, .12) + [(.04, .12), (.055, .05)], m["deep"], at=(x, -.10)); [sweep("fin", .17, .030, .012, [(0, .05), (.004, .105)], m["cap"], at=(x, -.10+q*.085)) for q in range(-2, 3)]
    for x in (-w/2+.20, w/2-.20): bolt(m, x, -h/2+.30, .24, .045, .3)


def s_end(m, id, S, w, h, down=False):
    d = -.07 if down else 0; W = w-.16; B = [(a*1.1, b*1.1, z*1.1, q, e) for a, b, z, q, e in S["bands"]]; g = B[-1][1]; sweep("well", W-2*g+.04, W-2*g+.04, disc(id, W)*.9 if id in ("halden", "watch", "archive", "carriers", "sixth") else (W-2*g+.04)/2, [(0, -.12), (.02, -.1)], m["slot"]); ring(m, W, W, disc(id, W), B); around(m, id, W/2-.12, .72)
    global CORNER; c = CORNER; CORNER = "round" if id == "archive" else c; q = W-2*g-.12; sweep("cap", q, q, q/2 if CORNER == "round" else q*.293, [(0, -.1), (0, .10+d)] + rounded(0, .12+d, .20, .27+d) + [(.36, .255+d), (.56, .225+d), (.78, .21+d)], m[S["go"]]); CORNER = c


# name: (width px, height px, 9-slice margins top right bottom left, builder)
PIECES = {
    "panel": (320, 320, (72, 72, 72, 72), panel),
    "plate": (260, 84, (34, 40, 34, 40), plate),
    "key": (200, 72, (26, 34, 26, 34), lambda m, w, h: key(m, w, h, "key")),
    "key-hover": (200, 72, (26, 34, 26, 34), lambda m, w, h: key(m, w, h, "keylit")),
    "key-down": (200, 72, (26, 34, 26, 34), lambda m, w, h: key(m, w, h, "key", .07)),
    "key-on": (200, 72, (26, 34, 26, 34), lambda m, w, h: key(m, w, h, "keyon", .10)),
    "tray": (120, 120, (16, 16, 16, 16), tray),
    "bezel": (520, 520, None, bezel),
    "endturn": (300, 300, None, endturn),
    "endturn-down": (300, 300, None, lambda m, w, h: endturn(m, w, h, True)),
    "deck": (320, 160, (60, 90, 30, 90), None),
}


SKIN_PIECES = {"panel": s_panel, "plate": s_plate, "key": lambda m, i, S, w, h: s_key(m, i, S, w, h, S["key"]), "key-hover": lambda m, i, S, w, h: s_key(m, i, S, w, h, S["lit"]), "key-down": lambda m, i, S, w, h: s_key(m, i, S, w, h, S["key"], .09),
               "key-on": lambda m, i, S, w, h: s_key(m, i, S, w, h, S["on"], .12), "tray": s_tray, "bezel": s_bezel, "endturn": s_end, "deck": s_deck, "endturn-down": lambda m, i, S, w, h: s_end(m, i, S, w, h, True)}


def main():
    global CORNER
    want = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; skins = [x for x in ["ship", *SKINS] if x in want] or ["ship", *SKINS]; only = [x for x in want if x in PIECES]
    for skin in skins:
        out = OUT if skin == "ship" else os.path.join(OUT, skin); os.makedirs(out, exist_ok=True)
        for name, (pw, ph, _, build) in PIECES.items():
            if only and name not in only or skin == "ship" and not build: continue
            sc = reset(); w, h = pw/PX, ph/PX
            if skin == "ship": CORNER = "two"; build(mats(), w, h)
            else: S = SKINS[skin]; CORNER = S["corner"]; SKIN_PIECES[name](skin_mats(S), skin, S, w, h)
            cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = max(w, h)
            co = bpy.data.objects.new("c", cam); co.location = (0, 0, 5); sc.collection.objects.link(co); sc.camera = co; big = name in ("bezel", "endturn", "endturn-down")
            sc.cycles.samples = 18; sc.render.resolution_x, sc.render.resolution_y = (pw, ph) if big and skin != "ship" else (pw*2, ph*2)  # 9-slice art is drawn at twice its CSS size
            sc.render.filepath = os.path.join(out, name + ".png")
            bpy.ops.render.render(write_still=True)
    json.dump({"_units": "CSS px; each 9-slice image is twice this size", "skins": list(SKINS),
               "pieces": {k: {"size": [v[0], v[1]], "slice": v[2]} for k, v in PIECES.items()}},
              open(os.path.join(OUT, "kit.json"), "w"), indent=1)


main()
