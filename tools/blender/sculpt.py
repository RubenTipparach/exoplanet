"""A small sculpting kit on signed distance fields: shapes blended into one skin, never parts stuck together.

It owns the maths build_colonists.py sculpts people with: distances to simple forms on arrays of points, the smooth
joins between them, and the step from a field to a mesh (OpenVDB, bundled with Blender). Everything here is ours; no
scanned, bought or generated human body is used anywhere (owner, 2026-12-22: no MakeHuman).
"""
import numpy as np
import openvdb

V = lambda *a: np.array(a, np.float32)


def ball(p, c, r):
    """Distance to an ellipsoid at c with radii r (first-order, exact for a sphere)."""
    q = (p-V(*c))/V(*(r if np.ndim(r) else (r, r, r))); k = np.linalg.norm(q, axis=1); g = np.linalg.norm(q/V(*(r if np.ndim(r) else (r, r, r))), axis=1)
    return k*(k-1)/np.maximum(g, 1e-6)


def bone(p, a, b, ra, rb=None):
    """Distance to a limb from a to b whose radius runs from ra to rb."""
    a, b = V(*a), V(*b); rb = ra if rb is None else rb; d = b-a; t = np.clip((p-a)@d/max(1e-9, d@d), 0, 1)
    return np.linalg.norm(p-a-t[:, None]*d, axis=1)-(ra+(rb-ra)*t)


def path(p, pts, rs):
    """Distance to a run of limbs through pts."""
    return np.minimum.reduce([bone(p, pts[i], pts[i+1], rs[i], rs[i+1]) for i in range(len(pts)-1)])


def slab(p, c, half, r, tilt=0.0):
    """Distance to a box with rounded edges, turned by `tilt` radians about x."""
    q = p-V(*c); cs, sn = np.cos(tilt), np.sin(tilt); q = np.stack([q[:, 0], cs*q[:, 1]+sn*q[:, 2], -sn*q[:, 1]+cs*q[:, 2]], 1)
    d = np.abs(q)-(V(*half)-r); return np.linalg.norm(np.maximum(d, 0), axis=1)+np.minimum(d.max(1), 0)-r


def join(a, b, k):
    h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k/4


def cut(a, b, k): return -join(-a, b, k)


def meet(a, b, k): return -join(-a, -b, k)


def step(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)


def mirror(p): q = p.copy(); q[:, 0] = np.abs(q[:, 0]); return q


def mesh(field, lo, hi, h):
    """The zero surface of `field` between the corners lo and hi, sampled every h metres: (vertices, faces)."""
    B = 4; n = [int(np.ceil((hi[i]-lo[i]+3*h)/h/B))*B for i in range(3)]; ax = [(lo[i]-h+h*np.arange(n[i])).astype(np.float32) for i in range(3)]
    mid = [a.reshape(-1, B).mean(1) for a in ax]; g = np.stack(np.meshgrid(*mid, indexing="ij"), -1); m = g.shape[:3]; far = field(g.reshape(-1, 3)).reshape(m)   # one look at each block of 4 cells,
    f = np.repeat(np.repeat(np.repeat(np.sign(far)*3*h, B, 0), B, 1), B, 2).astype(np.float32); near = np.abs(far) < h*B*1.7+h                                    # then a close one only where the skin can be
    keep = np.repeat(np.repeat(np.repeat(near, B, 0), B, 1), B, 2); i, j, k = np.nonzero(keep); f[keep] = np.clip(field(np.stack([ax[0][i], ax[1][j], ax[2][k]], 1)), -3*h, 3*h)
    for i in range(3): f = np.moveaxis(f, i, 0); f[0] = f[-1] = 3*h; f = np.moveaxis(f, 0, i)                     # closed at the box
    vg = openvdb.FloatGrid(3*h); vg.copyFromArray(f); vg.transform = openvdb.createLinearTransform(h)
    v, t, q = vg.convertToPolygons(0.0, 0.0); v = v+np.array([a[0] for a in ax], np.float32); faces = [tuple(x) for x in t]+[tuple(x) for x in q]
    a, b, c = (v[np.array([f[i] for f in faces])] for i in range(3))
    if (np.cross(a, b)*c).sum() < 0: faces = [f[::-1] for f in faces]
    return v, faces
