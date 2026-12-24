"""The face as an animator would build it: quads in loops (openspec change factions, "The head").

A sculpt (leader_kit.Head) is a field, and meshing a field gives triangle soup that creases when a lid closes. This lays one
hand-planned quad layout over any of our heads, as nested loops round what moves (owner, 2026-12-22, with a picture of a face
built that way): loops round each eye, inside a mask that runs round both and over the bridge; loops round the mouth from under
the nose to the chin, inside one that runs over the nose, down the cheeks and under the chin; the ball of the nose between them,
with loops round each wing and nostril; and the face's own outline round it all. The crown is the lid of a box, never rings closing on a point. The odd corners, where other than four edges
meet, stand where those loops part. Head metres, in the proportions the sculpt is written in; `lay` turns them into the leader's.
"""
import math
import numpy as np
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from sculpt import V

ROUND, SIDE_E, BRIDGE, BALL = 24, 4, 4, 4                                    # quads round an eye, down its side by the nose, from there to the midline, across half the ball of the nose
ACROSS, COLS = 11, 22                                                       # columns across half the brow and jaw, and from the midline to the nape
PIN, SEP, FOOT, RIM = 0, (.0034, .0030, .0030), .0165, .97                    # the nose's center wall: how firmly it holds, half its width front to back (m), how far back its foot is (m), and the nostril's edge against its hole
TURN, DEEP = 5, 12                                                           # the crown is the lid of a box: columns across half its front, rows from front to back
CAP, UNDER, NECK = 2, 3, 5                                                  # rows: hairline to crown, under the jaw, neck


def unit_(v): return v/np.linalg.norm(v)


def lerp(a, b, t): return a+(b-a)*t


