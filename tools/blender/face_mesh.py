"""The face as an animator would build it: quads in loops (openspec change factions, "The head").

A sculpt (leader_kit.Head) is a field, and meshing a field gives triangle soup that creases when a lid closes. This lays one
hand-planned quad layout over any of our heads. Half a head is a grid of columns (midline to nape) and rows (crown to neck)
with three holes: round the eye, the wing of the nose and the mouth, each filled with closed loops that follow the lids, the
nostril and the lips.
The only points where other than four edges meet are the corners of those holes, the crown and the ear. Head metres, in the
proportions the sculpt is written in; `lay` turns them into the leader's own.
"""
import math
import numpy as np
from sculpt import V

NOSE, EYE, SIDE = 4, 6, 14                                                 # columns: midline to the eye, across the eye, round to the nape
CAP, TOP, LID, MID, LIPS, CHIN, UNDER, NECK = 5, 5, 6, 7, 8, 3, 3, 5         # rows: crown, forehead, eye, cheek and nose, mouth, chin, under the jaw, neck
COLS = NOSE+EYE+SIDE


def unit_(v): return v/np.linalg.norm(v)


def lerp(a, b, t): return a+(b-a)*t


def curve(at, xs, ys): return np.interp(at, xs, ys)


class Lay:
    def __init__(s, H): s.H = H; s.f = lambda q: H.form_q(q, False); s.P = []; s.Q = []; s.pin = []; s.tag = []
    def add(s, p, pin=0): s.P.append(np.asarray(p, float)); s.pin.append(pin); return len(s.P)-1
    def cast(s, o, d):
        p = np.asarray(o, np.float32).copy(); d = np.asarray(d, np.float32); d = d/np.linalg.norm(d, axis=1, keepdims=True); t = np.zeros(len(p), np.float32)
        for _ in range(90): t = np.minimum(t+s.f(p+t[:, None]*d)*.6, .4)
        return p+t[:, None]*d
    def front(s, x, z): n = len(x); return s.cast(np.stack([x, np.full(n, -.16), z], 1), np.tile(V(0, 1, 0), (n, 1)))
    def snap(s, p, n=6):
        p = np.asarray(p, np.float32).copy(); e = .0012
        for _ in range(n):
            d = s.f(p); g = np.stack([s.f(p+V(*(e*(i == k) for k in range(3))))-s.f(p-V(*(e*(i == k) for k in range(3)))) for i in range(3)], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6); p -= g*np.clip(d, -.01, .01)[:, None]*.8
        return p


