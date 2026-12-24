"""The seven newer factions' leaders as drafts: in their own gear, faces covered, until their faces are sculpted.

Writes docs/mockups/ui/leaders/<faction>.webp (256 x 256, the round portrait) and <faction>-wide.webp (480 x 600). Everything is modeled
here from lathes, lofts and tubes: no body, scan or picture from anywhere else. A face, when it is made, comes from build_leaders.py.
Units are decimeters, z up, the figure looks toward -y.

Run: python -m venv with bpy, then: python tools/blender/build_masks.py -- [faction ...]
"""
import math, os, sys
import bpy, bmesh
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "mockups", "ui", "leaders")
TAU = 2*math.pi


def rgb(h): return tuple(((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (1, 3, 5))


def mat(base, rough=.5, metal=0.0, emit=0.0, wear=None, grain=0.0, scale=40, coat=0.0):
    m = bpy.data.materials.new("m"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; c = rgb(base)
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit*.32
    if wear:  # dirt that settles in two scales of noise, and bare edges
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 10; n.inputs["Roughness"].default_value = .7; r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
        e[0].position = .34; e[1].position = .60; e[0].color = (*[a*.55+w*.45 for a, w in zip(c, rgb(wear))], 1); e[1].color = (*c, 1); nt.links.new(n.outputs["Fac"], r.inputs[0])
        g = nt.nodes.new("ShaderNodeNewGeometry"); v = nt.nodes.new("ShaderNodeBevel"); v.samples = 4; v.inputs["Radius"].default_value = .05; d = nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; nt.links.new(v.outputs[0], d.inputs[0]); nt.links.new(g.outputs["Normal"], d.inputs[1])
        q = nt.nodes.new("ShaderNodeMapRange"); q.inputs[1].default_value = .99; q.inputs[2].default_value = .88; q.inputs[3].default_value = 0; q.inputs[4].default_value = .7; nt.links.new(d.outputs["Value"], q.inputs[0])
        x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; nt.links.new(q.outputs[0], x.inputs[0]); nt.links.new(r.outputs[0], x.inputs[6]); x.inputs[7].default_value = (*[min(1, a*1.5+.12) for a in c], 1); nt.links.new(x.outputs[2], b.inputs["Base Color"])
    if grain:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 4; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = grain; bp.inputs["Distance"].default_value = .04; nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def put(bm, m, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), bevel=0.0, sharp=42):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("o"); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(sharp)); o = bpy.data.objects.new("o", me); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = rot; o.scale = scale
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"; b.angle_limit = math.radians(40); b.harden_normals = False
    return o


def rings(R, m, close=True, wrap=True, **k):
    """A skin over rings of points, capped at both ends."""
    bm = bmesh.new(); L = [[bm.verts.new(p) for p in r] for r in R]
    for a, b in zip(L, L[1:]):
        for i in range(len(a) if wrap else len(a)-1): j = (i+1) % len(a); bm.faces.new((a[i], a[j], b[j], b[i]))
    if close: bm.faces.new(L[0]); bm.faces.new(L[-1])
    return put(bm, m, **k)


def lathe(P, m, n=64, **k): return rings([[(r*math.cos(TAU*i/n), r*math.sin(TAU*i/n), z) for i in range(n)] for r, z in P], m, **k)


def ease(S, n=8):
    """Sections eased between, so a body has no corner where two meet."""
    out = []
    for i in range(len(S)-1):
        a, b, c, d = S[max(0, i-1)], S[i], S[i+1], S[min(len(S)-1, i+2)]
        for s in range(n): t = s/n; out.append([.5*(2*q+(r-p)*t+(2*p-5*q+4*r-w)*t*t+(3*q-p-3*r+w)*t**3) for p, q, r, w in zip(a, b, c, d)])
    return out+[list(S[-1])]


def loft(S, m, n=56, st=8, **k):
    """Sections (z, half width, half depth, forward shift, squareness) stacked up."""
    R = []
    for z, w, d, y, e in ease(S, st):
        r = []
        for i in range(n): a = TAU*i/n; c, s = math.cos(a), math.sin(a); r.append((math.copysign(abs(c)**(2/e), c)*w, math.copysign(abs(s)**(2/e), s)*d-y, z))
        R.append(r)
    return rings(R, m, **k)


def tube(P, r, m, n=14, st=8, r1=None):
    Q = [Vector(p) for p in ease(P, st)] if len(P) > 2 else [Vector(p) for p in P]; R = []; up = Vector((0, 0, 1)); N = len(Q)-1
    for i, p in enumerate(Q):
        t = (Q[min(N, i+1)]-Q[max(0, i-1)]).normalized(); u = t.cross(up if abs(t.z) < .9 else Vector((1, 0, 0))).normalized(); v = t.cross(u); q = r+(r1-r)*i/N if r1 else r
        R.append([tuple(p+(u*math.cos(TAU*j/n)+v*math.sin(TAU*j/n))*q) for j in range(n)])
    return rings(R, m)


def box(x, y, z, w, d, h, m, bevel=.05, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, "co", Vector((v.co.x*w, v.co.y*d, v.co.z*h))) for v in bm.verts]; return put(bm, m, at=(x, y, z), rot=rot, bevel=bevel)


