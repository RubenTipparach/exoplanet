"""Is the face still made of loops? (openspec change factions, "The head"). Run by hand after a change to the layout:
/opt/blender/blender -b --factory-startup -P tools/blender/face_mesh_check.py
It lays the net over two different leaders and checks what an animator would: all quads, no edge shared by three faces, one
opening (the neck, the ears' tucked rims and the lids' inner edges aside), both sides the same, few odd corners.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import face_mesh as FM, leader_kit as K


THIN = .12                                                                  # the smallest face of an eye socket, against the middling one
DENT = .15                                                                  # mm the lip under a nostril may lie behind the lip on both sides of it
SMALL = 1.4e-8                                                             # m2: a square face an eighth of a millimeter across; a nostril's own are the smallest
FOLDS = 0                                                                  # faces on the nose that turn back on the next one, or are crushed to nothing


def check(name, **k):
    H = K.Head((0, 0, 1.6), (0, 0, 0), 1.1, form=1, **k); P, Q = FM.lay(H); P = P.astype(float); count, way = {}, {}
    for q in Q:
        assert len(set(q)) == 4, (name, "not a quad", q)
        for i in range(4): a, b = q[i], q[(i+1) % 4]; e = (min(a, b), max(a, b)); count[e] = count.get(e, 0)+1; way[(a, b)] = way.get((a, b), 0)+1
    assert np.isfinite(P).all(), (name, "a point is nowhere"); assert max(count.values()) == 2, (name, "an edge with", max(count.values()), "faces"); assert max(way.values()) == 1, (name, "neighbors face opposite ways")
    deg = np.zeros(len(P), int)
    for a, b in count: deg[a] += 1; deg[b] += 1
    rim = {i for e, c in count.items() if c == 1 for i in e}; odd = sum(1 for i, d in enumerate(deg) if d != 4 and d and i not in rim); assert odd < 80, (name, "corners that are not four", odd)
    local = H.loc(P.astype(np.float32)) if np.abs(P[:, 2]).max() > 1 else P; mid = (np.abs(local[:, 0]) < .004) & (local[:, 1] < -.055); chin = local[mid, 2].min(); line = local[mid]; own = H.own(line.astype(np.float32))[:, 2]; at = lambda v: line[np.abs(own-v).argmin(), 2]
    # a face fitted to a drawing keeps the drawing's own mouth, a little higher
    base, lips = at(-.0400+H.k["nose_up"]*.005), at(-.0592); share = (base-lips)/(base-chin); low_ = .27 if H.k.get("fit") else .29; assert low_ < share < .40, (name, "the mouth lies this far from nose to chin, and a third is right", round(float(share), 2))
    at, side = H.lips; m_ = at.copy(); m_[:, 0] = np.abs(m_[:, 0]); v_ = FM.part(H, at, H.mouth(m_)[3]); wrong = int(((v_*side) < 0).sum()); assert len(side) > 200 and not wrong, (name, "points that would open with the wrong lip", wrong)
    calm = H.own(P.astype(np.float32)); tree = KDTree(len(calm)); [tree.insert(v, i) for i, v in enumerate(calm.tolist())]; tree.balance(); far = np.array([tree.find((-x, y, z))[2] for x, y, z in calm.tolist()]); assert (far > 2e-4).sum() < .02*len(P), (name, "lopsided", int((far > 2e-4).sum()))      # both sides carry the same net, once the face's own expression is taken off
    q = np.array(Q); n = np.cross(P[q[:, 2]]-P[q[:, 0]], P[q[:, 3]]-P[q[:, 1]]); size = np.linalg.norm(n, axis=1)/2; n /= np.maximum(size[:, None]*2, 1e-12); by = {}
    for i, f in enumerate(Q):
        for j in range(4): by.setdefault((min(f[j], f[(j+1) % 4]), max(f[j], f[(j+1) % 4])), []).append(i)
    c = P[q].mean(1); face = lambda i: c[i][1] < -.04 and (abs(c[i][0]) < .024 and -.056 < c[i][2] < -.012 or abs(abs(c[i][0])-.034) < .030 and abs(c[i][2]) < .024)            # the nose and round the eyes: where loops are closest
    tag = H.loops+["ear"]*len(FM.ear(H)[1]); tag = tag+tag; tag += [""]*(len(Q)-len(tag)); rim = lambda a, b: "in" in (tag[a], tag[b]) or tag[a] == tag[b] == "lid"      # the edges of a nostril and a lid do turn back, inward
    fold = [e for e, f in by.items() if len(f) == 2 and not rim(*f) and face(f[0]) and n[f[0]]@n[f[1]] < -.6]; tiny = int(sum(size[i] < SMALL for i in range(len(Q)) if face(i)))
    near = [i for i in range(len(Q)//2) if tag[i] == "eye"]; small = sorted(size[i] for i in near); thin = small[0]/np.median(small); assert thin > THIN, (name, "a crushed face in the eye socket", round(float(thin), 3))
    c_, base = .0066*H.k["nose_w"]+.0023, -.0310+H.k["nose_up"]*.0050-.0135                  # the lip under the nose: a nostril's cut must not groove it
    y = np.linspace(-.130, -.060, 2801); lip = []
    for x in (c_-.0042, c_, c_+.0042): p = np.stack([0*y+x, y, 0*y+base], 1).astype(np.float32); lip.append(y[np.argmax(H.form_q(p) < 0)])
    dent = (lip[1]-(lip[0]+lip[2])/2)*1000; assert dent < DENT, (name, "a nostril grooves the lip, mm", round(float(dent), 2))
    at = np.array([i for i in range(len(Q)) if face(i)]); tree = BVHTree.FromPolygons([tuple(v) for v in P*100], [tuple(Q[i]) for i in at]); through = [(at[i], at[j]) for i, j in tree.overlap(tree) if i < j and not set(Q[at[i]]) & set(Q[at[j]])]
    if through: print("  through at", np.round(np.array([P[list(Q[i])].mean(0) for i, _ in through[:6]])*1000, 1).tolist())
    if tiny: print("  through nothing, crushed at", np.round(np.array([[*c[i], size[i]*1e5] for i in range(len(Q)) if face(i) and size[i] < SMALL][:8])*1000, 1).tolist(), {tag[i] for i in range(len(Q)) if face(i) and size[i] < SMALL})
    assert not through, (name, "faces by the nose or eyes that pass through each other", len(through))
    if fold: print("  folds at", np.round(np.array([P[list(e)].mean(0) for e in fold[:6]])*1000, 1).tolist())
    assert len(fold) <= FOLDS and tiny <= FOLDS, (name, "folded faces by the nose or eyes", len(fold), "crushed", tiny)
    print("OK", name, "mouth", round(float(share), 2), "socket", round(float(thin), 2), len(P), "points", len(Q), "quads", odd, "odd corners")


SHAPES = dict(plain={}, broad=dict(wide=1.02, jaw=1.14, nose=1.1, nose_w=1.42, bridge=1.35, lips=1.0, eye=1.22, lid=.22, brow=1.5, smile=.45), short=dict(wide=.92, long=1.025, jaw=.86, nose=.78, nose_up=1, bridge=.85, eye=1.2, tilt=.06, smile=.55), narrow=dict(wide=.89, long=1.10, nose=.85, nose_w=.88, smile=.4), long=dict(wide=.89, long=1.14, nose=.98, nose_w=.95, hook=.4))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_leaders.py")) as f: faces = re.findall(r"H = Head\([^\n]*?\), [\d.]+, (wide=[^\n]*?), form=1\)", f.read())      # and the seven leaders' own faces, read from where they are set
assert len(faces) == 7, ("leaders found", len(faces)); SHAPES.update({f"leader{i+1}": eval(f"dict({x})") for i, x in enumerate(faces)})
pick = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else SHAPES
for x in pick: check(x, **SHAPES[x])
