"""What every leader is made with: a head, hands, a body, hair, cloth and metal (openspec change factions).

It owns the sculptors build_leaders.py calls. A person is distance fields (sculpt.py) turned to smooth meshes, hair is real
strands combed along a flow, and surfaces are Blender node materials. All of it is ours: no MakeHuman, no scan, no bought
body (owner, 2026-12-22). Metres, z up, a figure faces -y; g = -1 is the person's right side, on the viewer's left.
"""
import json, math, os, zlib
import bpy
import numpy as np
from sculpt import V, ball, bone, path, slab, join, cut, meet, step, mirror, mesh

FINE = 1.0                                                                 # sampling multiplier: 1 for the picture, 2 for a preview


def unit(v): v = np.asarray(v, np.float32); return v/np.linalg.norm(v)


def lin(h, k=1.0): return np.array([min(1, (c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4)*k) for c in (int(h[i:i+2], 16)/255 for i in (1, 3, 5))], np.float32)


def rot(yaw=0, pitch=0, roll=0):
    """Turn a head: yaw to the viewer's right, pitch down, roll toward the viewer's right shoulder; radians."""
    a, b, c = (np.array(m, np.float32) for m in ([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]], [[1, 0, 0], [0, math.cos(pitch), -math.sin(pitch)], [0, math.sin(pitch), math.cos(pitch)]], [[math.cos(roll), 0, math.sin(roll)], [0, 1, 0], [-math.sin(roll), 0, math.cos(roll)]])); return a@b@c


# ---- Objects
def put(name, v, f, mat, col=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(), [], [tuple(int(i) for i in x) for x in f]); me.validate()
    if col is not None: a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([col, np.ones((len(col), 1))], 1).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [smooth]*len(me.polygons)); o = bpy.data.objects.new(name, me); o.data.materials.append(mat); bpy.context.scene.collection.objects.link(o); return o


def grow(name, field, lo, hi, h, mat, paint=None):
    """A field's skin as an object. `paint` gives each point its colour."""
    v, f = mesh(field, V(*lo), V(*hi), h*FINE); v = np.asarray(v, np.float32)
    if paint and len(v) and LIVE and name not in ("head", "bust"): e = h*FINE*.55; return put(name, v, f, mat, sum(paint(v+V(*o)*e) for o in ((1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1), (0, 0, 0)))/5)      # a printed edge is softened by sampling round each point, so it never shows steps
    return put(name, v, f, mat, paint(v) if paint else None) if len(v) else None


def tube(name, pts, r, mat, cyc=False, res=4):
    """A round cord through pts; r is one radius or one a point."""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = 1; c.bevel_resolution = res; c.use_fill_caps = True; s = c.splines.new("POLY"); s.points.add(len(pts)-1); rs = np.broadcast_to(np.asarray(r, float), len(pts))
    s.points.foreach_set("co", np.concatenate([np.asarray(pts, float), np.ones((len(pts), 1))], 1).ravel()); s.points.foreach_set("radius", rs); s.use_cyclic_u = cyc; s.use_smooth = True; o = bpy.data.objects.new(name, c); c.materials.append(mat); bpy.context.scene.collection.objects.link(o); return o


def spline(pts, n=40, cyc=False):
    """A smooth curve through pts (Catmull-Rom), n points a span."""
    P = np.asarray(pts, np.float64); m = len(P); out = []
    for i in range(m if cyc else m-1):
        a, b, c, d = (P[j % m] if cyc else P[min(max(j, 0), m-1)] for j in (i-1, i, i+1, i+2)); t = np.linspace(0, 1, n, endpoint=False)[:, None]; out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.concatenate(out+([] if cyc else [P[-1:]]))


def lathe(name, prof, mat, at=(0, 0, 0), n=48, M=None, smooth=True):
    """[radius, height] pairs turned about z, moved by M (3x3) and `at`."""
    p = np.asarray(prof, float); a = np.arange(n)*2*math.pi/n; v = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.repeat(p[:, 1:2], n, 1)], -1).reshape(-1, 3); v = (v@np.asarray(M, float).T if M is not None else v)+np.asarray(at, float)
    f = [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(len(p)-1) for k in range(n)]; f += [tuple(range(n))[::-1], tuple((len(p)-1)*n+k for k in range(n))]; return put(name, v, f, mat, smooth=smooth)


def box(name, c, half, mat, bevel=.004, M=None):
    s = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)*np.asarray(half, float); v = (s@np.asarray(M, float).T if M is not None else s)+np.asarray(c, float); o = put(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, smooth=False)
    if bevel: m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = 3; m.limit_method = "NONE"
    return o


def frame(z, x=(1, 0, 0)):
    """A 3x3 whose third axis is z."""
    z = unit(z); x = np.asarray(x, float); x = x-z*(x@z); x = x if np.linalg.norm(x) > 1e-3 else np.cross(z, (0, 1, 0)); x = unit(x); return np.stack([x, np.cross(z, x), z], 1)


def drop(field, o, d, lift=0.0, far=.8):
    """Where rays from points o along d first come within `lift` of a field: points lying on cloth or skin."""
    p = np.asarray(o, np.float32).copy(); d = unit(d); t = np.zeros(len(p), np.float32)
    for _ in range(60): s = field(p+t[:, None]*d)-lift; t = np.minimum(t+s*.7, far)
    return p+t[:, None]*d


def normal(field, p, e=.002):
    g = np.stack([field(p+V(*(e*(i == k) for k in range(3))))-field(p-V(*(e*(i == k) for k in range(3)))) for i in range(3)], 1); return g/np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)


# ---- Surfaces
class Mat:
    """A Principled material grown node by node; `col` may be a hex, or None to read the vertex colour."""
    def __init__(s, name, col=None, rough=.6, metal=0.0, coat=0.0, sheen=0.0, sss=0.0, emit=0.0, alpha=1.0, trans=0.0, spec=.5):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes["Principled BSDF"]; i = s.b.inputs; i["Roughness"].default_value = rough; i["Metallic"].default_value = metal; i["Coat Weight"].default_value = coat; i["Coat Roughness"].default_value = .12; i["Sheen Weight"].default_value = sheen; i["Sheen Roughness"].default_value = .4; i["Transmission Weight"].default_value = trans; i["Alpha"].default_value = alpha; i["Specular IOR Level"].default_value = spec
        if sss: i["Subsurface Weight"].default_value = sss; i["Subsurface Radius"].default_value = (1, .35, .18); i["Subsurface Scale"].default_value = .009
        if col is None: a = s.node("ShaderNodeVertexColor"); a.layer_name = "Col"; s.c = a.outputs[0]
        else: r = s.node("ShaderNodeRGB"); r.outputs[0].default_value = (*(lin(col) if isinstance(col, str) else col), 1); s.c = r.outputs[0]
        s.t.links.new(s.c, i["Base Color"]); s.h = None; g = s.node("ShaderNodeTexCoord"); s.co = g.outputs["Object"]
        if emit: s.t.links.new(s.c, i["Emission Color"]); i["Emission Strength"].default_value = emit
    def node(s, k): return s.t.nodes.new(k)
    def noise(s, scale, detail=4, stretch=(1, 1, 1), kind="noise"):
        m = s.node("ShaderNodeMapping"); m.inputs["Scale"].default_value = stretch; s.t.links.new(s.co, m.inputs[0]); n = s.node({"noise": "ShaderNodeTexNoise", "cell": "ShaderNodeTexVoronoi"}[kind]); n.inputs["Scale"].default_value = scale; s.t.links.new(m.outputs[0], n.inputs["Vector"])
        if kind == "noise": n.inputs["Detail"].default_value = detail
        return n.outputs[0]
    def wave(s, scale, axis, dist=0.0):
        w = s.node("ShaderNodeTexWave"); w.bands_direction = axis; w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = dist; w.inputs["Detail Scale"].default_value = 3; s.t.links.new(s.co, w.inputs["Vector"]); return w.outputs[1]
    def math(s, op, a, b):
        n = s.node("ShaderNodeMath"); n.operation = op
        for k, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[k].default_value = x
            else: s.t.links.new(x, n.inputs[k])
        return n.outputs[0]
    def bump(s, h, dist, strength=1.0):
        b = s.node("ShaderNodeBump"); b.inputs["Distance"].default_value = dist; b.inputs["Strength"].default_value = strength; s.t.links.new(h, b.inputs["Height"])
        if s.h: s.t.links.new(s.h, b.inputs["Normal"])
        s.h = b.outputs[0]; s.t.links.new(s.h, s.b.inputs["Normal"]); return s
    def shade(s, f, lo, hi):
        """Multiply the colour by lo..hi as f goes .3 to .7."""
        r = s.node("ShaderNodeMapRange"); r.inputs[1].default_value = .3; r.inputs[2].default_value = .7; r.inputs[3].default_value = lo; r.inputs[4].default_value = hi; s.t.links.new(f, r.inputs[0]); m = s.node("ShaderNodeVectorMath"); m.operation = "SCALE"; s.t.links.new(s.c, m.inputs[0]); s.t.links.new(r.outputs[0], m.inputs["Scale"]); s.c = m.outputs[0]; s.t.links.new(s.c, s.b.inputs["Base Color"]); return s
    def rough(s, f, lo, hi):
        r = s.node("ShaderNodeMapRange"); r.inputs[1].default_value = .3; r.inputs[2].default_value = .7; r.inputs[3].default_value = lo; r.inputs[4].default_value = hi; s.t.links.new(f, r.inputs[0]); s.t.links.new(r.outputs[0], s.b.inputs["Roughness"]); return s


def cloth(name, col=None, thread=420, rough=.85, sheen=.35, bump=.0006, blotch=(.82, 1.12)):
    m = Mat(name, col, rough, sheen=sheen); w = m.math("MULTIPLY", m.wave(thread/6.28, "DIAGONAL"), m.wave(thread/6.28, "Z")); m.shade(m.noise(9, 6), *blotch); m.bump(m.noise(26, 5), .003, .5); return m.bump(w, bump, .7).m
def felt(name, col=None): m = Mat(name, col, .95, sheen=.6); m.shade(m.noise(30, 8), .7, 1.2); return m.bump(m.noise(260, 6), .0016, .8).m
def knit(name, col=None): m = Mat(name, col, .9, sheen=.4); w = m.math("MULTIPLY", m.wave(34, "X", 1.5), m.wave(26, "Z")); m.shade(w, .62, 1.15); return m.bump(w, .004).m
def leather(name, col, rough=.45): m = Mat(name, col, rough); n = m.noise(14, 8); m.shade(n, .55, 1.25).rough(n, rough+.18, rough-.1); m.bump(m.noise(420, 2, kind="cell"), .0006, .7); return m.bump(m.noise(22, 8), .003, .6).m
def metal(name, col, rough=.28): m = Mat(name, col, rough, 1.0); n = m.noise(16, 9); m.shade(n, .62, 1.1).rough(n, rough+.22, rough-.08); return m.bump(m.noise(60, 6), .0008, .35).m
def glow(name, col, e): return Mat(name, col, .4, emit=e).m
def wood(name, col): m = Mat(name, col, .5); n = m.noise(6, 8, (14, 14, 1)); m.shade(n, .5, 1.25); return m.bump(n, .002, .6).m
def stone(name, col, scale=5): m = Mat(name, col, .8); n = m.noise(scale, 10); m.shade(n, .6, 1.2); return m.bump(n, .02, .6).m
def flat(name, col, rough=.6, **k): return Mat(name, col, rough, **k).m
def skin_mat(rough=.52): m = Mat("skin", None, rough, sss=.22, spec=.4); m.rough(m.noise(40, 5), rough+.10, rough-.08); m.bump(m.noise(900, 3, kind="cell"), .00022, .55); return m.bump(m.noise(70, 5), .0007, .45).m


def glass(name, col="#ffffff", rough=.02):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; o = t.nodes["Material Output"]; g = t.nodes.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = rough; tr = t.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (*lin(col), 1); f = t.nodes.new("ShaderNodeLayerWeight"); f.inputs[0].default_value = .22; x = t.nodes.new("ShaderNodeMixShader"); t.links.new(f.outputs[1], x.inputs[0]); t.links.new(tr.outputs[0], x.inputs[1]); t.links.new(g.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0]); return m


# ---- A head
def groove(d, q, pts, wide, deep):
    """Press a soft line into a surface: it fades to nothing at both ends, so it never leaves a pit."""
    A = np.array(pts, np.float32); L = np.linalg.norm(np.diff(A, axis=0), axis=1); T = np.concatenate([[0], np.cumsum(L)])/L.sum(); best = np.full(len(q), 9., np.float32); at = np.zeros(len(q), np.float32)
    for i in range(len(A)-1): v = A[i+1]-A[i]; t = np.clip((q-A[i])@v/(v@v), 0, 1); r = np.linalg.norm(q-A[i]-t[:, None]*v, axis=1); m = r < best; best[m] = r[m]; at[m] = (T[i]+t*(T[i+1]-T[i]))[m]
    return d+deep*np.exp(-(best/wide)**2)*np.clip(np.minimum(at, 1-at)*5, 0, 1)


def slab_nose(q, tip, tz, br, w):
    """The flat front plane of a nose, brow to tip: with sides that turn away from it, light breaks along an edge."""
    t = np.clip((.0100-q[:, 2])/(.0100-tz), 0, 1); y = -.0850+(tip+.0850)*t**1.15; half = (.0040+.0022*t)*(.5+.5*br)*(.7+.3*w); a, b = np.abs(q[:, 0])-half, np.abs(q[:, 1]-y-.0068)-.0050; c = np.abs(q[:, 2]-(.0100+tz)/2)-(.0100-tz)/2-.001
    o = np.stack([a, b, c], 1); return np.linalg.norm(np.maximum(o, 0), axis=1)+np.minimum(o.max(1), 0)-.0014


FACE = dict(wide=1, long=1, skull=1, jaw=1, chin=1, chin_out=0, nose=1, nose_w=1, nose_up=0, bridge=1, hook=0, lips=1, mouth=1, smile=0, eye=1, eye_gap=1, tilt=0, lid=0, brow=1, brow_y=0, brow_a=0, brow_w=1, cheek=1, real=0, lidded=0, form=0, full=0, jowl=0, gaunt=0, age=0, ears=1, ear_at=(0, 0, 0),
            lift=(0, 0), grin=(0, 0), stern=0, bend=0, apple=None, bag=0, lip=.0034, soft=0, fit=None)      # what a face is doing, side by side (their right, their left), in millimetres: nobody alive is the same on both


