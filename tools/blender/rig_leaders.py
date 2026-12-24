"""The seven leaders as live characters: skinned, with a face that moves, small enough for a phone (openspec change factions).

It owns docs/mockups/people/<faction>.glb. The person build_leaders.py sculpts is thinned to a triangle budget, unwrapped, its
materials baked to one set of textures, hung on a skeleton placed at the joints it was sculpted from, and given face shapes
worked out from the same measurements as the face. Nothing here is drawn twice: a changed sculpt is a re-run.
Owner, 2026-12-22: "These characters should be live in engine, rigged and animated". Motion is data/leader_moves.json.

Run: /opt/blender/blender -b --factory-startup -P tools/blender/rig_leaders.py -- <out folder> faction ...
"""
import json, math, os, struct, sys, time
import bmesh, bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import face_mesh as FM
import leader_kit as K
TWO = "--set" in sys.argv and sys.argv[sys.argv.index("--set")+1] == "2"      # which seven: build_leaders.py, or the second set
if TWO: import build_leaders_2 as L
else: import build_leaders as L
import build_leaders_3 as FIVE                                                  # five more of the first set, in a file of their own
from leader_kit import V, unit, step, bone
from leader_fit import clashes

T0 = time.time()
def say(*a): print("RIG", round(time.time()-T0), *a, flush=True)


# ---- Pieces: every object of the sculpt as plain arrays
class Piece:
    def __init__(s, name, v, f, mats, mi, col, smooth): s.name, s.v, s.f, s.mats, s.mi, s.col, s.smooth = name, v, f, mats, mi, col, smooth; s.w = s.dense = s.uv = None
    def area(s): a, b, c = (s.v[s.f[:, i]] for i in range(3)); return np.linalg.norm(np.cross(b-a, c-a), axis=1)/2


BUDGET = dict(drum=1100, clasp=700, motor=700, hipmotor=700, head=16000, bust=5000, hand=3400, glove=3400, eye=2600, fin=9e9, fan=9e9, bearing=9e9, buckle=9e9, ballots=9e9, brows=9e9, lashes=9e9)
DENSE = 4700                                                                 # triangles a square metre of cloth
FACIAL = {"beard", "stache", "goatee"}
HAIR = lambda m: "hair" in m


def kind(m):
    """What a material becomes in the engine: hair, glass, a light, or part of the baked skin."""
    if HAIR(m): return "hair"
    b = m.node_tree.nodes.get("Principled BSDF")
    if b is None or any(n.type == "BSDF_GLOSSY" for n in m.node_tree.nodes): return "glass"
    if b.inputs["Transmission Weight"].default_value > .3 or b.inputs["Alpha"].default_value < .9: return "glass"
    e = b.inputs["Emission Strength"].default_value; return "glow" if e >= 1.5 else "baked"


def take(o, dg, head):
    """One object, evaluated and thinned to its share of the budget."""
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); name = o.name.split(".")[0]; sound(me); t = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(t); me.calc_loop_triangles(); n = len(me.loop_triangles)
    if not n: return None
    hairy = o.data.materials and HAIR(o.data.materials[0]); smooth = me.polygons[0].use_smooth
    dense = None; c = me.color_attributes.get("Col")
    if c and not hairy: a = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); b = np.empty(len(me.vertices)*4, np.float32); c.data.foreach_get("color", b); dense = (a.reshape(-1, 3), b.reshape(-1, 4))
    if not hairy:
        area = sum(x.area for x in me.polygons); goal = BUDGET.get(name) or min(24000, max(300, area*DENSE*(1.6 if area < .2 else 1)))
        if name == "head" and head.k["form"]:                                     # the face is laid out by hand in loops, never thinned
            q, f = FM.lay(head); me = bpy.data.meshes.new("face"); me.from_pydata(head.out(q).tolist(), [], [tuple(x) for x in f]); me.materials.append(o.data.materials[0]); smooth = True; near = KDTree(len(dense[0])); [near.insert(x, i) for i, x in enumerate(dense[0].tolist())]; near.balance(); a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", dense[1][[near.find(v.co)[1] for v in me.vertices]].ravel())
        elif n > goal*1.1:
            if name == "head":                                                # keep the triangles where the face moves
                v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", v); q = head.loc(v.reshape(-1, 3)); ex, ey, ez = head.ex(); a = np.abs(q[:, 0]); near = lambda c, r: np.exp(-(((a-c[0])/r[0])**2+((q[:, 1]-c[1])/r[1])**2+((q[:, 2]-c[2])/r[2])**2)); w = np.clip(near((ex, -.08, ez), (.026, .03, .018))+near((.010, -.09, -.059), (.026, .03, .016))+.4*near((0, -.08, -.02), (.07, .05, .09))+.45*near((.0765*head.k["wide"], .016, -.008), (.016, .020, .030)), 0, 1); g = t.vertex_groups.new(name="keep"); [g.add([int(i)], float(1-w[i]*.92), "REPLACE") for i in np.nonzero(w > .02)[0]]; g.add([int(i) for i in np.nonzero(w <= .02)[0]], 1, "REPLACE")
            m = t.modifiers.new("d", "DECIMATE"); m.ratio = goal/n
            if name == "head": m.vertex_group = "keep"; m.vertex_group_factor = 6
            me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.calc_loop_triangles(); v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", v); f = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get("vertices", f); mi = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("material_index", mi); c = me.color_attributes.get("Col"); col = None
    if c: col = np.empty(len(me.vertices)*4, np.float32); c.data.foreach_get("color", col); col = col.reshape(-1, 4)
    p = Piece(name, v.reshape(-1, 3), f.reshape(-1, 3), list(me.materials), mi, col, smooth); p.dense = dense; p.uv = K.UVS.get(o.name) if hairy else None; outward(p); bpy.data.objects.remove(t); return p


def sound(me):
    """Faces of a small made piece all look the same way: out."""
    if len(me.polygons) < 60000: b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()


def outward(p):
    """Turn every solid part that was built inside out: its volume comes out below zero."""
    lab = patches(p.f, np.ones(len(p.v), bool), len(p.v)); a, b, c = (p.v[p.f[:, k]]-p.v.mean(0) for k in range(3)); vol = np.bincount(lab[p.f[:, 0]], (np.cross(a, b)*c).sum(1), len(p.v)+1); bad = vol[lab[p.f[:, 0]]] < 0; p.f[bad] = p.f[bad][:, ::-1]


def crumbs(p):
    """Hollowing a coat can leave a small closed island inside a sleeve. Nothing holds it, so it would hang in the air when the arm moves: drop it."""
    lab = patches(p.f, np.ones(len(p.v), bool), len(p.v)); ids, n = np.unique(lab, return_counts=True); gone = [i for i in ids[ids != ids[n.argmax()]] if np.ptp(p.v[lab == i], axis=0).max() < .24]
    if not gone: return
    out = np.isin(lab, gone); keep = ~out[p.f[:, 0]]; at = np.cumsum(~out)-1; say(p.name, "dropped", len(gone), "loose islands"); p.f, p.mi, p.v = at[p.f[keep]], p.mi[keep], p.v[~out]; p.col = p.col[~out] if p.col is not None else None


def normals(p): a, b, c = (p.v[p.f[:, k]] for k in range(3)); n = np.cross(b-a, c-a); return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def grid(P, dirs, step_):
    """Parallel rays from all round, as eyes would see the figure: (start, direction) a direction at a time."""
    v = np.concatenate([p.v for p in P]); mid = (v.min(0)+v.max(0))/2
    for d in dirs:
        x = unit(np.cross(d, V(0, 0, 1)) if abs(d[2]) < .95 else V(1, 0, 0)); y = np.cross(x, d); u, w = (v-mid)@x, (v-mid)@y; a, b = np.meshgrid(np.arange(u.min(), u.max(), step_), np.arange(w.min(), w.max(), step_)); yield mid-d*3+a.ravel()[:, None]*x+b.ravel()[:, None]*y, d


def around(n, up=-.45):
    """n directions spread over the sphere, looking inward, none from far underfoot."""
    i = np.arange(n*2)+.5; ph = np.arccos(1-i/n); th = math.pi*(1+5**.5)*i; D = -np.stack([np.cos(th)*np.sin(ph), np.sin(th)*np.sin(ph), np.cos(ph)], 1).astype(np.float32); return D[-D[:, 2] > up][:n]