def smooth(at, xs, ys):
    """A curve through a few points, with no corners (Catmull-Rom)."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); at = np.asarray(at, float); m = np.gradient(ys, xs); i = np.clip(np.searchsorted(xs, at, "right")-1, 0, len(xs)-2); h = xs[i+1]-xs[i]; t = (at-xs[i])/h
    return ys[i]*(1+2*t)*(1-t)**2+m[i]*h*t*(1-t)**2+ys[i+1]*t*t*(3-2*t)+m[i+1]*h*t*t*(t-1)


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
    L = Lay(H); k = H.k; ex, ey, ez = H.ex(); er = H.ball(); sl = er*H.slit(); w = k["nose_w"]; P = lambda i: np.array([L.P[j] for j in i])
    wing = .0198*(.12+.88*w)+.0022; tip = -.0905-.0190*k["nose"]; tz = -.0310+k["nose_up"]*.0050; far = H.reach(); mw = k["mouth"]**.6
    def path(n, at, x, z): i = np.arange(n+1); return np.stack([smooth(i, at, x), smooth(i, at, z)], 1)
    def lay_(xz, pin=0): return [L.add(p, pin) for p in L.front(xz[:, 0], xz[:, 1])]
    def strip(out, ring, tag, closed=False):                                      # one row of quads between a loop and the next one in
        n = len(out) if closed else len(out)-1; L.Q += [(out[(i+1) % len(out)], out[i], ring[i], ring[(i+1) % len(out)]) for i in range(n)]; L.tag += [tag]*n
    def grid(I, tag):
        for r in range(len(I)-1):
            for q in range(len(I[0])-1): L.Q.append((I[r][q], I[r+1][q], I[r+1][q+1], I[r][q+1])); L.tag.append(tag)
    around = lambda th, z: L.cast(np.stack([np.sin(th)*.2, .005-np.cos(th)*.2, z], 1), np.stack([-np.sin(th), np.cos(th), 0*th], 1))
    between = lambda a, b, t: [L.add(p) for p in L.snap(lerp(P(a), P(b), t))]

    # The loops everything hangs on: round the eye, the mask round both eyes, over the nose and round the mouth to the chin.
    a = np.arange(ROUND)*2*math.pi/ROUND; o_ = H.lids(np.array([ex]))[:2]; tall, deep = max(.0215, float(o_[0][0])-ez+.0075), max(.0165, ez-float(o_[1][0])+.0070); E = lay_(np.stack([ex-np.cos(a)*np.where(np.cos(a) > 0, sl+.0074, sl+.0076), ez+np.sin(a)*np.where(np.sin(a) > 0, tall, deep)], 1)); top, low = 2, ROUND-2
    M = lay_(path(24, [0, 4, 8, 12, 14, 16, 18, 20, 22, 24], [0, .0165, .0360, .0545, .0610, .0605, .0550, .0430, .0290, .0170], [.0330, .0345, .0370, .0270, .0130, -.0020, -.0140, -.0215, -.0218, -.0168]))
    M += lay_(np.stack([np.linspace(.0170, 0, BRIDGE+1)[1:], np.linspace(-.0168, -.0140, BRIDGE+1)[1:]], 1))
    C = M[:-BRIDGE-2:-1]+lay_(path(18, [0, 2, 6, 9, 10, 12, 14, 16, 18], [.0170, .0270, .0415*mw, .0510*mw, .0515*mw, .0475*mw, .0380*mw, .0210*mw, 0], [-.0168, -.0250, -.0410, -.0590, -.0655, -.0790, -.0905, -.0990, -.1025])[1:])
    xb = np.linspace(0, 1, BRIDGE+1)[:-1]; B = []                                    # the bridge, between the eyes
    for i, z in enumerate(np.linspace(.0115, -.0060, SIDE_E+1)): e = E[(top-i) % ROUND]; p = P([e])[0]; B.append(lay_(np.stack([xb*p[0], lerp(z, p[2], xb**2)], 1))+[e])
    grid(B, '')
    L.loops = M+C                                                             # the two great loops keep their curve while the net between them settles
    inner = B[0][:-1]+[E[(top+i) % ROUND] for i in range(ROUND-SIDE_E+1)]+B[-1][-2::-1]; m1 = between(M, inner, .5); strip(m1, inner, ''); strip(M, m1, 'mask')

    # The eye: loops that close in on the lids.
    N = ROUND; u = -np.cos(a)*1.0; up = np.sin(a) >= -1e-9; x = ex+u*sl*.985; hi, lo, _ = H.lids(x); rim = np.stack([x, np.where(up, hi, lo)], 1); O = P(E)[:, [0, 2]]; mid = np.array([ex, ez])
    away = (rim-mid)/np.linalg.norm(rim-mid, axis=1, keepdims=True); prev = E
    for t_, how, tag in ((.66, 0, 'eye'), (.32, 0, 'eye'), (None, .0046, 'eye'), (None, .0022, 'lid'), (None, .0003, 'lid')):                    # two loops of socket, then the fold, the lid and its edge
        lid = lambda how: rim+away*how*(1-.58*np.abs(u)**4)[:, None]; xz = lerp(lid(.0046), O, t_) if t_ is not None else lid(how); ring_ = lay_(xz, .85 if t_ is None else .6 if t_ < .5 else 0); strip(prev, ring_, tag, True); prev = ring_
    back = np.stack([rim[:, 0], np.zeros(N), rim[:, 1]], 1); back[:, 1] = ey-np.sqrt(np.maximum((er+.0002)**2-(rim[:, 0]-ex)**2-(rim[:, 1]-ez)**2, 1e-8)); ring_ = [L.add(p, 1) for p in back]; strip(prev, ring_, 'lid', True)      # the lid's thickness, back to the ball

    # The ball of the nose: a strip over the tip and back along the underside, and beside it loops round the wing, its swell and the nostril.
    NZ = np.array([.0105, .0050, -.0008, -.0045, -.0080, -.0108, -.0132])+tz; b = len(NZ)-1; I = [[-1]*(BALL+1) for _ in NZ]; over = V(.0105, .0101, .0088, .0066, .0040)+tz; sx = V(.86, .97, 1.03, 1.06, 1.06, 1.03, .97)*wing; sz = V(.0058, .0028, -.0002, -.0030, -.0056, -.0080, -.0102)+tz; base_ = V(-.0132, -.0132, -.0130, -.0122, -.0102)+tz      # its outline is round
    for r, z in enumerate(NZ):
        g = np.linspace(0, 1, BALL+1); pts = L.front(g*sx[r], over if r == 0 else base_ if r == b else lerp(z, sz[r], g**2))
        if 3 <= r < b: y, z = [(tip+.0032*far, tz-.0076), (tip+.0100*far, tz-.0098), (tip+FOOT*far, tz-.0108)][r-3]; pts[:2] = L.snap([(0, y, z), (SEP[r-3], y, z)])
        for q in range(BALL+1):
            if not (0 < r < b and 1 < q < BALL): I[r][q] = L.add(pts[q], PIN if q == 1 and 3 <= r < b else 0)
    grid([row[:2] for row in I], 'nose'); h, m_ = b, BALL-1
    out = [I[h-i][1] for i in range(h+1)]+[I[0][1+i] for i in range(1, m_+1)]+[I[i][BALL] for i in range(1, h+1)]+[I[b][BALL-i] for i in range(1, m_)]; N = len(out); O = P(out); hub = V(.0105*w, tip+.0140*far, tz-.0030); hole, gap = H.nares()
    away = lambda p: (p-hub)/np.linalg.norm(p-hub, axis=1, keepdims=True); look = unit_(V(.50, -.45, -.74)); e1 = unit_(np.cross(V(0, 0, 1), look)); e2 = np.cross(look, e1); e1 = e1 if e1[0] > 0 else -e1; e2 = e2 if e2[2] > 0 else -e2
    flat = np.stack([(O-hub)@e1, (O-hub)@e2], 1); ang = np.unwrap(np.arctan2(flat[:, 1], flat[:, 0])); even = ang.mean()+np.sign(ang[-1]-ang[0])*(np.arange(N)-(N-1)/2)*2*math.pi/N; ang = .35*ang+.65*even
    def under(f):                                                             # onto the underside from just below it; a point that would start in the lip comes forward
        p = np.stack([hole[0]+gap[0]*f*np.cos(ang), hole[1]-gap[1]*f*np.sin(ang), np.full(N, tz-.0122)], 1).astype(np.float32)
        for _ in range(12): p[:, 1] -= np.clip(.0006-L.f(p), 0, .002)
        for _ in range(30): p[:, 2] = np.minimum(p[:, 2]+np.clip(L.f(p), -.0004, .003)*.5, tz-.0035)
        return p
    rim, prev, d0 = under(RIM), out, away(O); d1 = away(rim)
    for f in (.20, .48, .78): d = d0*(1-f)+d1*f; d /= np.linalg.norm(d, axis=1, keepdims=True); ring_ = [L.add(p) for p in (L.cast(hub+d*.024, -d) if f < .7 else L.snap(P(prev)*.45+rim*.55))]; strip(prev, ring_, 'nose', True); prev = ring_
    for pp, tag in ((rim, 'nose'), (under(.72), 'in')): ring_ = [L.add(p, .9) for p in pp]; strip(prev, ring_, tag, True); prev = ring_
    q = [q[::-1] for q in strips(prev)]; L.Q += q; L.tag += ['in']*len(q)

    # Round the mouth: every loop runs from under the nose, past the corner, to the chin.
    base = I[b]; R_ = path(12, [0, 2, 4, 6, 8, 10, 12], [wing*.97, .0335*mw, .0430*mw, .0415*mw, .0325*mw, .0175*mw, 0], [tz-.0102, -.0465, -.0610, -.0740, -.0840, -.0900, -.0920]); R = base+lay_(R_[1:])
    Y = I[0]+[I[i][BALL] for i in range(1, b+1)]+R[BALL+1:]; c1 = between(C, Y, .6); strip(c1, Y, ''); strip(C, c1, 'muzzle')
    N = len(R); a = np.arange(N)/(N-1)*math.pi; cx, cz = H.mouth(np.zeros((1, 3), np.float32)+V(.01, -.09, -.06))[:2]
    x = np.sin(a)*cx; x = np.minimum(x, cx*.999); q0 = np.stack([x, 0*x-.09, 0*x], 1).astype(np.float32); m = H.mouth(q0); hu, hl, line = m[5], m[6], m[2]; up = a <= math.pi/2+1e-6; O = P(R)[:, [0, 2]]
    edge = np.stack([x+.0012*np.sin(a)**6, line+np.where(up, hu+.0002, -hl-.0002)], 1); prev = R; L.mouth = []; L.side = {}
    for t_, how, tag in ((.72, 0, 'mouth'), (.46, 0, 'mouth'), (.22, 0, 'mouth'), (None, 1.0, 'mouth'), (None, .52, 'lips'), (None, .06, 'lips')):
        xz = lerp(edge, O, t_) if t_ is not None else np.stack([x+.0012*how*np.sin(a)**6, line+np.where(np.arange(N) == N//2, 0, np.where(up, 1, -1))*(np.abs(edge[:, 1]-line)*how if how > .1 else .00004)], 1); ring_ = lay_(xz, 0 if t_ else 1 if how < .1 else .9); L.mouth.append(ring_)
        if t_ is None and how < .1:                                            # the two lips meet at one depth, so nothing shows between them
            for i in range(N//2): y = (L.P[ring_[i]][1]+L.P[ring_[N-1-i]][1])/2; L.P[ring_[i]][1] = L.P[ring_[N-1-i]][1] = y
        strip(prev, ring_, tag); prev = ring_
        if t_ is None: L.side.update({r: 0 if i == N//2 else 1 if up[i] else -1 for i, r in enumerate(ring_)})      # which lip a point is on: the net knows, whatever the sculpt does under it
    side = np.where(np.arange(N) == N//2, 0, np.where(up, 1, -1))
    for y, s_, gap in ((.0030, .985, .00004), (.0140, .86, .0040), (.0230, .74, .0060)):                         # and in, behind the lips, so a mouth can open: a pocket that never crosses its own line
        pp = P(L.mouth[-1]); xi = pp[:, 0]*s_; ln = H.mouth(np.stack([xi, 0*xi-.09, 0*xi], 1).astype(np.float32))[2]; pp = np.stack([xi, pp[:, 1]+y, ln+side*gap*(.35+.65*np.cos(a)**2)], 1); ring_ = [L.add(p, 2) for p in pp]; strip(prev, ring_, 'in'); prev = ring_; L.side.update({r: 0 if i == N//2 else 1 if up[i] else -1 for i, r in enumerate(ring_)})
    q = [(prev[N-1-i], prev[N-2-i], prev[i+1], prev[i]) for i in range(N//2-1)]; L.Q += q; L.tag += ['in']*len(q)                  # its back wall

    # The cheekbone: a patch in the fork between the mask and the loop that runs to the chin.
    fork, i1, j1 = len(M)-1-BRIDGE, 4, 5; pm, pc = P([M[fork-i] for i in range(i1+1)]), P([C[BRIDGE+j] for j in range(j1+1)]); W = [[M[fork-i] if j == 0 else C[BRIDGE+j] if i == 0 else L.add(L.snap([pm[i]+pc[j]-pm[0]])[0]) for i in range(i1+1)] for j in range(j1+1)]; grid(W, 'cheek')
    O = M[:fork-i1+1]+[W[j][i1] for j in range(1, j1+1)]+[W[j1][i] for i in range(i1-1, -1, -1)]+C[BRIDGE+j1+1:]

    # The rest of the head: rows and columns round the face's outline, from the hairline to the edge of the jaw.
    down = len(O)-1-2*ACROSS; nr = CAP+down+UNDER+NECK+1; t = np.linspace(0, 1, down+1); az = np.linspace(0, math.pi, COLS+1); G = np.zeros((nr, COLS+1, 3)); th_ = smooth(t, [0, .5, 1], [1.12, 1.42, 1.22]); z_, zb = lerp(.066, -.074, t), lerp(.055, -.056, t)
    for r in range(down+1):
        g = np.arange(COLS-ACROSS+1)/(COLS-ACROSS); G[CAP+r, ACROSS:] = around(lerp(th_[r], math.pi, g), lerp(z_[r], zb[r], g**1.3))
        if r in (0, down): g = np.arange(ACROSS)/ACROSS; G[CAP+r, :ACROSS] = around(g*th_[r], lerp(.070 if r == 0 else -.1085, z_[r], g**(2 if r == 0 else 1.5)))
    c = V(0, .012, .030); ring = G[CAP]-c; el = np.arctan2(ring[:, 2], np.hypot(ring[:, 0], ring[:, 1])); az0 = np.arctan2(ring[:, 0], -ring[:, 1])               # over the crown, on rays from the middle of the skull
    u = np.arange(COLS+1); at = [0, TURN, TURN+DEEP//2, TURN+DEEP, COLS]; box = np.stack([smooth(u, at, [0, .042, .056, .044, 0]), smooth(u, at, [-.060, -.049, .006, .062, .074]), .056+0*u], 1); box /= np.linalg.norm(box, axis=1, keepdims=True); low = ring/np.linalg.norm(ring, axis=1, keepdims=True)
    def out_(d): d = d/np.linalg.norm(d, axis=1, keepdims=True); return L.cast(c+d*.2, -d)
    for r in range(CAP): G[r] = out_(lerp(box, low, r/CAP))
    def neck(z): d = np.stack([np.sin(az), -np.cos(az), 0*az], 1); return L.cast(np.stack([0*az, 0*az+.030+(-.10-z)*.14, 0*az+z], 1)+d*.13, -d)
    n0, jaw = neck(-.128), CAP+down
    for i in range(1, UNDER+1): G[jaw+i] = L.snap(lerp(G[jaw], n0, i/UNDER))
    for i in range(1, NECK+1): G[jaw+UNDER+i] = neck(lerp(-.128, -.186, i/NECK))
    G[:, 0, 0] = 0; G[:, -1, 0] = 0; I = [[-1 if CAP < r < jaw and q < ACROSS else L.add(G[r, q]) for q in range(COLS+1)] for r in range(nr)]
    lid = [I[0][:TURN+1]]                                                      # the brow's columns run straight on over the top and down the back, and turn at four corners, as on a box
    for i in range(1, DEEP):
        s, g = i/DEEP, np.arange(TURN)/TURN; A, B_ = box[:TURN], box[COLS:COLS-TURN:-1]; side = box[TURN+i]*V(0, 1, 1)*(1-g[:, None])+box[TURN+i]*g[:, None]; lid.append([L.add(p) for p in out_(side+(lerp(A, B_, s)-lerp(lerp(A[0], box[TURN], g[:, None]), lerp(B_[0], box[TURN+DEEP], g[:, None]), s))*.5)]+[I[0][TURN+i]])
    lid.append(I[0][COLS-TURN:][::-1]); grid(lid[::-1], '')
    grid(I[:CAP+1], ''); grid([row[ACROSS:] for row in I[CAP:jaw+1]], ''); grid(I[jaw:], '')
    F = I[CAP][:ACROSS+1]+[I[CAP+r][ACROSS] for r in range(1, down+1)]+I[jaw][:ACROSS][::-1]; f1, f2 = between(F, O, .36), between(F, O, .70); strip(F, f1, 'jaw'); strip(f1, f2, ''); strip(f2, O, '')
    for i in range(len(L.P)):
        if abs(L.P[i][0]) < 1e-5: L.P[i][0] = 0
    return L


def pocket(H, q):
    """Which points (the sculpt's proportions, mirrored) are the inside of the mouth: in the head, behind the lips."""
    return (H.form_q(q, False) < -.0016) & (q[:, 0] < .034*H.k["mouth"]) & (np.abs(q[:, 2]+.059) < .014) & (q[:, 1] < -.040)


def nostril(H, q):
    """How far up inside a nostril each point is, 0 on the face to 1 in the dark (the sculpt's proportions, mirrored)."""
    c, r = H.nares(); d = np.linalg.norm((q-c)/r, axis=1)
    return np.clip((q[:, 2]-c[2]+.0004)/.0014, 0, 1)*(d < 1.30)


def front(H, x): return Lay(H).cast(np.stack([np.abs(x), 0*x-.13, 0*x-.0592], 1).astype(np.float32), np.tile(V(0, 1, 0), (len(x), 1)))[:, 1].min()      # how far forward the lips come


def tongue(H):
    """A tongue lying in the floor of the mouth, a soft closed form with a furrow down it: points in head metres, and quads. It goes down with the jaw."""
    n, m = 16, 9; a = np.arange(n)*2*math.pi/n; t = np.linspace(-1, 1, m)*.985; w = np.sqrt(1-np.abs(t)**2.6); x = np.outer(w, np.cos(a))*.0125*H.k["mouth"]; z = np.outer(w**.6, np.sin(a))*.0017-.0626; z = z-.0007*np.exp(-(x/.0022)**2)*(np.sin(a) > 0)
    y = front(H, np.linspace(-.02, .02, 21))+.0205+.0042*t[:, None]+.30*np.abs(x); P = np.stack([x, y, z], 2).reshape(-1, 3).astype(np.float32); Q = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m-1) for j in range(n)]; p = P.copy()
    for _ in range(12): p += P-H.own(p)
    return p, Q