class Head:
    """Origin between the ears, face toward -y, about 0.235 from chin to crown before its own proportions."""
    def __init__(s, at, turn=(0, 0, 0), size=1.12, **k):
        s.k = {**FACE, **k}; s.k['nose_w'] = .93*(1+(s.k['nose_w']-1)*.5) if s.k['form'] else s.k['nose_w']; s.at = V(*at); s.R = rot(*turn); s.size = size; s.bent = None
        if s.k["fit"]: s.bend_to(s.k["fit"])
    def bend_to(s, name):
        f = name if isinstance(name, dict) else json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/faces", name+".json"))); s.bent = (np.array(f["centers_m"], np.float32), np.array(f["weights_m"], np.float32), f["reach_m"])
    def loc(s, p): return (p-s.at)@s.R/s.size                                # world to head
    def out(s, p): return np.asarray(p, np.float32)*s.size@s.R.T+s.at         # head to world
    def own(s, p):                                                             # undo this face's proportions, so one sculpt serves all
        k = s.k; q = p.copy(); z = p[:, 2]; low = step(.02, -.075, z); top = step(.03, .10, z); q[:, 0] = p[:, 0]/(k["wide"]*(1+(k["jaw"]-1)*low)*(1+(k["skull"]-1)*top)); q[:, 2] = np.where(z < 0, z/k["long"], z/(1+(k["skull"]-1)*.8))
        if k["form"]: q[:, 2] = np.where(z < 0, z/(1+(k["long"]-1)*.35), q[:, 2]); low = step(-.122, -.076, z); q[:, 2] += (.0042*step(-.016, -.046, z)+k["lip"]*step(-.045, -.062, z))*low      # brow to nose, and nose to chin, are equal thirds, and the mouth lies a third of the way down the last (`lip` lowers it)
        if k["form"]: q = q-s.mime(q)
        if s.bent is not None: q = q-s.bend_(q)
        if k["real"]: q[:, 2] += .0085*step(-.004, -.040, q[:, 2])*step(-.113, -.072, q[:, 2])                  # a grown face: the nose ends and the mouth sits lower, over a shorter chin
        return q
    def bend_(s, q):
        """The last few millimetres that bring each feature to its place in a leader's own drawing (data/faces, solved by face_fit.py)."""
        c, w, r = s.bent; out = np.zeros_like(q)
        for i in range(0, len(q), 200000): b = q[i:i+200000]; d2 = ((b[:, None]-c[None])**2).sum(2); out[i:i+200000] = np.exp(-d2/(r*r))@w
        return out
    def unown(s, q, n=14):
        """Out of the sculpt's proportions and into this leader's: `own`, backward."""
        q = np.asarray(q, np.float32); p = q.copy()
        for _ in range(n): p += q-s.own(p)
        return p
    def eye_at(s, g): ex, ey, ez = s.ex(); return s.unown(V(g*ex, ey, ez)[None])[0] if s.k["soft"] else V(g*ex*s.k["wide"], ey, ez)      # the middle of an eyeball, in head metres
    def mime(s, q):
        """How far this face's own expression carries each point: a brow up, a corner of the mouth pulled, a nose once broken. The
        whole sculpt, its paint and its net move together, so the two sides of a face can differ and still be one face."""
        k = s.k; x, z = q[:, 0], q[:, 2]; a = np.abs(x); F = step(-.020, -.045, q[:, 1]); out = np.zeros_like(q); side = lambda two: np.where(x < 0, two[0], two[1])*.001; g = lambda cx, cz, wx, wz: np.exp(-(((a-cx)/wx)**2+((z-cz)/wz)**2))*F
        up = side(k["lift"]); pull = side(k["grin"]); out[:, 2] = up*g(.034, .029, .020, .012)-.0010*k["stern"]*(3.4*g(.012, .025, .012, .010))+pull*(g(.031, -.057, .013, .012)+.42*g(.040, -.030, .017, .014)); out[:, 0] = np.sign(x)*(pull*.55*g(.031, -.057, .013, .012)-.0012*k["stern"]*g(.012, .025, .010, .010))+.001*k["bend"]*np.exp(-((x/.016)**2+((z+.012)/.013)**2))*F
        return out
    def ball(s): return .0142*(1.05 if s.k["form"] else 1.10)*s.k["eye"]**.70                             # the eyeball's radius: large, so an eye reads from across a room
    def ex(s): return .0338*s.k["eye_gap"], -.0650+(s.ball()-.0142)*.62, .001
    def new(s): return max(s.k["real"], s.k["lidded"], s.k["form"])                       # lids that wrap the ball: every `real` face, and any other that asks with `lidded`
    def slit(s): return .93 if s.k["real"] else .94 if s.new() else 1.10                           # half the width of the open eye, in eyeballs
    def lids(s, x):
        """The edge of the upper and the lower lid at x (one side), and where x stands across the eye, -1 to 1."""
        k = s.k; er = s.ball(); ex, _, ez = s.ex(); u = (x-ex)/(er*s.slit()); a = np.clip(1-u*u, 0, 1); mid = ez-.0004+(k["tilt"]+.05)*(x-ex)
        if k["form"]: mid = mid+.0008*u; return mid+er*(.462+.125*k["soft"]-.17*k["lid"])*a**.62*(1-.18*u), mid-er*(.360-.010*k["soft"]-.05*max(0, k["smile"]))*a**.64*(1+.20*u), u       # calm: the upper lid lies over the top of the iris, the lower is a flatter line that just meets the foot of it
        if s.new(): mid = mid+.0008*u; return mid+er*(.475-.15*k["lid"])*a**.60*(1-.16*u), mid-er*.40*a**.80*(1+.16*u), u           # an almond: highest toward the nose above, lowest away from it below
        return mid+er*(.55-.22*k["lid"])*a**.50*(1-.12*u), mid-er*(.45-.07*max(0, k["smile"]))*a**.66*(1+.10*u), u

    def vault(s, q): return join(ball(q, (0, .019, .040), (.0800, .096, .084)), ball(q, (0, .014, .062), (.0700, .0810, .0590)), .02)       # the skull: two thirds as wide as the head is tall, broad on top, never an egg
    def form(s, p):
        """The head built on a skull's landmarks (openspec change factions, "The head"): a brow the nose grows out of, eyes set back
        in its shade, one plane from cheekbone to jaw, a jaw with a corner, and a neck that starts under it."""
        return s.form_q(mirror(s.own(p)))
    def ear_field(s, E):
        """An ear lies back along the skull: a rim, a bowl, the ridge inside it, a lobe."""
        r = np.hypot(E[:, 1]/.0165, (E[:, 2]-.004)/.0255)
        ear = ball(E, (.0010, .003, .002), (.0050, .0170, .0290)); ear = cut(ear, ball(E, (.0068, -.002, .001), (.0050, .0105, .0190)), .004); ear = join(ear, np.hypot((r-1)*.0175, E[:, 0]-.0040)-.0021, .004); ear = join(ear, bone(E, (.0035, .0055, -.012), (.0035, .0050, .012), .0020), .004); ear = join(ear, ball(E, (.0020, -.005, -.0255), (.0042, .0072, .0075)), .006); return join(ear, ball(E, (.0045, -.0135, -.003), (.0032, .0040, .0060)), .004)
    def unear(s, E):
        """Out of the ear's own axes, back to the head's."""
        M = np.array([[.95, -.31, 0], [.31, .95, -.14], [0, .14, 1]], np.float32); return E*(s.k["ears"]*.95)@np.linalg.inv(M).T+V(.0745, .016, -.012)+V(*s.k["ear_at"])
    def lobe(s, side, out):
        """The world point `out` metres from the middle of an ear's lobe, where an earring hangs. side: -1 their right, 1 their left."""
        return s.out(s.unown(s.unear(V(out, -.004, -.026)[None]).astype(np.float32))*V(side, 1, 1))[0]
    def reach(s): return min(1.1, max(.6, (.0025+.0190*s.k["nose"])/.0225))                # how far a nose stands out from the lip, against a middling one
    def form_q(s, q, ears=True):
        k = s.k; q = mirror(q); x, y, z = q.T; ex, ey, ez = s.ex(); er = s.ball(); a = k["age"]; ck = k["cheek"]; jw = k["jaw"]; F = y < -.030
        bump = lambda c, w, h: h*np.exp(-(((x-c[0])/w[0])**2+((z-c[1])/w[1])**2))*F                              # a rise (or a dent, h > 0) laid on the front of the face
        d = s.vault(q); d = join(d, ball(q, (0, -.030, .040), (.060, .057, .050)), .03)                                   # the skull, and a forehead that stands up
        d = join(d, ball(q, (0, -.022, -.022), (.0640, .0610, .0600)), .030)                                                                    # the middle of the face
        jaw = join(bone(q, (.0580, .006, -.012), (.0465, -.006, -.066), .0130, .0150), bone(q, (.0465, -.006, -.066), (.0130*k["chin"], -.0700-k["chin_out"], -.0985), .0150, .0135), .022)
        if k["soft"]: jaw = join(jaw, bone(q, (.0590, .009, -.014), (.0510, -.001, -.0630), .0068, .0080), .012); jaw = join(jaw, bone(q, (.0510, -.001, -.0630), (.0170, -.0590, -.0900), .0080, .0110), .016)      # a jaw with a corner under the ear
        jaw = join(jaw, ball(q, (0, -.034, -.062), (.0470, .0500, .0430)), .022); d = join(d, jaw, .024)
        d = join(d, ball(q, (0, -.0765-k["chin_out"], -.0980), (.0190*k["chin"], .0160, .0140*(.6+.4*k["chin"]))), .016)
        d = join(d, bone(q, (.0370, -.0640, -.0200), (.0665, -.0180, -.0095), .0110*ck, .0095*ck), .024); d = join(d, ball(q, (.0340, -.0540, -.0400), (.0230, .0220, .0270)), .026)      # cheekbone, and the flesh below it
        if k["full"]: d = join(d, ball(q, (.0400, -.0400, -.0560), (.0195, .0260, .0280)), .034)
        if k["soft"]: d = d*(1-k["soft"])+k["soft"]*join(join(d, ball(q, (.0290, -.0470, -.0500), (.0245, .0290, .0290)), .026), ball(q, (.0095, -.0590, -.0840), (.0195, .0235, .0180)), .026); d = d*(1-k["soft"])+k["soft"]*join(d, ball(q, (.0385, -.0390, -.0500), (.0205, .0290, .0250)), .022)      # a young face: cheek, jaw and chin are one soft curve
        if k["soft"]: d = d*(1-k["soft"])+k["soft"]*join(d, ball(q, (.0335, -.0590, -.0290), (.0235, .0262, .0200)), .018)      # and the cheek is a round apple, highest under the outer half of the eye
        if k["jowl"]: d = d*(1-k["jowl"])+k["jowl"]*join(d, ball(q, (.0400, -.0360, -.0800), (.0230, .0300, .0220)), .028)
        if k["gaunt"]: d = d+.0075*k["gaunt"]*np.exp(-(((x-.054)/.018)**2+((y+.036)/.028)**2+((z+.050)/.024)**2))
        d = join(d, ball(q, (0, -.0670, -.0600), (.0300*k["mouth"], .0265, .0250)), .024)                                                               # the teeth under the lips
        b = k["brow"]**.6; d = join(d, path(q, [(0, -.0800, .0200), (.0200, -.0800, .0230), (.0440, -.0645, .0215), (.0580, -.0420, .0130)], [.0085*b, .0092*b, .0085*b, .0060]), .018)      # one brow, running back into the temple
        d = d+bump((ex-.0145, ez+.0045), (.0095, .0110), .0075)+bump((ex+.001, ez+.0075), (.0200, .0070), .0066)+bump((ex+.002, ez-.0105), (.0190, .0080), .0026+.0010*min(1, a))
        n, w = k["nose"], k["nose_w"]; tip = -.0905-.0190*n; tz = -.0310+k["nose_up"]*.0050; br = k["bridge"]
        d = join(d, path(q, [(0, -.0830, .0190), (0, -.0850-.0030*(br-1), .0040), (0, (-.0850+tip)/2-.0015-.0024*k["hook"], -.0130+.0020*k["hook"]), (0, tip+.0040, tz+.0020)], [.0085, .0064*br, .0070*br, .0078*(.5+.5*w)]), .0125)
        d = join(d, bone(q, (0, -.0760, .0060), (0, tip+.0200, tz+.0010), .0095*br, .0125*(.4+.6*w)), .010)                                              # the wedge behind the bridge: a nose is planted on the face
        d = join(d, ball(q, (.0165, -.0690+.0040*k["soft"], -.0300), (.0165, .0175, .0240)), .023-.005*k["soft"])                                                                       # the cheek climbs to meet the side of the nose
        d = join(d, slab_nose(q, tip, tz, br, w)+.0022*k["soft"], .010); sf = k["soft"]
        d = join(d, ball(q, (0, tip+.0010, tz), (.0098*w*(1+.16*sf), .0090*(1+.12*sf), .0082*(1+.18*sf))), .010-.0025*sf); wing = ball(q, ((.0130+.0006*sf)*w, tip+.0165-.0010*sf, tz-.0030-.0006*sf), (.0068*w*(1+.09*sf), .0110*(1+.01*sf), .0078*(1+.05*sf))); s.seam = np.exp(-((wing-d)/.0030)**2)*step(.0098*w, .0140*w, x)*step(tz-.0110, tz-.0070, z)*(1-step(tz-.0010, tz+.0050, z))*F; d = join(d, wing, .0095-.0010*sf)+.0004*sf*s.seam; d = cut(d, np.maximum(ball(q, (.0066*w+.0023, tip+.0098*s.reach(), tz-.0105), (.0032*w*(1-.06*sf), .0046*s.reach()*(1-.30*sf), .0036*(1-.12*sf))), tz-.0106-q[:, 2]), .0030)      # the nostrils, which stop at the base of the nose and never groove the lip; a wing is a round form of its own, set off by the crease where it meets the nose and cheek (`seam`)
        cx, cz, _, v, _, hu, hl, on = s.mouth(q); L, sm = k["lips"], k["smile"]; t = np.clip(x/cx, 0, 1)
        # A lip is a rolled volume, not a line: the upper leans out to its edge, the lower is a cushion with a shadow under it.
        su, sl = np.clip(v/hu, 0, 1.8), np.clip(-v/hl, 0, 1.9); full = np.clip(1-t**2.2, 0, 1)
        upper = .0030*L*full**.6*np.where(su < 1, np.sin((.30+.70*su)*math.pi/2), np.clip(1-(su-1)/(.8-.22*k["soft"]), 0, 1)**2); lower = .0044*L*np.clip(1-(t/(.92-.08*k["soft"]))**2.4, 0, 1)*np.where(sl < .5, .62*k["soft"]+(1-.62*k["soft"])*np.sin(np.clip(sl/.5, 0, 1)*math.pi/2)**.6, np.maximum(np.cos(np.clip((sl-.5)/1.3, 0, 1)*math.pi/2), 0)**1.3)
        sf = k["soft"]; upper = upper*(1+.45*sf*np.clip((su-.12)/.45, 0, 1))+.0014*sf*np.exp(-(x/.0050)**2)*np.clip(1-np.abs(su-.45)/.75, 0, 1); lower = lower*(1+.30*sf*np.clip((sl-.12)/.45, 0, 1))+.0012*sf*np.exp(-((x-.0085)/.0060)**2)*np.clip(1-np.abs(sl-.55)/.7, 0, 1)      # round, full lips: a pearl in the middle of the upper, two cushions in the lower
        d = d-on*np.where(v > 0, upper, lower)+on*(.0012-.0009*k["soft"])*np.exp(-(v/.0012)**2)*step(1.0, .82, t)+bump((cx+.0010, cz), (.0060, .0065), .0010+.0005*abs(sm))+k["soft"]*(bump((cx+.0002, cz-.0004), (.0052, .0060), .0011)+bump((cx+.0095, cz+.0010), (.0060, .0100), -.0007))+bump((0, -.0775), (.0190, .0055), .0026)
        d = groove(d, q, [(0, -.0990, -.0395), (0, -.0985, -.0440), (0, -.0970, -.0490)], .0032, .0010*(1-k["soft"]))
        if k["soft"]: d = d+k["soft"]*(bump((0, -.0455), (.0034, .0076), .0021)+bump((.0062, -.0462), (.0024, .0070), -.0009)+bump((0, -.0880), (.0026, .0052), .0014)+bump((.0074, -.0885), (.0060, .0070), -.0007))      # the philtrum, pressed in between two raised edges that run to the peaks of the lip, and a small dent in the chin
        f = .14+a*.80+.60*max(0, sm)+.78*k["soft"]; d = d+k["soft"]*(bump((.0195, -.0405), (.0052, .0062), .0013)+bump((.0335, -.0420), (.0080, .0110), -.0012)); d = groove(d, q, [(.0170*w, -.0900, -.0290), (.0280, -.0820, -.0440), (cx+.0075, -.0740, -.0580), (cx+.0085, -.0690, -.0700)], .0052, .0024*f); d = groove(d, q, [(.0200*w, -.0890, -.0290), (.0285, -.0820, -.0420), (.0335, -.0770, -.0530)], .0030, .0015) if k["soft"] else d
        if a: d = groove(d, q, [(.0180, -.0800, -.0130), (.0300, -.0770, -.0200), (.0440, -.0680, -.0180)], .0045, .0017*a); d = d-.00062*a*np.sin(z*560+3*np.cos(x*50)+1.1*np.sin(x*140))*step(.042, .054, z)*step(.080, .066, z)*F*step(.050, .030, x)
        ap = max(0, sm) if k["apple"] is None else k["apple"]; d = d+bump((.0400, -.0290), (.0160, .0125), -.0030*ap)+bump((.0300, -.0440), (.0060, .0110), .0009*ap)                    # a smile lifts the cheek into an apple, and the fold under it deepens
        if k["bag"]: d = d+k["bag"]*(bump((ex+.0005, ez-.0098), (.0120, .0026), -.0011)+bump((ex+.0010, ez-.0140), (.0125, .0021), .0010))
        if k["stern"]: d = groove(d, q, [(.0062, -.0850, .0150), (.0068, -.0850, .0240), (.0056, -.0850, .0350)], .0022, .0016*k["stern"])
        if a: d = groove(d, q, [(.0520, -.0600, .0020), (.0600, -.0500, .0070)], .0016, .0010*a); d = groove(d, q, [(.0525, -.0590, -.0025), (.0610, -.0480, -.0055)], .0016, .0010*a)      # crow's feet
        if ears: d = join(d, s.ear_field(s.ear(q))*k["ears"], .007)
        hi, lo, _ = s.lids(x); u = (x-ex)/(er*s.slit()); on = y < ey
        wrap = np.linalg.norm((q-V(ex, ey, ez))*V(.90, 1, 1), axis=1)-er-.0023; d = join(d, wrap, .0070)
        d = d+on*.0015*np.exp(-((z-hi-.0040+.0010*k["lid"])/.0012)**2)*step(1.25, .85, u)*step(-1.05, -.55, u)
        low = on*step(1.20, .80, np.abs(u)); d = d-.0010*low*np.exp(-((z-lo+.0026)/.0017)**2)+(.0009-.0003*k["soft"])*low*np.exp(-((z-lo+.0068)/.0018)**2)      # the lower lid is a soft roll with a crease under it, not the edge of a hole
        d = cut(d, np.maximum.reduce([z-hi, lo-z, y-ey+er*.44, (np.abs(u)-1)*er*s.slit()+.0004]), .0010)
        return join(d, s.throat(q), .014)

    def skin(s, p):
        """Distance to the skin, in head metres. Forms run into each other; nothing is cut hard into a cheek."""
        if s.k["form"]: return s.form(p)
        k = s.k; q = mirror(s.own(p)); ex, ey, ez = s.ex(); a = k["age"]; ck = k["cheek"]; er = s.ball()
        d = ball(q, (0, .016, .040), (.0755, .092, .084)); d = join(d, ball(q, (0, -.022, .020), (.066, .066, .066)), .03)
        d = join(d, ball(q, (0, -.026, -.045), (.057, .060, .064)), .04)
        f = k["full"]; jw = .0085*k["real"]                                                                              # full: the side of the face runs from cheekbone to jaw with no dent and no corner
        if f: d = join(d, ball(q, (.040, -.026, -.034), (.0285*f, .042, .046)), .034)
        d = join(d, bone(q, (.050-.007*f-jw, .006, -.050+.004*f), (.012, -.062-k["chin_out"], -.098*(.5+.5*k["chin"])), .0185-jw*.4, .0170*k["chin"]), .026)
        d = join(d, ball(q, (0, -.076-k["chin_out"], -.098), (.018*k["chin"], .014, .014)), .022)
        d = join(d, ball(q, (.034, -.060, -.032), (.024*ck, .019*ck, .024*ck)), .032); d = join(d, bone(q, (.034, -.0725, -.0165), (.066, -.030, -.0040), .0105, .0085), .022)                                                       # the full of the cheek
        if k["jowl"]: d = d*(1-k["jowl"])+k["jowl"]*join(d, ball(q, (.036-.010*f, -.036, -.078), (.026, .030, .026)), .03)        # a fuller jaw, blended in: a flattened ball would leave a ring
        if k["gaunt"] and k["real"]: d = d+.011*k["gaunt"]*np.exp(-(((q[:, 0]-.056)/.020)**2+((q[:, 1]+.040)/.026)**2+((q[:, 2]+.052)/.022)**2))      # a hollow, never a hole
        elif k["gaunt"]: d = cut(d, ball(q, (.060, -.054, -.056), (.016, .022, .024)), .045*k["gaunt"])
        d = join(d, bone(q, (.010, -.086, .0250-.0035*s.new()), (.047, -.066, .0262-.0035*s.new()), .0078*k["brow"]**.7, .0074*k["brow"]**.7), .017)
        if s.new():                                                                                # no bowl: deep beside the nose and under the brow, and level with the cheek below and outside
            dent = lambda c, w, h: h*np.exp(-(((q[:, 0]-c[0])/w[0])**2+((q[:, 2]-c[1])/w[1])**2))*(q[:, 1] < -.03); d = d+dent((ex-.0150, ez+.0030), (.0085, .0110), .0062)+dent((ex-.001, ez+.0105), (.0170, .0052), .0036)+dent((ex+.004, ez-.0125), (.0150, .0050), .0012+.0012*min(1, a))
        else: d = cut(d, ball(q, (ex, -.094, ez), (er*1.24, .0165, er*.98)), .013)
        n, w = k["nose"], k["nose_w"]; tip = -.0880-.0185*n; tz = -.0300+k["nose_up"]*.006; mid = V(0, (-.0825+tip)/2-.004*k["hook"]-.001, -.006+.003*k["hook"])
        d = join(d, path(q, [(0, -.0815-.003*(k["bridge"]-1)*4, .014), mid, (0, tip+.003, tz+.002)], [.0062*k["bridge"], .0066*k["bridge"], .0078*(.5+.5*w)]), .0095)
        d = join(d, ball(q, (0, tip, tz), (.0096*w, .0092, .0084)), .010); d = join(d, ball(q, (.0122*w, tip+.0130, tz-.0025), (.0068*w, .0095, .0070)), .0075)
        d = cut(d, ball(q, (.0066*w, tip+.0092, tz-.0098), (.0036*w, .0052, .0036)), .003)
        cx, cz, _, v, up, hu, hl, on = s.mouth(q); L, sm = k["lips"], k["smile"]; cy = -.080
        d = join(d, ball(q, (0, -.0705, -.059), (.036*k["mouth"], .0205, .023)), .026)
        # The upper lip is a thin plane that leans in from a crisp edge down to the line. The lower is full in its middle only
        # and runs out into the chin with no edge. The line between them goes on past both, into a tuck in the cheek.
        t = np.clip(q[:, 0]/cx, 0, 1); mid_ = np.clip(1-t**2, 0, 1); su, sl = np.clip(v/hu, 0, 1.6), np.clip(-v/hl, 0, 1.7)
        upper = .0017*L*mid_**.7*np.where(su < 1, .35+.65*su**.8, np.clip(1-(su-1)/.6, 0, 1)**2); lower = .0036*L*np.clip(1-(t/.80)**2, 0, 1)*np.where(sl < .42, np.sin(np.clip(sl/.42, 0, 1)*math.pi/2)**.7, np.maximum(np.cos(np.clip((sl-.42)/1.25, 0, 1)*math.pi/2), 0)**1.6)
        d = d-on*np.where(v > 0, upper, lower)+on*(.0012+.0004*t)*np.exp(-(v/.0011)**2)*step(1.0, .80, t)
        d = d+(q[:, 1] < -.04)*(.0017*(1-.55*k["real"])+.0008*max(0, sm))*np.exp(-(((q[:, 0]-cx-.0002)/.0040)**2+((q[:, 2]-cz)/.0050)**2))
        d = groove(d, q, [(0, -.0940, -.036), (0, -.0943, -.041), (0, -.0946, -.047)], .0036, .0009); d = d+.0024*np.exp(-((q[:, 0]/.017)**2+((q[:, 2]+.0785)/.0055)**2))*(q[:, 1] < -.05)
        f = a*.8+.5*max(0, sm); d = groove(d, q, [(.0160*w, -.0880, -.027), (.0270, -.0810, -.042), (cx+.0065, -.0725, -.056), (cx+.0074, -.0690, -.070)], .0050, .0024*f)
        if a: d = groove(d, q, [(.018, -.0850, -.0115), (.030, -.0800, -.0185), (.046, -.0690, -.0160)], .0042, .0019*a); d = groove(d, q, [(.054, -.058, .002), (.064, -.046, .006)], .0022, .0014*a)
        if a and s.new(): d = groove(d, q, [(.054, -.058, -.002), (.064, -.046, -.006)], .0020, .0011*a)        # crow's feet
        if a: d = d-.0009*a*(1-.5*k["real"])*np.sin(q[:, 2]*620+4*np.cos(q[:, 0]*50)+k["real"]*(1.8*np.sin(p[:, 0]*83+1)+1.2*np.sin(p[:, 0]*37)))*step(.040, .052, q[:, 2])*step(.088, .074, q[:, 2])*step(-.03, -.06, q[:, 1])*step(.055, .035, q[:, 0])   # brow lines
        E = s.ear(q)                 # ears: a rim, a bowl, a lobe
        r = np.hypot(E[:, 1]/.0175, (E[:, 2]-.004)/.0265); ear = ball(E, (.003, .003, .002), (.0055, .0190, .0300)); ear = cut(ear, ball(E, (.0088, -.001, .002), (.0055, .0120, .0205)), .004); ear = join(ear, np.hypot((r-1)*.019, E[:, 0]-.0075)-.0026, .004); ear = join(ear, ball(E, (.004, -.004, -.027), (.0048, .0080, .0080)), .006); ear = join(ear, ball(E, (.0065, -.0145, -.004), (.0035, .0040, .0060)), .004); d = join(d, ear*k["ears"], .008)
        eb = np.linalg.norm(q-V(ex, ey, ez), axis=1); hi, lo, _ = s.lids(q[:, 0])
        if s.new():
            wrap = np.linalg.norm((q-V(ex, ey, ez))*V(.90, 1, 1), axis=1)-er-.0021; d = join(d, wrap, .0075); u = (q[:, 0]-ex)/(er*s.slit()); on = (q[:, 1] < ey)
            d = d+on*.0011*np.exp(-((q[:, 2]-hi-.0042+.0012*k["lid"])/.0011)**2)*step(1.25, .85, u)*step(-1.05, -.55, u)                         # the crease over the lid
            return join(cut(d, np.maximum.reduce([q[:, 2]-hi, lo-q[:, 2], q[:, 1]-ey+er*(.34 if k["real"] else .44), (np.abs(u)-1)*er*s.slit()+.0004]), .0012), s.throat(q), .030)
        open_ = np.where(q[:, 1] < ey+.004, np.minimum(hi-q[:, 2], q[:, 2]-lo), -1); lid = np.maximum(eb-er-.0019, open_); d = join(d, lid, .0042)
        d = cut(d, np.abs(eb-er-.0032)+np.abs(q[:, 2]-hi-.0042-.001*k["lid"])*.9-.0004+(q[:, 1] > ey)*1., .0030)                          # the fold over the lid
        return join(d, s.throat(q), .030)

    def throat(s, q):
        """The neck alone, in the head's own proportions, mirrored: what a collar stands round."""
        k = s.k
        if k["form"]: neck = join(bone(q, (0, .022, -.060), (0, .040, -.20), .0490*(.55+.45*k["jaw"]), .0560*(.5+.5*k["jaw"])), bone(q, (.050, .026, -.050), (.020, -.002, -.190), .0100, .0085), .036); return join(neck, bone(q, (0, -.010, -.105), (0, -.002, -.200), .0190, .0150), .024)
        neck = join(bone(q, (0, .024, -.070), (0, .046, -.20), .050*(.35+.65*k["jaw"]), .056*(.5+.5*k["jaw"])), bone(q, (.050, .024, -.055), (.012, -.010, -.190), .0105, .0090), .028); neck = join(neck, ball(q, (0, -.012, -.135), (.012, .014, .014)), .02); return neck

    def mouth(s, q):
        """The lips, drawn on the face by width and height: corner x and z, cupid's bow, height off the line, lip edges, mask."""
        k = s.k; L, sm = k["lips"], k["smile"]; cx = (.0292-.0018*k["form"])*k["mouth"]+.0024*max(0, sm); x = q[:, 0]; t = np.clip(x/cx, 0, 1); cz = -.0590+.0046*sm*(1-.10*k["form"])+.0010*k["form"]; line = -.0592+(cz+.0592)*t**2.6+(.0006*np.exp(-((x-.0080)/.0050)**2)-.0004*np.exp(-(x/.0050)**2))
        sf = k["soft"]; hu = .0058*L**.8*(1+.10*sf)*((1-sf)*np.clip(1-t**1.35, 0, 1)+sf*1.10*np.clip(1-t/.95, 0, 1)**.92)*(1+(.08+.14*sf)*np.exp(-((x-.0056)/.0036)**2)-(.13+.09*sf)*np.exp(-(x/.0030)**2))+.0001; hl = .0078*L**.8*(1+.14*sf)*np.clip(1-(t/(.86-.07*sf))**(2.2+.1*sf), 0, 1)**(.9-.05*sf)+.0001; return cx, cz, line, q[:, 2]-line, None, hu, hl, step(cx+.0020, cx-.0040, x)*(q[:, 1] < -.045)

    def ear(s, q):
        """Points as the ear sees them: out from the head, back, up. `q` is in the head's own proportions, mirrored."""
        if s.k["form"]: E = q-V(.0745, .016, -.012)-V(*s.k["ear_at"]); return np.stack([E[:, 0]*.95-E[:, 1]*.31, E[:, 0]*.31+E[:, 1]*.95-E[:, 2]*.14, E[:, 2]+E[:, 1]*.14], 1)/(s.k["ears"]*.95)
        E = q-V(.0765, .014, -.008); return np.stack([E[:, 0]*.90-E[:, 1]*.43, E[:, 0]*.43+E[:, 1]*.90, E[:, 2]], 1)/s.k["ears"]
    def scalp(s, p): q = mirror(s.own(p)); return join(s.vault(q) if s.k["form"] else ball(q, (0, .016, .040), (.0755, .092, .084)), ball(q, (0, -.022, .020), (.066, .066, .066)), .03)
    def line(s, p, high=0.0):
        """Below zero where hair grows: over the brow, round the ear, down to the nape."""
        q = mirror(s.own(p)); x, y, z = q.T; front = .072+high-.9*np.maximum(x-.030, 0)-z; side = np.where(y < -.012, .030-z+(-.012-y)*1.2, .012-z+np.abs(y-.014)*.2); nape = -.062-z; return np.where(y < -.030, front, np.where(y < .020, np.maximum(side, -.2), nape))

    def build(s, col, iris="#5a3b22", lip=None, stubble=0, hairc=None, under=None, freckles=0, extra=None, marks=(), flush=1.0):
        """Skin, eyes and lashes. `under` marks where hair roots darken the scalp. `marks` are what a life leaves on
        a face: ([(x, z), ...], half width, tone, strength), one point for a mole, a line for a scar, on one side only."""
        k = s.k; c0 = lin(col) if isinstance(col, str) else col; hc = lin(hairc) if hairc else c0*.3; ex, ey, ez = s.ex(); er = s.ball(); s.c0 = c0; a_ = min(1, k["age"]); re_ = k["real"]
        def paint(P):
            p = s.loc(P); q = mirror(s.own(p)); c = np.repeat(c0[None], len(p), 0); mix = lambda c, t, w: c*(1-w[:, None])+np.asarray(t, np.float32)*w[:, None]; near = lambda c_, r: np.clip(1-np.linalg.norm((q-V(*c_))/V(*r), axis=1), 0, 1)
            c = mix(c, c0*V(1.18, .74, .68), np.clip(near((.040, -.070, -.028), (.032, .035, .026))*1.1+near((0, -.106, -.030), (.017, .024, .014))*1.2+near((.078, .012, -.01), (.02, .03, .035))*.7, 0, 1)*.55*flush)
            c = mix(c, c0*V(.70, .52, .52), near((ex, ey-.012, ez), (.026, .022, .018))*(.22 if s.new() else .55))
            cx, _, _, v, _, hu, hl, on = s.mouth(q); lips = on*np.where(v > 0, step(.0006+.0006*k["soft"], -.0006-.0008*k["soft"], v-hu), step(.0014+.0010*k["soft"], -.0022-.0016*k["soft"], -v-hl)); tone = c0*V(.84, .56, .52); t_l = .28+.62*k["soft"]; tone = tone*(1-t_l)+(lin(lip) if lip else tone)*t_l; c = mix(c, tone*np.where(v > 0, .80+.04*k["soft"], 1.06-.10*k["soft"])[:, None], lips*(.78+.17*k["soft"])); c = mix(c, c0*V(.24, .10, .09), step(cx+.0016, cx-.0030, q[:, 0])*(q[:, 1] < -.045)*np.exp(-(v/(.0010-.00030*k["soft"]))**2)*.88); c = mix(c, c0*V(.72, .60, .58), (q[:, 1] < -.05)*np.exp(-((q[:, 0]/.013)**2+((v+hl+.0030)/.0026)**2))*(.45-.15*k["soft"]))
            if k["soft"]: tuck = np.hypot((q[:, 0]-cx-.0006)/1.25, v); F_ = q[:, 1] < -.045; c = mix(c, c0*V(.58, .40, .36), F_*np.exp(-(tuck/.0036)**2)*.50); c = mix(c, c0*V(.20, .08, .07), F_*np.exp(-(tuck/.0018)**2)*.92); c = mix(c, tone*V(1.30, 1.34, 1.32), F_*np.exp(-(((q[:, 0]-.0062)/.0062)**2+((v+hl*.46)/(.20*hl+.0004))**2))*.50); c = mix(c, c0*1.12, F_*np.exp(-((v-hu-.0012)/.0010)**2)*np.exp(-((q[:, 0]-.0058)/.0050)**2)*.35)      # near the skin's own color: the upper lip in shade, the lower in light, and a shadow below
            if k["soft"]: nz = -.0310+k["nose_up"]*.0050; c = mix(c, c0*V(.46, .26, .21), .60*(q[:, 1] < -.06)*step(1.15, .70, np.hypot((q[:, 0]-.0066*k["nose_w"]-.0023)/.0037, (q[:, 2]-nz+.0092+.18*(q[:, 0]-.009))/.0030)))      # the nostrils
            if k["soft"]: ct = s.mouth(q)[1]; c = mix(c, c0*V(.52, .30, .27), .60*(q[:, 1] < -.04)*np.exp(-((q[:, 0]-cx-.0012)/.0030)**2-((q[:, 2]-ct-.0003-.25*np.maximum(q[:, 0]-cx, 0))/.0011)**2))      # the corner of the mouth, pressed in: a short soft shadow that carries the line on
            if k["soft"]: x0 = .0165*k["nose_w"]+(cx+.0062-.0165*k["nose_w"])*np.clip((-.0290-q[:, 2])/.0270, 0, 1)**.80; c = mix(c, c0*V(.66, .44, .40), .50*k["soft"]*(q[:, 1] < -.04)*np.exp(-((q[:, 0]-x0)/.0020)**2)*step(-.0270, -.0320, q[:, 2])*step(-.0600, -.0480, q[:, 2]))      # the smile line: the cheek rolls over the flat triangle beside the nose
            if k["soft"]: F_ = q[:, 1] < -.05; dent = lambda x0, z0, a, b: F_*np.exp(-((q[:, 0]-x0)/a)**2-((q[:, 2]-z0)/b)**2); c = mix(c, c0*V(.62, .42, .38), dent(0, -.0455, .0027, .0070)*.70); c = mix(c, c0*1.14, dent(.0056, -.0465, .0016, .0062)*.45); c = mix(c, c0*V(.68, .48, .44), dent(0, -.0880, .0022, .0044)*.60); s.form_q(q, False); c = mix(c, c0*V(.50, .31, .28), s.seam*.28)      # the philtrum and its lit edges, the dent of the chin, the crease round a nose wing
            hi, lo, u = s.lids(q[:, 0]); at = (np.linalg.norm(q-V(ex, ey, ez), axis=1) < er+.0045)*(q[:, 1] < ey)*step(1.12, .98, np.abs(u)); c = mix(c, c0*V(.10, .06, .05), at*np.exp(-((q[:, 2]-hi-.0004)/.0011)**2)*.9); below = lo-q[:, 2]; c = mix(c, c0*V(.98, .60, .56)+.05, at*np.exp(-((below-.0002)/.0009)**2)*(.80 if k["form"] else .6)); c = mix(c, c0*V(.26, .13, .11), k["form"]*at*np.exp(-((below-.0014-.0002*np.clip(u, 0, 1))/.00055)**2)*(.18+.62*step(-.25, .85, u))*(.6+.4*k["soft"])); c = mix(c, c0*1.10, k["form"]*at*np.exp(-((below-.0032)/.0012)**2)*.35); c = mix(c, c0*V(.62, .46, .44), k["form"]*(q[:, 1] < ey)*step(1.15, .75, np.abs(u))*np.exp(-((below-.0070)/.0016)**2)*.24); c = mix(c, c0*V(.52, .36, .35), at*step(-.0004, .0010, q[:, 2]-hi)*step(.0085, .0035, q[:, 2]-hi)*.55); c = mix(c, c0*V(.30, .19, .18), at*np.exp(-((q[:, 2]-hi-.0046*(.6+.4*np.clip(1-u*u, 0, 1)))/.0009)**2)*.55)      # a dark line at the lashes, a wet rim below with a fine line of lashes under it, darker outward, a lit roll and its crease, a shaded lid and its fold
            if freckles:                                                                               # scattered by a seeded generator: thick over the nose and cheeks, few on the brow, no two alike
                fine = k["soft"] > 0; R = np.random.default_rng(29); n = 210; at = np.stack([R.normal(0, .030, n), R.normal(-.016, .0135, n)], 1); at[170:] = np.stack([R.uniform(-.045, .045, 40), R.uniform(.030, .062, 40)], 1); size, dark = R.uniform(.0007, .0016, n), R.uniform(.35, 1, n)
                if fine: n = 640; at = np.stack([R.normal(0, .034, n), R.normal(-.018, .0165, n)], 1); at[470:] = np.stack([R.uniform(-.060, .060, 170), R.uniform(-.085, .068, 170)], 1); size, dark = .00046+.00052*R.random(n)**2, R.uniform(.38, .95, n)      # many and small, as real ones are
                o_ = s.own(p); w = np.zeros(len(p), np.float32)
                for (fx, fz), fr, fd in zip(at, size, dark): w = np.maximum(w, fd*step(1.35, .55, np.hypot(o_[:, 0]-fx, (o_[:, 2]-fz)*1.1)/fr))
                c = mix(c, c0*(V(.42, .23, .17) if fine else V(.50, .27, .17)), w*(q[:, 1] < -.035)*(1-lips)*(step(-.105, -.036, q[:, 2]) if fine else step(-.050, -.036, q[:, 2]))*freckles)
            if k["form"] and k["age"] > .35:                                                          # the lines a face has earned, in the skin as well as the form: they are finer than the net, so the form alone would lose them
                x_, y_, z_ = q.T; on_ = (y_ < -.03); dip = np.clip(np.sin(z_*560+3*np.cos(x_*50)+1.1*np.sin(x_*140)), 0, 1)**3*step(.040, .048, z_)*step(.078, .066, z_)*step(.050, .026, x_)*np.clip(k["age"]-.35, 0, 1); ink = lambda pts, w: np.exp(-(groove(np.zeros(len(q), np.float32), V(1, 0, 1)*q, [(x0, 0, z0) for x0, z0 in pts], w, 1.0)-1)**2*6)
                deep = .85*dip+.42*k["stern"]*ink([(.0062, .0150), (.0068, .0240), (.0056, .0350)], .0011)+.30*k["bag"]*ink([(ex-.0105, ez-.0115), (ex, ez-.0142), (ex+.0115, ez-.0118)], .0011)+.34*k["age"]*(ink([(.0520, .0030), (.0610, .0085)], .0008)+ink([(.0525, -.0025), (.0620, -.0035)], .0008)+ink([(.0515, -.0070), (.0600, -.0120)], .0008))
                c = mix(c, c0*V(.40, .26, .24), np.clip(deep*on_*(1-lips), 0, .7))
            for pts, wide, tone, k_ in marks:
                o_ = s.own(p); A = np.array(pts, np.float32); u_ = o_[:, [0, 2]]; r_ = np.linalg.norm(u_-A[0], axis=1)
                for a0, a1 in zip(A[:-1], A[1:]): v_ = a1-a0; t_ = np.clip((u_-a0)@v_/(v_@v_), 0, 1); r_ = np.minimum(r_, np.linalg.norm(u_-a0-t_[:, None]*v_, axis=1))
                c = mix(c, c0*V(*tone), step(1.4, .6, r_/wide)*(q[:, 1] < -.03)*k_)
            if stubble: c = mix(c, hc*.8+c0*.2, step(-.022, -.052, q[:, 2]-.25*np.maximum(q[:, 1]+.03, 0))*step(.035, .010, q[:, 1])*step(-.122, -.104, q[:, 2])*(1-lips)*stubble)
            if under is not None: c = mix(c, hc*.7 if hc.sum() < c0.sum() else hc*.35+c0*.65, step(.004, -.006, under(p))*(s.scalp(p) < .012)*((q[:, 0] < .064*k["wide"]) | (q[:, 2] > .036) | (q[:, 1] > .050) | (q[:, 1] < -.014)))
            # Painted light: hollows go warm and dark, ridges catch, the brow is golden, the middle of the face red, the jaw cool.
            front = step(.02, -.03, q[:, 1]); c = c*(1+front[:, None]*(step(.022, .045, q[:, 2])[:, None]*V(.05, .04, -.04)+(step(-.055, -.030, q[:, 2])*step(.030, .010, q[:, 2]))[:, None]*V(.09, -.05, -.06)+step(-.055, -.080, q[:, 2])[:, None]*V(-.10, -.05, .03)))
            n_ = normal(s.skin, p, .0015); out = lambda e: np.clip(s.skin(p+n_*e)/e, 0, 1.3); hol = np.clip(1-.5*(out(.010)+out(.022)), 0, 1)*(1-.65*k["soft"]); c = c*(1-hol[:, None]*(V(.62, .72, .74) if re_ else V(.60, .84, .88))).clip(.34, 1); edge = np.clip(s.skin(p-n_*.006)/-.006, 0, 1); c = c*(1+.22*np.clip(.92-edge, 0, .5)/.5*(1-lips))[:, None]
            if k["real"]:                                                                          # real skin: less red, uneven in tone, pored, darker under the eye
                w = np.sin(p[:, 0]*61+np.sin(p[:, 2]*83)*1.7)*np.sin(p[:, 2]*71+np.sin(p[:, 1]*57)*1.9); f_ = np.sin(p[:, 0]*1130+np.sin(p[:, 2]*790)*2.3)*np.sin(p[:, 2]*1270+np.sin(p[:, 0]*910)*2.1); g_ = c@V(.30, .59, .11); keep = .74*(1-lips)+.80*lips; c = g_[:, None]+(c-g_[:, None])*keep[:, None]; c = c*(1+.055*w+.050*f_)[:, None]; c = mix(c, c0*V(.66, .56, .60), near((ex-.002, ey-.010, ez-.0125), (.019, .02, .0075))*(.35+.35*a_))
            if k["form"]: w = np.sin(p[:, 0]*61+np.sin(p[:, 2]*83)*1.7)*np.sin(p[:, 2]*71+np.sin(p[:, 1]*57)*1.9); f_ = np.sin(p[:, 0]*1130+np.sin(p[:, 2]*790)*2.3)*np.sin(p[:, 2]*1270+np.sin(p[:, 0]*910)*2.1); c = c*(1+.060*w+.045*f_)[:, None]; c = mix(c, c0*V(.58, .44, .48), near((ex-.002, ey-.010, ez-.0125), (.019, .02, .0075))*(.18+.55*k["bag"]))      # living skin is uneven
            if (k["real"] or k["form"]) and k["age"] > .35:                                                                  # fine lines, painted: fanned from the corner of the eye, under it, and over the lip
                o_ = V(ex+.0125, 0, ez); rr = np.hypot(q[:, 0]-o_[0], q[:, 2]-o_[2]); th = np.arctan2(q[:, 2]-o_[2], q[:, 0]-o_[0]); fan = np.exp(-((rr-.0105)/.0055)**2)*step(1.0, .7, np.abs(th))*np.clip(np.cos(th*13+.6), 0, 1)**5; low = np.exp(-(((q[:, 0]-ex)/.012)**2+((q[:, 2]-ez+.0115)/.0045)**2))*np.clip(np.sin(q[:, 2]*2300+q[:, 0]*420), 0, 1)**4; over = max(0, k["age"]-.9)*2*np.exp(-(((q[:, 2]+.0530)/.0035)**2+(q[:, 0]/.020)**2))*np.clip(np.sin(q[:, 0]*1500), 0, 1)**4*(1-lips); c = c*(1-(.42*fan+.26*low+.30*over)*min(1.2, k["age"])*(q[:, 1] < -.03))[:, None]
            if k["real"] or k["form"]:
                t_ = np.clip((q[:, 0]-.0110)/.0425, 0, 1); arc = .0270-.0062*k["real"]+k["brow_y"]*.004+.0088*(1-.35*k["real"])*np.sin(t_*2.25)-.0068*t_-k["brow_a"]*.010*(1-t_); c = mix(c, hc*.6+c0*.15, .72*np.exp(-((q[:, 2]-arc)/(.0044*(1-.55*t_)*k["brow_w"]))**2)*step(.0085, .0125, q[:, 0])*step(.0560, .0480, q[:, 0])*(q[:, 1] < -.02))      # the fine hairs of the brow, painted under the thick ones
            return extra(p, q, c, mix) if extra else c
        S = s.size; pad = V(.125, .145, .15)*S; grow("head", lambda P: np.maximum(s.skin(s.loc(P))*S+.0030*step(-.168, -.190, s.loc(P)[:, 2]), -(s.loc(P)[:, 2]+.195)*S), s.at-V(.13, .15, .24)*S, s.at+V(.13, .16, .16)*S*k["skull"], .00100/FINE, skin_mat(), paint)
        HEADS[:] = [s]; SKINS.append(("face", lambda P: s.skin(s.loc(P))*S, lambda P: np.where(bone(s.loc(P), (0, .024, -.05), (0, .046, -.20), .057, .060) > 0, s.loc(P)[:, 2]+.112*k["long"], -1), set()))       # the neck itself is inside every collar
        white = Mat("eye", None, .06, coat=1.0, sss=.05).m
        for g in (-1, 1):
            c = s.out(s.eye_at(g)[None])[0]; n = 72; look = unit(s.R@V(-g*.02, -1, -.02)); M = frame(look); a = np.concatenate([np.linspace(0, .72, 19), np.linspace(.78, math.pi, 17)]); prof = np.stack([np.sin(a), np.cos(a)], 1)*er*S*.985; r = prof[:, 0]/(er*S); bulge = prof.copy(); bulge[:, 1] += np.where((a < .55), .0011*S*np.cos(a/.55*math.pi/2), 0)
            v = np.stack([np.outer(bulge[:, 0], np.cos(np.arange(n)*2*math.pi/n)), np.outer(bulge[:, 0], np.sin(np.arange(n)*2*math.pi/n)), np.repeat(bulge[:, 1:2], n, 1)], -1).reshape(-1, 3)@M.T+c; rr = np.repeat(a, n); th = np.tile(np.arange(n), len(a)); ic = lin(iris); IR = .77 if k["real"] else 1.06 if k["soft"] else .86 if k["lidded"] or k["form"] else 1.0; rr = rr/IR; up = (((v-c)@s.R)/(er*S))[:, 2]; col_ = np.repeat((V(.68, .640, .605) if k["soft"] else V(.80, .765, .73))[None], len(v), 0); red = np.clip((rr*IR-.75)/.6, 0, 1)[:, None]; col_ = col_*(1-red)+V(.62, .40, .36)*red
            fib = .80+.40*np.sin(th*2.2)*np.sin(th*.9+1); I = rr < .60; col_[I] = (np.minimum(ic*1.25+.012, 1)*fib[:, None]*(1.15-1.3*up)[:, None]*(1-.80*step(.47, .58, rr))[:, None]*(.55+.45*step(.24, .36, rr))[:, None])[I]; col_[rr < (.29 if k["soft"] else .255)] = .0025      # lighter below, where light gathers, and a dark ring round it
            side_ = (((v-c)@s.R)/(er*S))[:, 0]; w_ = np.maximum(step(.115, .060, np.hypot(side_+.17, up-.16)), .45*step(.075, .030, np.hypot(side_-.16, up+.17)))*(I if k["soft"] else I | (rr < .7)) if k["form"] else 0*up
            col_ = np.clip(col_*(1-(.62*step(.12, .66, up) if k["soft"] else .45*step(.28, .72, up)))[:, None], 0, 1); col_ = col_*(1-w_[:, None])+V(.96, .97, 1.0)*w_[:, None]       # a window caught in each eye: an eye without one looks dead
            col_ = np.clip(col_, 0, 1)                             # the shade of the upper lid
            f = [(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(len(a)-1) for j in range(n)]; put("eye", v, f, white, col_)
        return s

    def bust(s, B):
        """Neck, collarbones, chest and shoulders as real skin, under whatever is worn: an open collar shows a body, never a gap."""
        S = s.size; c0 = s.c0; top = s.at[2]-.150*S
        def body(p):
            q = mirror(p); d = join(B.trunk(p)+.004, s.skin(s.loc(p))*S, .035); d = join(d, bone(q, (.022, -.030*B.d-.012, 1.432-B.slope*.5), (.135*B.w, -.012, 1.446-B.slope), .0085, .0075), .016)      # collarbones
            d = d+.0035*np.exp(-((q[:, 0]/.012)**2+((q[:, 2]-1.425+B.slope*.5)/.012)**2))*(p[:, 1] < 0); return np.maximum(d+.0020*step(-.176, -.160, s.loc(p)[:, 2]), np.maximum(p[:, 2]-top, 1.17-p[:, 2]))      # the hollow of the throat
        def paint(P): c = np.repeat(c0[None], len(P), 0); w = np.exp(-(((P[:, 2]-1.40)/.07)**2+(P[:, 0]/.10)**2))*(P[:, 1] < 0)*.35; return c*(1-w[:, None])+c0*V(1.10, .80, .74)*w[:, None]
        grow("bust", body, (-.27*B.w, -.22, 1.165), (.27*B.w, .20, top+.006), .0036, skin_mat(), paint); return s

    def brows(s, col, thick=1.0, seed=3):
        """Eyebrow hairs, brushed outward along an arch."""
        R = np.random.default_rng(seed); k = s.k; n = int(260*thick); P = []
        if k["soft"]:                                                             # one soft, full shape, thick by the nose and drawn out to a point, combed along its length
            u = np.linspace(0, 1, 18); Q, N = [], []
            for g in (-1, 1):
                x = .0082+.0500*u; z = .0262+k["brow_y"]*.004+.0100*np.sin(u*2.30)-.0072*u; o = s.unown(np.stack([g*x, np.full(18, -.075), z], 1)); o[:, 1] = -.14
                q = drop(lambda p: s.skin(p), o, (0, 1, 0), .0001); Q.append(q); N.append(normal(s.skin, q, .005))
            m = hair_mat(col); H_, HN = [], []; n = 13                                # and hairs that stand out of it: up at the inner end, along it further out
            for g in (-1, 1):
                t = np.arange(n)/n; r = np.linspace(0, 1, 6)[None]; x = .0072+.0400*t[:, None]+r*(.0066+.0054*t[:, None]); u_ = (x-.0082)/.0500; z = .0262+k["brow_y"]*.004+.0100*np.sin(u_*2.30)-.0072*u_+(-.0026+r*.0056)*np.clip(1-t[:, None]*1.0, .1, 1); o = s.unown(np.stack([g*x, np.full(x.shape, -.075), z], -1).reshape(-1, 3)); o[:, 1] = -.14
                q = drop(lambda p: s.skin(p), o, (0, 1, 0), .0009); H_.append(q.reshape(n, 6, 3)); HN.append(normal(s.skin, q, .005).reshape(n, 6, 3))
            swathes("brows", s.out(np.concatenate(H_).reshape(-1, 3)).reshape(-1, 6, 3), np.concatenate(HN)@s.R.T, .00075*s.size, .0005*s.size, m, 5, seed, .8)
            return swathes("brows", s.out(np.concatenate(Q)).reshape(2, 18, 3), (np.concatenate(N)@s.R.T).reshape(2, 18, 3), (.0047*k["brow_w"]*s.size), .0007*s.size, m, 11, seed, .8, rand=0)
        if LIVE and k["form"]:                                                    # two rows of short locks that overlap into one brow: they stand up by the nose and lie down toward the temple
            Q = []; N = []; n = 15
            for g in (-1, 1):
                for row in range(2):
                    t = ((np.arange(n)+.5*row)/n)**1.05; run = np.linspace(0, 1, 6)[None]*(.27-.07*t[:, None]); tt = np.clip(t[:, None]+run-.03, 0, 1.10); x = .0105+.0430*tt; rise = (.0062*np.clip(1-t*2.6, 0, 1)[:, None]+.0012*(1-t[:, None]))*np.linspace(-.5, 1, 6)[None]
                    z = .0268+k["brow_y"]*.004+.0088*np.sin(tt*2.25)-.0068*tt-k["brow_a"]*.010*(1-tt)+(.0024*k["brow_w"]*(1-.55*tt))*(row*2-1)*.62+rise*(1 if row else .55); w_ = R.normal(0, .00035, (n, 1)); o = np.stack([g*x, np.full(x.shape, -.075), z+w_], -1).reshape(-1, 3).astype(np.float32); o = o+s.mime(o)*V(1, 0, 1); o[:, 0] *= k["wide"]; o[:, 1] = -.14
                    q = drop(lambda p: s.skin(p), o, (0, 1, 0), .0003); Q.append(q.reshape(n, 6, 3)); N.append(normal(s.skin, q, .004).reshape(n, 6, 3))
            P, N = np.concatenate(Q), np.concatenate(N); return swathes("brows", s.out(P.reshape(-1, 3)).reshape(P.shape), N@s.R.T, .0021*k["brow_w"]*s.size, .0010*thick**.4*s.size, hair_mat(col), 5, seed)
        if LIVE:
            N = []
            for g in (-1, 1):
                for row in range(3):
                    n = 14; t = ((np.arange(n)+.33*row)/n)**1.1+.05*(row == 0)+.03*(row == 2); run = np.linspace(0, 1, 6)[None]*(.22-.05*t[:, None]); tt = np.clip(t[:, None]+run-.02*row, 0, 1.12); off = (.0036*k["brow_w"]*thick**.35*(1-.62*tt)+.0003)*((row-1)*.92); x = .0110+.0425*tt; z = .0270-.0062*k["real"]+k["brow_y"]*.004+.0088*(1-.35*k["real"])*np.sin(tt*2.25)-.0068*tt-k["brow_a"]*.010*(1-tt)+off+run*.006*(1-1.6*t[:, None]); o = np.stack([g*x*k["wide"], np.full(x.shape, -.14), z], -1).reshape(-1, 3); r = drop(lambda p: s.skin(p), o, (0, 1, 0), .0004); P.append(r.reshape(n, 6, 3)); N.append(normal(s.skin, r, .004).reshape(n, 6, 3))
            P, N = np.concatenate(P), np.concatenate(N); return swathes("brows", s.out(P.reshape(-1, 3)).reshape(P.shape), N@s.R.T, .0019*k["brow_w"]*thick**.35*s.size*(1-.15*k["real"]), .0011*thick**.35*s.size*(1-.55*max(k["real"], 1.1*k["form"])), hair_mat(col), 5, seed)
        for g in (-1, 1):
            t = R.random(n)**.85; w = (.0040*k["brow_w"]*(1-.6*t)+.0008)*(R.random(n)*2-1); x = .0125+.040*t; z = .0278+k["brow_y"]*.004+.0075*np.sin(t*2.2)-.006*t-k["brow_a"]*.010*(1-t)+w; o = np.stack([g*x*k["wide"], np.full(n, -.14), z], 1); r = drop(lambda p: s.skin(p), o, (0, 1, 0), .0002); d = np.stack([g*(.55+.5*t), .30*t+.05, .75-1.0*t], 1); d = d/np.linalg.norm(d, axis=1, keepdims=True); L = (.0065+.003*R.random(n))[:, None]; nrm = normal(s.skin, r)
            P.append(np.stack([r+d*L*u+nrm*(.0016*math.sin(u*2.4)) for u in np.linspace(0, 1, 5)], 1))
        strands("brows", s.out(np.concatenate(P).reshape(-1, 3)).reshape(-1, 5, 3), .00022*s.size, hair_mat(col), .2)
    def lashes(s, long=1.0):
        k = s.k; ex, ey, ez = s.ex(); er = s.ball(); P = []; n = 46
        if k["soft"]:                                                             # a dark, soft line that thickens outward and ends in a wing, not a comb of spikes
            u = np.linspace(-.93, 1.13, 22); x = ex+u*er*s.slit(); z = s.lids(ex+np.clip(u, -1, .97)*er*s.slit())[0]+.0006+.0030*np.clip(u-.86, 0, 1)*4; y = ey-np.sqrt(np.maximum((er+.0021)**2-(x-ex)**2-(z-ez)**2, 1e-7)); y[u > .8] = np.minimum(y[u > .8], drop(lambda p: s.form_q(p, False), np.stack([x, 0*x-.14, z], 1)[u > .8].astype(np.float32), (0, 1, 0), .0006)[:, 1]); Q, N = [], []
            for g in (-1, 1): v = np.stack([x, y, z], 1).astype(np.float32); nn = v-V(ex, ey, ez); nn /= np.linalg.norm(nn, axis=1, keepdims=True); Q.append(s.out(s.unown(v[::-1]*V(g, 1, 1)))); N.append(nn[::-1]*V(g, 1, 1)@s.R.T)
            return swathes("lashes", np.stack(Q), np.stack(N), .0031*s.size, .0012*s.size, hair_mat("#2a1510"), 7, 1, .9, rand=0)
        for g in (-1, 1):
            u = np.linspace(-.80, 1.0, n); x = ex+u*er*s.slit()*.964; z = s.lids(x)[0]+.0003; y = ey-np.sqrt(np.maximum((er+.0019)**2-(x-ex)**2-(z-ez)**2, 1e-8)); r = np.stack([x, y, z], 1); out = np.clip(u, -.4, 1); d = np.stack([.15*u+.75*out*np.abs(out), -np.ones(n), np.full(n, .10)], 1); d /= np.linalg.norm(d, axis=1, keepdims=True); L = er*.36*long*(.62+.55*np.clip(u+.4, 0, 1.2))*(1+.12*np.where(np.arange(n) % 3 == 0, 1, -1))
            q = np.stack([r+d*(L*t)[:, None]+np.stack([0*u, 0*u, L*t*t*.62], 1) for t in np.linspace(0, 1, 5)], 1); q[..., 0] *= g*k["wide"]; P.append(q)
        strands("lashes", s.out(np.concatenate(P).reshape(-1, 3)).reshape(-1, 5, 3), .00040*s.size, hair_mat("#0a0706"), .15)


# ---- Hair
def hair_mat(col, rough=.32):
    m = bpy.data.materials.new("hair"); m["hair"] = [float(x) for x in (lin(col) if isinstance(col, str) else col)]; m.use_nodes = True; t = m.node_tree; o = t.nodes["Material Output"]; h = t.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "COLOR"; h.inputs["Color"].default_value = (*(lin(col) if isinstance(col, str) else col), 1); h.inputs["Roughness"].default_value = rough; h.inputs["Radial Roughness"].default_value = .4; h.inputs["Random Roughness"].default_value = .3; [setattr(i, "default_value", .25) for i in h.inputs if i.identifier == "RandomColor" or i.name == "Random Color"]; t.links.new(h.outputs[0], o.inputs[0]); return m


def locks(name, P, r, mat, sides=4, tip=.12, seed=1):
    """Solid tapered locks along P (locks, points, 3): the engine's hair. Each lock is a shade of its own."""
    k, m, _ = P.shape; T = np.gradient(P, axis=1); T /= np.maximum(np.linalg.norm(T, axis=2, keepdims=True), 1e-7); X = np.empty_like(T); a = np.where(np.abs(T[:, 0, 2:]) < .9, V(0, 0, 1), V(1, 0, 0))
    for i in range(m): a = a-T[:, i]*(a*T[:, i]).sum(1, keepdims=True); a = a/np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-7); X[:, i] = a      # carried along, so a lock never flips over
    Y = np.cross(T, X)
    u = np.linspace(0, 1, m); w = (np.asarray(r).reshape(-1, 1)*np.clip(.55+u*3, 0, 1)*(1-(1-tip)*u**2.2))[..., None, None]; a = np.arange(sides)*2*math.pi/sides; ring = P[:, :, None]+w*(X[:, :, None]*np.cos(a)[:, None]+Y[:, :, None]*np.sin(a)[:, None]*.7); v = ring.reshape(-1, 3)
    f = [(i*m*sides+j*sides+q, i*m*sides+j*sides+(q+1) % sides, i*m*sides+(j+1)*sides+(q+1) % sides, i*m*sides+(j+1)*sides+q) for i in range(k) for j in range(m-1) for q in range(sides)]+[tuple(i*m*sides+q for q in range(sides))[::-1] for i in range(k)]+[tuple((i*m+m-1)*sides+q for q in range(sides)) for i in range(k)]
    c = V(*mat["hair"]); R = np.random.default_rng(seed); shade = np.repeat((.78+.42*R.random(k))[:, None], m*sides, 1).reshape(-1, 1)*np.tile(np.repeat(.62+.55*u, sides), k)[:, None]; return put(name, v, f, mat, np.clip(c*shade, 0, 1))