def tucked(P):
    """Cloth that lies inside other cloth is cut away, but for a margin at the edge, and that margin is pressed in a little.
    So thinning the mesh can never let a gown poke through the stole on top of it, or lie in the same plane and flicker."""
    solid = [p for p in P if kind(p.mats[0]) == "baked" and p.name not in ("eye", "nail")]; trees = [(p, BVHTree.FromPolygons(p.v.tolist(), p.f.tolist()), p.v.min(0), p.v.max(0)) for p in solid if len(p.f) > 200]
    for p in solid:
        if len(p.f) < 200 or p.name in ("head", "fin", "ballots", "lining"): continue                       # a head has its own layers; fins and paper are too thin to press
        n = np.zeros_like(p.v); fn = normals(p); [np.add.at(n, p.f[:, k], fn) for k in range(3)]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); inside = np.zeros(len(p.v), bool)
        for q, t, lo, hi in trees:
            if q is p or q.name in ("head", "hand", "glove"): continue
            for i in np.nonzero(((p.v > lo) & (p.v < hi)).all(1) & ~inside)[0]:
                votes = 0
                for d in (n[i], V(.36, .48, .80), V(-.64, .60, .48)):
                    _, m, _, dist = t.ray_cast(p.v[i].tolist(), d.tolist(), 1.2); votes += dist is not None and float(np.dot(m, d)) > 0
                inside[i] = votes == 3
        if not inside.any(): continue
        p.v = np.where(inside[:, None], p.v-n*.0022, p.v).astype(np.float32); deep = inside.copy()
        for _ in range(2): out = ~deep; e = p.f[out[p.f].any(1)]; deep[e.ravel()] = False                    # two rows of margin
        keep = ~deep[p.f].all(1); p.f, p.mi = p.f[keep], p.mi[keep]; trim(p)
    return [p for p in P if len(p.f)]


def seen(pieces):
    """Drop triangles nobody can ever see: the insides of solid clothes. A triangle stays if any of 35 rays from it gets out,
    or if any of a million eyes' rays from all round land on it."""
    solid = [p for p in pieces if kind(p.mats[0]) != "glass"]; V_, F_, o = [], [], 0
    for p in solid: V_.append(p.v); F_.append(p.f+o); o += len(p.v)
    tree = BVHTree.FromPolygons(np.concatenate(V_).tolist(), np.concatenate(F_).tolist()); i = np.arange(72)+.5; ph = np.arccos(1-2*i/72); th = math.pi*(1+5**.5)*i; D = np.stack([np.cos(th)*np.sin(ph), np.sin(th)*np.sin(ph), np.cos(ph)], 1).astype(np.float32)
    hit = np.zeros(sum(map(len, F_)), bool)
    for s, d in grid(solid, around(40), .0050):
        d = d.tolist()
        for x in s.tolist():
            k = tree.ray_cast(x, d)[2]
            if k is not None: hit[k] = True
    say("looked at from all round"); at = 0
    for p in solid:
        keep = hit[at:at+len(p.f)].copy(); at += len(p.f)
        if p.name in ("eye", "fin", "teeth", "tongue"): continue                                   # an eye turns, so its back is seen too; a fin is thinner than the gap a ray needs
        n = normals(p); m = p.v[p.f].mean(1)+n*.0012
        if p.name == "head" and K.HEADS[0].k["form"]: H = K.HEADS[0]; keep |= ((lambda c: (c[:, 1] < -.030) & (c[:, 2] > -.120) & (c[:, 2] < .070))(H.loc(p.v[p.f].mean(1)))); keep |= FM.pocket(H, K.mirror(H.own(H.loc(p.v)))).astype(int)[p.f].max(1) > 0      # the inside of a mouth is seen when it opens, and no triangle leaves the front of a face: rays miss the ones down in its folds, and each would leave a gap by the lips and nose
        for j in np.nonzero(~keep)[0]:
            up = D@n[j]
            for d in [n[j], *D[np.argsort(-up)[:34]]]:
                if tree.ray_cast(m[j].tolist(), d.tolist(), .55)[0] is None: keep[j] = True; break
        if p.name in FACIAL and keep.any():                                              # the rays are not the same from both sides, so whiskers that mirror each other are kept or dropped as a pair
            c = K.HEADS[0].loc(p.v[p.f].mean(1)); kept = np.nonzero(keep)[0]; near = KDTree(len(kept)); [near.insert(c[j].tolist(), int(j)) for j in kept]; near.balance()
            for j in np.nonzero(~keep)[0]: keep[j] = near.find((-c[j, 0], c[j, 1], c[j, 2]))[2] < .0012
        # Triangles beside a seen one stay too, so no edge opens when a joint bends: more of them where skin meets cloth.
        for _ in range(4 if p.name == "bust" else 1): v = np.zeros(len(p.v), bool); v[p.f[keep].ravel()] = True; keep |= v[p.f].any(1)
        p.f, p.mi = p.f[keep], p.mi[keep]; trim(p)
    return [p for p in pieces if len(p.f)]


def faults(P):
    """What an eye would call broken, in square centimetres: `holes`, where a look from outside lands on the back of a surface,
    and `flicker`, where two pieces lie in one plane (within 0.3 mm)."""
    solid = [p for p in P if kind(p.mats[0]) != "glass"]; F_, o, who = [], 0, []
    for i, p in enumerate(solid): F_.append(p.f+o); o += len(p.v); who += [i]*len(p.f)
    n = np.concatenate([normals(p) for p in solid]); tree = BVHTree.FromPolygons(np.concatenate([p.v for p in solid]).tolist(), np.concatenate(F_).tolist()); holes, flicker, s_ = {}, {}, .008
    for s, d in grid(solid, around(14), s_):
        dl = d.tolist()
        for x in s.tolist():
            at, _, k, _ = tree.ray_cast(x, dl)
            if k is None or kind(solid[who[k]].mats[0]) == "hair": continue
            if n[k]@d > .12: a = holes.setdefault(solid[who[k]].name, [0, None]); a[0] += 1; a[1] = [round(y, 3) for y in at]
            else:
                _, _, j, _ = tree.ray_cast((np.asarray(at)+d*.00002).tolist(), dl, .0003/max(.15, -float(n[k]@d)))
                if j is not None and who[j] != who[k] and n[j]@n[k] > .97: a = flicker.setdefault("/".join(sorted((solid[who[k]].name, solid[who[j]].name))), [0, None]); a[0] += 1; a[1] = [round(y, 3) for y in at]
    k = s_*s_*1e4/14; out = lambda b: {a: [round(c*k, 2), at] for a, (c, at) in sorted(b.items(), key=lambda x: -x[1][0]) if c*k > .15}; return dict(holes=out(holes), flicker=out(flicker))


def lopsided(P, H):
    """How much more of a beard or a mustache grows on one side of the face than the other: 0 is even, 1 is all on one side."""
    out = {}
    for n in FACIAL:
        g = [p for p in P if p.name == n]
        if g: x = np.concatenate([H.loc(p.v[p.f].mean(1))[:, 0] for p in g]); a = np.concatenate([p.area() for p in g]); out[n] = round(float(abs((a*np.sign(x)).sum())/a.sum()), 3)
    return out


def trim(p):
    u, inv = np.unique(p.f.ravel(), return_inverse=True); p.v = p.v[u]; p.f = inv.reshape(-1, 3).astype(np.int32); p.col = p.col[u] if p.col is not None else None; p.w = p.w[u] if p.w is not None else None; p.uv = p.uv[u] if p.uv is not None else None


