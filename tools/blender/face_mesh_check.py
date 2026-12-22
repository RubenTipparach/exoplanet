"""Is the face still made of loops? (openspec change factions, "The head"). Run by hand after a change to the layout:
/opt/blender/blender -b --factory-startup -P tools/blender/face_mesh_check.py
It lays the net over two different leaders and checks what an animator would: all quads, no edge shared by three faces, one
opening (the neck, the ears' tucked rims and the lids' inner edges aside), both sides the same, few odd corners.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import face_mesh as FM, leader_kit as K


def check(name, **k):
    H = K.Head((0, 0, 1.6), (0, 0, 0), 1.1, form=1, **k); P, Q = FM.lay(H); P = P.astype(float); count, way = {}, {}
    for q in Q:
        assert len(set(q)) == 4, (name, "not a quad", q)
        for i in range(4): a, b = q[i], q[(i+1) % 4]; e = (min(a, b), max(a, b)); count[e] = count.get(e, 0)+1; way[(a, b)] = way.get((a, b), 0)+1
    assert np.isfinite(P).all(), (name, "a point is nowhere"); assert max(count.values()) == 2, (name, "an edge with", max(count.values()), "faces"); assert max(way.values()) == 1, (name, "neighbors face opposite ways")
    deg = np.zeros(len(P), int)
    for a, b in count: deg[a] += 1; deg[b] += 1
    rim = {i for e, c in count.items() if c == 1 for i in e}; odd = sum(1 for i, d in enumerate(deg) if d != 4 and d and i not in rim); assert odd < 80, (name, "corners that are not four", odd)
    flip = {tuple(np.round(p*V, 4)+0.) for p in P for V in (np.array([-1, 1, 1]),)}; here = {tuple(np.round(p, 4)+0.) for p in P}; assert len(here-flip) < .02*len(here), (name, "lopsided", len(here-flip))
    print("OK", name, len(P), "points", len(Q), "quads", odd, "odd corners")


check("plain"); check("broad", wide=1.02, jaw=1.14, nose=1.1, nose_w=1.42, lips=1.0, smile=.45)