def shell(f, nu, nv, t, m, **k):
    """A curved plate: f(u, v) gives a point, and it gets a thickness."""
    bm = bmesh.new(); V = [[bm.verts.new(f(i/nu, j/nv)) for j in range(nv+1)] for i in range(nu+1)]
    for i in range(nu):
        for j in range(nv): bm.faces.new((V[i][j], V[i+1][j], V[i+1][j+1], V[i][j+1]))
    o = put(bm, m, **k); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = t; s.offset = 0; b = o.modifiers.new("b", "BEVEL"); b.width = t*.35; b.segments = 2; b.limit_method = "ANGLE"; return o


def cap_of(R, a0, a1, e0, e1, squash=(1, 1, 1), at=(0, 0, 0)):
    """Part of a ball: turn a (0 is the front) and height e, in radians."""
    return lambda u, v: (at[0]+math.sin(a0+(a1-a0)*v)*math.cos(e0+(e1-e0)*u)*R*squash[0], at[1]-math.cos(a0+(a1-a0)*v)*math.cos(e0+(e1-e0)*u)*R*squash[1], at[2]+math.sin(e0+(e1-e0)*u)*R*squash[2])


def ball(x, y, z, r, m, s=(1, 1, 1)): return lathe([(max(.001, math.cos(a)*r), math.sin(a)*r) for a in [-math.pi/2+math.pi*i/20 for i in range(21)]], m, 40, at=(x, y, z), scale=s)
def hoop(r, t, m, at, rot=(math.pi/2, 0, 0), n=72): return rings([[((r+t*math.cos(TAU*j/14))*math.cos(TAU*i/n), (r+t*math.cos(TAU*j/14))*math.sin(TAU*i/n), t*math.sin(TAU*j/14)) for j in range(14)] for i in range(n+1)], m, close=False, at=at, rot=rot)
def disc(r, d, m, at, rot=(math.pi/2, 0, 0), n=48): return lathe([(r*.9, 0), (r, r*.08), (r, d-r*.08), (r*.9, d)], m, n, at=at, rot=rot)


def text(s, size, m, at, rot=(math.pi/2, 0, 0), d=.02):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = size; c.extrude = d; c.align_x = "CENTER"; c.align_y = "CENTER"; c.materials.append(m); o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = rot


def both(f): f(1); f(-1)


BODY = [(-6.6, 1.75, 1.10, 0, 2.6), (-5.0, 1.72, 1.10, 0, 2.6), (-3.8, 1.92, 1.16, .05, 2.7), (-2.9, 2.05, 1.05, .02, 2.7), (-2.35, 1.72, .92, 0, 2.5), (-1.95, 1.02, .78, 0, 2.2), (-1.55, .70, .68, 0, 2.0)]


def body(cloth, k=1.0, arms=True, sleeve=.52):
    loft([(z, w*k, d*k, y, e) for z, w, d, y, e in BODY], cloth)
    if arms: both(lambda s: (ball(s*1.92*k, .05, -2.85, .66*k, cloth), tube([(s*1.98*k, .05, -2.9), (s*2.28*k, .05, -4.2), (s*2.35*k, -.15, -5.6), (s*2.1*k, -.7, -6.8)], sleeve*1.1*k, cloth, 24, 8, sleeve*.85*k)))


def light(at, to, e, c, size):
    l = bpy.data.lights.new("a", "AREA"); l.energy = e; l.color = rgb(c); l.size = size; o = bpy.data.objects.new("a", l); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(to)-Vector(at)).to_track_quat("-Z", "Y").to_euler()