# ---- Skeleton
class Rig:
    """Bones at the sculpt's own joints. `at[name]` is (head, tail), `up[name]` its parent."""
    def __init__(s, B, H, G):
        s.at, s.up = {}, {}; add = s.add; sk = H.at+V(0, .02, -.055)
        add("root", None, (0, 0, 0), (0, 0, .2)); add("hips", "root", (0, .012, .93), (0, .012, 1.05)); add("spine", "hips", (0, .012, 1.05), (0, .012, 1.22)); add("chest", "spine", (0, .012, 1.22), (0, .020, 1.42)); add("neck", "chest", (0, .026, 1.44), sk); add("head", "neck", sk, H.out(np.array([[0, .01, .13]], np.float32))[0]); add("skirt", "hips", (0, .012, .86), (0, .012, .30))
        ex, ey, ez = H.ex()
        for g, side in ((-1, "R"), (1, "L")):
            e = H.out(H.eye_at(g)[None])[0]; add("eye"+side, "head", e, e+H.R@V(0, -.03, 0)); el, wr = B.arms[g]; sh = B.shoulder(g); add("collar"+side, "chest", (g*.03, .01, 1.40), sh); add("arm"+side, "collar"+side, sh, el); add("fore"+side, "arm"+side, el, wr); _, J = G[g]; add("hand"+side, "fore"+side, wr, (np.asarray(J[1][0])+np.asarray(J[2][0]))/2)
            for f, pts in zip(("index", "middle", "ring", "little", "thumb"), J): [add(f+str(k)+side, "hand"+side if not k else f+str(k-1)+side, pts[k], pts[k+1]) for k in range(3)]
            k, a, t = B.legs[g]; add("thigh"+side, "hips", B.hip(g), k); add("shin"+side, "thigh"+side, k, a); add("foot"+side, "shin"+side, a, V(a[0], a[1], .03)+t*.12)
        s.names = list(s.at); s.i = {n: i for i, n in enumerate(s.names)}
    def add(s, n, up, a, b): s.at[n] = (V(*a), V(*b)); s.up[n] = up
    def one(s, n, count): w = np.zeros((count, len(s.names)), np.float32); w[:, s.i[n]] = 1; return w
    def chain(s, p, names, soft):
        """Weights along a run of bones: nearest wins, and shares near a joint."""
        d = np.stack([seg(p, *s.at[n]) for n in names], 1); e = np.exp(-(d-d.min(1, keepdims=True))/soft); w = np.zeros((len(p), len(s.names)), np.float32); w[:, [s.i[n] for n in names]] = e/e.sum(1, keepdims=True); return w


def seg(p, a, b): d = b-a; t = np.clip((p-a)@d/max(1e-9, d@d), 0, 1); return np.linalg.norm(p-a-t[:, None]*d, axis=1)


def trunk(R, p, cloth):
    """Up the spine by height; cloth below the hips lags with the hem, trousers go with the legs."""
    z = p[:, 2]; k = [("hips", .99), ("spine", 1.13), ("chest", 1.30), ("neck", 1.475), ("head", 1.60)]; w = np.zeros((len(p), len(R.names)), np.float32); H = [h for _, h in k]
    for i, (n, h) in enumerate(k): lo = H[i-1] if i else -9; hi = H[i+1] if i+1 < len(k) else 9; w[:, R.i[n]] = np.clip(np.where(z < h, (z-lo)/(h-lo) if i else 1, (hi-z)/(hi-h) if i+1 < len(k) else 1), 0, 1)
    if cloth: s = step(.92, .45, z)[:, None]; w = w*(1-s)+R.one("skirt", len(p))*s
    return w


def patches(f, on, n):
    """Connected patches of a mesh among the points marked `on`: a label each."""
    lab = np.where(on, np.arange(n), n); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = e[on[e].all(1)]
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m)
        if (new == lab).all(): return lab
        lab = new


def soften(w, f, n, times):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); deg = np.bincount(e[:, 0], minlength=n)[:, None].clip(1)
    for _ in range(times): s = np.zeros_like(w); np.add.at(s, e[:, 0], w[e[:, 1]]); w = .5*w+.5*s/deg
    return w


BASE = {"bust", "gown", "shift", "shirt", "coat", "outer", "vest", "arm", "shoulder", "layer", "under", "slacks", "hose", "trews", "wade", "suit", "boot", "sole", "calf", "wraps", "hand", "glove", "head", "slicker"}
LEGS = {"slacks", "hose", "trews", "wade", "suit", "boot", "sole", "calf", "wraps", "rolled", "kneeplate"}
FOREARM = {"cuff", "cufflight", "stripe", "roll", "rolllight", "plate"}          # hard rings: they ride on the forearm whole
WORN = {"seal", "nail", "ballots", "collar", "float", "floatlight", "root", "sprig", "fin", "rib", "tier", "yoke", "lining", "cinch", "shirt", "shift", "outer", "clasp", "hose", "breath", "screen", "readout", "bandolier", "motor", "motorlight", "piston"}        # near the head, but not on it
SITS = {"floatlight": "float"}                                                   # a lamp moves exactly as the thing it is set on
LOOSE = {"thought": "chest", "orbit": "chest", **{n: "chest" for n in ("pack", "fan", "fanspar", "fantip", "fanhub", "fanhublight")}, **{n: "collarL" for n in ("pauldron", "six", "platebolt")}}
STIFF = {"disc", "vote", "bolt", "buckle", "button", "clasp", "eye2", "bar", "token", "tool", "ring", "sample", "cap2", "heart", "spark", "vial", "garden", "stopper", "bind", "screen", "readout", "motor", "hipmotor", "drum", "ballast", "core", "corecap"}


def hang(id, P, R, B, H, G):
    """Give every piece its weights: the big clothes and the body by the sculpt, all else by what it lies on."""
    jaw = H.loc; far = lambda p, g: B.limb(p, g); bases = []
    for p in P:
        n, v = p.name, p.v; q = H.loc(v); mid = v.mean(0); hq = H.loc(mid[None])[0]
        if n == "head": s = step(-.115, -.185, q[:, 2])[:, None]; c = step(-.17, -.215, q[:, 2])[:, None]; p.w = R.one("head", len(v))*(1-s)+(R.one("neck", len(v))*(1-c)+R.one("chest", len(v))*c)*s
        elif n == "eye" and abs(hq[1]) < .2: p.w = R.one("eyeR" if hq[0] < 0 else "eyeL", len(v))
        elif n in LOOSE: p.w = R.one(LOOSE[n], len(v))
        elif any(n in names for names in L.IN_HAND[id].values()): g = next(g for g, names in L.IN_HAND[id].items() if n in names); p.w = R.one("hand"+"RL"[g > 0], len(v))
        elif n in ("hand", "glove"):
            g = -1 if np.linalg.norm(mid-B.arms[-1][1]) < np.linalg.norm(mid-B.arms[1][1]) else 1; s = "RL"[g > 0]; names = ["fore"+s, "hand"+s]+[f+str(k)+s for f in ("index", "middle", "ring", "little", "thumb") for k in range(3)]; p.w = soften(R.chain(v, names, .0035), p.f, len(v), 2)
            wr = B.arms[g][1]; ax = unit(wr-B.arms[g][0]); u = (v-wr)@ax; s_ = step(.015, -.05, u)[:, None]*(np.linalg.norm(v-wr, axis=1) < .30)[:, None]; bend = p.w.copy(); p.w = bend*(1-s_)+R.one("fore"+s, len(v))*s_
        elif n in LEGS and n in BASE:
            d = [np.minimum(seg(v, *R.at["thigh"+s]), seg(v, *R.at["shin"+s])) for s in "RL"]; side = d[0] < d[1]; w = np.where(side[:, None], R.chain(v, ["thighR", "shinR", "footR"], .012), R.chain(v, ["thighL", "shinL", "footL"], .012)); top = step(.80, .93, v[:, 2])[:, None]; p.w = soften(w*(1-top)+R.one("hips", len(v))*top, p.f, len(v), 8)
        elif n in FOREARM: g = min((-1, 1), key=lambda g: np.linalg.norm(mid-(B.arms[g][0]+B.arms[g][1])/2)); p.w = R.one("fore"+"RL"[g > 0], len(v))
        elif n in ("arm", "shoulder", "under"): s = "RL"[mid[0] > 0]; p.w = soften(np.where((v[:, 0] > 0)[:, None], R.chain(v, ["collarL", "armL", "foreL"], .010), R.chain(v, ["collarR", "armR", "foreR"], .010)), p.f, len(v), 5)
        elif n in BASE:
            w = trunk(R, v, True); t = B.torso(v)
            for g in (-1, 1):                                                   # a sleeve is the patch near an arm that reaches its shoulder, and any end of it a cuff cut off
                s = "RL"[g > 0]; sh, (el, wr) = B.shoulder(g), B.arms[g]; r = np.linalg.norm(v-sh, axis=1); d = B.limb(v, g); on = (d < t-.004) & (g*v[:, 0] > .10); lab = patches(p.f, on, len(v)); near = on & (r < .15); good = on & np.isin(lab, np.unique(lab[near])); axis = seg(v, el, wr); good |= np.isin(lab, [i for i in np.unique(lab[on & ~good]) if axis[lab == i].mean() < .085]); w[good] = R.chain(v[good], ["collar"+s, "arm"+s, "fore"+s], .012)
            p.w = soften(w, p.f, len(v), 14)
        elif hq[2] > -.150 and np.linalg.norm(hq) < .34 and not n.startswith("neck") and n not in WORN or HAIR(p.mats[0]) and n not in ("braid", "braid2"): p.w = R.one("head", len(v))
        if p.w is not None and n in BASE and n != "head": bases.append(p)
    pts = np.concatenate([p.v for p in bases]); W = np.concatenate([p.w for p in bases]); tree = KDTree(len(pts)); [tree.insert(x, i) for i, x in enumerate(pts.tolist())]; tree.balance()
    def lie(v): out = np.empty((len(v), W.shape[1]), np.float32); [out.__setitem__(j, W[[h[1] for h in tree.find_n(x, 3)]].mean(0)) for j, x in enumerate(v.tolist())]; return out
    for p in P:
        if p.w is not None: continue
        size = np.ptp(p.v, axis=0).max(); p.w = np.repeat(lie(p.v.mean(0)[None]), len(p.v), 0) if p.name in STIFF and size < .3 else lie(p.v)
        if p.name in ("braid", "braid2"): z = step(-.02, -.10, H.loc(p.v)[:, 2])[:, None]; p.w = R.one("head", len(p.v))*(1-z)+p.w*z
    for p in P:
        if p.name == "float": p.w = soften(p.w, p.f, len(p.v), 40)                   # one thick ring: it bends as a whole, never point by point
    for p in P:
        if p.name in SITS: on = [o for o in P if o.name == SITS[p.name]]; v = np.concatenate([o.v for o in on]); w = np.concatenate([o.w for o in on]); p.w = np.repeat(w[np.argsort(np.linalg.norm(v-p.v.mean(0), axis=1))[:6]].mean(0)[None], len(p.v), 0)
    for p in P: k = np.argsort(-p.w, 1)[:, 4:]; np.put_along_axis(p.w, k, 0, 1); p.w[p.w < .004] = 0; p.w /= p.w.sum(1, keepdims=True)