def row(H, n):
    """Along the upper teeth: -1 to 1, how far out, and 1 in the gap between two. The middle pair is widest."""
    u = np.linspace(-1, 1, n); x = u*.0268*H.k["mouth"]; edge = np.cumsum([0, .0064, .0050, .0054, .0052, .0056]); near = np.abs(np.abs(x)[:, None]-edge*H.k["mouth"]).min(1); return u, x, np.clip(1-near/.00075, 0, 1)


def enamel(H, n=161):
    """The color of each point of `teeth`: warm white, darker in the gaps and toward the back, gum along the top."""
    u, _, notch = row(H, n); tone = np.array([.70, .63, .52])*(1-.42*np.clip(np.abs(u)-.35, 0, 1)-.62*notch)[:, None]*(1, 1, 1); gum = np.tile([.36, .125, .115], (n, 1)); at = [1, .12, 0, 0, 0, .12, 1]
    return np.concatenate([np.concatenate([gum*w+tone*(1-w), np.ones((n, 1))], 1) for w in at]).astype(np.float32)


def teeth(H):
    """The upper row as one bowed, closed band with a notch between each pair: points in head metres, and quads."""
    n, m = 161, 7; u, x, notch = row(H, n); y = front(H, x)+.0134+.0165*np.abs(u)**2.4
    ring = [(.0000, .0070), (.0000, .0010), (.0002, -.0026), (.0011, -.0036), (.0030, -.0030), (.0034, .0010), (.0034, .0070)]; P = np.concatenate([np.stack([x, y+a+.0007*notch*(j < 4), 0*x-.0561+b+(.0007*notch+.0012*u**2)*(j in (2, 3, 4))], 1) for j, (a, b) in enumerate(ring)]).astype(np.float32)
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
    count = {}; [count.__setitem__(e, count.get(e, 0)+1) for q in Q for e in [tuple(sorted((q[i], q[(i+1) % 4]))) for i in range(4)]]; rim = np.zeros(len(P), bool); rim[[i for e, c in count.items() if c == 1 for i in e]] = True; free &= ~(rim & ~mid) & (P[:, 2] > low_+.002)
    for _ in range(n):
        s = np.zeros_like(P); np.add.at(s, a[:, 0], P[a[:, 1]]); m = s/deg[:, None]; m[mid, 0] = 0; N = P.copy(); N[free] += (m-P)[free]*k; N[free] = L.snap(N[free], 3); N[mid, 0] = 0; P = N
    return P