def loft_(b):  # Teodora Quill, First Pilot: up on a mast, wing spars folded at her back
    b.sky("#8fb2cc", 1.1); al, dk, cl, or_, web = mat("#b7c2cc", .34, .75, wear="#4a5662"), mat("#1f2a33", .55, .2, wear="#0c1013"), mat("#4d6273", .8, grain=.35, scale=26), mat("#ff7a4d", .7, grain=.25, scale=30), mat("#2a343c", .7, grain=.3)
    body(cl, .92, sleeve=.46); lathe([(1.02, -2.25), (1.10, -1.95), (1.02, -1.55), (.86, -1.35), (.80, -1.50)], web, close=False); hoop(.98, .07, al, (0, 0, -1.52), (0, 0, 0))
    loft([(-1.25, .60, .68, .05, 2.2), (-.95, .92, 1.00, .10, 2.3), (0, 1.12, 1.24, .02, 2.2), (.75, .98, 1.12, -.08, 2.1), (1.15, .60, .72, -.14, 2.1), (1.30, .08, .10, -.16, 2)], al)
    shell(cap_of(1.24, -1.25, 1.25, -.42, .34, (1, 1.10, .95)), 14, 40, .07, mat("#ff8a4a", .06, .92, coat=1)); shell(cap_of(1.27, -1.30, 1.30, .34, .46, (1, 1.10, .95)), 3, 40, .10, dk); shell(cap_of(1.27, -1.30, 1.30, -.54, -.42, (1, 1.10, .95)), 3, 40, .10, dk)
    loft([(-1.12, .20, .16, 1.12, 2.4), (-.86, .34, .24, 1.12, 2.6), (-.56, .22, .16, 1.18, 2.4)], dk); both(lambda s: (disc(.30, .16, dk, (s*1.08, .1, -.05), (0, s*math.pi/2, 0)), hoop(.19, .035, or_, (s*1.25, .1, -.05), (0, math.pi/2, 0))))
    for i, s in [(i, s) for i in range(4) for s in (1, -1)]:
        a = .30+.30*i; tip = (s*(.9+2.9*math.sin(a)), 1.2+.12*i, -2.4+4.6*math.cos(a)); tube([(s*.55, 1.05, -2.9), tip], .055, al, 10)
        if i < 3: b0, b1 = a, a+.30; shell(lambda u, v, b0=b0, b1=b1, s=s: (s*(.62+(.28+2.9*math.sin(b0+(b1-b0)*v))*u), 1.12+.1*v+.10*math.sin(v*math.pi), -2.85+(.45+4.4*math.cos(b0+(b1-b0)*v)-.35*math.sin(v*math.pi))*u), 12, 8, .025, or_ if i % 2 == 0 else mat("#dfe6ea", .8, grain=.2))
    both(lambda s: (tube([(s*1.18, -.72, -2.10), (s*1.05, -1.18, -3.2), (s*.55, -1.26, -4.4), (s*.1, -1.24, -5.2)], .13, web, 12), box(s*1.03, -1.22, -3.25, .42, .10, .30, al)))
    disc(.42, .14, al, (0, -1.22, -4.75)); hoop(.30, .035, mat("#ff8a5c", .4, emit=3), (0, -1.38, -4.75)); box(-.62, -1.20, -3.85, .55, .16, .40, dk); [box(-.80+.18*i, -1.30, -3.85, .09, .02, .18+.05*(i % 2), mat("#a8dcff", .4, emit=2), .01) for i in range(3)]
    for x, y, h in [(-4.2, 9, 9), (4.8, 14, 7), (1.6, 22, 12), (-9, 24, 10)]: tube([(x, y, -12), (x+.5, y, h)], .13, dk, 8); [lathe([(.05, 0), (1.3, .2), (1.6, .55), (1.2, .85), (.05, .95)], al, 24, at=(x+.3, y, z)) for z in range(-6, int(h)-1, 3)]; tube([(x+.5, y, h), (x+9, y+3, -8)], .04, dk, 6)
    for x, y, z, r in [(-7, 34, -5, 6), (3, 38, -7, 8), (13, 36, -4, 6), (-16, 40, -8, 9)]: ball(x, y, z, r, mat("#e8eef2", 1), (1.6, 1, .5))
    return "#ffe9d0", "#ff9a70"


def wakened(b):  # Bastian Roe, First Up: the coat they woke in, frost still on the glass
    b.sky("#0e2027", .35); ice, quilt, dk, fl = mat("#c9dde3", .30, .05, wear="#7fa0aa", coat=.4), mat("#3f5f6b", .85, grain=.4, scale=20), mat("#1c2c33", .5, .3, wear="#0a1114"), mat("#ffb27a", .4, emit=5)
    body(quilt, 1.08, sleeve=.62)
    for i in range(5): z = -2.05+.21*i; r = 1.62-.10*i; rings([[((r+.21*math.cos(TAU*j/16)+.025*math.sin(i*2+12*TAU*q/72))*math.cos(TAU*q/72), (r*.86+.21*math.cos(TAU*j/16))*math.sin(TAU*q/72), z-.10*math.cos(TAU*q/72+math.pi/2)*0+.17*math.sin(TAU*j/16)+(.16 if math.sin(TAU*q/72) > 0 else 0)*math.sin(TAU*q/72)) for j in range(16)] for q in range(73)], quilt if i % 2 else mat("#d3e2e6", .85, grain=.4, scale=22), close=False)
    loft([(-1.35, .86, .86, 0, 2.4), (-.9, 1.16, 1.14, 0, 2.6), (0, 1.36, 1.32, -.06, 2.6), (.8, 1.22, 1.20, -.10, 2.5), (1.30, .78, .80, -.12, 2.3), (1.48, .10, .10, -.14, 2)], ice)
    g = mat("#35525d", .16, .0, coat=1); g.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*rgb("#ffb880"), 1); g.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .05
    lathe([(.98, 0), (1.02, .06), (.98, .16), (.86, .20), (.80, .12)], dk, 64, close=False, at=(0, -1.18, -.02), rot=(math.pi/2, 0, 0), scale=(.98, 1.05, 1)); hoop(.84, .040, fl, (0, -1.33, -.02)); lathe([(.82, 0), (.72, .13), (.48, .24), (.20, .29), (.002, .30)], g, 64, at=(0, -1.22, -.02), rot=(math.pi/2, 0, 0), scale=(1, 1.06, 1))
    for i in range(60):  # frost creeping in from the rim
        a = TAU*i/60; q = .66+.07*math.sin(i*2.7)+.05*math.sin(i*5.1); tube([(math.sin(a)*.80, -1.30, math.cos(a)*.85-.02), (math.sin(a+.10)*(q+.80)/2, -1.42, math.cos(a+.10)*(q+.82)/2-.02), (math.sin(a+.04)*q, -1.48, math.cos(a+.04)*q-.02)], .030, ice, 6, 4, .005)
    for i in range(9): a = -1.2+i*.30; tube([(math.sin(a)*1.0, -1.40, math.cos(a)*1.06-.02), (math.sin(a)*(.66+.10*(i % 3)), -1.50, math.cos(a)*(.70+.08*(i % 2))-.02)], .022, ice, 6, 1, .004)
    both(lambda s: (box(s*1.36, .0, -.05, .26, .72, .82, dk, .08), box(s*1.50, -.05, -.05, .06, .34, .10, fl, .02), box(s*1.15, -1.12, -3.6, .50, .14, .95, ice, .06), tube([(s*1.36, .2, -.4), (s*1.75, .1, -1.2), (s*1.4, -.6, -2.2), (s*1.15, -1.1, -3.1)], .10, dk, 12)))
    box(0, -1.24, -3.35, .88, .16, .62, dk, .06); text("0001", .36, fl, (0, -1.34, -3.35)); [box(s*.16, -1.26, -4.1-.5*i, .07, .08, .36, ice, .02) for i in range(4) for s in (1, -1)]
    for i in range(-3, 4):
        for j in range(3): x, z = i*3.1, -5+j*3.6; loft([(-1.5, .9, .6, 0, 4), (0, 1.15, .7, 0, 4), (1.4, .9, .6, 0, 4)], ice, at=(x, 11, z)); box(x, 10.2, z+.45, 1.0, .1, .85, fl if (i*2+j) % 3 else mat("#12313c", .3), .2)
    return "#dff3ff", "#ffa060"