UVS = {}                                                                     # hair's own map: across a lock and along it, for the comb lines


def swathes(name, P, N, W, T, mat, top=7, seed=1, blunt=.7, even=False, rand=1, ribbon=None):
    """Sculpted hair, for the engine: broad combed locks that overlap into one mass. P is (locks, points, 3), N the way out of
    the head there, W and T half the width and the height of a lock. Its back is flat, its face a soft ridge. `even`: the second
    half of the locks mirrors the first, so it takes the same chances. `ribbon` is (tone, lean) of each lock: broad ribbons that taper at
    both ends, keep the width they are given and lie a little on edge."""
    P = np.asarray(P, np.float32); k, m, _ = P.shape; R = np.random.default_rng(seed); any_ = lambda *s: np.full((k, *s), .5) if not rand else np.concatenate([R.random((k//2, *s))]*2) if even else R.random((k, *s)); t = np.gradient(P, axis=1); t /= np.maximum(np.linalg.norm(t, axis=2, keepdims=True), 1e-7); X = np.cross(t, N); X /= np.maximum(np.linalg.norm(X, axis=2, keepdims=True), 1e-7)
    for i in range(1, m): X[:, i] *= np.where((X[:, i]*X[:, i-1]).sum(1, keepdims=True) < 0, -1, 1)
    X[:, 1:-1] = (X[:, :-2]+2*X[:, 1:-1]+X[:, 2:])/4; X /= np.maximum(np.linalg.norm(X, axis=2, keepdims=True), 1e-7); Y = np.cross(X, t); Y *= np.where((Y*N).sum(2, keepdims=True) < 0, -1, 1); u = np.linspace(0, 1, m); a = np.linspace(-1, 1, top); s_ = top+1
    w = np.minimum(1, .34+u*2.4)*np.maximum(1-u**3.2, .02)**blunt*np.asarray(W).reshape(-1, 1)*(.62+.75*any_(1)); h = np.minimum(1, .45+u*2.2)*np.maximum(1-u**3, .06)*np.asarray(T).reshape(-1, 1)*(.75+.6*any_(1))
    lean = (any_(1)-.5)*.5 if ribbon is None else ribbon[1][:, None];
    if ribbon is not None: w = np.sin(np.clip(.02+.98*u, 0, 1)**.80*math.pi)**.62*np.asarray(W).reshape(-1, 1); w = np.maximum(w, .05*np.asarray(W).reshape(-1, 1)); h = np.maximum(w*.14, .0010)
    lean = np.concatenate([lean[:k//2], lean[k//2:]*(-1 if even else 1)]); x = np.concatenate([a, [0]]); y = np.concatenate([1.35*(1-np.abs(a)**2.4)-.35, [-.45]]); v = P[:, :, None]+X[:, :, None]*(w[..., None]*x)[..., None]+Y[:, :, None]*(h[..., None]*y+w[..., None]*x*lean[..., None])[..., None]
    f = [(b+i*s_+j, b+i*s_+(j+1) % s_, b+(i+1)*s_+(j+1) % s_, b+(i+1)*s_+j) for b in range(0, k*m*s_, m*s_) for i in range(m-1) for j in range(s_)]+[tuple(b+q for q in range(s_))[::-1] for b in range(0, k*m*s_, m*s_)]+[tuple(b+(m-1)*s_+q for q in range(s_)) for b in range(0, k*m*s_, m*s_)]
    tone = (.80+.40*any_(1, 1) if ribbon is None else ribbon[0][:, None, None])*(.62+.50*np.sin(np.clip(u*1.25, 0, 1)*math.pi/2))[None, :, None]*np.concatenate([.55+.62*(1-np.abs(a)**2.5), [.40]])[None, None]; c = np.clip(tone.reshape(-1, 1)*V(*mat["hair"]), 0, 1)
    off = .5*R.random((k, 1, 1)); flat = name == "brows" and not rand; uv = np.stack(np.broadcast_arrays(off+(.02 if flat else .5 if ribbon is None else .26)*(np.concatenate([a, [0]])*.5+.5)[None, None], u[None, :, None]*.9+.05), -1).reshape(-1, 2); o = put(name, v.reshape(-1, 3), f, mat, c); UVS[o.name] = uv.astype(np.float32); return o


def spaced(roots, s):
    """The first of these points, in order, that stand at least s from one another."""
    pick = []
    for i, p in enumerate(roots):
        if not pick or np.linalg.norm(roots[pick]-p, axis=1).min() >= s: pick.append(i)
    return np.array(pick, int)


# How many solid locks stand for a bundle of strands, how many points along each, and how thick, in metres.
BUNDLE = dict(brows=(420, 4, .00042), lashes=(92, 5, .00052), coil=(32, 14, .0046), knot=(40, 18, .0030), spray=(110, 8, .0020), braid=(24, 72, .0046), braid2=(3, 60, .0060))


def strands(name, P, r, mat, tip=.35):
    """P is (strands, points, 3) in world metres."""
    if LIVE and name == "spray": q = P[np.linspace(0, len(P)-1, 26).astype(int)][:, np.linspace(0, P.shape[1]-1, 9).astype(int)]; return swathes(name, q, np.broadcast_to(V(0, -.35, 1), q.shape), .0085, .0040, mat, 7, 4)
    if LIVE:
        k, m, th = BUNDLE[name]; n = len(P); pick = np.linspace(0, n-1, min(k, n)).astype(int); at = np.linspace(0, P.shape[1]-1, min(m, P.shape[1])).astype(int); return locks(name, P[pick][:, at], th, mat, 4, .5 if name in ("coil", "knot", "braid", "braid2") else .15)
    n, m, _ = P.shape; c = bpy.data.hair_curves.new(name); c.add_curves([m]*n); c.position_data.foreach_set("vector", P.astype(np.float32).ravel()); a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", np.tile(r*np.linspace(1, tip, m), n).astype(np.float32)); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o


def comb(H, name, mat, roots, flow, length, lift, n=20, per=45, spread=.006, clump=.75, wob=.0015, r=.00023, seed=1, tip=.3, solid=None, even=False):
    """Grow locks. Each root (head metres) walks along flow(p, t) for `length`, held `lift(t)` off the scalp; `per` strands
    follow it, gathered toward its tip by `clump`."""
    R = np.random.default_rng(seed); K = len(roots); p = np.asarray(roots, np.float32).copy(); L = np.broadcast_to(np.asarray(length, np.float32), K)*(1-.18*R.random(K)); Q = [p.copy()]; sk = solid or H.skin
    for i in range(1, n):
        t = i/(n-1); d = flow(p, t); d = d/np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); p = p+d*(L/(n-1))[:, None]; dist = sk(p); want = lift(t)*(.75+.5*R.random(K) if i == 1 else jit); jit = .75+.5*R.random(K) if i == 1 else jit
        push = np.maximum(want-dist, 0); p = p+normal(sk, p)*push[:, None]; Q.append(p.copy())
    Q = np.stack(Q, 1)
    if LIVE:
        if even: half = Q[:, 0, 0] > .0016; Q, roots = Q[half], roots[half]
        ROOTS.append((H.out(roots), V(*mat["hair"]), name)); [Q.__setitem__((slice(None), slice(1, -1)), (Q[:, :-2]+2*Q[:, 1:-1]+Q[:, 2:])/4) for _ in range((4 if H.k["soft"] else 2) if name == "curls" else 5)]; mean = float(np.mean(L)); W = min(.0122, .0030+.066*mean); T = W*(.46 if mean < .07 else .40)
        if name == "curls": W, T = (.0098, .0062) if H.k["soft"] else (.0125, .0050)
        if name == "curls" and H.k["form"]: lim = (.056, .068, -.022) if H.k["soft"] else (.034, .056, -.050); on = ((Q[:, :, 2] < lim[0]) & (np.abs(Q[:, :, 0]) < lim[1]) & (Q[:, :, 1] < lim[2])).any(1) | ((H.k["soft"] > 0) & ((Q[:, :, 1] < -.086) & (np.abs(Q[:, :, 0]) < .070)).any(1)); Q, roots = Q[~on], roots[~on]       # no curl hangs over the face, or drops its shadow on it
        if name == "beard" and mean > .07: W, T = .0066, .0036                       # a long beard is many combed strands, not a few petals
        if THIN: W, T = min(.0072, .0016+.052*mean), min(.0024, .0007+.018*mean)
        pick = spaced(roots, W*1.05 if THIN else max(.0062, W*(1.30 if H.k["soft"] else 1.22 if mean > .07 and name != "beard" else 1.0))); at = np.linspace(0, n-1, min(n, 31 if name == "curls" and H.k["soft"] else 22 if name == "curls" else 10 if mean > .07 else 6)).astype(int); q = Q[pick][:, at]; N = normal(sk if solid or name in ("beard", "stache", "goatee") else H.scalp, q.reshape(-1, 3), .012).reshape(q.shape); q[:, 0] -= N[:, 0]*T*.6; side_ = np.cross(np.gradient(q, axis=1), N); side_ /= np.maximum(np.linalg.norm(side_, axis=2, keepdims=True), 1e-7); uu = np.linspace(0, 1, q.shape[1])[None, :, None]; q = q+N*(T*1.3*R.random((len(q), 1, 1)))+side_*(uu*W*(.9*(R.random((len(q), 1, 1))-.5)+.45*np.sin(uu*5+R.random((len(q), 1, 1))*6.28)))
        if even: flip = V(-1, 1, 1); q, N = np.concatenate([q, q*flip]), np.concatenate([N, N*flip]); ROOTS.append((H.out(roots*flip), V(*mat["hair"]), name))
        S = H.size
        if name == "beard" and mean > .07: i = np.arange(0, len(q), 3); swathes(name, H.out((q-N*T*1.1)[i].reshape(-1, 3)).reshape(q[i].shape), N[i]@H.R.T, W*2.6*S, T*.8*S, mat, 5, seed+7)      # wider locks under them, so no skin shows between
        return swathes(name, H.out(q.reshape(-1, 3)).reshape(q.shape), N@H.R.T, W*S, T*S, mat, 5 if name == "curls" and H.k["soft"] else 7 if mean > .03 else 5, seed, even=even)
    off = R.normal(size=(K, per, 1, 3))*spread; t = np.linspace(0, 1, n)[None, None, :, None]; ph = R.random((K, per, 1, 3))*6.28; g = 1-clump*t**.7; P = Q[:, None]+off*g+wob*np.sin(t*9+ph)*t
    P[:, :, 0] = (Q[:, None, 0]+off[:, :, 0]); return strands(name, H.out(P.reshape(-1, 3)).reshape(-1, n, 3), r*H.size, mat, tip)


def mane(H, name, mat, under, mass, side, layers, seed=1, points=27, mid=(0, .040, .030), over=(), loose=(), rest=None, keep=None):
    """A big head of curly hair as one soft body: a closed volume in shade, and broad flat ribbons lying over it in clumps. A clump shares one
    wave and one end, and its ribbons part from each other toward it; how wide, long and turned it is, is its own. `mass` is the volume, a
    field below zero inside, in head metres. `layers`, from the bottom one up, are (clumps, length, half width, height over the volume,
    lowest place it starts, tone). `side(points)` draws the hair aside as it falls. `over` starts clumps at a point and sends them a way of
    their own first, (point, direction): across a parting. `loose` adds single curls, (points, half width). `rest(points)` is a field in the
    world that hair lies on top of, and `keep(paths)` may leave some ribbons out."""
    R = np.random.default_rng(seed); c = np.array(mid, np.float32); a, b = 72, 46
    def hit(d):                                                                 # out from the middle to where the volume ends
        r = np.zeros(len(d), np.float32); on = np.ones(len(d), bool); r[:] = .02
        for _ in range(120): r[on] += .0036; on[on] = mass(c+d[on]*r[on][:, None]) < 0
        for h in (.0018, .0009, .00045): r += np.where(mass(c+d*r[:, None]) < 0, h, -h)
        return c+d*r[:, None]
    th, ph = np.meshgrid(np.linspace(.02, math.pi-.02, b), np.arange(a)*2*math.pi/a, indexing="ij"); d = np.stack([np.sin(th)*np.cos(ph), np.sin(th)*np.sin(ph), np.cos(th)], -1).reshape(-1, 3).astype(np.float32); v = hit(d)
    w = v.reshape(b, a, 3)
    for _ in range(3): w[1:-1] = (w[1:-1]*2+w[:-2]+w[2:]+np.roll(w, 1, 1)[1:-1]+np.roll(w, -1, 1)[1:-1])/6
    nv = normal(mass, v, .006); v = v-nv*(.0052+.0028*np.sin(ph.ravel()*31+9*th.ravel()))[:, None]; f = [(i*a+j, (i+1)*a+j, (i+1)*a+(j+1) % a, i*a+(j+1) % a) for i in range(b-1) for j in range(a)]+[tuple(range(a)), tuple((b-1)*a+j for j in range(a))[::-1]]
    o = put(name, H.out(v), f, under, np.repeat(np.clip(V(*under["hair"])*.75, 0, 1)[None], len(v), 0)); UVS[o.name] = np.stack([ph.ravel()*2, th.ravel()*.4], 1).astype(np.float32)
    tri = np.array([(x[0], x[1], x[2]) for x in f[:-2]]+[(x[0], x[2], x[3]) for x in f[:-2]]); A = v[tri[:, 0]]; e1, e2 = v[tri[:, 1]]-A, v[tri[:, 2]]-A; area = np.linalg.norm(np.cross(e1, e2), axis=1); norm = lambda x: x/np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-6)
    S_, G, L, W, hi, tone, bias, own = [], [], [], [], [], [], [], []           # every ribbon: where it starts, its clump, length, half width, height, tone, first way, place in the clump
    def clump(p, long, wide, up, shade, way=None):
        k = int(R.integers(3, 5)); g = len(G) and G[-1]+1; wd = R.uniform(*wide); ln = R.uniform(*long)
        for i in range(k): j = i-(k-1)/2; S_.append(p); G.append(g); L.append(ln*R.uniform(.82, 1.08)); W.append(wd*R.uniform(.70, 1.08)); hi.append(up+.0025*(i % 3)); tone.append(shade*R.uniform(.84, 1.16)); bias.append(way); own.append((j, wd))
    for n, long, wide, up, low, shade in layers:
        k_ = R.choice(len(tri), 3000, p=area/area.sum()); q = R.random((3000, 2)); q = np.where(q.sum(1, keepdims=True) > 1, 1-q, q); s = (A[k_]+e1[k_]*q[:, :1]+e2[k_]*q[:, 1:]).astype(np.float32); s = s[(H.scalp(s) > .008) & (s[:, 2] > low)]; near = .12
        while len(spaced(s, near)) < n: near *= .95
        for p in s[spaced(s, near)][:n]: clump(p, long, wide, up, shade)
    for p, way in over: clump(np.array(p, np.float32), layers[1][1], layers[1][2], layers[-1][3]+.001, layers[-1][5], V(*way))
    p = np.stack(S_).astype(np.float32); G = np.array(G); L, W, hi, tone = map(np.array, (L, W, hi, tone)); own = np.array(own); K, m, C = len(p), points, G.max()+1; pick = lambda lo, hi_: R.uniform(lo, hi_, C)[G]
    first = np.stack([V(0, 0, 0) if x is None else x for x in bias]); turned = (first != 0).any(1); phase = pick(0, 6.28)+own[:, 0]*.16; bend = pick(.75, 1.10); lam = np.maximum(pick(.105, .150), W*7.2); lead = np.where(turned, 0, R.normal(0, .42, C)[G]); hand = np.where(R.random(C) < .5, 1, -1)[G]; hook = hand*pick(2.4, 4.3)*R.uniform(.8, 1.15, K); roll = (R.random(C) < .50)[G]; part = own[:, 0]*pick(.10, .30)
    turn = lambda x, ax, an: x*np.cos(an)[:, None]+np.cross(ax, x)*np.sin(an)[:, None]
    def flow(p, nn, t): want = side(p)+V(0, 0, -1.0); w_ = step(.45, .10, t)*turned; want = want*(1-w_)[:, None]+first*1.6*w_[:, None]; return norm(want-nn*(want*nn).sum(1, keepdims=True))
    p = p-normal(mass, p, .010)*mass(p)[:, None]; nn = normal(mass, p, .012); go = flow(p, nn, 0); p = p+np.cross(go, nn)*(own[:, 0]*own[:, 1]*1.35)[:, None]; h = L/(m-1); Q, N = [], []; X = None; out = np.zeros(K)
    for j in range(m):
        t = j/(m-1); near_ = normal(mass, p, .012); on = near_[:, 2] > -.12; nn = norm(np.where(on[:, None], nn*.4+near_*.6, nn)); go = norm(go*.70+flow(p, nn, t)*.30); go = norm(go-nn*(go*nn).sum(1, keepdims=True)); end = np.clip((t-.70)/.30, 0, 1)
        if end > 0 and t-1/(m-1) <= .70: roll &= (np.bincount(G, p[:, 2])/np.bincount(G))[G] < .060      # only the low ones lift off: a loop at the crown leaves a gap under it
        an = lead*(1-t)+bend*np.sin(phase+6.283*t*L/lam)*(1-.6*end)+part*step(.45, 1, t)*2+np.where(roll, 0, hook*end**1.4); d = turn(go, nn, an); x = norm(np.cross(d, nn)); X = x if X is None else np.where((end > 0)[..., None] & roll[:, None], X, x); up = np.where(roll, np.abs(hook)*1.05*end**1.4, 0); d2 = np.where(roll[:, None], turn(d, X, up), d)      # an end either curls round in the surface, or rolls up off it
        lift = hi+.004-.012*max(0, 1-t*5); fix = np.clip(lift-mass(p), np.where(on, -.010, 0), .012)*np.where(roll & (end > 0), 0, 1); p = p+nn*fix[:, None]; Q.append(p.copy()); N.append(norm(np.cross(X, d2))); p = p+d2*h[:, None]
    Q, N = np.stack(Q, 1).astype(np.float32), np.stack(N, 1).astype(np.float32); Q[:, 1:-1] = (Q[:, :-2]+2*Q[:, 1:-1]+Q[:, 2:])/4; N[:, 1:-1] = norm(N[:, :-2]+N[:, 1:-1]*2+N[:, 2:])
    e_ = int(m*.68); far_ = mass(Q[:, :e_].reshape(-1, 3)).reshape(K, e_).max(1); on = ((N[:, 1:e_]*N[:, :e_-1]).sum(2).min(1) > .62) & ((far_ < .024) | (Q[:, e_, 2] < -.05))      # a ribbon that turned over, or came off the volume, is left out
    Q, N, W, tone, own = Q[on], N[on], W[on], tone[on], own[on]
    lean = np.where(own[:, 0] >= 0, 1, -1)*.30; P = [(Q, N, W, tone, lean)]
    for path_, w_ in loose: q = spline([V(*x) for x in path_], 12); q = q[np.linspace(0, len(q)-1, m).round().astype(int)].astype(np.float32); q[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4; nn = normal(H.skin, q, .012); q = q+nn*np.maximum(.0050-H.skin(q), 0)[:, None]; P.append((q[None], nn[None], np.array([w_]), np.array([1.05]), np.array([.1])))
    Q, N, W, tone, lean = (np.concatenate([x[i] for x in P]) for i in range(5))
    if rest is not None:
        for _ in range(7):
            x = H.out(Q.reshape(-1, 3)).astype(np.float32); d = rest(x); low = d < 0; x[low] += normal(rest, x[low], .004)*np.minimum(-d[low], .030)[:, None]; q = H.loc(x).reshape(Q.shape).astype(np.float32); q[:, :2] = Q[:, :2]; Q = q; Q[:, 2:-1] = (Q[:, 1:-2]+2*Q[:, 2:-1]+Q[:, 3:])/4
    if keep is not None: on = keep(Q); on[len(P[0][0]):] = True; Q, N, W, tone, lean = Q[on], N[on], W[on], tone[on], lean[on]
    ROOTS.append((H.out(Q[:, 0]), V(*mat["hair"]), name)); return swathes(name, H.out(Q.reshape(-1, 3)).reshape(Q.shape), N@H.R.T, W*H.size, W*H.size*.22, mat, 5, seed, ribbon=(tone, lean))


def mustache(H, mat, n=8, reach=.041, fall=.022, W=.0036, T=.0020, seed=9):
    """Locks combed from under the nose out past the corners of the mouth, the same on both sides."""
    k = H.k; u = np.linspace(0, 1, 10)[None]; P = []
    for row in range(2):
        i = (np.arange(n)+.5*row)/n; x0 = .0022+.0230*i; z0 = -.0455-.0045*row-.0020*i; xe = reach-.0050*(1-i)-.003*row; ze = -.0480-fall*(.45+.55*i); x = x0[:, None]+(xe-x0)[:, None]*u**.85; z = z0[:, None]+(ze-z0)[:, None]*u**1.7; P.append(np.stack([x*k["wide"], np.full(x.shape, -.16), z*k["long"]], -1))
    P = np.concatenate(P); r = drop(H.skin, P.reshape(-1, 3), (0, 1, 0), .0006); N = normal(H.skin, r, .010).reshape(P.shape); q = r.reshape(P.shape)+N*(.0016*np.sin(u*2.6))[..., None]; q[:, 0] -= N[:, 0]*.0012; flip = V(-1, 1, 1); q, N = np.concatenate([q, q*flip]), np.concatenate([N, N*flip])
    ROOTS.append((H.out(q[:, 1]), V(*mat["hair"]), "stache")); return swathes("stache", H.out(q.reshape(-1, 3)).reshape(q.shape), N@H.R.T, W*H.size, T*H.size, mat, 5, seed, even=True)


def cap(H, name, mat, where, pole, T, grey=None, wide=.0075, wool=0.0, fade=.012, turn=.25, cols=340, rows=34, seed=1, mid=(0, .010, .0), even=False, reach=.94):
    """Short hair and combed hair as one mass that lies on the head, never a pile of separate locks (owner: "not all hair needs to be like driplets").
    Its rows run round `pole`, the way the hair is combed to (a direction from `mid`), so its columns are the strands. Combed hair has soft
    furrows of about `wide`; `wool` (0 to 1) breaks them into tight curls. It thins to nothing over `fade` at a hairline of uneven strands.
    `where` is below zero where hair grows, `T` its height (a number, or a function of points). `even` makes one side the mirror of the other.
    `reach` is how far round from the pole it goes: hair that covers the point opposite its pole needs nearly 1."""
    R = np.random.default_rng(seed); A = unit(pole); X = unit(np.cross(A, (1, .02, 0) if abs(A[0]) < .8 else (0, 1, 0))); X = V(1, 0, 0) if even else X; Y = np.cross(A, X); u = np.arange(cols)/cols; v = np.linspace(.004, 1, rows)
    def noise(n, x, y=None):                                                    # smooth, round the head, without a seam
        k = R.integers(1, n, 14); m = R.uniform(-3, 3, 14); f = R.random(14)*6.283; return sum(np.sin(6.283*(k[i]*x+(m[i]*y if y is not None else 0))+f[i]) for i in range(14))/14**.5
    U, W = np.meshgrid(u, v, indexing="ij"); side = np.sign((U+.25) % 1-.5+1e-9); F = np.abs((U+.25) % 1-.5) if even else U; U1 = F+turn*.02*noise(5, F, W)*(np.sin(6.283*F) if even else 1); a = 6.28318531*(.25+side*U1 if even else U1); th = W*math.pi*reach; d = np.cos(th)[..., None]*A+np.sin(th)[..., None]*(np.cos(a)[..., None]*X+np.sin(a)[..., None]*Y); d = d.reshape(-1, 3).astype(np.float32); o = V(*mid).astype(np.float32)
    t = np.full(len(d), .02, np.float32); live = np.ones(len(d), bool)
    for _ in range(60): f = H.skin(o+d*t[:, None]); live &= f < 0; t = np.where(live, t+np.clip(-f*.8, .0004, .02), t)
    p = o+d*t[:, None]; n = normal(H.skin, p, .010); w = np.asarray(where(p)); e_ = H.ear(mirror(H.own(p))); w = np.where((np.abs(e_[:, 0]) < .030) & (mid[2] > -.02), np.maximum(w, (1.22-np.hypot(e_[:, 1]/.0175, (e_[:, 2]-.003)/.0290))*.018), w).reshape(cols, rows); tall = np.asarray(T(p) if callable(T) else np.full(len(p), T)).reshape(cols, rows)
    lock = max(12, int(round(.50/wide))); c = np.sort((np.arange(lock)+R.uniform(-.32, .32, lock))/lock); i = np.searchsorted(c, U1 % 1.0) % lock; lo, hi = c[i-1], c[i]; span = (hi-lo) % 1.0; s_ = ((U1-lo) % 1.0)/np.maximum(span, 1e-6)
    ph = R.random(lock); ridge = (1-np.abs(2*s_-1)**2.6); high = .72+.42*ph[i]; ragged = (ph[(i*7+3) % lock]-.5)*fade*1.2+(1-ridge)*fade*.75         # each lock its own height and its own end
    q = p*1; curl = np.sin(q[:, 0]*400+2.1*np.sin(q[:, 2]*250))*np.sin(q[:, 1]*390+2.3*np.sin(q[:, 0]*230))*np.sin(q[:, 2]*410+1.9*np.sin(q[:, 1]*260)); curl = np.clip(curl*1.6+.5, 0, 1).reshape(cols, rows)
    fine = .5+.5*np.sin(6.283*(U1*lock*2.6+.35*noise(9, F, W))); form = (1-wool)*(.70+.24*ridge+.06*fine)*high+wool*(.74+.36*curl); inn = np.clip((-w-ragged*(1-.5*wool))/fade, 0, 1); lift = tall*form*np.sqrt(inn); skin_ = np.where(inn > 0, .0004, -.0016); P = p.reshape(cols, rows, 3)+n.reshape(cols, rows, 3)*(lift+skin_)[..., None]
    keep = inn > 0; flat = (n*d).sum(1).reshape(cols, rows) > .30; f = [];                # a face seen edge on from inside is a spike, not hair
    far = np.linalg.norm(P-np.roll(P, -1, 0), axis=2)
    for i_ in range(cols):
        j = (i_+1) % cols
        for r in range(rows-1):
            e = ((i_, r), (j, r), (j, r+1), (i_, r+1))
            if any(keep[x] for x in e) and all(flat[x] for x in e) and np.linalg.norm(P[i_, r]-P[i_, r+1]) < .030 and far[i_, r] < .03: f.append(tuple(x[0]*rows+x[1] for x in e))
    f = np.array(f); part = np.arange(cols*rows)
    while True:                                                                     # crumbs of hair cut off from the rest are left out
        low = part[f].min(1); new = part.copy(); np.minimum.at(new, f.ravel(), np.repeat(low, 4)); new = new[new]
        if (new == part).all(): break
        part = new
    k_, n_ = np.unique(part[f[:, 0]], return_counts=True); f = f[np.isin(part[f[:, 0]], k_[n_ > .06*len(f)])]; g = P.reshape(-1, 3); m = np.cross(g[f[:, 2]]-g[f[:, 0]], g[f[:, 3]]-g[f[:, 1]]); f = f if (m*n[f[:, 0]]).sum() > 0 else f[:, ::-1]
    tone = ((1-wool)*(.58+.40*ridge+.16*fine)*(.84+.32*ph[(i*5+1) % lock])+wool*(.45+.75*curl))*(.55+.45*np.sqrt(inn)); col = V(*mat["hair"])[None]*tone.reshape(-1, 1)
    if grey: mix_ = (np.asarray(grey[1](p)) if callable(grey[1]) else ph[(i*11+5) % lock] < grey[1]).reshape(-1, 1); col = np.where(mix_, V(*lin(grey[0]))[None]*tone.reshape(-1, 1), col)
    used = np.unique(f); at = np.full(len(g), -1); at[used] = np.arange(len(used)); ob = put(name, H.out(g[used].astype(np.float32)), at[f], mat, np.clip(col[used], 0, 1)); UVS[ob.name] = np.stack([(U*6).reshape(-1), (W*.9+.05).reshape(-1)], 1)[used].astype(np.float32)
    deep = np.zeros(len(g), bool); deep[used] = True; deep &= inn.reshape(-1) > .85; r_ = R.permutation(np.nonzero(deep)[0])[:4000]; ROOTS.append((H.out(p[r_]), V(*mat["hair"]), "cap")); return ob      # the scalp is tinted only well inside the hair, so no paint shows past its edge (owner: "I dont like spraty painted heads")


def seeds(H, where, n, seed=1, field=None):
    """Points spread evenly over the scalp (or the whole skin) where where(p) is below zero."""
    R = np.random.default_rng(seed); f = field or H.scalp; d = R.normal(size=(n*14, 3)); d = d/np.linalg.norm(d, axis=1, keepdims=True)
    o = V(0, .0, -.01)+d.astype(np.float32)*.24; t = np.zeros(len(o), np.float32)
    for _ in range(40): t = np.minimum(t+f(o-d.astype(np.float32)*t[:, None])*.8, .24)
    p = o-d.astype(np.float32)*t[:, None]; p = p[where(p) < 0]; pick = [0] if len(p) else []; dist = np.full(len(p), 9.)
    for _ in range(min(n, len(p))-1): dist = np.minimum(dist, np.linalg.norm(p-p[pick[-1]], axis=1)); pick.append(int(dist.argmax()))
    return p[pick]


def braid(name, pts, r, mat, turns=9, per=260, hair=.00030, seed=2):
    """A three-strand plait down a path (world metres), as hair."""
    P = spline(pts, 40); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.cross(T, (0, 1, 0)); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(T, X); u = np.linspace(0, 1, n); R = np.random.default_rng(seed); out = []; w = r*(1-.45*u**2)
    for k in range(3):
        a = u*turns*2*math.pi+k*2*math.pi/3; c = P+X*(np.sin(a)*w)[:, None]+Y*(np.sin(2*a)*w*.55)[:, None]; th = R.random(per)*6.28; q = np.sqrt(R.random(per))*.62; tw = u[None]*7+th[:, None]; out.append(c[None]+(X[None]*(np.cos(tw)*q[:, None]*w)[..., None]+Y[None]*(np.sin(tw)*q[:, None]*w)[..., None]))
    if LIVE: return plait(name, [o[:1]*0+o.mean(0)[None] for o in out], w, X, Y, mat) if per > 100 else None
    return strands(name, np.concatenate(out)[:, ::2], hair, mat, .9)


def plait(name, C, w, X, Y, mat, sides=18):
    """A plait for the engine: three solid strands, each grooved along its length like combed hair, one groove gone grey."""
    v, f, c, o = [], [], [], 0; a = np.arange(sides)*2*math.pi/sides; up = np.arange(sides) % 3 != 0; base = V(*mat["hair"])
    for k, c_ in enumerate(C):
        P = c_[0]; n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); A = X-T*(X*T).sum(1, keepdims=True); A /= np.linalg.norm(A, axis=1, keepdims=True); B_ = np.cross(T, A); th = a[None]+np.arange(n)[:, None]*.05; r = (w[:, None]*.66*np.where(up, 1, .84)[None]*np.clip(np.minimum(np.arange(n), n-1-np.arange(n))/4, .02, 1)[:, None])[..., None]
        v.append((P[:, None]+r*(A[:, None]*np.cos(th)[..., None]+B_[:, None]*np.sin(th)[..., None])).reshape(-1, 3)); f += [(o+i*sides+j, o+i*sides+(j+1) % sides, o+(i+1)*sides+(j+1) % sides, o+(i+1)*sides+j) for i in range(n-1) for j in range(sides)]+[tuple(o+j for j in range(sides))[::-1], tuple(o+(n-1)*sides+j for j in range(sides))]; o += n*sides
        col = np.where(up, 1.3, .45)[:, None]*base; col[1:3] = V(.42, .40, .38) if k == 0 else col[1:3]; c.append(np.tile(col, (n, 1)))
    return put(name, np.concatenate(v), f, mat, np.clip(np.concatenate(c), 0, 1))


def wound(name, c, r, mat, rope, slant=7, ridges=11, sides=44):
    """A coil or knot of combed hair along a path (world metres). For the engine it is one solid roll with furrows that wind round it,
    thinning at its ends; for a render, the strands that `rope` makes."""
    if not LIVE: return strands(name, rope, .00030, mat, .9)
    c = np.asarray(c, float); n = len(c); u = np.linspace(0, 1, n); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); mid = c-c.mean(0); A = mid-T*(mid*T).sum(1, keepdims=True); A /= np.linalg.norm(A, axis=1, keepdims=True); B_ = np.cross(T, A)
    a = np.arange(sides)*2*math.pi/sides; ph = ridges*a[None]+slant*2*math.pi*u[:, None]; f_ = .5+.5*np.cos(ph+.9*np.sin(2*a[None]+5*u[:, None])); R = r*np.clip(np.minimum(u, 1-u)*14, .10, 1)[:, None]**.5*(.93+.09*f_**.7)
    v = c[:, None]+R[..., None]*(A[:, None]*np.cos(a)[None, :, None]+B_[:, None]*np.sin(a)[None, :, None]); f = [(i*sides+j, i*sides+(j+1) % sides, (i+1)*sides+(j+1) % sides, (i+1)*sides+j) for i in range(n-1) for j in range(sides)]+[tuple(range(sides))[::-1], tuple((n-1)*sides+j for j in range(sides))]
    return put(name, v.reshape(-1, 3), f, mat, np.clip((.42+.85*f_).reshape(-1, 1)*V(*mat["hair"]), 0, 1))


# ---- Hands, arms, trunk
def hand_at(g, w, d, n):
    """The hand's own axes: finger direction, palm direction, thumb direction. The thumb side is fixed by which hand it is."""
    d = unit(d); n = np.asarray(n, np.float32); n = unit(n-d*(n@d)); return d, n, (np.cross(d, n) if g < 0 else np.cross(n, d))


def thumb_way(d, t, n, thumb):
    """The thumb's three bones: how long, which way. `thumb` leans it (along the fingers, toward the palm); "round" closes it on a pole."""
    if thumb == "round": return (.044, d*.50+t*.34+n*.62), (.032, d*.50-t*.22+n*.80), (.026, d*.95-t*.25+n*.10)
    a, b = thumb; return (.044, d*(.62+a)+t*.72+n*(.30+b)), (.032, d*(.86+a)+t*.36+n*(.34+b)), (.026, d*(.95+a)+t*.10+n*(.34+b))


def grip(g, at, axis, reach, r, size, fat):
    """A fist closed on a pole of radius r through `at`: (wrist, fingers, palm, pose). The pole lies across the palm, thumb
    toward `axis`, and each finger bends by the arc its own bones make round the pole. `reach` is where the hand comes from."""
    a = unit(axis); d = unit(reach); d = unit(d-a*(d@a)); n = np.cross(a, d) if g < 0 else np.cross(d, a); R = r/size+.0125*fat; b = [math.degrees(math.asin(min(.95, l/2/R))) for l in (.044, .027, .021)]
    return V(*at)-(d*.092+n*(R+.0035*fat))*size, d, n, dict(curl=(b[0], b[0]+b[1], b[1]+b[2]), spread=.10, thumb="round", size=size, fat=fat)


def hand(p, g, w, d, n, curl=(25, 30, 20), spread=1.0, size=1.0, thumb=(0, 0), fat=1.0, each=(0, 0, 0, 0), stub=.05):
    """Distance to a bare hand at wrist w. `curl` is the bend at the three joints of a finger, in degrees, toward the palm; `stub` is how far it runs back into the sleeve, short on a bent wrist."""
    d, n, t = hand_at(g, w, d, n); S = size; w = V(*w); r = np.full(len(p), 9., np.float32); near = np.linalg.norm(p-w-d*.09*S, axis=1) < .20*S; q = p[near]
    if not len(q): return r
    at = lambda u, f, m: w+(d*u+t*f+n*m)*S; h = bone(q, at(-stub, 0, 0), at(.012, 0, 0), .0290*S*fat, .0265*S*fat)
    for f0, f1, r0, r1 in ((.012, .029, .0165, .0125), (.004, .010, .0165, .0128), (-.006, -.010, .0160, .0122), (-.014, -.028, .0155, .0112)): h = join(h, bone(q, at(.012, f0, .001), at(.088, f1, 0), r0*S*fat, r1*S*fat), .014*S)
    h = join(h, bone(q, at(.020, .016, .010), at(.052, .034, .012), .0165*S*fat, .0135*S*fat), .016*S); h = join(h, bone(q, at(.018, -.020, .009), at(.060, -.024, .008), .0130*S*fat, .0110*S*fat), .016*S)     # thumb pad, heel
    for i, (f, L, rr) in enumerate(((.029, .94, .0096), (.0100, 1.04, .0100), (-.0100, .97, .0095), (-.0280, .78, .0084))):
        a = 0; c = at(.090-.004*abs(i-1.2), f, 0); pts = [c]; fan = (1.4-i)*.075*spread
        for ln, cr in zip((.044, .027, .021), curl): a += math.radians(cr+each[i]*(1 if ln < .044 else .8)); c = c+unit(d*math.cos(a)+n*math.sin(a)+t*fan*math.cos(a))*ln*L*S; pts.append(c)
        rs = np.array([1.12, 1.0, .93, .80])*rr*S*fat; fg = path(q, pts, rs)
        for j in (1, 2): fg = join(fg, ball(q, pts[j]-n*.0008*S, rs[j]*1.06), .004)
        h = join(h, fg, .0055*S)
    c = at(.026, .024, .008); pts = [c]
    for ln, v in thumb_way(d, t, n, thumb): c = c+unit(v)*ln*S; pts.append(c)
    h = join(h, path(q, pts, np.array([.0150, .0122, .0112, .0092])*S*fat), .012*S); r[near] = h; return r


def joints(g, w, d, n, curl=(25, 30, 20), spread=1.0, size=1.0, thumb=(0, 0), fat=1.0, each=(0, 0, 0, 0), stub=.05):
    """Where each finger bends, knuckle to tip, index to little finger and then the thumb: hand()'s own numbers, for the rig."""
    d, n, t = hand_at(g, w, d, n); S = size; w = V(*w); at = lambda u, f, m: w+(d*u+t*f+n*m)*S; out = []
    for i, (f, L) in enumerate(((.029, .94), (.0100, 1.04), (-.0100, .97), (-.0280, .78))):
        a = 0; c = at(.090-.004*abs(i-1.2), f, 0); pts = [c]; fan = (1.4-i)*.075*spread
        for ln, cr in zip((.044, .027, .021), curl): a += math.radians(cr+each[i]*(1 if ln < .044 else .8)); c = c+unit(d*math.cos(a)+n*math.sin(a)+t*fan*math.cos(a))*ln*L*S; pts.append(c)
        out.append(pts)
    c = at(.026, .024, .008); pts = [c]
    for ln, v in thumb_way(d, t, n, thumb): c = c+unit(v)*ln*S; pts.append(c)
    return out+[pts]


def nails(g, w, d, n, mat, curl=(25, 30, 20), spread=1.0, size=1.0, thumb=(0, 0), fat=1.0, each=(0, 0, 0, 0), stub=.05):
    d, n, t = hand_at(g, w, d, n); S = size; w = V(*w); at = lambda u, f, m: w+(d*u+t*f+n*m)*S; tips = []
    for i, (f, L, rr) in enumerate(((.029, .94, .0096), (.0100, 1.04, .0100), (-.0100, .97, .0095), (-.0280, .78, .0084))):
        a = 0; c = at(.090-.004*abs(i-1.2), f, 0); fan = (1.4-i)*.075*spread
        for ln, cr in zip((.044, .027, .021), curl): a += math.radians(cr+each[i]*(1 if ln < .044 else .8)); v = unit(d*math.cos(a)+n*math.sin(a)+t*fan*math.cos(a)); c = c+v*ln*L*S
        m = unit(n*math.cos(a)-d*math.sin(a)); tips.append((c+v*.001*S-m*rr*.60*S*fat, v, m, rr*S*fat))
    c = at(.026, .024, .008)
    for ln, v in thumb_way(d, t, n, thumb): v = unit(v); c = c+v*ln*S
    m = unit(t*-.75+n*.55-v*(v@(t*-.75+n*.55))); tips.append((c-m*.0058*S*fat, v, m, .0112*S*fat))
    for c, v, m, r in tips: x = np.cross(v, m); a = np.arange(16)*math.pi/8; M = np.stack([x, v, -m], 1); u = np.linspace(0, math.pi, 9); q = np.stack([np.outer(np.sin(u), np.cos(a))*r*.68, np.outer(np.sin(u), np.sin(a))*r*.86, np.repeat(np.cos(u)[:, None], 16, 1)*r*.34], -1).reshape(-1, 3); put("nail", q@M.T+c, [(i*16+j, (i+1)*16+j, (i+1)*16+(j+1) % 16, i*16+(j+1) % 16) for i in range(8) for j in range(16)], mat)


# What clothes must stay out of: (name, distance to the skin in metres, where it counts). leader_fit.py measures against it.
THIN = False                                                               # the second set: hair in finer, closer locks
LIVE = False                                                               # sculpting for the engine: hair is solid locks, not strands
ROOTS, GRIPS, BODIES = [], {}, []                                          # where hair grows, each hand's joints, the body: what the rig is built from
SKINS = []
HEADS = []                                                                 # the leader's head, so their picture can be cropped to it


STAND = {-1: ((-.098, -.028, .500), (-.112, .020), (-.26, -1)), 1: ((.118, -.075, .497), (.158, -.045), (.50, -1))}      # weight on one leg, the other eased out


class Body:
    """The trunk, arms and legs under the clothes: fields only. `arms[g]` is (elbow, wrist); `legs[g]` is (knee, where
    the ankle stands on the floor, which way the toes point). `rise` is how high the sole of the shoe lifts the foot.
    `skirt` is (height, radius) at the hem of whatever hangs from the hips."""
    def __init__(s, arms, wide=1.0, deep=1.0, belly=0.0, bust=0.0, hips=1.0, arm=1.0, slope=0.0, legs=None, leg=1.0, foot=1.0, rise=.024, skirt=(.50, .16)):
        s.arms = {g: (V(*a[0]), V(*a[1])) for g, a in arms.items()}; s.w, s.d, s.belly, s.bust, s.hips, s.arm, s.slope, s.leg, s.foot, s.rise, s.skirt = wide, deep, belly, bust, hips, arm, slope, leg, foot, rise, skirt
        BODIES[:] = [s]; s.legs = {g: (V(*k), V(*a, rise+.082*foot), unit((*t, 0))) for g, (k, a, t) in (legs or STAND).items()}
    def shoulder(s, g): return V(g*.172*s.w, .014, 1.400-s.slope)
    def trunk(s, p):
        q = mirror(p); w, b = s.w, s.d; d = ball(q, (0, .012, 1.290), (.158*w, .110*b, .165)); d = join(d, ball(q, (0, .006, 1.160), (.140*w, .102*b, .130)), .06); d = join(d, ball(q, (0, .000, 1.050), (.136*w, .100*b, .100)), .06); d = join(d, ball(q, (0, .010, .930), (.160*s.hips, .118*b, .120)), .06)
        d = join(d, bone(q, (.050, .022, 1.425), tuple(s.shoulder(1)), .052, .058*(.5+.5*s.arm)), .06); d = join(d, bone(q, (0, .034, 1.500), (.085*w, .030, 1.412-s.slope*.5), .056, .042), .055); d = join(d, ball(q, (.082*w, -.050*b, 1.305), (.078, .048, .055)), .05)
        if s.belly: d = join(d, ball(q, (0, -.045, 1.105), (.150*w, .115*s.belly, .150)), .07)
        if s.bust: d = join(d, ball(q, (.068, -.076*b, 1.268), (.060, .040*s.bust+.020, .058)), .045)
        return d
    def torso(s, p): return s.hang(p, *s.skirt)
    def hang(s, p, hem, r):
        """The trunk with cloth hanging from the hips to a hem, resting on the legs where they push it out."""
        z = hem+r*.6; d = join(s.trunk(p), bone(p, (0, .010, .92), (0, .010, min(z, .85)), .140*s.hips, max(.140*s.hips, r*.985)), .08); d = join(d, bone(p, (0, .010, min(z, .85)), (0, .010, min(hem, .8)), max(.140*s.hips, r*.985), r), .03); return join(d, np.minimum(s.thigh(p, -1), s.thigh(p, 1))-.012, .06)
    def hip(s, g): return V(g*.082*s.hips, .014, .900)
    def thigh(s, p, g): k = s.legs[g][0]; h = s.hip(g); return join(bone(p, h, k, .088*s.leg, .055*s.leg), ball(p, h*.6+k*.4+V(g*.006, -.016, 0), (.070*s.leg, .068*s.leg, .150)), .04)
    def shin(s, p, g): k, a, _ = s.legs[g]; d = bone(p, k, a, .051*s.leg, .0345*(.5+.5*s.leg)); return join(join(d, ball(p, k*.70+a*.30+V(0, .020, 0), (.050*s.leg, .052*s.leg, .115)), .04), ball(p, k+V(0, -.012, 0), (.046*s.leg, .046*s.leg, .056)), .03)
    def limb_leg(s, p, g): return join(s.thigh(p, g), s.shin(p, g), .03)
    def step_in(s, p, g):
        """Into a foot's own axes, in its own size: outward, toward the toes, up from the sole of the foot."""
        _, a, t = s.legs[g]; q = p-V(a[0], a[1], s.rise); return np.stack([(q[:, 0]*-t[1]+q[:, 1]*t[0])*g, q@t, q[:, 2]], 1)/s.foot
    def sole(s, p, g, over, thick=None):
        """A sole cut to the shoe's own outline, hollowed under the arch."""
        q = s.step_in(p, g); o = q.copy(); o[:, 2] = .028; t = thick or s.rise; z = p[:, 2]; return cut(meet(s.last(o)*s.foot-over, np.abs(z-t/2-.001)-t/2, .004), np.maximum(np.abs(q[:, 1]-.030)-.026, z-t*.42), .004)
    def last(s, q): d = join(ball(q, (0, -.036, .038), (.034, .042, .040)), bone(q, (0, -.015, .062), (.000, .095, .036), .035, .031), .03); d = join(d, ball(q, (.002, .102, .030), (.045, .062, .031)), .03); return join(d, ball(q, (-.010, .150, .024), (.034, .044, .024)), .03)
    def tread(s, p, g): return join(s.last(s.step_in(p, g))*s.foot, s.shin(p, g), .035)
    def shoe(s, p, g, over, top, crush=.004):
        """A shoe or a boot drawn over the foot and up to `top`, creased where the ankle bends."""
        a = s.legs[g][1]; d = s.tread(p, g)-over-creases(p, a+V(0, -.02, .02), (0, 0, 1), crush, reach=.07, f=.8); return meet(np.maximum(d, s.rise*.8-p[:, 2]), p[:, 2]-top, .006)
    def upper(s, p, g): a = s.arm; sh, el = s.shoulder(g), s.arms[g][0]; d = bone(p, sh, el, .056*a, .042*a); return join(d, ball(p, sh*.58+el*.42+V(0, -.012, 0), (.045*a, .050*a, .070)), .03)
    def fore(s, p, g): a = s.arm; el, wr = s.arms[g]; d = bone(p, el, wr, .041*a, .0275*(.5+.5*a)); return join(d, ball(p, el*.72+wr*.28, .046*a), .03)
    def limb(s, p, g): return join(s.upper(p, g), s.fore(p, g), .012)


def creases(p, at, axis, amp, n=5, reach=.09, f=1.0):
    """Cloth bunched round a joint: slanting ridges that fade away from it."""
    ax = unit(axis); q = p-V(*at); u = q@ax; r = np.linalg.norm(q, axis=1); s = np.cross(ax, (0, 1, 0)); s = unit(s) if np.linalg.norm(s) > .1 else V(1, 0, 0); a = np.arctan2(q@s, q@np.cross(ax, s)); return amp*np.exp(-(r/reach)**2)*(np.abs(np.sin(u*110*f+1.6*np.sin(a*2+.7)+.8*np.sin(a*3+u*30)))-.4)


def legging(B, p, g, r0, r1, r2, to=1.0, fold=.006):
    """A trouser leg: r0 at the hip, r1 at the knee, r2 at its hem, `to` of the way down the shin, gathered at knee and hem."""
    h, (k, a, _) = B.hip(g), B.legs[g]; e = k+(a-k)*to; ax = unit(e-k); d = join(join(bone(p, h, k, r0, r1), bone(p, k, e, r1, r2), .03), B.limb_leg(p, g)-.007, .02)
    return np.maximum(d-creases(p, k+V(0, .02, 0), ax, fold, reach=.12)-creases(p, e-ax*.05, ax, fold*.9, reach=.09, f=1.2)-creases(p, h+V(0, -.06, -.06), unit((g*.6, 0, -1)), fold*.7, reach=.13, f=.7), (p-e)@ax)


def trousers(B, p, r0, r1, r2, to=1.0, waist=1.02, fold=.006): return np.maximum(join(B.trunk(p)-.012, np.minimum(legging(B, p, -1, r0, r1, r2, to, fold), legging(B, p, 1, r0, r1, r2, to, fold)), .035), p[:, 2]-waist)


def hollow(d, p, hem, t=.010, up=.30, gap=None):
    """Cloth that hangs open at the bottom: `t` thick from the hem to `up` above it, parted where `gap` is below zero."""
    low = np.min(hem) if np.ndim(hem) else hem; out = np.maximum(np.maximum(d, np.where(p[:, 2] < low+up, -d-t, -9)), hem-p[:, 2]); return out if gap is None else cut(out, gap, .006)


def drape(p, amp, n, top, bottom, wander=1.0):
    """Hanging folds that open as they fall from z = top to z = bottom."""
    a = np.arctan2(p[:, 1]-.01, p[:, 0]); t = np.clip((top-p[:, 2])/(top-bottom), 0, 1); return amp*t*(np.sin(a*n+wander*np.sin(a*3+p[:, 2]*5))+.35*np.sin(a*n*2.3+p[:, 2]*9))