# ---- The face: each shape is how far a point of the head moves
def bite(H):
    """How far the upper teeth move with a shape. They wait behind the upper lip, and come down and forward with the word or the smile, so they show under it."""
    full = H.k["lips"]*H.k["upper"]; out = lambda *a: np.asarray(H.R)@np.array(a)*H.size; return dict(open=out(0, -.0010-.0030*full, -.0060-.0030*full), grin=out(0, .0004, -.0012-.0012*full))


def shapes(H):
    k = H.k; ex, ey, ez = H.ex(); er = H.ball(); I = lambda q: (np.sign(q[:, 0]), np.abs(q[:, 0]))
    def blink(q):
        """The upper lid turns down over the ball about the eye's own middle; the fold above it follows less."""
        s, a = I(q); hi, lo, u = H.lids(np.clip(a, ex-er*(H.slit()-.01), ex+er*(H.slit()-.01))); u = (a-ex)/(er*H.slit()); w = step(1.20, .92, np.abs(u))*step(-.0016, .0004, q[:, 2]-hi)*step(er*.85, .0012, q[:, 2]-hi)*(q[:, 1] < ey+.004)*(q[:, 1] > ey-.040)
        y, z = q[:, 1]-ey, q[:, 2]-ez; r = np.hypot(y, z); turn = np.arcsin(np.clip((hi-ez)/er, -.95, .95))-np.arcsin(np.clip((lo-ez)/er, -.95, .95)); an = np.arctan2(z, -y)-w*(turn+.05); out = np.zeros_like(q); on = (w > 0) & (r > 1e-4); rr = r+w*.0008; out[on, 1] = (-rr*np.cos(an)-y)[on]; out[on, 2] = (rr*np.sin(an)-z)[on]; return out
    def mouth(q):
        a = np.abs(q[:, 0]); m = q.copy(); m[:, 0] = a; cx, cz, line, v, _, hu, hl, on = H.mouth(m); return a, cx, v, on
    def open_(q):
        """The jaw turns about the ears. Between the lips the skin draws back into the dark of the mouth."""
        a, cx, v, on = mouth(q); v = FM.part(H, q, v); front = step(.02, -.03, q[:, 1]); t = np.clip(a/cx, 0, 1); inside = on > .2; apart = k["form"] > 0; lip = (step(.00001, -.00001, v) if apart else step(.0006, -.0022, v))*(1-t**3)+step(-.004, -.03, v)*t**3; past = step(.0, -.016, q[:, 2]+.059); lip = past+(lip-past)*on if apart else np.where(inside, lip, past); w = lip*front*step(-.150, -.115, q[:, 2]); an = .20*w; y, z = q[:, 1]-.004, q[:, 2]+.018; out = np.zeros_like(q); out[:, 1] = y*np.cos(an)-z*-np.sin(an)-y; out[:, 2] = z*np.cos(an)+y*np.sin(an)-z; out[:, 1] += np.where(inside & (not apart), .013*np.exp(-((v+.0004)/.0016)**2)*(1-t**4), 0); out[:, 2] += np.where(inside, .0016*np.exp(-((v-.004)/.004)**2)*(1-t*t), 0); return out
    def corner(q):
        """What every shape of the mouth needs: side, distance out, corner, height off the line, how much a point goes with the corner, and the front of the face."""
        s, _ = I(q); a, cx, v, on = mouth(q); f = step(-.026, -.050, q[:, 1]); e = a-cx; along = np.where(e < 0, np.clip(a/cx, 0, 1)**1.7, np.exp(-(np.maximum(e, 0)/.0175)**2)); return s, a, cx, v, along, f
    half = lambda q, left: step(-.007, .007, q[:, 0]*(1 if left else -1))                  # their left is +x
    def smile(q, left):
        """One corner follows the curve of the teeth: out and back more than up, and its half of both lips goes with it, longer and thinner. The
        cheek is pushed up and out over the fold beside the mouth. A corner that only goes up makes a clown's mouth (owner: "realistic smiles, not manic ones")."""
        s, a, cx, v, along, f = corner(q); z = q[:, 2]; f = f*k["beam"][1 if left else 0]*half(q, left); w = along*np.exp(-(v/np.where(v > 0, .021, .0150))**2)*f
        lip = np.exp(-(v/.0085)**2)*step(cx+.004, cx*.72, a)*f; c = np.exp(-(((a-.0415)/.0175)**2+((z+.034)/.0150)**2))*f
        t = np.clip(((a-.0180)*.0230-(z+.0390)*.0200)/(.0230**2+.0200**2), 0, 1); fold = np.exp(-((np.hypot(a-.0180-.0230*t, z+.0390+.0200*t))/.0042)**2)*np.sin(math.pi*np.clip(t*.86+.07, 0, 1))*f; wing = np.exp(-(((a-.0150)/.0055)**2+((z+.0400)/.0075)**2))*f
        out = np.zeros_like(q); out[:, 0] = s*(.0066*w+.0010*c+.0008*wing); out[:, 2] = .0050*w+.0032*c-.18*v*lip+.0005*lip; out[:, 1] = .0056*w-.0026*c+.0012*fold+.0012*lip; return out
    def grin(q):
        """The lips part along a smile: the upper draws up and thins, the lower drops, and both meet at the corners. The jaw stays where it is."""
        s, a, cx, v, along, f = corner(q); v = FM.part(H, q, v); h = np.clip(1-np.clip(a/cx/.98, 0, 1)**2.1, 0, 1); up = v > 0; d = np.exp(-(v/np.where(up, .0120, .0170))**2); out = np.zeros_like(q)
        out[:, 2] = np.where(up, .0027*h*d-.20*np.clip(v, 0, .006)*h, -.0040*h*d); out[:, 1] = np.where(up, .0007, .0010)*h*d*f; out[:, 2] *= step(-.020, -.040, q[:, 1]); return out
    def press(q):
        """Lips shut tight: both roll in, the line goes hard and the corners tuck."""
        s, a, cx, v, along, f = corner(q); lip = np.exp(-(v/.0090)**2)*step(cx+.006, cx*.80, a)*f; tuck = np.exp(-(((a-cx-.002)/.0050)**2+(v/.0070)**2))*f; chin = np.exp(-((a/.0170)**2+((q[:, 2]+.0800)/.0085)**2))*f
        out = np.zeros_like(q); out[:, 2] = -.58*v*lip+.0009*chin; out[:, 1] = .0019*lip+.0014*tuck-.0008*chin; out[:, 0] = s*.0008*tuck; return out
    def frown(q):
        """The corners go down, past whatever smile the face was born with, and the lower lip is pushed up under the upper."""
        s, a, cx, v, _, f = corner(q); e = a-cx; along = np.where(e < 0, np.clip(a/cx, 0, 1)**2.0, np.exp(-(np.maximum(e, 0)/.0150)**2)); w = along*np.exp(-(v/np.where(v > 0, .0150, .0190))**2)*f*(1+.55*max(0, k["smile"])); chin = np.exp(-((a/.0170)**2+((q[:, 2]+.0800)/.0085)**2))*f
        out = np.zeros_like(q); out[:, 2] = -.0060*w+.0011*chin+.0006*np.exp(-(v/.007)**2)*np.clip(1-a/cx, 0, 1)*f; out[:, 0] = -s*.0012*w; out[:, 1] = -.0013*chin; return out
    def sneer(q):
        """The nose wrinkles and bunches the upper lip beside it, more on their right: scorn, or a bad smell. The lips stay shut: a lip drawn off the teeth on one side tore the line."""
        s, a, cx, v, _, f = corner(q); v = FM.part(H, q, v); z = q[:, 2]; g = f*np.where(q[:, 0] < 0, 1, .45+.55*step(.012, 0, a)); wing = np.exp(-(((a-.0150)/.0080)**2+((z+.0380)/.0100)**2))*g; lift = np.exp(-(((a-.0150)/.0100)**2))*np.exp(-(v/.0150)**2)*(1-np.exp(-(v/.0045)**2))*(v > 0)*g; curl = np.exp(-(((a-cx)/.0110)**2+(v/.0110)**2))*g; root = np.exp(-(((a-.0085)/.0070)**2+((z+.0100)/.0095)**2))*(q[:, 1] < -.04)
        out = np.zeros_like(q); out[:, 2] = .0034*wing+.0046*lift+.0024*curl+.0018*root; out[:, 1] = -.0008*wing-.0010*lift+.0009*np.sin(z*1500)*root; out[:, 0] = s*.0008*wing; return out
    def squint(q):
        """What the eyes do in a smile that is meant, and the mouth cannot do for them: the cheek rises, the lower lid turns up over the ball
        and straightens, and the skin past the corner gathers. The upper lid and the brow stay at rest."""
        s, a = I(q); hi, lo, u = H.lids(np.clip(a, ex-er*(H.slit()-.01), ex+er*(H.slit()-.01))); d = q[:, 2]-lo; f = (q[:, 1] < -.035); arch = np.clip(1-((a-ex)/(er*H.slit()))**2, 0, 1)**.72
        w = arch*np.where(d < 0, np.exp(-(d/.0085)**2), step(.0024, .0007, d))*f*(q[:, 1] < ey+.004); y, z = q[:, 1]-ey, q[:, 2]-ez; r = np.maximum(np.hypot(y, z), 1e-4); an = np.arctan2(z, -y)+w*.0038/er; rr = r+w*.0004; out = np.zeros_like(q); on = w > 1e-3; out[on, 1] = (-rr*np.cos(an)-y)[on]; out[on, 2] = (rr*np.sin(an)-z)[on]
        c = np.exp(-(((a-.0420)/.0185)**2+((q[:, 2]+.0270)/.0120)**2))*step(-.026, -.045, q[:, 1]); out[:, 2] += .0033*c; out[:, 1] -= .0026*c
        x, z = a-(ex+er*1.02), q[:, 2]-ez; far = np.hypot(x, z); crow = step(.0010, .0060, x)*np.exp(-((far-.0095)/.0060)**2)*np.exp(-(z/.0095)**2)*step(-.010, -.030, q[:, 1]); out[:, 1] += .0007*(.25+min(1, k["age"]))*np.cos(np.arctan2(z, np.maximum(x, 1e-4))*7.5)*crow; out[:, 0] -= s*.0010*crow; return out
    def wide(q):
        """The upper lid draws up off the iris: surprise, or a hard stare."""
        s, a = I(q); hi, lo, u = H.lids(np.clip(a, ex-er*(H.slit()-.01), ex+er*(H.slit()-.01))); u = (a-ex)/(er*H.slit()); w = np.clip(1-u*u, 0, 1)**.6*step(-.0050, -.0030, q[:, 2]-hi)*step(er*1.05, er*.30, q[:, 2]-hi)*(q[:, 1] < ey+.004)*(q[:, 1] > ey-.040)
        y, z = q[:, 1]-ey, q[:, 2]-ez; r = np.hypot(y, z); an = np.arctan2(z, -y)+w*.15; out = np.zeros_like(q); on = (w > 0) & (r > 1e-4); out[on, 1] = (-r*np.cos(an)-y)[on]; out[on, 2] = (r*np.sin(an)-z)[on]; return out
    def knit(q):
        """The brows come down and together."""
        s, a = I(q); b = np.exp(-(((a-.0150)/.0165)**2+((q[:, 2]-.026)/.0135)**2))*(q[:, 1] < -.03); out = np.zeros_like(q); out[:, 2] = -.0078*b; out[:, 0] = -s*.0034*b*np.clip(a/.012, 0, 1)**1.5; out[:, 1] = -.0009*b; return out
    def worry(q):
        """The inner ends of the brows go up and the outer ends down: sorrow, or a plea."""
        s, a = I(q); z = q[:, 2]; g = (q[:, 1] < -.03); b = np.exp(-(((a-.0120)/.0140)**2+((z-.029)/.0150)**2))*g; o = np.exp(-(((a-.0460)/.0130)**2+((z-.026)/.0120)**2))*g; out = np.zeros_like(q); out[:, 2] = .0074*b-.0022*o; out[:, 0] = -s*.0016*b*np.clip(a/.012, 0, 1)**1.5; return out
    def brow(q, left): s, a = I(q); b = np.exp(-(((a-.034)/.026)**2+((q[:, 2]-.028)/.014)**2))*(q[:, 1] < -.03)*half(q, left); out = np.zeros_like(q); out[:, 2] = .0066*b; return out
    def round_(q): a, cx, v, on = mouth(q); f = np.exp(-((a/.030)**2+((q[:, 2]+.059)/.016)**2))*(q[:, 1] < -.045); out = np.zeros_like(q); out[:, 0] = -q[:, 0]*.34*f; out[:, 1] = -.0045*f; return out
    F = dict(blink=blink, open=open_, round=round_, smileL=lambda q: smile(q, True), smileR=lambda q: smile(q, False), grin=grin, press=press, frown=frown, sneer=sneer, squint=squint, wide=wide, knit=knit, worry=worry, browL=lambda q: brow(q, True), browR=lambda q: brow(q, False))
    def world(fn):
        def run(P): q = H.loc(P); o = H.own(q.copy()); return (fn(o)*V(k["wide"], 1, 1))*H.size@H.R.T
        return run
    return {n: world(f) for n, f in F.items()}