def remade(b):  # Liriope Sandh, First Patient: a mask she grew, and no glass anywhere
    b.sky("#123028", .5); iv, ro, pl, gr = mat("#d8cdbf", .42, wear="#a08c7c", coat=.25), mat("#a9655f", .55, wear="#6b3b3a", grain=.15), mat("#3a2833", .75, grain=.3, scale=30), mat("#6ff0c0", .4, emit=4)
    body(pl, .94, sleeve=.42); [loft([(-.13, .62-.02*i, .60-.02*i, 0, 2.1), (0, .69-.02*i, .67-.02*i, 0, 2.1), (.13, .60-.02*i, .58-.02*i, 0, 2.1)], ro if i % 2 else iv, at=(0, .06, -1.98+.24*i)) for i in range(4)]
    loft([(-1.28, .30, .34, .62, 2.1), (-1.08, .54, .66, .36, 2.2), (-.6, .84, .98, .16, 2.2), (0, 1.00, 1.16, .02, 2.2), (.6, .96, 1.14, -.08, 2.1), (1.02, .66, .80, -.12, 2.1), (1.20, .08, .10, -.14, 2)], ro)
    F = lambda u, v: None
    def mask(u, v):  # brow, a long nose ridge, cheeks and chin in one plate
        x = (v-.5)*2; z = 1.02-2.22*u; w = .98*math.sqrt(max(.02, 1-((z+.02)/1.22)**2*.86)); f = math.sqrt(max(0, 1-(x*.90)**2)); y = -(1.24-.10*(z*z))*f; ridge = .20*math.exp(-(x/.16)**2)*math.exp(-((z+.12)/.42)**2); eye = -.17*sum(math.exp(-((x-s*.42)/.24)**2-((z-.16)/.15)**2) for s in (1, -1)); chin = .10*math.exp(-(x/.35)**2-((z+.98)/.22)**2); brow = .07*math.exp(-((z-.40)/.12)**2)*(1-math.exp(-(x/.10)**2)); return (x*w, y-ridge-eye-chin-brow, z)
    shell(mask, 72, 72, .06, iv)
    both(lambda s: (loft([(-.055, .02, .03, 0, 2), (0, .23, .05, 0, 2), (.055, .02, .03, 0, 2)], gr, 24, at=(s*.385, -1.045, .155), rot=(0, s*-.10, s*.42)), [tube([(s*(.60-.035*i), -.98+.02*i, -.42-.15*i), (s*(.76-.05*i), -.72+.03*i, -.40-.17*i), (s*(.85-.07*i), -.40, -.30-.18*i)], .026, gr, 10) for i in range(3)]))
    for i in range(5):  # a crest of plates laid back over the skull, each under the one before
        a = .42+.36*i; c = (0, -math.cos(a)*1.08+.06, math.sin(a)*1.10+.02); shell(lambda u, v, a=a, i=i: ((v-.5)*(1.16-.10*abs(i-1.5))*(1-.55*u*u), -math.cos(a+.52*u)*(1.10+.20*u)*(1-.42*(v*2-1)**2)+.04, math.sin(a+.52*u)*(1.14+.22*u)*(1-.16*(v*2-1)**2)), 10, 14, .055, [iv, ro][i % 2])
    both(lambda s: [shell(lambda u, v, i=i: (s*(.72+.62*v+.30*i)*1.0, -.95*math.cos(u*1.9-.55)*(1-.10*i), -1.98-.22*i-.42*v*v+.10*math.sin(u*math.pi)), 14, 8, .07, [iv, ro, iv][i]) for i in range(3)])
    [shell(lambda u, v, i=i: ((v-.5)*(1.30-.16*i), -1.16-.10*math.cos((v-.5)*2.4), -3.0-.52*i-.44*u-.16*math.cos((v-.5)*3)), 6, 16, .07, iv if i % 2 == 0 else ro) for i in range(5)]; ball(0, -1.36, -3.08, .12, gr)
    for i, (x, z, r) in enumerate([(-5, 2.5, 2.2), (4.6, 3.4, 1.7), (5.6, -2.2, 2.0), (-5.6, -3.6, 1.5)]): hoop(r, .22, iv, (x, 9, z)); disc(r, .1, mat(["#2f7a62", "#5fd8ac"][i % 2], .5, emit=.8), (x, 9.3, z))
    for i in range(-3, 4): tube([(i*3, 10.4, -9), (i*2.7, 9.6, 0), (i*1.5, 7.8, 7)], .24, ro, 12)
    return "#fff0e2", "#6ff0c0"


