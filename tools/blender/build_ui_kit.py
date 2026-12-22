"""Exoplanet's console kit: every interface piece modelled as a solid and rendered face on (openspec change ui-kit).

It owns docs/mockups/ui/*.png, docs/mockups/ui/<faction>/*.png and docs/mockups/ui/kit.json (each piece's size and 9-slice margins).
The plain kit is the colony ship's own hardware: glazed ceramic shells with worn edges, titanium screws, smoked glass. It serves the
screens that belong to nobody. Each faction rebuilt that hardware its own way (SKINS): its own corner, bands, material and key.
A 9-slice piece has its detail in its corners only; tools/ui_post.py then makes every stretched row and column exactly
uniform, so no seam shows at any size.

Run: /opt/blender/blender -b --factory-startup -P tools/blender/build_ui_kit.py -- [skin or piece ...]   (skins: ship and the seven factions)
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
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.30
    for rot, e, c, a in [((-0.62, -0.5, 0), 2.1, (1, .95, .86), 0.10), ((0.7, 0.8, 0), 0.5, (.6, .8, 1), 0.5)]:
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
        e[0].position = .30; e[1].position = .56; e[0].color = (*[b0*.62+w0*.38 for b0, w0 in zip(base, wear)], 1); e[1].color = (*base, 1)
        nt.links.new(n.outputs["Fac"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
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
        "shell": material("shell", (.70, .685, .63), .38, wear=(.34, .27, .2), grain=.10, coat=.35),
        "dark": material("dark", (.035, .042, .05), .5, grain=.08),
        "glass": material("glass", (.010, .021, .027), .24, coat=.0),
        "steel": material("steel", (.55, .56, .57), .32, metal=1.0),
        "slot": material("slot", (.01, .01, .01), .8),
        "key": material("key", (.135, .155, .17), .42, wear=(.32, .33, .33), grain=.10),
        "keylit": material("keylit", (.23, .26, .275), .4, wear=(.45, .45, .43), grain=.10),
        "keyon": material("keyon", (.70, .685, .63), .4, wear=(.38, .3, .22), grain=.10),
        "lamp": material("lamp", (.30, .85, .78), .4, emit=1.6),
        "go": material("go", (.60, .10, .025), .34, wear=(.40, .07, .02), grain=.06, coat=.5),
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


SKINS = {
    # white glaze, a blue enamel line, a gold bead; suns at the corners
    "charter": dict(corner="round", r=.34, bands=[(0, .11, .17, "white", .05), (.10, .19, .12, "blue", .02), (.18, .25, .17, "gold", .035)], key="blue", lit="blue2", on="gold", glass="#0c1a2b", go="gold",
                    mats=dict(white=("#e9e4d6", .3, 0, "#a89a80", .5), blue=("#2b62a0", .28, 0, "#1c3c62", .6), blue2=("#3f7cc0", .28, 0, "#28588c", .6), gold=("#efb23a", .34, .45, "#c98a24", .4))),
    # bent living wood in three growths, leaves where it turns
    "understory": dict(corner="round", r=.40, bands=[(0, .10, .13, "bark", .05), (.08, .20, .19, "wood", .06), (.19, .26, .12, "sap", .035)], key="moss", lit="moss2", on="lime", glass="#10190f", go="bloom",
                       mats=dict(bark=("#5b3b22", .8, 0, "#2f1d10", 0), wood=("#a9743f", .62, 0, "#6d4522", .1), sap=("#d9b173", .5, 0, "#a27a42", .2), moss=("#3d5b2b", .7, 0, "#24391a", 0), moss2=("#527a38", .7, 0, "#365424", 0), lime=("#b5cf5c", .6, 0, "#7f9c38", 0), leaf=("#5f9a38", .5, 0, "#34601e", .2), bloom=("#d0602c", .45, 0, "#8c3416", .3))),
    # cast steel and orange paint, a bolt on every corner
    "halden": dict(corner="cut", r=.40, bands=[(0, .12, .20, "cast", .03), (.12, .24, .14, "paint", .02), (.24, .29, .19, "cast", .02)], key="cast2", lit="cast3", on="melt", glass="#16120f", go="paint",
                   mats=dict(cast=("#5a5c5e", .5, .75, "#35312e", 0), cast2=("#474442", .55, .35, "#2c2624", 0), cast3=("#65605c", .5, .35, "#403834", 0), paint=("#d2601f", .45, 0, "#6e3416", .2), melt=("#f6b73a", .5, 0, "#c47a18", 0))),
    # one dark facet, one pale line, one red lamp
    "watch": dict(corner="cut", r=.30, bands=[(0, .20, .15, "slate", .09), (.19, .225, .10, "pale", .01)], key="slate2", lit="slate3", on="pale", glass="#0c0f17", go="red",
                  mats=dict(slate=("#343a52", .36, .2, "#1f2334", .2), slate2=("#2c3146", .4, .2, "#1e2232", .1), slate3=("#454c6a", .4, .2, "#2e344a", .1), pale=("#c9cdd6", .4, .1, "#8f94a2", 0), red=("#cf2a18", .3, 0, "#7c140a", .5), lamp=("#ff3a22", .4, 0, None, 0, 2.2))),
    # brass and plum lacquer, corners cut like old book plates
    "archive": dict(corner="scallop", r=.24, bands=[(0, .09, .18, "brass", .04), (.08, .20, .13, "plum", .03), (.19, .24, .17, "verd", .022)], key="plum", lit="plum2", on="cream", glass="#1a0f17", go="verd",
                    mats=dict(brass=("#d19c48", .34, .7, "#8c6228", 0), plum=("#7c3f60", .34, 0, "#4a2238", .5), plum2=("#9c5480", .34, 0, "#6a3454", .5), verd=("#4fa596", .5, .1, "#2c6c62", 0), cream=("#eadfc6", .5, 0, "#b8a682", .1))),
    # teak, cream paint and rope, lashed at the corners
    "tidewright": dict(corner="round", r=.26, bands=[(0, .10, .16, "cream", .045), (.09, .21, .12, "teak", .02), (.20, .27, .18, "rope", .035)], key="sea", lit="sea2", on="cream", glass="#07191c", go="buoy",
                       mats=dict(cream=("#ece0c6", .45, 0, "#b39c74", .3), teak=("#9a5f34", .55, 0, "#643a1e", .2), rope=("#cdb27c", .85, 0, "#94784a", 0), sea=("#17696c", .42, 0, "#0e4346", .4), sea2=("#23898c", .42, 0, "#17605f", .4), buoy=("#e76a28", .35, 0, "#a84014", .5))),
    # pearl with a light in the seam
    "quorum": dict(corner="round", r=.56, bands=[(0, .16, .19, "pearl", .08), (.155, .175, .13, "lamp", .006), (.175, .23, .14, "pearl", .025)], key="lilac", lit="lilac2", on="mint", glass="#15112a", go="lilac",
                   mats=dict(pearl=("#e4e3ee", .25, 0, "#c0bcd6", .7), lilac=("#5e4f98", .32, 0, "#433676", .5), lilac2=("#7a69bc", .32, 0, "#5a4a94", .5), mint=("#9fe6d4", .4, 0, "#74c4b0", .3), lamp=("#7ff0d8", .4, 0, None, 0, 1.5))),
}


def skin_mats(S):
    m = mats(); m["glass"] = material("glass", rgb(S["glass"]), .35)
    for k, v in S["mats"].items(): m[k] = material(k, rgb(v[0]), v[1], v[2], wear=rgb(v[3]) if v[3] else None, coat=v[4], grain=.05, emit=v[5] if len(v) > 5 else 0)
    return m


def ring(m, w, h, r, bands, lift=0):
    """The skin's bands round one outline, each a closed moulding."""
    for i0, i1, z, mat, e in bands:
        z += lift; sweep(mat, w, h, r, [(i0, -.1)] + rounded(i0, z-e, i0+e, z) + [(i1-e+e*math.sin(a*math.pi/12), z-e+e*math.cos(a*math.pi/12)) for a in range(1, 7)] + [(i1, -.1)], m[mat], cap=False, hole=True)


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


