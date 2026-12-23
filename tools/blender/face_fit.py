"""Bring a leader's face to the place of every feature in a drawing of them (openspec change factions, "Faces from a drawing").

/opt/blender/blender -b --factory-startup -P tools/blender/face_fit.py -- understory
Reads data/faces/<id>_marks.json (pixels read off the drawing) and the leader's own proportions, finds the camera the drawing was
made from, and solves for the smallest smooth bend of the sculpt that lands each feature on its mark. Writes data/faces/<id>.json,
which leader_kit.Head applies. Depth is not in a drawing: it stays as sculpted wherever the marks do not ask.
"""
import json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import face_mesh as FM, leader_kit as K
from sculpt import V, mirror

DATA = os.path.join(HERE, "../../data/faces"); REACH = .024; FAR = 1.15       # how far one mark's bend is felt, and the camera's distance (head metres)
LOOSE = dict(mouth=.0016, lip=.0016, brow=.0020)                             # a drawing's expression: how far its two sides may differ here; elsewhere, hardly


def head(id):
    with open(os.path.join(HERE, "build_leaders.py")) as f: s = f.read()
    a = s.index("def "+id+"("); k = eval("dict("+re.search(r"H = Head\([^\n]*?\), [\d.]+, (wide=[^\n]*?)\)[;.]", s[a:]).group(1)+")"); k["fit"] = None; return K.Head((0, 0, 0), (0, 0, 0), 1.0, **k)


def features(H):
    """Each feature's place in the sculpt's proportions: name -> point. R is x < 0."""
    k = H.k; ex, ey, ez = H.ex(); sl = H.ball()*H.slit(); w = k["nose_w"]; tz = -.0310+k["nose_up"]*.0050; m = H.mouth(np.zeros((1, 3), np.float32)+V(0, -.09, -.06)); cx, cz, line, _, _, hu, hl, _ = m; cx = float(np.ravel(cx)[0]); line0 = float(np.ravel(line)[0]); m2 = H.mouth(V(.0056, -.09, -.06)[None]); lid = lambda x: [float(v[0]) for v in H.lids(np.array([x]))[:2]]
    bz = lambda x: .0262+k["brow_y"]*.004+.0100*math.sin((x-.0082)/.05*2.3)-.0072*(x-.0082)/.05
    P = dict(eye_out=(ex+sl*.97, sum(lid(ex+sl*.97))/2), eye_in=(ex-sl*.97, sum(lid(ex-sl*.97))/2), lid_top=(ex, lid(ex)[0]), lid_low=(ex, lid(ex)[1]), brow_in=(.0100, bz(.0100)), brow_mid=(.0320, bz(.0320)), brow_tail=(.0575, bz(.0575)), wing=(.0195*w, tz-.0030), nostril=(.0066*w+.0023, tz-.0105), mouth=(cx-.0004, float(np.ravel(cz)[0])), lip_top=(.0056, float(m2[2][0]+m2[5][0])))
    mid = dict(nose_tip=tz+.0008, nose_base=tz-.0128, lip_dip=line0+float(hu[0]), lip_line=line0, lip_low=line0-float(hl[0])); names = [n+"_"+s for n in P for s in "RL"]+list(mid); xz = [(g*p[0], p[1]) for p in P.values() for g in (-1, 1)]+[(0, z) for z in mid.values()]
    L = FM.Lay(H); xz = np.array(xz); q = L.front(np.abs(xz[:, 0]), xz[:, 1]); q[:, 0] = xz[:, 0]; out = dict(zip(names, q))
    for n, e in (("ear_top", (.001, .003, .031)), ("ear_lobe", (.002, -.005, -.032))): p = H.unear(V(*e)[None])[0]; out[n+"_R"] = p*V(-1, 1, 1); out[n+"_L"] = p
    return out


def camera(c, p):
    """Pixels of the drawing for points in head metres. c: yaw, pitch, roll, scale, x, y."""
    a, b, r, s, x, y = c; ca, sa, cb, sb, cr, sr = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(r), math.sin(r); X = p[:, 0]*ca+p[:, 1]*sa; Y = -p[:, 0]*sa+p[:, 1]*ca; Z = p[:, 2]; D = Y*cb-Z*sb; U = Y*sb+Z*cb; f = s*FAR/(FAR+D); return np.stack([x+f*(X*cr-U*sr), y-f*(X*sr+U*cr)], 1)