def carriers(b):  # Domenico Asante, Broker: a long coat, a lifted case, and the price where a face would be
    b.sky("#1b2026", .5); mu, co, cy, bk, cl = mat("#c9a227", .45, .35, wear="#5e4a12"), mat("#2c2f36", .75, grain=.3, scale=28), mat("#45d2ea", .4, emit=4), mat("#0b1116", .12, .1, coat=1), mat("#a8861f", .82, grain=.4, scale=22)
    body(co, .98, sleeve=.50); both(lambda s: (shell(lambda u, v: (s*(.60+1.52*u+.16*math.sin(v*2)*u), -.98*math.cos(v*2.7-.35)*(1.02-.10*u), -1.78-.92*u*u-.10*math.sin(v*3)), 12, 24, .10, cl), shell(lambda u, v: (s*(.38+.95*v+.12*u), -1.22+.42*v*v-.10*u*(1-v), -2.5-3.9*u), 16, 10, .09, cl), shell(lambda u, v: (s*(.30+.62*v*(1-.65*u)+.10), -1.20+.12*v-.10*u, -1.75-1.75*u-.25*v), 10, 6, .07, mu), box(s*2.02, -.1, -2.45, .92, 1.15, .22, mu, .05, (0, s*.34, 0))))
    loft([(-1.7, .82, .80, 0, 3), (-1.35, .92, .90, 0, 3), (-1.2, .84, .82, 0, 3)], co)
    loft([(-1.22, .74, .74, 0, 4), (-1.05, 1.00, 1.02, 0, 4.4), (.72, 1.08, 1.10, 0, 4.6), (1.02, .94, .96, 0, 4.4), (1.12, .60, .62, 0, 4)], mu, st=5); box(0, -1.07, -.10, 1.66, .16, 1.20, co, .10); box(0, -1.13, -.10, 1.44, .12, .98, bk, .08)
    text("48", .84, cy, (-.12, -1.20, -.02)); text("+3", .24, mat("#f3c73a", .4, emit=3), (.50, -1.20, .24)); box(-.12, -1.20, -.47, .92, .02, .05, cy, .01); both(lambda s: ([box(s*1.10, y, 0, .10, .16, 1.3, co, .03) for y in (-.5, -.1, .3)], box(s*1.02, -1.0, .92, .22, .22, .22, co, .04), box(s*1.02, -1.0, -1.0, .22, .22, .22, co, .04))); box(0, .05, 1.17, .70, .9, .12, co, .04); tube([(.80, .4, 1.0), (.84, .4, 2.3)], .03, co, 8); ball(.84, .4, 2.3, .07, cy)
    tube([(-1.02, -1.18, -2.3), (0, -1.42, -3.35), (1.02, -1.18, -2.3)], .055, mat("#8f979d", .3, .9), 10); box(0, -1.46, -3.55, .64, .12, .42, co, .05); [box(-.18+.18*i, -1.54, -3.55, .11, .02, [.12, .20, .26][i], cy, .01) for i in range(3)]
    K = ["#b9553a", "#4d7f86", "#c9a227", "#d8d3c4", "#8a3c2a"]
    for i in range(-3, 4):
        for j in range(5):
            m = mat(K[(i*3+j*2) % 5], .6, .2, wear="#2a201a"); x, z = i*4.1+(j % 2)*.5, -8+j*3.0; box(x, 12, z, 3.9, 3, 2.85, m, .06); [box(x-1.5+q*.5, 10.45, z, .24, .12, 2.3, m, .03) for q in range(7)]
    box(-5.2, 9.5, 3.6, 2.6, .3, 1.2, bk); text("76  12  95", .62, cy, (-5.2, 9.3, 3.6))
    return "#fff1d6", "#38c6e0"