# ---- Baking
def paint(o, P, mats, size, shot, img):
    """The sculpt's painted patterns live on its dense points. Look every texel up there, so thinning the mesh blurs nothing."""
    pid = np.concatenate([np.full(len(p.v), i+1, np.float32) for i, p in enumerate(P)]); a = o.data.attributes.new("pid", "FLOAT", "POINT"); a.data.foreach_set("value", pid)
    def say_(kind_, out_):
        for m in mats: t = m.node_tree; n = t.nodes.new(kind_); (setattr(n, "attribute_name", "pid") if kind_ == "ShaderNodeAttribute" else None); e = t.nodes.get("say") or t.nodes.new("ShaderNodeEmission"); e.name = "say"; t.links.new(n.outputs[out_], e.inputs[0]); t.links.new(e.outputs[0], t.nodes["Material Output"].inputs[0])
    edge = bpy.context.scene.render.bake; was, edge.margin = edge.margin, 0; say_("ShaderNodeNewGeometry", "Position"); at = shot("at", "EMIT", 1, size, True, True)[..., :3].reshape(-1, 3); say_("ShaderNodeAttribute", "Fac"); who = shot("who", "EMIT", 1, size, True, True)[..., 0].ravel(); edge.margin = was; full = np.ones((size*size, 4), np.float32); who = np.where(np.abs(who-np.round(who)) < .02, np.round(who), 0).astype(int)
    for i, p in enumerate(P):
        if p.dense is None: continue
        v, c = p.dense; k = np.nonzero(who == i+1)[0]
        if not len(k): continue
        if len(v) > 60000: m = np.zeros(len(v), bool); lo, hi = p.v.min(0)-.01, p.v.max(0)+.01; m = ((v > lo) & (v < hi)).all(1); v, c = v[m], c[m]
        t = KDTree(len(v)); [t.insert(x, j) for j, x in enumerate(v.tolist())]; t.balance(); q = at[k].tolist(); near = np.array([[(h[1], h[2]) for h in t.find_n(x, 3)] for x in q]) if len(v) >= 3 else None
        if near is None: continue
        w = 1/(near[..., 1]+1e-5)**2; full[k] = (c[near[..., 0].astype(int)]*w[..., None]).sum(1)/w.sum(1)[:, None]
    full = flood(full.reshape(size, size, 4), who.reshape(size, size) > 0)      # no margin on the lookup: halfway between two patches is some third place, and its paint ran along the seams
    im = bpy.data.images.new("paint", size, size, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(full.ravel()); o.data.attributes.remove(o.data.attributes["pid"])
    for m in mats:
        t = m.node_tree
        for n in [n for n in t.nodes if n.type == "VERTEX_COLOR" or n.type == "ATTRIBUTE" and n.attribute_name == "Col"]: x = t.nodes.new("ShaderNodeTexImage"); x.image = im; x.interpolation = "Linear"; [t.links.new(x.outputs[0], l.to_socket) for l in list(n.outputs["Color"].links)]


def lend(o, size):
    """A needle of a triangle, too thin in the picture to own a texel, wears the strip of its neighbor along their longest edge.
    Left alone it shows whatever color lies beside it: a black or white sliver on plain cloth."""
    me = o.data; n = len(me.polygons); f = np.empty(n*3, np.int32); me.loops.foreach_get("vertex_index", f); f = f.reshape(-1, 3); uv = np.empty(n*6, np.float32); lay = me.uv_layers.active.data; lay.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2)
    e = uv[:, [1, 2, 0]]-uv; long = np.linalg.norm(e, axis=2).max(1); a = np.abs(e[:, 0, 0]*e[:, 1, 1]-e[:, 0, 1]*e[:, 1, 0]); thin = a/np.maximum(long, 1e-9)*size < 1.6
    edge = {(int(f[t, k]), int(f[t, (k+1) % 3])): (t, k) for t in range(n) for k in range(3)}; done = 0; lab = np.arange(n)
    link = np.array([(t, u) for (x, y), (t, k) in edge.items() if (h := edge.get((y, x))) and (u := h[0]) > t and abs(uv[t, k]-uv[u, (h[1]+1) % 3]).max() < 1e-6 and abs(uv[t, (k+1) % 3]-uv[u, h[1]]).max() < 1e-6])
    while True:                                                                # the islands of the unwrap: only a scrap of a few triangles can miss its texels
        new = lab.copy(); m = np.minimum(lab[link[:, 0]], lab[link[:, 1]]); np.minimum.at(new, link[:, 0], m); np.minimum.at(new, link[:, 1], m)
        if (new == lab).all(): break
        lab = new
    thin &= np.bincount(lab, minlength=n)[lab] <= 4
    for _ in range(4):
        fixed = []
        for t in np.nonzero(thin)[0]:
            q = o.data.vertices; c = [np.array(q[int(i)].co) for i in f[t]]; L = [np.linalg.norm(c[(k+1) % 3]-c[k]) for k in range(3)]
            for k in np.argsort(L)[::-1]:
                k = int(k); a_, b_ = int(f[t, k]), int(f[t, (k+1) % 3]); hit = edge.get((b_, a_))
                if hit is None or thin[hit[0]] or me.polygons[hit[0]].material_index != me.polygons[int(t)].material_index: continue
                u, j = hit; ub, ua, far = uv[u, j], uv[u, (j+1) % 3], uv[u, (j+2) % 3]; x = c[(k+2) % 3]; s = float(np.clip((x-c[k])@(c[(k+1) % 3]-c[k])/max(1e-12, L[k]**2), 0, 1)); on = ua+(ub-ua)*s
                fixed.append((t, k, ua.copy(), ub.copy(), on+(far-on)*.12)); break
        if not fixed: break
        for t, k, a_, b_, c_ in fixed: uv[t, k], uv[t, (k+1) % 3], uv[t, (k+2) % 3] = a_, b_, c_; thin[t] = False; done += 1
    lay.foreach_set("uv", uv.ravel()); say(o.name, "slivers lent a neighbor's paint:", done, "left:", int(thin.sum()))