def corners(m, id, w, h, k=1.0):
    """What each side puts where its frame turns. All of it stays inside the 9-slice corner."""
    for n, (sx, sy) in enumerate([(-1, 1), (1, 1), (1, -1), (-1, -1)]):
        X, Y = sx*w/2, sy*h/2; at = lambda i, j=None: (X-sx*i*k, Y-sy*(i if j is None else j)*k); d = math.atan2(-sy, -sx)
        if id == "charter":
            x, y = at(.20); boss(m, "gold", x, y, .15, .17*k, .25); boss(m, "blue", x, y, .185, .10*k, .3); boss(m, "gold", x, y, .21, .045*k, .8)
            for i in range(12): a = i*math.pi/6; blade(m, "gold", x+math.cos(a)*.13*k, y+math.sin(a)*.13*k, .14, a, .10*k, .022*k)
        if id == "understory":
            x, y = at(.14)
            for a, L, W in [(d+.785, .52, .075), (d-.785, .52, .075), (d+.42, .36, .07), (d-.42, .36, .07)]: blade(m, "leaf", x, y, .19, a, L*k, W*k)
            boss(m, "bloom", x, y, .20, .07*k, .8)
        if id == "halden":
            x, y = at(.255); boss(m, "cast", x, y, .15, .17*k, .15); global CORNER; CORNER = "cut"; o = sweep("nut", .20*k, .20*k, .058*k, [(0, .14)] + rounded(0, .23, .02, .25), m["cast"]); o.location = (x, y, 0); o.rotation_euler[2] = .3+n; boss(m, "melt", x, y, .24, .042*k, .4)
        if id == "watch" and n in (0, 2): x, y = at(.165); o = sweep("lamp", .20*k, .042*k, .012, [(0, .08), (0, .145), (.008, .155)], m["lamp"]); o.location = (x, y, 0); o.rotation_euler[2] = d+math.pi/2
        if id == "archive": x, y = at(.10); boss(m, "brass", x, y, .06, .115*k, .9); boss(m, "verd", x, y, .15, .05*k, .8)
        if id == "tidewright":
            for along in (0, 1):
                for i in range(4):
                    q = (.36+i*.062)*k; o = sweep("lash", .058*k, .33*k, .028*k, [(0, .05)] + rounded(0, .185, .028*k, .213), m["rope"]); x, y = (X-sx*q, Y-sy*.135*k) if along else (X-sx*.135*k, Y-sy*q); o.location = (x, y, 0); o.rotation_euler[2] = (0 if along else math.pi/2)+.12
        if id == "quorum":
            for i, s_ in [(-.42, .035), (0, .06), (.42, .035)]: a = d+math.pi+i; x, y = X-sx*.56*k+math.cos(a)*.47*k, Y-sy*.56*k+math.sin(a)*.47*k; boss(m, "lilac", x, y, .17, s_*k, .8)