def outbound(b):  # Halima Trevanion, Mission Lead: helmet on, because it might be today
    b.sky("#060b18", .5); wh, na, or_, st, au = mat("#e2e0da", .42, wear="#8c877c", coat=.2), mat("#1f2a44", .6, .1, wear="#0c1120"), mat("#ff5a1f", .5, wear="#8c2c0c"), mat("#9aa1a6", .3, .9), mat("#d08a2a", .07, 1.0)
    cloth = mat("#d9d6ce", .85, grain=.5, scale=18); body(cloth, 1.10, sleeve=.66); [hoop(.70-.02*i, .05, na, (s*2.42, .02, -4.05-.42*i), (.05, 0, 0)) for i in range(4) for s in (1, -1)]
    lathe([(1.05, -2.02), (1.32, -1.92), (1.38, -1.70), (1.24, -1.55), (1.12, -1.60)], or_, close=False); hoop(1.24, .08, st, (0, 0, -1.50), (0, 0, 0)); [box(1.33*math.sin(a), -1.33*math.cos(a), -1.76, .22, .14, .24, st, .03, (0, 0, a)) for a in (-1.2, -.6, 0, .6, 1.2)]
    ball(0, 0, 0, 1.52, wh, (1, 1, 1)); shell(cap_of(1.57, -1.12, 1.12, -.62, .58), 22, 40, .06, au); shell(cap_of(1.60, -1.20, 1.20, .58, .74), 4, 40, .14, wh); shell(cap_of(1.60, -1.20, 1.20, -.76, -.62), 4, 40, .12, na); both(lambda s: shell(cap_of(1.60, s*1.12, s*1.24, -.70, .68), 20, 3, .12, na))
    for i in range(12):
        for j in range(2):
            if (i+j) % 2: a = -1.5+i*.25; shell(cap_of(1.555, a, a+.25, .92+.13*j, 1.05+.13*j), 2, 4, .03, na)
    both(lambda s: (disc(.36, .20, na, (s*1.42, .12, -.05), (0, s*math.pi/2, 0)), box(s*1.05, -.95, 1.12, .34, .30, .22, na, .05, (-.5, 0, s*.5)), box(s*1.09, -1.12, 1.10, .22, .06, .12, mat("#fff0d0", .4, emit=9), .02, (-.3, 0, s*.5))))
    box(0, -1.32, -3.5, 1.5, .38, 1.05, wh, .10); [disc(.13, .10, [or_, na, st][i], (-.45+.45*i, -1.50, -3.25)) for i in range(3)]; box(0, -1.52, -3.72, 1.1, .04, .26, mat("#0b1116", .2), .02); text("T-00", .24, mat("#ffb48a", .4, emit=3), (0, -1.56, -3.72)); both(lambda s: tube([(s*.7, -1.4, -3.7), (s*1.25, -1.5, -3.2), (s*1.3, -1.15, -2.3), (s*.95, -.95, -1.9)], .13, or_ if s > 0 else st, 14))
    disc(.44, .06, na, (-1.55, -1.10, -3.15), (math.pi/2, 0, -.5)); hoop(.38, .04, or_, (-1.58, -1.17, -3.15), (math.pi/2, 0, -.5)); [box(1.35, -1.12, -2.9-.17*i, .6, .05, .10, [na, wh, or_][i], .01, (0, 0, .5)) for i in range(3)]
    for x in (3.6,): lathe([(1.7, -14), (1.7, 5), (1.45, 7), (.6, 9), (.02, 9.4)], wh, 40, at=(x, 13, 0)); [lathe([(1.72, z), (1.74, z+.05), (1.74, z+1.2), (1.72, z+1.25)], na, 40, at=(x, 13, 0)) for z in (-6, 1.5)]
    for x, y in [(-1.2, 13), (-1.2, 15), (-3.4, 13), (-3.4, 15)]: tube([(x, y, -14), (x, y, 11)], .12, or_, 8)
    [tube([(-1.2, 13, z), (-3.4, 13, z+2)], .07, or_, 6) for z in range(-10, 9, 2)]; [box(-2.3, 14, z, 2.6, 2.4, .1, st, .02) for z in range(-10, 11, 4)]; [box(.8, 14, z, 3, .5, .3, st, .05) for z in (-2, 4)]; [ball(x, 20, z, .16, mat("#fff3d8", .4, emit=30)) for x, z in [(-6.5, 3.5), (-6.1, 3.5), (7.6, 5.2), (8.0, 5.2)]]
    return "#fff6e8", "#ff7a3a"