def stacked(o, N=1024):
    """The triangles whose place in the unwrap another triangle holds already."""
    bpy.ops.object.mode_set(mode="OBJECT"); me = o.data; me.calc_loop_triangles(); L_ = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get("loops", L_); P_ = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("polygon_index", P_)
    uv = np.empty(len(me.loops)*2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); t = uv.reshape(-1, 2)[L_.reshape(-1, 3)]*N; own = np.full((N, N), -1, np.int32); bad = {}
    for i, (a, b, c) in enumerate(t):
        d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d) < 1e-6: continue
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int); X = np.arange(max(0, x0), min(N, x1+1)); Y = np.arange(max(0, y0), min(N, y1+1))[:, None]
        u = ((X+.5-a[0])*(c[1]-a[1])-(Y+.5-a[1])*(c[0]-a[0]))/d; v = ((b[0]-a[0])*(Y+.5-a[1])-(b[1]-a[1])*(X+.5-a[0]))/d; m = (u > .02) & (v > .02) & (u+v < .98)
        if not m.any(): continue
        w = own[Y[0, 0]:Y[-1, 0]+1, X[0]:X[-1]+1]; hit = m & (w >= 0)
        if hit.any(): bad[P_[i]] = int(hit.sum())
        w[m & (w < 0)] = i
    return np.array(sorted(bad), int), sum(bad.values())


def unfold(o, tag):
    """A thin or deep form (an ear) folds over itself in the unwrap, and two places then share one paint. Such faces get islands of their own."""
    for k in range(3):
        bad, n = stacked(o); say(tag, "faces sharing paint:", len(bad), "texels:", n)
        if len(bad): on = np.zeros(len(o.data.polygons), bool); on[bad] = True; o.data.polygons.foreach_set("select", on)
        bpy.ops.object.mode_set(mode="EDIT")
        if not len(bad): return
        bpy.ops.mesh.select_mode(type="FACE"); bpy.ops.uv.smart_project(angle_limit=.7, island_margin=.0016, area_weight=.4, scale_to_bounds=False); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.0016)


def flood(a, on):
    """Fill what a bake left empty between its patches with the color beside it: a texture seen small averages in its gaps, and a black one shows as a scratch along every seam."""
    if a.shape[0] < 2: return a
    w = on.astype(np.float32)[..., None]; h = a.shape[0]//2; box = lambda x: x.reshape(h, 2, h, 2, -1).sum((1, 3)); n = box(w); low = flood((box(a*w)/np.maximum(n, 1e-6)).astype(np.float32), n[..., 0] > 0)
    return np.where(on[..., None], a, low.repeat(2, 0).repeat(2, 1)).astype(np.float32)