def build(H):
    """Points (in the sculpt's proportions), quads, and per point how firmly it is held. The half with x >= 0."""
    L = Lay(H); k = H.k; ex, ey, ez = H.ex(); er = H.ball(); sl = er*H.slit(); w = k["nose_w"]
    rows = [CAP, TOP, LID, MID, LIPS, CHIN, UNDER, NECK]; R = np.concatenate([[0], np.cumsum(rows)]); nr = R[-1]+1
    z_front = [None, .070, .0300, -.0185, -.0455, -.0790, -.1080]; z_side = [None, .066, .0290, -.0150, -.0330, -.0550, -.0700]; z_back = [None, .055, .0200, -.0150, -.0300, -.0450, -.0560]
    G = np.zeros((nr, COLS+1, 3)); wing = .0198*(.12+.88*w)+.0022; tip = -.0905-.0190*k["nose"]; tz = -.0310+k["nose_up"]*.0050; far = H.reach(); NZ = np.array([-.0185, tz+.0075, tz+.0010, tz-.0040, tz-.0075, tz-.0105, tz-.0132, -.0455]); mx = .0375*k["mouth"]
    xs4 = curve(np.arange(nr), [0, R[1], R[2], R[3], R[3]+1, R[3]+2, R[4]-1, R[4], R[4]+2, R[4]+4, R[4]+6, R[5], R[6]], [.0145, .0145, .0125, .0125, wing-.0022, wing, wing, wing, mx*.86, mx, mx*.86, .0205, .0180])
    xs10 = curve(np.arange(nr), [0, R[1], R[2], R[3], R[4], R[5], R[6]], [.046, .050, .0545, .0570, .0560, .0480, .0420])
    for r in range(R[1], R[6]+1):
        b = int(np.searchsorted(R, r, "right")-1); b = min(b, 5); t = (r-R[b])/rows[b]; zf, zs, zb = (lerp(q[b], q[b+1], t) for q in (z_front, z_side, z_back)); zf = NZ[r-R[3]] if R[3] <= r < R[4] else zf
        x = np.concatenate([np.linspace(0, xs4[r], NOSE+1), np.linspace(xs4[r], xs10[r], EYE+1)[1:]]); u = np.linspace(0, 1, NOSE+EYE+1); z = zf+(zs-zf)*u**2*.45; A = L.front(x, z); th0 = math.atan2(A[-1, 0], -A[-1, 1]); g = np.linspace(0, 1, SIDE+1)[1:]; th = th0+(math.pi-th0)*g
        zz = np.where(th < 1.9, lerp(z[-1], zs, np.clip((th-th0)/(1.9-th0), 0, 1)), lerp(zs, zb, np.clip((th-1.9)/(math.pi-1.9), 0, 1))); d = np.stack([np.sin(th), -np.cos(th), 0*th], 1); o = d*.2+np.stack([0*zz, 0*zz+.005, zz], 1); G[r, :NOSE+EYE+1] = A; G[r, NOSE+EYE+1:] = L.cast(o, -d)
    c = V(0, .012, .030)                                                           # over the crown, on rays from the middle of the skull
    ring = G[R[1]]-c; el = np.arctan2(ring[:, 2], np.hypot(ring[:, 0], ring[:, 1])); az = np.linspace(0, math.pi, COLS+1); az0 = np.arctan2(ring[:, 0], -ring[:, 1])
    for r in range(R[1]): t = r/R[1]; e = lerp(1.32, el, t); a = lerp(az, az0, t); d = np.stack([np.cos(e)*np.sin(a), -np.cos(e)*np.cos(a), np.sin(e)], 1); G[r] = L.cast(c+d*.2, -d)
    # under the jaw to the neck
    def neck(z): d = np.stack([np.sin(az), -np.cos(az), 0*az], 1); return L.cast(np.stack([0*az, 0*az+.030+(-.10-z)*.14, 0*az+z], 1)+d*.13, -d)
    n0, n1 = neck(-.128), neck(-.186)
    for i in range(1, UNDER+1): G[R[6]+i] = L.snap(lerp(G[R[6]], n0, i/UNDER))
    for i in range(1, NECK+1): G[R[7]+i] = neck(lerp(-.128, -.186, i/NECK))
    # The middle of the nose runs over the tip and back along the underside to the lip, where a look from the front sees nothing.
    for i, (y, z) in enumerate([(tip+.0032*far, tz-.0076), (tip+.0100*far, tz-.0098), (tip+.0175*far, tz-.0108)]): G[R[3]+3+i, :2] = L.snap([(0, y, z), ((.0040, .0024, .0026)[i], y, z)])
    G[:, 0, 0] = 0; G[:, -1, 0] = 0
    eye = lambda r, q: R[2] < r < R[3] and NOSE < q < NOSE+EYE; lip = lambda r, q: R[4] < r < R[5] and q < NOSE or R[3]+1 < r < R[4]-1 and 1 < q < NOSE
    I = -np.ones((nr, COLS+1), int)
    for r in range(nr):
        for q in range(COLS+1):
            if not eye(r, q) and not lip(r, q): I[r, q] = L.add(G[r, q])
    for r in range(nr-1):
        for q in range(COLS):
            if R[2] <= r < R[3] and NOSE <= q < NOSE+EYE or R[4] <= r < R[5] and q < NOSE or R[3]+1 <= r < R[4]-1 and 1 <= q < NOSE: continue
            L.Q.append((I[r, q], I[r+1, q], I[r+1, q+1], I[r, q+1])); L.tag.append('fold' if q == NOSE and r >= R[3] or q == NOSE-1 and R[2] <= r < R[3] else 'jaw' if q == NOSE+EYE+2 or r == R[1]+1 and q < NOSE+EYE+2 else '')
    for i in range(3): L.pin[I[R[3]+3+i, 1]] = .6                                # the strip between the nostrils keeps its width
    P = lambda i: np.array([L.P[j] for j in i])

    # The eye: from the corner by the nose, over the top, to the outer corner, and back underneath.
    t, b, l, r_, h = R[2], R[3], NOSE, NOSE+EYE, LID//2
    out = [I[t+h-i, l] for i in range(h+1)]+[I[t, l+i] for i in range(1, EYE+1)]+[I[t+i, r_] for i in range(1, LID+1)]+[I[b, r_-i] for i in range(1, EYE+1)]+[I[b-i, l] for i in range(1, h)]
    N = len(out); a = np.arange(N)*2*math.pi/N; u = -np.cos(a)*1.0; up = np.sin(a) >= -1e-9; x = ex+u*sl*.985; hi, lo, _ = H.lids(x); rim = np.stack([x, np.where(up, hi, lo)], 1); O = P(out)[:, [0, 2]]; mid = np.array([ex, ez])
    away = (rim-mid)/np.linalg.norm(rim-mid, axis=1, keepdims=True); prev = out
    for t_, how in ((.62, 0), (.36, 0), (None, .0046), (None, .0022), (None, .0003)):                    # two loops of socket, then the fold, the lid and its edge
        xz = lerp(rim, O, t_) if t_ is not None else rim+away*how*np.where(np.abs(u) > .95, .8, 1)[:, None]; ring_ = [L.add(p, .0 if t_ else .85) for p in L.front(xz[:, 0], xz[:, 1])]
        L.Q += [(prev[(i+1) % N], prev[i], ring_[i], ring_[(i+1) % N]) for i in range(N)]; prev = ring_
    e = P(prev); back = np.stack([rim[:, 0], np.zeros(N), rim[:, 1]], 1); back[:, 1] = ey-np.sqrt(np.maximum((er+.0002)**2-(rim[:, 0]-ex)**2-(rim[:, 1]-ez)**2, 1e-8)); ring_ = [L.add(p, 1) for p in back]                # the lid's thickness, back to the ball
    L.Q += [(prev[(i+1) % N], prev[i], ring_[i], ring_[(i+1) % N]) for i in range(N)]
    L.lid = prev; L.ball = ring_; n = N; L.tag += [x for x in ('', 'socket', '', 'lid', 'edge', 'edge') for _ in range(n)]

    def mark(*names): n = (len(L.Q)-len(L.tag))//len(names); L.tag += [x for x in names for _ in range(n)]; L.tag += ['']*(len(L.Q)-len(L.tag))
    # The wing of the nose: loops from the crease beside it, over its swell, to the rim of the nostril and up inside.
    t, b = R[3]+1, R[4]-1; h, m_ = b-t, NOSE-1; out = [I[t+h-i, 1] for i in range(h+1)]+[I[t, 1+i] for i in range(1, m_+1)]+[I[t+i, NOSE] for i in range(1, h+1)]+[I[b, NOSE-i] for i in range(1, m_)]; N = len(out); O = P(out); hub = V(.0105*w, tip+.0140*far, tz-.0030); hole = V(.0066*w+.0023, tip+.0098*far, 0)
    away = lambda p: (p-hub)/np.linalg.norm(p-hub, axis=1, keepdims=True); a0 = math.atan2(1, -.35)-math.pi/2; look = unit_(V(.50, -.45, -.74)); e1 = unit_(np.cross(V(0, 0, 1), look)); e2 = np.cross(look, e1); e1 = e1 if e1[0] > 0 else -e1; e2 = e2 if e2[2] > 0 else -e2
    flat = np.stack([(O-hub)@e1, (O-hub)@e2], 1); ang = np.unwrap(np.arctan2(flat[:, 1], flat[:, 0])); even = ang.mean()+np.sign(ang[-1]-ang[0])*(np.arange(N)-(N-1)/2)*2*math.pi/N; ang = .35*ang+.65*even
    def under(f):                                                             # onto the underside from just below it; a point that would start in the lip comes forward
        p = np.stack([hole[0]+.0032*w*f*np.cos(ang), hole[1]-.0046*far*f*np.sin(ang), np.full(N, tz-.0122)], 1).astype(np.float32)
        for _ in range(12): p[:, 1] -= np.clip(.0006-L.f(p), 0, .002)
        for _ in range(30): p[:, 2] = np.minimum(p[:, 2]+np.clip(L.f(p), -.0004, .003)*.5, tz-.0035)
        return p
    rim, prev, d0 = under(1.20), out, away(O); d1 = away(rim)
    for f in (.20, .48, .78): d = d0*(1-f)+d1*f; d /= np.linalg.norm(d, axis=1, keepdims=True); pp = L.cast(hub+d*.024, -d) if f < .7 else L.snap(P(prev)*.45+rim*.55); ring_ = [L.add(p) for p in pp]; L.Q += [(prev[(i+1) % N], prev[i], ring_[i], ring_[(i+1) % N]) for i in range(N)]; prev = ring_
    for pp in (rim, under(.72)): ring_ = [L.add(p, .9) for p in pp]; L.Q += [(prev[(i+1) % N], prev[i], ring_[i], ring_[(i+1) % N]) for i in range(N)]; prev = ring_
    mark('base', 'wing', '', 'rim', 'in'); L.Q += [q[::-1] for q in strips(prev)]; mark('in')

    # The mouth: from the midline over the upper lip, round the corner, to the midline under the lower.
    out = [I[R[4], q] for q in range(NOSE+1)]+[I[R[4]+i, NOSE] for i in range(1, LIPS+1)]+[I[R[5], NOSE-i] for i in range(1, NOSE+1)]; N = len(out); a = np.arange(N)/(N-1)*math.pi; cx, cz = H.mouth(np.zeros((1, 3), np.float32)+V(.01, -.09, -.06))[:2]
    x = np.sin(a)*cx; x = np.minimum(x, cx*.999); q0 = np.stack([x, 0*x-.09, 0*x], 1).astype(np.float32); m = H.mouth(q0); hu, hl, line = m[5], m[6], m[2]; up = a <= math.pi/2+1e-6; O = P(out)[:, [0, 2]]
    edge = np.stack([x+.0012*np.sin(a)**6, line+np.where(up, hu+.0002, -hl-.0002)], 1); prev = out; L.mouth = []
    for t_, how in ((.66, 0), (.34, 0), (None, 1.0), (None, .52), (None, .06)):
        xz = lerp(edge, O, t_) if t_ is not None else np.stack([x+.0012*how*np.sin(a)**6, line+np.where(np.arange(N) == N//2, 0, np.where(up, 1, -1))*np.maximum(np.abs(edge[:, 1]-line)*how, .00015)], 1); pp = L.front(xz[:, 0], xz[:, 1]); ring_ = [L.add(p, 0 if t_ else .9) for p in pp]; L.mouth.append(ring_)
        L.Q += [(prev[i+1], prev[i], ring_[i], ring_[i+1]) for i in range(N-1)]; prev = ring_
    side = np.where(np.arange(N) == N//2, 0, np.where(up, 1, -1))
    for y, s_, gap in ((.0045, .96, .0008), (.0140, .86, .0040), (.0230, .74, .0060)):                         # and in, behind the lips, so a mouth can open: a pocket that never crosses its own line
        pp = P(L.mouth[4]); xi = pp[:, 0]*s_; ln = H.mouth(np.stack([xi, 0*xi-.09, 0*xi], 1).astype(np.float32))[2]; pp = np.stack([xi, pp[:, 1]+y, ln+side*gap*(.35+.65*np.cos(a)**2)], 1); ring_ = [L.add(p, 2) for p in pp]; L.Q += [(prev[i+1], prev[i], ring_[i], ring_[i+1]) for i in range(N-1)]; prev = ring_
    L.Q += [(prev[N-1-i], prev[N-2-i], prev[i+1], prev[i]) for i in range(N//2-1)]                  # its back wall
    L.tag += [x for x in ('', 'mouth', '', 'lips', 'lips', 'in', 'in', 'in') for _ in range(N-1)]; L.tag += ['in']*(len(L.Q)-len(L.tag))
    return L


def pocket(H, q):
    """Which points (the sculpt's proportions, mirrored) are the inside of the mouth: in the head, behind the lips."""
    return (H.form_q(q, False) < -.0016) & (q[:, 0] < .034*H.k["mouth"]) & (np.abs(q[:, 2]+.059) < .014) & (q[:, 1] < -.040)


def nostril(H, q):
    """How far up inside a nostril each point is, 0 on the face to 1 in the dark (the sculpt's proportions, mirrored)."""
    k, far = H.k, H.reach(); w = k["nose_w"]; tip = -.0905-.0190*k["nose"]; tz = -.0310+k["nose_up"]*.0050
    c, r = V(.0066*w+.0023, tip+.0098*far, tz-.0105), V(.0032*w, .0046*far, .0036); d = np.linalg.norm((q-c)/r, axis=1)
    return np.clip((q[:, 2]-c[2]+.0004)/.0014, 0, 1)*(d < 1.30)


def teeth(H):
    """The upper row as one bowed, closed band with a notch between each pair: points in head metres, and quads."""
    n, m = 81, 7; u = np.linspace(-1, 1, n); x = u*.0215*H.k["mouth"]; q = np.stack([np.abs(x), 0*x-.13, 0*x-.0592], 1).astype(np.float32); y = Lay(H).cast(q, np.tile(V(0, 1, 0), (n, 1)))[:, 1].min()+.0098+.0135*u**2; gap = np.abs((np.abs(x)/.0068*(1+.25*np.abs(u))) % 1-.5)*2; notch = np.clip((gap-.80)/.20, 0, 1)
    ring = [(.0000, .0070), (.0000, .0010), (.0002, -.0026), (.0011, -.0036), (.0030, -.0030), (.0034, .0010), (.0034, .0070)]; P = np.concatenate([np.stack([x, y+a+.0007*notch*(j < 4), 0*x-.0545+b+(.0007*notch+.0012*u**2)*(j in (2, 3, 4))], 1) for j, (a, b) in enumerate(ring)]).astype(np.float32)
    Q = [(i*n+j, ((i+1) % m)*n+j, ((i+1) % m)*n+j+1, i*n+j+1) for i in range(m) for j in range(n-1)]; p = P.copy()
    for _ in range(12): p += P-H.own(p)
    return p, Q


def split(P, Q, pin, mid):
    """Each quad into four. Returns points, quads, pins."""
    P = [np.asarray(p, float) for p in P]; pin = list(pin); E = {}; out = []
    hold = lambda *i: 1 if max(pin[j] for j in i) == 2 and min(pin[j] for j in i) < 2 else min(pin[j] for j in i)      # a point half way into the mouth is in the mouth, not on the face
    def edge(a, b):
        k = (min(a, b), max(a, b))
        if k not in E: P.append((P[a]+P[b])/2); pin.append(hold(a, b)); E[k] = len(P)-1
        return E[k]
    for a, b, c, d in Q:
        P.append((P[a]+P[b]+P[c]+P[d])/4); pin.append(hold(a, b, c, d)); m = len(P)-1; ab, bc, cd, da = edge(a, b), edge(b, c), edge(c, d), edge(d, a); out += [(a, ab, m, da), (ab, b, bc, m), (m, bc, c, cd), (da, m, cd, d)]
    return np.array(P), out, np.array(pin)


def relax(L, P, Q, pin, n, k=.5):
    """Even the net out along the surface: each free point drifts to the middle of its neighbors, then back onto the sculpt."""
    a = np.array([(q[i], q[(i+1) % 4]) for q in Q for i in range(4)]); a = np.unique(np.concatenate([a, a[:, ::-1]]), axis=0); deg = np.bincount(a[:, 0], minlength=len(P)); mid = np.abs(P[:, 0]) < 1e-7; low_ = P[:, 2].min(); free = pin < .5
    count = {}; [count.__setitem__(e, count.get(e, 0)+1) for q in Q for e in [tuple(sorted((q[i], q[(i+1) % 4]))) for i in range(4)]]; rim = np.zeros(len(P), bool); rim[[i for e, c in count.items() if c == 1 for i in e]] = True; free &= ~(rim & ~mid) & (P[:, 2] > low_+.002) & (P[:, 2] < P[:, 2].max()-.002)
    for _ in range(n):
        s = np.zeros_like(P); np.add.at(s, a[:, 0], P[a[:, 1]]); m = s/deg[:, None]; m[mid, 0] = 0; N = P.copy(); N[free] += (m-P)[free]*k; N[free] = L.snap(N[free], 3); N[mid, 0] = 0; P = N
    return P


def ease(P, Q, times=40):
    """Where faces round the nose turn back on their neighbors, or are crushed, let the net go slack there until they lie flat."""
    q = np.array(Q); a = np.array([(f[i], f[(i+1) % 4]) for f in Q for i in range(4)]); own = np.repeat(np.arange(len(Q)), 4); e = np.sort(a, 1); o = np.lexsort(e.T[::-1]); same = (e[o[1:]] == e[o[:-1]]).all(1); one, two = own[o[1:][same]], own[o[:-1][same]]
    link = np.unique(np.concatenate([a, a[:, ::-1]]), axis=0); deg = np.bincount(link[:, 0], minlength=len(P))[:, None]; mid = np.abs(P[:, 0]) < 1e-7; c = P[q].mean(1); near = (np.abs(c[:, 0]) < .026) & (c[:, 2] > -.052) & (c[:, 2] < -.010) & (c[:, 1] < -.068)
    for _ in range(times):
        n = np.cross(P[q[:, 2]]-P[q[:, 0]], P[q[:, 3]]-P[q[:, 1]]); size = np.linalg.norm(n, axis=1); n = n/np.maximum(size, 1e-12)[:, None]; bad = near & (size < 7e-8); k = near[one] & near[two] & ((n[one]*n[two]).sum(1) < -.35); bad[one[k]] = True; bad[two[k]] = True
        if not bad.any(): break
        w = np.zeros(len(P)); w[q[bad].ravel()] = .6; m = np.zeros_like(P); np.add.at(m, link[:, 0], P[link[:, 1]]); P = P+(m/deg-P)*w[:, None]; P[mid, 0] = 0
    return P


def whole(P, Q):
    """Mirror the half onto the other side, sharing the midline."""
    n = len(P); mid = np.abs(P[:, 0]) < 1e-6; to = np.where(mid, np.arange(n), 0); to[~mid] = n+np.arange((~mid).sum()); return np.concatenate([P, P[~mid]*V(-1, 1, 1)]), list(Q)+[tuple(int(to[i]) for i in q[::-1]) for q in Q]


def cap(P, Q):
    """Close the crown with quads that meet at one point."""
    count = {}
    for q in Q:
        for i in range(4): e = (q[i], q[(i+1) % 4]); count[e] = count.get(e, 0)+1
    go = {b: a for a, b in count if (b, a) not in count and P[a][2] > .09 and P[b][2] > .09}; s = max(go, key=lambda i: (P[i][1], i)); loop = [s]
    while go[loop[-1]] != s: loop.append(go[loop[-1]])
    return strips(loop)


def strips(loop):
    """Quads straight across a closed loop of even length, side to side."""
    n = len(loop); return [(loop[i], loop[i+1], loop[n-2-i], loop[n-1-i]) for i in range(n//2-1)]


def ear(H, rings=9, n=28):
    """One ear as loops: a net over its face, folded round the rim and tucked into the skull."""
    k = H.k; at = V(.0710, .014, -.012); f = lambda E: H.ear_field(E)
    a = np.arange(n)*2*math.pi/n; shape = lambda r: np.stack([0*a, (.0172*np.cos(a)*(1-.20*np.clip(-np.sin(a), 0, 1)))*r+.001, .0295*np.sin(a)*r-.0005], 1).astype(np.float32); P, Q = [], []
    def cast(E, d):
        E = E.astype(np.float32).copy()
        for _ in range(60): E[:, 0] += d*np.clip(f(E), -.004, .01)*.7
        return E
    for r in np.linspace(.12, .97, rings): E = shape(r); E[:, 0] = .03; P.append(cast(E, -1))
    E = shape(1.03); E[:, 0] = .0008; P.append(E); E = shape(.93); E[:, 0] = -.0045; P.append(E); E = shape(.60); E[:, 0] = -.012; P.append(E)
    m = len(P); Q = [(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(m-1) for j in range(n)]; P = np.concatenate(P); P = np.concatenate([P, P[:n].mean(0)[None]]); c = len(P)-1; Q += [(c, j, (j+1) % n, (j+2) % n) for j in range(0, n, 2)]
    return H.unear(P), Q


def lay(H, fine=1):
    """Points in head metres and quads for a whole head, ears included."""
    L = build(H); P, Q, pin = np.array(L.P), L.Q, np.array(L.pin); P = relax(L, P, Q, pin, 14)
    for _ in range(fine):
        P, Q, pin = split(P, Q, pin, 0); P[np.abs(P[:, 0]) < 1e-7, 0] = 0; keep = pin < .99; P[keep] = L.snap(P[keep], 4); P = relax(L, P, Q, pin, 4, .4)
    P = ease(P, Q)
    H.loops = list(L.tag)
    for _ in range(fine): H.loops = [t for t in H.loops for _ in range(4)]
    P[np.abs(P[:, 0]) < 1e-6, 0] = 0; e, Qe = ear(H); n = len(P); P = np.concatenate([P, e]); Q = list(Q)+[tuple(i+n for i in q) for q in Qe]
    P, Q = whole(P, Q); Q += cap(P, Q); p = P.astype(np.float32).copy()
    for _ in range(12): p += P-H.own(p)                                      # out of the sculpt's proportions and into this leader's
    return p, Q