def ease(P, Q, times=40):
    """Where faces round the nose turn back on their neighbors, pass through one another or are crushed, let the net go slack there until they lie flat."""
    q = np.array(Q); a = np.array([(f[i], f[(i+1) % 4]) for f in Q for i in range(4)]); own = np.repeat(np.arange(len(Q)), 4); e = np.sort(a, 1); o = np.lexsort(e.T[::-1]); same = (e[o[1:]] == e[o[:-1]]).all(1); one, two = own[o[1:][same]], own[o[:-1][same]]
    link = np.unique(np.concatenate([a, a[:, ::-1]]), axis=0); deg = np.bincount(link[:, 0], minlength=len(P))[:, None]; mid = np.abs(P[:, 0]) < 1e-7; c = P[q].mean(1); near = (np.abs(c[:, 0]) < .026) & (c[:, 2] > -.052) & (c[:, 2] < -.010) & (c[:, 1] < -.068)
    last, more = None, 4                                                       # once clean, a few more passes over the same faces, so none is left just touching
    for _ in range(times):
        n = np.cross(P[q[:, 2]]-P[q[:, 0]], P[q[:, 3]]-P[q[:, 1]]); size = np.linalg.norm(n, axis=1); n = n/np.maximum(size, 1e-12)[:, None]; bad = near & (size < 7e-8); k = near[one] & near[two] & ((n[one]*n[two]).sum(1) < -.35); bad[one[k]] = True; bad[two[k]] = True
        at = np.nonzero(near)[0]; tree = BVHTree.FromPolygons([tuple(v) for v in P*100], [Q[i] for i in at])
        for i, j in tree.overlap(tree):
            if i < j and not set(Q[at[i]]) & set(Q[at[j]]): bad[at[i]] = bad[at[j]] = True
        if bad.any(): last = bad if last is None else last | bad
        elif last is None or not more: break
        else: bad, more = last, more-1
        w = np.zeros(len(P)); w[q[bad].ravel()] = .6; m = np.zeros_like(P); np.add.at(m, link[:, 0], P[link[:, 1]]); P = P+(m/deg-P)*w[:, None]; P[mid, 0] = 0
    return P