def attendants(b):  # Eleven, First Steward: not a person, and very polite about it
    b.sky("#121a21", .6); en, gy, ru, bl, gl = mat("#dfe4e6", .28, .02, wear="#9aa5aa", coat=.6), mat("#59636d", .45, .4, wear="#262c31"), mat("#23282c", .7), mat("#4aa3ff", .4, emit=7), mat("#070c11", .08, coat=1)
    loft([(-6.6, 1.35, 1.0, 0, 3.4), (-4.6, 1.55, 1.12, 0, 3.6), (-3.1, 1.85, 1.15, 0, 3.8), (-2.35, 1.70, 1.0, 0, 3.4), (-2.05, 1.05, .75, 0, 3)], en); lathe([(.60, -2.15), (.66, -2.0), (.56, -1.9)], gy, at=(0, 0, 0)); both(lambda s: (tube([(s*.26, .05, -2.1), (s*.20, .02, -1.15)], .075, mat("#a8b0b5", .25, .95), 12), tube([(s*.42, .15, -2.05), (s*.50, .25, -1.6), (s*.34, .2, -1.15)], .05, ru, 10))); tube([(0, .1, -2.1), (0, .06, -1.1)], .17, gy, 20)
    loft([(-1.10, .70, .62, 0, 3.6), (-.88, 1.12, .92, 0, 4), (0, 1.30, 1.02, 0, 4.4), (.72, 1.16, .92, 0, 4), (.96, .76, .60, 0, 3.6)], en, st=8); loft([(-.62, .74, .16, 0, 4), (0, .96, .20, 0, 4.4), (.60, .76, .16, 0, 4)], gl, at=(0, -.92, -.03)); hoop(.42, .062, bl, (0, -1.13, -.03)); hoop(.58, .022, gy, (0, -1.11, -.03)); lathe([(.24, 0), (.22, .06), (.10, .12), (.002, .13)], bl, 40, at=(0, -1.09, -.03), rot=(math.pi/2, 0, 0))
    both(lambda s: (disc(.34, .16, gy, (s*1.24, 0, -.02), (0, s*math.pi/2, 0)), disc(.18, .06, bl, (s*1.40, 0, -.02), (0, s*math.pi/2, 0)))); tube([(.95, .1, .75), (1.02, .1, 1.65)], .035, gy, 10); ball(1.02, .1, 1.68, .08, mat("#ffcf70", .4, emit=4))
    both(lambda s: (ball(s*2.02, 0, -2.75, .56, gy), loft([(-.55, .30, .34, 0, 3), (0, .60, .60, 0, 3.2), (.42, .46, .46, 0, 3), (.52, .2, .2, 0, 3)], en, at=(s*2.12, 0, -2.62), rot=(0, s*.25, 0)), tube([(s*2.1, 0, -3.0), (s*2.45, -.05, -4.5)], .20, gy, 18), loft([(-1.1, .30, .30, 0, 3), (0, .40, .40, 0, 3), (.7, .28, .28, 0, 3)], en, at=(s*2.44, -.15, -5.0))))
    box(0, -1.14, -3.15, 1.60, .05, .72, gy, .10); text("11", .56, en, (-.42, -1.18, -3.17)); [box(.28+.26*i, -1.18, -3.05, .14, .03, .14, bl if i < 2 else mat("#35506a", .4), .03) for i in range(3)]; box(.52, -1.18, -3.34, .62, .03, .07, en, .01); [box(0, -1.12, -4.15-.24*i, 1.1-.1*i, .05, .07, ru, .02) for i in range(4)]
    for s in (1, -1):
        for i in range(5):
            for j in range(5): x = s*(4.6-.12*i); box(x, 4+i*3.2, -6+j*2.5, .5, 2.9, 2.2, en, .14); box(x-s*.30, 4+i*3.2, -6+j*2.5+.55, .06, 1.1, .14, gy, .03); (i*3+j) % 4 or box(x-s*.30, 4+i*3.2, -6+j*2.5-.2, .06, .5, .28, bl, .05)
    [box(0, 4+i*3.2, 7.2, 5.5, .5, .15, mat("#dcecff", .4, emit=4), .03) for i in range(5)]; box(0, 21, 0, 9.5, .3, 16, gy); hoop(2.3, .25, en, (0, 20.6, .6)); disc(2.2, .1, mat("#2d5f94", .4, emit=.5), (0, 20.8, .6))
    return "#eef6ff", "#4aa3ff"