def s_panel(m, id, S, w, h):
    g = S["bands"][-1][1]; sweep("glass", w-.10-2*g+.04, h-.10-2*g+.04, max(.05, S["r"]-g if CORNER == "round" else S["r"]-g*.586-.03 if CORNER == "cut" else S["r"]-.03), [(0, -.09), (.02, -.08)], m["glass"]); ring(m, w-.10, h-.10, S["r"], S["bands"]); corners(m, id, w-.10, h-.10)


def s_plate(m, id, S, w, h):
    k = .52; B = [(a*k, b*k, z*.8, q, e*k) for a, b, z, q, e in S["bands"]]; sweep("field", w-.06-2*B[-1][1]+.02, h-.06-2*B[-1][1]+.02, S["r"]*k*.6, [(0, -.06), (.01, -.05)], m["glass"]); ring(m, w-.06, h-.06, S["r"]*k, B)


def s_key(m, id, S, w, h, face, z=.17):
    r = min(S["r"], .30)*.62; sweep("well", w-.02, h-.02, r+.03, [(0, -.1), (0, .02), (.02, .035), (.05, .0), (.055, -.06)], m["dark"])
    rim = S["bands"][0][3] if id not in ("understory", "watch") else S["bands"][-1][3]
    sweep("rim", w-.12, h-.12, r, [(0, -.05)] + rounded(0, z-.10, .03, z-.055) + [(.05, z-.055), (.06, -.05)], m[rim], cap=False, hole=True); sweep("cap", w-.21, h-.21, max(.01, r-.03), [(0, -.05)] + rounded(0, z-.05, .045, z) + [(.08, z-.006)], m[face])


def s_tray(m, id, S, w, h):
    sweep("lip", w-.02, h-.02, .10, [(0, -.1)] + rounded(0, .01, .03, .04) + [(.055, .02), (.06, -.05)], m[S["bands"][-1][3]], cap=False, hole=True); sweep("glass", w-.12, h-.12, .05, [(0, -.05), (.01, -.045)], m["glass"])


def disc(id, w): return {"halden": w*.293, "watch": w*.293, "archive": w*.16}.get(id, w/2)


def s_bezel(m, id, S, w, h):
    B = [(a*1.15, b*1.15, z*1.3, q, e*1.15) for a, b, z, q, e in S["bands"]]; ring(m, w-.14, h-.14, disc(id, w-.14), B); around(m, id, (w-.14)/2-.16, 1.0)