def bake(o, P, size, tag):
    """Unwrap a mesh and paint its materials into pictures: colour, normal, and occlusion-roughness-metal."""
    true = np.concatenate([p.v for p in P]); grown = np.concatenate([(p.v-p.v.mean(0))*min(6, max(1, .10/max(1e-4, np.ptp(p.v, axis=0).max())))+p.v.mean(0) for p in P]); o.data.vertices.foreach_set("co", grown.ravel()); o.data.update()      # a nail or a rivet is unwrapped larger than life, so it gets paint of its own
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0016, area_weight=.4, scale_to_bounds=False); unfold(o, tag); bpy.ops.object.mode_set(mode="OBJECT"); o.data.vertices.foreach_set("co", true.ravel()); o.data.update(); say(tag, "unwrapped")
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.render.bake.use_clear = True; img = {}; mats = [m for m in {s.material for s in o.material_slots} if m]; pick = {}
    for m in mats: pick[m] = m.node_tree.nodes.new("ShaderNodeTexImage")
    def shot(name, kind_, samples, side, data, deep=False):
        im = bpy.data.images.new(f"{tag}-{name}", side, side, float_buffer=deep); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; sc.cycles.samples = samples
        for m in mats: pick[m].image = im; m.node_tree.nodes.active = pick[m]
        bpy.ops.object.bake(type=kind_); a = np.empty(side*side*4, np.float32); im.pixels.foreach_get(a); img[name] = im; return a.reshape(side, side, 4)
    def through(sock):
        """Send one of the material's own inputs straight out as light, so the bake reads it whatever the metal does."""
        for m in mats:
            t = m.node_tree; b = t.nodes["Principled BSDF"]; e = t.nodes.get("say") or t.nodes.new("ShaderNodeEmission"); e.name = "say"; i = b.inputs[sock]; [t.links.remove(l) for l in list(e.inputs[0].links)]
            if i.is_linked: t.links.new(i.links[0].from_socket, e.inputs[0])
            else: x = i.default_value; e.inputs[0].default_value = tuple(x) if hasattr(x, "__len__") else (x, x, x, 1)
            t.links.new(e.outputs[0], t.nodes["Material Output"].inputs[0])
    shot("normal", "NORMAL", 1, size, True); ao = shot("ao", "AO", 24, size//2, True); say(tag, "normal, ao"); paint(o, P, mats, size, shot, img); say(tag, "paint"); through("Base Color"); c = shot("color", "EMIT", 1, size, False); c = flood(c, c[..., :3].max(2) > 1e-4); c[..., 3] = 1; img["color"].pixels.foreach_set(c.ravel()); img["color"].update(); through("Roughness"); r = shot("rough", "EMIT", 1, size//2, True); through("Metallic"); m_ = shot("metal", "EMIT", 1, size//2, True); r, m_, ao = [flood(x, r[..., 0].copy() > 1e-4) for x in (r, m_, ao)]; say(tag, "color, rough, metal")
    orm = np.ones_like(ao); orm[..., 0] = .25+.75*ao[..., 0]; orm[..., 1] = np.clip(r[..., 0], .06, 1); orm[..., 2] = m_[..., 0]; im = bpy.data.images.new(f"{tag}-orm", size//2, size//2); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(orm.ravel()); img["orm"] = im
    lend(o, size); m = bpy.data.materials.new(tag); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; tex = {}
    for n in ("color", "orm", "normal"): x = t.nodes.new("ShaderNodeTexImage"); x.image = img[n]; img[n].pack(); tex[n] = x
    t.links.new(tex["color"].outputs[0], b.inputs["Base Color"]); s = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(tex["orm"].outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs["Roughness"]); t.links.new(s.outputs[2], b.inputs["Metallic"]); nm = t.nodes.new("ShaderNodeNormalMap"); t.links.new(tex["normal"].outputs[0], nm.inputs["Color"]); t.links.new(nm.outputs[0], b.inputs["Normal"])
    g = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    if not g.interface.items_tree: g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    n = t.nodes.new("ShaderNodeGroup"); n.node_tree = g; t.links.new(s.outputs[0], n.inputs["Occlusion"])
    o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set("material_index", [0]*len(o.data.polygons)); [o.data.color_attributes.remove(c_) for c_ in list(o.data.color_attributes)]


def lump(name, P, arm, R):
    """Pieces joined into one skinned object."""
    v = np.concatenate([p.v for p in P]); w = np.concatenate([p.w for p in P]); f, mi, mats, sm, o = [], [], [], [], 0; col = np.concatenate([p.col if p.col is not None else np.ones((len(p.v), 4), np.float32) for p in P])
    for p in P: f.append(p.f+o); o += len(p.v); base = len(mats); mats += p.mats; mi.append(p.mi+base); sm.append(np.full(len(p.f), p.smooth))
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], np.concatenate(f).tolist()); [me.materials.append(m) for m in mats]; me.polygons.foreach_set("material_index", np.concatenate(mi)); me.polygons.foreach_set("use_smooth", np.concatenate(sm)); a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", col.ravel()); [me.uv_layers.new(name="comb").data.foreach_set("uv", np.concatenate([p.uv if p.uv is not None else np.full((len(p.v), 2), .5, np.float32) for p in P])[np.concatenate(f).ravel()].ravel()) for _ in (0,) if any(p.uv is not None for p in P)]; ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); gs = [ob.vertex_groups.new(name=n) for n in R.names]
    for b in np.nonzero(w.max(0) > 0)[0]: [gs[b].add([int(i)], float(w[i, b]), "REPLACE") for i in np.nonzero(w[:, b])[0]]
    ob.parent = arm; ob.modifiers.new("rig", "ARMATURE").object = arm; return ob