def sixth(b):  # Marek Ondura, Door Captain: a mask cut from the door, and the seam that held
    b.sky("#140a07", .4); ru, sc, be, am, bl = mat("#6e3427", .6, .5, wear="#2a120c"), mat("#2c1f1c", .65, .4, wear="#100907"), mat("#a39a92", .34, .85), mat("#ffb000", .4, emit=7), mat("#4a3d34", .95, grain=.6, scale=16)
    body(mat("#3a302b", .88, grain=.45, scale=22), 1.06, sleeve=.60); W = lambda P, r=.040: [ball(p.x, p.y, p.z, r*(1+.12*math.sin(i*2.1)), be, (1, 1, .8)) for i, p in enumerate([Vector(q) for q in ease(P, 14)])]
    shell(lambda u, v: ((1.02+1.42*u+.10*math.sin(v*17)*u)*math.sin(-2.6+5.2*v), .12-(.80+.42*u+.07*math.sin(v*17)*u)*math.cos(-2.6+5.2*v), -1.62-1.05*u*u-.55*u-.10*math.sin(v*11)*u), 16, 90, .10, bl); lathe([(.98, -2.0), (1.08, -1.72), (.95, -1.42), (.80, -1.4)], bl, close=False)
    loft([(-1.25, .72, .74, 0, 2.4), (-.8, 1.04, 1.06, 0, 2.6), (0, 1.18, 1.20, -.05, 2.5), (.75, 1.02, 1.06, -.08, 2.3), (1.18, .60, .64, -.10, 2.2), (1.32, .1, .1, -.1, 2)], sc)
    P = lambda x, z: (x, -1.42+.30*x*x+.10*max(0, abs(z)-.7), z)
    def plate(u, v):
        z = 1.02-2.30*u; w = .92 if z > -.2 else .92-.42*((-.2-z)/1.08)**1.3; w -= .16*max(0, (z-.62)/.4); return P((v-.5)*2*w, z)
    shell(plate, 26, 24, .13, ru); shell(lambda u, v: (lambda p: (p[0], p[1]-.08, p[2]))(P((v-.5)*1.50, .40-.52*u)), 8, 20, .10, sc); box(0, -1.60, .14, 1.16, .05, .13, am, .03); [box(-.44+.22*i, -1.63, .14, .035, .05, .20, sc, .008) for i in range(5)]
    W([P(-.60, .92), P(-.30, .60), P(-.36, .46)]); W([P(.78, -.22), P(.40, -.50), P(.44, -.86), P(.28, -1.12)]); W([P(-.86, -.1), P(-.74, -.55), P(-.50, -.98)]); [disc(.07, .07, be, tuple(Vector(P(x, z))+Vector((0, -.05, 0)))) for x, z in [(-.72, .74), (.72, .74), (-.80, .02), (.80, .02), (-.44, -1.0), (.40, -1.16)]]
    both(lambda s: (disc(.24, .20, sc, (s*.42, -1.28, -.66), (math.pi/2, 0, s*.35)), [box(s*(.44), -1.52, -.66+.09*(i-1), .30, .03, .035, be, .005, (0, 0, s*.35)) for i in range(3)], disc(.32, .22, ru, (s*1.10, .05, .0), (0, s*math.pi/2, 0)), hoop(.20, .04, be, (s*1.33, .05, 0), (0, math.pi/2, 0))))
    both(lambda s: (shell(cap_of(.98, s*.1, s*1.9, -.35, 1.15, (1.05, 1.0, .75), (s*1.95, .05, -2.72)), 12, 18, .11, ru if s > 0 else sc), W([(s*1.75, -.93, -2.45), (s*2.35, -.75, -2.35), (s*2.80, -.25, -2.40)])))
    tube([(-1.5, -1.06, -2.9), (0, -1.36, -4.1), (1.5, -1.06, -5.2)], .14, sc, 14); hoop(.40, .055, am if False else mat("#d9930c", .45, .4, wear="#5a3a06"), (-.10, -1.48, -3.95)); [tube([(-.10, -1.48, -3.95), (-.10+.38*math.cos(a), -1.48, -3.95+.38*math.sin(a))], .035, mat("#d9930c", .45, .4), 8) for a in (.5, .5+TAU/3, .5+2*TAU/3)]; box(.95, -1.18, -3.4, .5, .1, .5, ru, .03); text("6", .42, am, (.95, -1.25, -3.4))
    hoop(5.0, .7, ru, (.6, 13, .6)); disc(4.7, .3, sc, (.6, 13.8, .6)); [disc(.28, .3, be, (.6+5.0*math.cos(TAU*i/14), 12.3, .6+5.0*math.sin(TAU*i/14))) for i in range(14)]; hoop(1.9, .20, mat("#d9930c", .5, .4), (.6, 12.6, .6)); [tube([(.6, 12.6, .6), (.6+4.2*math.cos(a), 13, .6+4.2*math.sin(a))], .20, sc, 10) for a in [TAU*i/6 for i in range(6)]]
    hoop(4.35, .05, mat("#ff6a1a", .4, emit=9), (.6, 13.2, .6)); [box(x, 15, 0, 5, .5, 26, sc, .1) for x in (-7.4, 8.6)]
    return "#ffdcb8", "#ff7a1f"


WHO = {"loft": loft_, "wakened": wakened, "remade": remade, "carriers": carriers, "outbound": outbound, "attendants": attendants, "sixth": sixth}


class Set:
    def sky(self, c, e):
        w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*rgb(c), 1); w.node_tree.nodes["Background"].inputs[1].default_value = e


def main():
    want = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; os.makedirs(OUT, exist_ok=True)
    for id in want or WHO:
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .35
        key, rim = WHO[id](Set()); light((-5.5, -7, 5), (0, 0, -.8), 1700 if id == "sixth" else 1000, key, 2.2); light((5.2, 3.6, 2.6), (0, 0, -1), 1100, rim, 1.6); light((-4.5, 4.5, 1), (0, 0, -2), 260, rim, 2); light((4, -8, -2), (0, 0, -2), 110, "#9fb6cc", 5); light((0, 6, 7), (0, 13, 0), 900, key, 4)
        for name, w, h, eye, to, lens in [("-wide", 480, 600, (-1.5, -14.6, .1), (0, 0, -1.22), 82), ("", 256, 256, (-1.3, -12.6, .35), (0, 0, -.42), 100)]:
            cam = bpy.data.cameras.new("c"); cam.lens = lens; cam.sensor_width = 36; cam.sensor_fit = "HORIZONTAL"; cam.dof.use_dof = True; cam.dof.focus_distance = (Vector(eye)-Vector((0, -1, 0))).length; cam.dof.aperture_fstop = .13; o = bpy.data.objects.new("c", cam); o.location = eye; o.rotation_euler = (Vector(to)-Vector(eye)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); sc.camera = o
            sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.image_settings.file_format = "WEBP"; sc.render.image_settings.quality = 88; sc.render.filepath = os.path.join(OUT, f"{id}{name}.webp"); bpy.ops.render.render(write_still=True)
        print("made", id, flush=True)


main()