def around(m, id, R, k):
    """The corner's ornament, set round a circle."""
    n = {"charter": 8, "understory": 14, "halden": 8, "watch": 4, "archive": 4, "tidewright": 8, "quorum": 12}[id]
    for i in range(n):
        a = 2*math.pi*(i+.5)/n; x, y = math.cos(a)*R, math.sin(a)*R
        if id == "charter": boss(m, "gold", x, y, .17, .06*k, .7)
        if id == "understory": blade(m, "leaf", math.cos(a)*(R+.03), math.sin(a)*(R+.03), .20, a+1.35, .40*k, .06*k)
        if id == "halden": boss(m, "cast", x, y, .20, .055*k, .6)
        if id == "watch": o = sweep("lamp", .05*k, .20*k, .012, [(0, .08), (0, .19), (.008, .20)], m["lamp"]); a -= math.pi/4; o.location = (math.cos(a)*(R+.06), math.sin(a)*(R+.06), 0); o.rotation_euler[2] = a
        if id == "archive": q = R*1.414-.16; boss(m, "brass", math.cos(a)*q, math.sin(a)*q, .08, .19*k, .8)
        if id == "tidewright":
            for j in (-1, 0, 1): b = a+j*.075/R*1.05; o = sweep("lash", .36*k, .062, .03, [(0, .05)] + rounded(0, .215, .03, .245), m["rope"]); o.location = (math.cos(b)*(R+.02), math.sin(b)*(R+.02), 0); o.rotation_euler[2] = b
        if id == "quorum": boss(m, "lilac" if i % 3 else "mint", x, y, .22, (.03 if i % 3 else .05)*k, .8)


def s_end(m, id, S, w, h, down=False):
    d = -.07 if down else 0; W = w-.16; B = [(a*1.1, b*1.1, z*1.1, q, e) for a, b, z, q, e in S["bands"]]; g = B[-1][1]; sweep("well", W-2*g+.04, W-2*g+.04, disc(id, W)*.9 if id in ("halden", "watch", "archive") else (W-2*g+.04)/2, [(0, -.12), (.02, -.1)], m["slot"]); ring(m, W, W, disc(id, W), B); around(m, id, W/2-.12, .72)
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
}


SKIN_PIECES = {"panel": s_panel, "plate": s_plate, "key": lambda m, i, S, w, h: s_key(m, i, S, w, h, S["key"]), "key-hover": lambda m, i, S, w, h: s_key(m, i, S, w, h, S["lit"]), "key-down": lambda m, i, S, w, h: s_key(m, i, S, w, h, S["key"], .09),
               "key-on": lambda m, i, S, w, h: s_key(m, i, S, w, h, S["on"], .12), "tray": s_tray, "bezel": s_bezel, "endturn": s_end, "endturn-down": lambda m, i, S, w, h: s_end(m, i, S, w, h, True)}


def main():
    global CORNER
    want = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; skins = [x for x in ["ship", *SKINS] if x in want] or ["ship", *SKINS]; only = [x for x in want if x in PIECES]
    for skin in skins:
        out = OUT if skin == "ship" else os.path.join(OUT, skin); os.makedirs(out, exist_ok=True)
        for name, (pw, ph, _, build) in PIECES.items():
            if only and name not in only: continue
            sc = reset(); w, h = pw/PX, ph/PX
            if skin == "ship": CORNER = "two"; build(mats(), w, h)
            else: S = SKINS[skin]; CORNER = S["corner"]; SKIN_PIECES[name](skin_mats(S), skin, S, w, h)
            cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = max(w, h)
            co = bpy.data.objects.new("c", cam); co.location = (0, 0, 5); sc.collection.objects.link(co); sc.camera = co; big = name in ("bezel", "endturn", "endturn-down")
            sc.cycles.samples = 32; sc.render.resolution_x, sc.render.resolution_y = (pw, ph) if big and skin != "ship" else (pw*2, ph*2)  # 9-slice art is drawn at twice its CSS size
            sc.render.filepath = os.path.join(out, name + ".png")
            bpy.ops.render.render(write_still=True)
    json.dump({"_units": "CSS px; each 9-slice image is twice this size", "skins": list(SKINS),
               "pieces": {k: {"size": [v[0], v[1]], "slice": v[2]} for k, v in PIECES.items()}},
              open(os.path.join(OUT, "kit.json"), "w"), indent=1)


main()
