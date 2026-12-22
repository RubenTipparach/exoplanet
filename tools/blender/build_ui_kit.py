"""Exoplanet's console kit: every interface piece modelled as a solid and rendered face on (openspec change ui-kit).

It owns docs/mockups/ui/*.png and docs/mockups/ui/kit.json (each piece's size and 9-slice margins). The look is the colony ship's
own hardware: glazed ceramic shells with worn edges, titanium screws, and smoked glass screens set into them.
A 9-slice piece has its detail in its corners only; tools/ui_post.py then makes every stretched row and column exactly
uniform, so no seam shows at any size.

Run: /opt/blender/blender -b --factory-startup -P tools/blender/build_ui_kit.py -- [piece ...]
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


def outline(w, h, r, cut, n=10):
    """A rounded rectangle; `cut` chamfers the top-right and bottom-left corners instead, the kit's own silhouette."""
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
        o = outline(w-2*inset, h-2*inset, max(0.002, r-inset), max(0, cut-inset*0.6))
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


def main():
    want = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    for name, (pw, ph, _, build) in PIECES.items():
        if want and name not in want: continue
        sc = reset(); w, h = pw/PX, ph/PX
        build(mats(), w, h)
        cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = max(w, h)
        co = bpy.data.objects.new("c", cam); co.location = (0, 0, 5); sc.collection.objects.link(co); sc.camera = co
        sc.render.resolution_x, sc.render.resolution_y = pw*2, ph*2  # drawn at twice the CSS size
        sc.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)
    json.dump({"_units": "CSS px; each PNG is twice this size",
               "pieces": {k: {"size": [v[0], v[1]], "slice": v[2]} for k, v in PIECES.items()}},
              open(os.path.join(OUT, "kit.json"), "w"), indent=1)


main()