def solve(id):
    H = head(id); H.k["fit"] = None; J = json.load(open(os.path.join(DATA, id+"_marks.json"))); M = {k: np.array(v, float) for k, v in J["marks_px"].items()}; F = features(H); names = list(F); q = np.array([F[n] for n in names], float)
    twin = {n: (n[:-2]+("_L" if n.endswith("_R") else "_R") if n[-2:] in ("_R", "_L") else n) for n in names}; still = np.array([(x, y, z) for x in (-.05, 0, .05) for y, z in ((-.045, .085), (.03, .115), (.09, .04), (.06, -.05))]+[(g*.045, .04, -.12) for g in (-1, 1)]+[(0, -.03, -.17), (0, -.075, .060)], float)
    outline = np.array(J["outline_px"], float); mid = outline.mean(0)-(0, 250); t = np.gradient(outline, axis=0); nrm = np.stack([t[:, 1], -t[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True); nrm *= np.where(((outline-mid)*nrm).sum(1) < 0, -1, 1)[:, None]
    un = lambda m: H.unown(m) if len(m) else m; bent = lambda v: setattr(H, "bent", v); cam = np.array([-.4, 0, -.2, 2900., 560, 560]); d = np.zeros_like(q); cq = np.zeros((0, 3)); cd = np.zeros((0, 3))
    def kernel(a, b): return np.exp(-((a[:, None]-b[None])**2).sum(2)/REACH**2)
    for turn in range(7):
        n = len(names); c2 = np.concatenate([cq, cq*V(-1, 1, 1)]); allq = np.concatenate([q, c2, still]); N = len(allq); dd = np.concatenate([d, cd, np.zeros((len(still), 3))]); nc = len(cq); bent(None)
        for it in range(10):
            m = allq+dd; C = np.linalg.inv(np.linalg.cholesky(kernel(m, m)+.02*np.eye(N))); p = un(m); uv = camera(cam, p); rows, res = [], []; e = 1e-4; Jp = [(camera(cam, un(m+np.eye(3)[i]*e))-uv)/e for i in range(3)]; Jc = [(camera(cam+np.eye(6)[i]*h, p)-uv)/h for i, h in enumerate((1e-4, 1e-4, 1e-4, 1., 1., 1.))]
            def row(i, way, goal, w):
                r = np.zeros(6+3*N); r[:6] = [w*(j[i]@way) for j in Jc]; r[6+3*i:9+3*i] = [w*(j[i]@way) for j in Jp]; rows.append(r); res.append(w*((goal-uv[i])@way))
            for i, name in enumerate(names):
                if name in M: w = .14 if name.startswith("ear") else .30; row(i, V(1, 0), M[name], w); row(i, V(0, 1), M[name], w)
            for j in range(nc): row(n+j, nrm[j], outline[j], .5)
            stiff = 1/.0045 if turn else 1/.0009; A = np.zeros((3*N, 6+3*N))                                     # first the camera, with the face held; then the face
            for ax in range(3): A[ax*N:(ax+1)*N, 6+ax::3] = C*stiff*(1.5 if ax == 1 else 1)
            rows.append(A); res.append(-np.concatenate([C@dd[:, ax]*stiff*(1.5 if ax == 1 else 1) for ax in range(3)]))
            pair = [(i, names.index(twin[x]), next((v for k, v in LOOSE.items() if x.startswith(k)), .00025)) for i, x in enumerate(names) if x <= twin[x]]+[(n+j, n+nc+j, .00025) for j in range(nc)]
            for i, j, s in pair:
                for ax in range(3):
                    r = np.zeros(6+3*N); sg = -1 if ax == 0 else 1; r[6+3*i+ax] += 1/s
                    r[6+3*j+ax] += (0 if i == j else -sg/s)
                    if i == j and ax: continue
                    rows.append(r); res.append(-(dd[i, ax]-(0 if i == j else sg*dd[j, ax]))/s)
            for i in range(N-len(still), N):
                for ax in range(3): r = np.zeros(6+3*N); r[6+3*i+ax] = 1/.0003; rows.append(r); res.append(-dd[i, ax]/.0003)
            A = np.vstack([np.atleast_2d(r) for r in rows]); b = np.concatenate([np.atleast_1d(r) for r in res]); x = np.linalg.lstsq(A, b, rcond=None)[0]; cam = cam+x[:6]*(.7 if it < 3 else 1); dd = dd+np.clip(x[6:].reshape(-1, 3), -.004, .004)
        d, cd = dd[:n], dd[n:n+2*nc]; m = allq+dd; W = np.linalg.solve(kernel(m, m)+1e-3*np.eye(N), dd); bent((m.astype(np.float32), W.astype(np.float32), REACH))
        P, Q = FM.lay(H, 0); P = P.astype(np.float32); own = H.own(P); uv = camera(cam, P); use = (own[:, 2] > -.114) & (own[:, 1] < .012) & (np.abs(own[:, 0]) < .0705); at = [int(np.where(use, uv@nrm[j], -1e9).argmax()) for j in range(len(outline))]
        near = own[at].astype(float); cq = near if not len(cq) else .5*(cq+near); full = H.unown(cq.astype(np.float32)); bent(None); now = H.own(full).astype(float); bent((m.astype(np.float32), W.astype(np.float32), REACH)); cd = np.concatenate([now-cq, (now-cq)*V(-1, 1, 1)])
        uvn = camera(cam, H.unown(q.astype(np.float32))); err = {x: float(np.linalg.norm(uvn[i]-M[x])) for i, x in enumerate(names) if x in M}; edge = [float((outline[j]-uv[at[j]])@nrm[j]) for j in range(len(outline))]
        print("FIT", turn, "mean px", round(np.mean(list(err.values())), 1), "outline", [round(v) for v in edge], "camera", np.round(cam, 3).tolist(), "bend mm", round(float(np.abs(d).max()*1000), 1))
    print("WORST", sorted(((round(v), k) for k, v in err.items()), reverse=True)[:10]); json.dump({"_": "Solved by tools/blender/face_fit.py from "+id+"_marks.json. Do not edit by hand.", "reach_m": REACH, "camera": cam.round(5).tolist(), "centers_m": m.round(6).tolist(), "weights_m": W.round(6).tolist()}, open(os.path.join(DATA, id+".json"), "w"))


solve(sys.argv[-1])
