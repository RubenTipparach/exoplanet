"""Does a leader's outfit fit? (openspec change factions)

It owns one measurement: how deep anything worn or held runs into skin it should lie on. Every solid of the person is
sampled over its whole surface, so a thin sheet that passes right through a jaw is caught even when its corners are clear.
The skins are the fields the figure was sculpted from (leader_kit.SKINS): the face and jaw, each hand past the wrist, each
shoe, each leg below the knee. Owner, 2026-12-22: "Watch out for geometry clipping . See chin."
"""
import bpy
import numpy as np

SKIN = {"head", "bust", "eye", "hand", "nail", "glove", "arm", "shoulder", "calf", "brows", "lashes"}
SET_IN = {"line", "node", "hoop"}                                           # through the skin on purpose: the Quorum's implant, a pierced ear
ROOM = .004                                                                 # metres a thing may press into skin before it counts


def points(o, dg, every=.004):
    """Points spread over an object's surface, about one each `every` metres, and its corners."""
    e = o.evaluated_get(dg); me = e.to_mesh()
    if me is None or not len(me.vertices): return np.zeros((0, 3), np.float32)
    v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); M = np.array(o.matrix_world, np.float32); v = v@M[:3, :3].T+M[:3, 3]
    me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get("vertices", t); a, b, c = (v[t.reshape(-1, 3)[:, k]] for k in range(3)); area = np.linalg.norm(np.cross(b-a, c-a), axis=1)/2; e.to_mesh_clear()
    n = int(min(200000, area.sum()/every**2))
    if n < 1: return v
    R = np.random.default_rng(1); i = R.choice(len(area), n, p=area/area.sum()); u = R.random((n, 2)).astype(np.float32); f = u.sum(1) > 1; u[f] = 1-u[f]; return np.concatenate([v, a[i]+u[:, :1]*(b-a)[i]+u[:, 1:]*(c-a)[i]])


def clashes(person, skins):
    """[skin, what runs into it, how deep in millimetres, where], deepest first."""
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for o in person:
        name = o.name.split(".")[0]
        if o.type not in ("MESH", "CURVE") or name in SKIN | SET_IN: continue
        p = points(o, dg)
        for skin, field, where, own in skins:
            if name in own or not len(p): continue
            q = p[where(p) > 0]
            if not len(q): continue
            d = field(q); i = int(d.argmin())
            if d[i] < -ROOM and -d[i] > out.get((skin, name), (0,))[0]: out[skin, name] = (float(-d[i]), [round(float(x), 3) for x in q[i]])
    return sorted(([s, n, round(d*1000, 1), at] for (s, n), (d, at) in out.items()), key=lambda x: -x[2])