def plain(name, rough, metal=0, emit=None, alpha=1, vcol=False, coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Alpha"].default_value = alpha
    if vcol: n = m.node_tree.nodes.new("ShaderNodeVertexColor"); n.layer_name = "Col"; m.node_tree.links.new(n.outputs[0], b.inputs["Base Color"])
    if emit is not None: b.inputs["Base Color"].default_value = (*(np.asarray(emit[:3])*.2), 1); b.inputs["Emission Color"].default_value = (*emit[:3], 1); b.inputs["Emission Strength"].default_value = 1
    return m


def shade(dense, roots, H):
    v, c = dense; c = c.copy(); E = H.ear(K.mirror(H.own(H.loc(v)))); bare = step(1.15, .95, np.sqrt((E[:, 0]/.016)**2+(E[:, 1]/.024)**2+((E[:, 2]-.001)/.036)**2))*step(-.026, -.018, E[:, 0])      # no hair on an ear, nor close behind it: the ear is thin and would pick up its shade
    for pts, col, n in roots: t = KDTree(len(pts)); [t.insert(x, i) for i, x in enumerate(pts.tolist())]; t.balance(); d = np.array([t.find(x)[2] for x in v.tolist()]); w = (np.clip((.0060-d)/.0025, 0, 1) if n == "cap" else np.clip(1.25*np.array([sum(math.exp(-(h[2]/.0095)**2) for h in t.find_n(x, 5)) for x in v.tolist()])-(1.4 if n in FACIAL else .9), 0, 1))[:, None]*(.85 if n == "beard" else .55 if n in FACIAL else .4 if n == "down" else 1.)*(1-bare[:, None]); c[:, :3] = c[:, :3]*(1-w)+col*.55*w
    return c


def true_light(path, H):
    """Light the face by the sculpt it was laid on, not by the average of the faces round each point: where the loops round an eye are
    drawn together into long thin quads that average leans, and showed as a crease outside the eye that nobody sculpted (owner: "side of
    her eyes are messed up"). A point the net leaves (a lid's edge, a nostril's, the inside of the mouth) keeps its own. Works on the exported model, so it can be run alone: `--light`."""
    d = bytearray(open(path, "rb").read()); n = struct.unpack("<I", d[12:16])[0]; j = json.loads(bytes(d[20:20+n])); at = lambda i: 28+n+j["bufferViews"][j["accessors"][i]["bufferView"]].get("byteOffset", 0)+j["accessors"][i].get("byteOffset", 0)
    p = next(m for m in j["meshes"] if m["name"].split(".")[0] == "skin")["primitives"][0]["attributes"]; c = j["accessors"][p["POSITION"]]["count"]; get = lambda i: np.frombuffer(bytes(d[at(i):at(i)+12*c]), "<f4").reshape(-1, 3); turn = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)      # y up to z up
    q = H.loc(turn(get(p["POSITION"]))).astype(np.float32); old = turn(get(p["NORMAL"]))@H.R; off = np.abs(H.skin(q)); e = .0006; g = np.stack([H.skin(q+V(*(e*(i == k) for k in range(3))))-H.skin(q-V(*(e*(i == k) for k in range(3)))) for i in range(3)], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    c_, r_ = H.nares(); near = np.linalg.norm((K.mirror(H.own(q))-c_)/r_, axis=1); w = (step(.0006, .0002, off)*step(.10, .45, (g*old).sum(1))*step(1.3, 1.9, near))[:, None]; new = old*(1-w)+g*w; new = (new/np.maximum(np.linalg.norm(new, axis=1, keepdims=True), 1e-9))@H.R.T; new = np.stack([new[:, 0], new[:, 2], -new[:, 1]], 1).astype("<f4"); o = at(p["NORMAL"]); d[o:o+12*c] = new.tobytes(); open(path, "wb").write(bytes(d)); return int((w > .5).sum())


def face_of(id):
    """The head a leader is built round, without building the rest."""
    class Got(Exception): pass
    real = L.Head
    def grab(*a, **k): raise Got(a, k)
    L.Head = grab
    try: getattr(L, id)()
    except Got as g: a, k = g.args
    finally: L.Head = real
    H = real(*a, **k); FM.lay(H); return H


def one(id, folder):
    bpy.ops.wm.read_factory_settings(use_empty=True); K.LIVE = True; K.FINE = 1.35; K.THIN = TWO; K.SKINS.clear(); K.ROOTS.clear(); K.GRIPS.clear(); K.UVS.clear(); _, lights, o = getattr(L, id)(); bpy.context.view_layer.update(); H, B = K.HEADS[0], K.BODIES[0]; H.bust(B); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); clips = clashes([x for x in bpy.data.objects if x.type != "LIGHT" and not HAIR(x.data.materials[0])], K.SKINS); [print("CLIP", id, *c) for c in clips]; say(id, "sculpted"); glow_lamps = [(tuple(x.location), x.data.energy, tuple(x.data.color)) for x in bpy.data.objects if x.type == "LIGHT"]
    P = [p for p in (take(x, dg, H) for x in list(bpy.data.objects) if x.type in ("MESH", "CURVE")) if p]; [bpy.data.objects.remove(x) for x in list(bpy.data.objects)]; say("thinned to", sum(len(p.f) for p in P))
    for p in P:                                                                # skin under hair is the hair's shade, so no scalp shows between locks
        if p.name == "head":
            p.col = shade((p.v, p.col), K.ROOTS, H); p.dense = p.dense and (p.dense[0], shade(p.dense, K.ROOTS, H))
    if H.k["form"]:                                                             # a mouth that opens has a dark inside, teeth and a tongue
        for p in P:
            if p.name == "head":                                                 # and light does not reach far up a nose
                up = lambda v, c: np.concatenate([c[:, :3]*(1-.9*FM.nostril(H, K.mirror(H.own(H.loc(v))))[:, None]), c[:, 3:]], 1).astype(np.float32); p.col = up(p.v, p.col); p.dense = (p.dense[0], up(*p.dense))
                i = FM.pocket(H, K.mirror(H.own(H.loc(p.v)))); dark = np.array([.150, .034, .032, 1], np.float32); p.col[i] = dark; g = p.v[p.f[i[p.f].all(1)]]; w = np.array([(a, b, 5-a-b) for a in range(6) for b in range(6-a)], np.float32)/5; more = np.einsum('kj,njd->nkd', w, g).reshape(-1, 3); p.dense = (np.concatenate([p.dense[0], more]), np.concatenate([p.dense[1], np.tile(dark, (len(more), 1))]))      # the whole inside, closely, so no cheek is the nearest paint
        for n_, (q, f), c_, r_ in (("teeth", FM.teeth(H), FM.enamel(H), .22), ("tongue", FM.tongue(H), np.array([[.30, .085, .078, 1]]), .40)): f = np.array(f, np.int32); f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); t = Piece(n_, H.out(q).astype(np.float32), f, [K.Mat(n_, None, r_).m], np.zeros(len(f), np.int32), np.tile(np.asarray(c_, np.float32), (len(q)//len(c_), 1)), True); t.dense = (t.v, t.col); outward(t); P.append(t)
    [crumbs(p) for p in P if p.name in ("gown", "coat", "outer", "slicker", "shirt")]
    P = seen(tucked(P)); say("seen", sum(len(p.f) for p in P)); wrong = faults(P); wrong["lopsided"] = lopsided(P, H); print("FAULTS", id, wrong); R = Rig(B, H, K.GRIPS); hang(id, P, R, B, H, K.GRIPS); say("weighted")
    a = bpy.data.armatures.new("rig"); arm = bpy.data.objects.new(id, a); bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
    for n in R.names: e = a.edit_bones.new(n); e.head, e.tail = (Vector([float(x) for x in y]) for y in R.at[n]); e.parent = a.edit_bones[R.up[n]] if R.up[n] else None
    bpy.ops.object.mode_set(mode="OBJECT")
    group = lambda f: [p for p in P if f(p)]; k = lambda p: kind(p.mats[0]); FACE = {"brows", "lashes", "beard", "stache", "goatee"}; made = []
    g = group(lambda p: p.name in ("head", "bust", "teeth", "tongue")); g_skin = g; skin = lump("skin", g, arm, R); bake(skin, g, 2048, "skin"); made.append(skin)
    g = group(lambda p: p.name not in ("head", "bust", "teeth", "tongue") and not (p.name == "eye" and len(p.v) > 300) and k(p) == "baked"); body = lump("body", g, arm, R); bake(body, g, 2048, "body"); made.append(body)
    for name, f, m in (("eyes", lambda p: p.name == "eye" and k(p) == "baked" and len(p.v) > 300, plain("eyes", .08, vcol=True)), ("whiskers", lambda p: k(p) == "hair" and p.name in FACE, plain("whiskers", .55, vcol=True)), ("hair", lambda p: k(p) == "hair" and p.name not in FACE, plain("hair", .45, vcol=True)), ("glass", lambda p: k(p) == "glass", plain("glass", .04, alpha=.22))):
        g = group(f)
        if g: x = lump(name, g, arm, R); x.data.materials.clear(); x.data.materials.append(m); x.data.polygons.foreach_set("material_index", [0]*len(x.data.polygons)); made.append(x)
    lit = {}
    for p in group(lambda p: k(p) == "glow"): b = p.mats[0].node_tree.nodes; c = tuple(round(x, 3) for x in next(n for n in b if n.type == "RGB").outputs[0].default_value[:3]) if any(n.type == "RGB" for n in b) else (1, 1, 1); lit.setdefault(c, []).append(p)
    for i, (c, g) in enumerate(lit.items()): x = lump(f"glow{i}", g, arm, R); x.data.materials.clear(); x.data.materials.append(plain(f"glow{i}", .5, emit=c)); x.data.polygons.foreach_set("material_index", [0]*len(x.data.polygons)); made.append(x)
    for ob in made:                                                            # the face shapes, on skin and whiskers alike, so a beard goes with its jaw
        if ob.name not in ("skin", "whiskers"): continue
        v = np.empty(len(ob.data.vertices)*3, np.float32); ob.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); ob.shape_key_add(name="Basis")
        hard = np.concatenate([np.full(len(p.v), p.name == "teeth") for p in g_skin]) if ob.name == "skin" else np.zeros(len(v), bool); teeth = bite(H)
        for n, fn in shapes(H).items(): s = ob.shape_key_add(name=n); m = fn(v).astype(np.float32); m[hard] = teeth.get(n, 0); s.data.foreach_set("co", (v+m).ravel())
    tris = {ob.name: len(ob.data.polygons) for ob in made}; out = os.path.join(folder, id+".glb"); bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=82, export_animations=False, export_skins=True, export_morph=True, export_morph_normal=False, export_try_sparse_sk=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_def_bones=False, export_rest_position_armature=True, export_tangents=False)
    say(id, "lit by the sculpt:", true_light(out, H), "points")
    fig = dict(**(dict(set=2) if TWO else {}), clips=clips, faults=wrong, triangles=tris, bones=len(R.names), kb=os.path.getsize(out)//1024, head=[round(float(x), 4) for x in H.at], lights=[[list(at), w, s, c] for at, w, s, c in lights], lamps=[[list(map(lambda x: round(x, 3), at)), w, [round(x, 3) for x in c]] for at, w, c in glow_lamps], amb=o.get("amb"), look=o.get("look", (0, 0, .955)))
    json.dump(fig, open(os.path.join(folder, id+".json"), "w")); say(id, "DONE", sum(tris.values()), "triangles", fig["kb"], "KB", tris)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--")+1:]; os.makedirs(a[0], exist_ok=True)
    for id, L in [(x, FIVE if not TWO and x in FIVE.IN_HAND else L) for x in a[1:] if x in L.F]: say(id, "lit by the sculpt:", true_light(os.path.join(a[0], id+".glb"), face_of(id)), "points") if "--light" in a else one(id, a[0])