def part(H, q, v):
    """Height off the lip line for points `q` (the sculpt's proportions), with its sign from the net: a point of the upper lip stays above and
    one of the lower goes with the jaw, so neighbors never part in a zigzag (owner: "seperating polygons for the mouth")."""
    if getattr(H, "lips", None) is None: return v
    at, side = H.lips; tree = KDTree(len(at)); [tree.insert(p, i) for i, p in enumerate(at.tolist())]; tree.balance(); v = np.array(v, float)
    for i in np.nonzero((q[:, 1] < -.03) & (np.abs(v) < .012))[0]:
        _, j, d = tree.find(q[i].tolist())
        if d is not None and d < 2e-4: v[i] = np.sign(side[j])*max(abs(v[i]), 1e-4)
    return v


def loosen(P, Q, tags, times=60):
    """A wide open eye can pinch a face of its socket against the lid, or fold it: let those few go slack until they have room. The lid itself stays."""
    q = np.array(Q); t = np.array(tags); eye = t == 'eye'; a = np.array([(f[i], f[(i+1) % 4]) for f in Q for i in range(4)]); link = np.unique(np.concatenate([a, a[:, ::-1]]), axis=0); deg = np.bincount(link[:, 0], minlength=len(P))[:, None]; hold = np.zeros(len(P), bool); hold[q[t == 'lid'].ravel()] = True; last = np.zeros(len(q), bool)
    for _ in range(times):
        n = np.cross(P[q[:, 2]]-P[q[:, 0]], P[q[:, 3]]-P[q[:, 1]]); size = np.linalg.norm(n, axis=1); at = np.zeros_like(P); [np.add.at(at, q[:, i], n) for i in range(4)]; to_ = at[q].sum(1)
        back = (n*to_).sum(1) < .35*size*np.linalg.norm(to_, axis=1); bad = eye & ((size < .15*np.median(size[eye])) | back)      # crushed, or folded back over the one beside it
        if not bad.any(): break
        last |= bad; w = np.zeros(len(P)); w[q[last].ravel()] = .5; w[hold] = 0; m = np.zeros_like(P); np.add.at(m, link[:, 0], P[link[:, 1]]); P = P+(m/deg-P)*w[:, None]
        for g in (-1, 1):                                                      # and step back from the lid, down its own slope, so the strip beside it keeps a width
            lid, i = hold & (P[:, 0]*g > 0), np.nonzero((w > 0) & (P[:, 0]*g > 0))[0]
            if not len(i) or not lid.any(): continue
            c = (P[lid].min(0)+P[lid].max(0))/2; o = (P[i]-c)*V(1, 0, 1); o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9); to = np.zeros((len(i), 3)); far = np.zeros(len(i))
            for n_, j in enumerate(i): e = link[link[:, 0] == j, 1]; r = P[e]-P[j]; ahead = r@o[n_]; b = ahead.argmax(); to[n_] = r[b]/max(np.linalg.norm(r[b]), 1e-9) if ahead[b] > 0 else 0; far[n_] = np.linalg.norm(r[b])
            P[i] += to*np.clip((far-.0006)*.25, 0, .00005)[:, None]
    return P


def whole(P, Q):
    """Mirror the half onto the other side, sharing the midline."""
    n = len(P); mid = np.abs(P[:, 0]) < 1e-6; to = np.where(mid, np.arange(n), 0); to[~mid] = n+np.arange((~mid).sum()); return np.concatenate([P, P[~mid]*V(-1, 1, 1)]), list(Q)+[tuple(int(to[i]) for i in q[::-1]) for q in Q]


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
    L = build(H); P, Q, pin = np.array(L.P), L.Q, np.array(L.pin); held = pin.copy(); held[L.loops] = .6; held[np.abs(P[:, 0]) < 1e-7] = pin[np.abs(P[:, 0]) < 1e-7]; P = relax(L, P, Q, held, 14)
    side = np.array([[L.side.get(i, 0)] for i in range(len(P))], float)
    for _ in range(fine):
        side = split(side, Q, pin, 0)[0]; P, Q, pin = split(P, Q, pin, 0); P[np.abs(P[:, 0]) < 1e-7, 0] = 0; keep = pin < .99; P[keep] = L.snap(P[keep], 4); P = relax(L, P, Q, pin, 4, .4)
    P = ease(P, Q)
    H.loops = list(L.tag)
    for _ in range(fine): H.loops = [t for t in H.loops for _ in range(4)]
    P = loosen(P, Q, H.loops)
    P[np.abs(P[:, 0]) < 1e-6, 0] = 0; e, Qe = ear(H); n = len(P); P = np.concatenate([P, e]); side = np.concatenate([side[:, 0], np.zeros(len(e))]); side = np.concatenate([side, side[np.abs(P[:, 0]) >= 1e-6]]); tags = H.loops+['ear']*len(Qe); tags = tags+tags; Q = list(Q)+[tuple(i+n for i in q) for q in Qe]
    P, Q = whole(P, Q); p = P.astype(np.float32).copy()
    for _ in range(12): p += P-H.own(p)                                      # out of the sculpt's proportions and into this leader's
    p = loosen(p, Q, tags).astype(np.float32); on = np.abs(side) > .01; H.lips = H.own(p)[on], side[on]
    return p, Q
