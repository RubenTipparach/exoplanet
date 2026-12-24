"""The seven leaders, each in a place of their own (openspec change factions).

It owns docs/mockups/people/<faction>-place.webp and -person.webp (two plates of one Cycles render, layered by the Factions
page) and <faction>.webp (the head and shoulders used on buttons and panels). A leader is one function: a face, a pose, an
outfit made for that person and nobody else, and the scene. An outfit is gear: suits, seals, plates and instruments that come from
what the faction does and believes, never from a nation or a body (CLAUDE.md sections 1 and 7). Sculptors are in leader_kit.py and scene_kit.py.

Run: /opt/blender/blender -b --factory-startup -P tools/blender/build_leaders.py -- [--look] faction ...
`--fit` only measures what runs into skin (leader_fit.py; every run does it too), `--place` renders the place alone,
`--close x,y,z` looks at one spot, `--look` is a quick small picture in the scratch folder named by EXO_LOOK. One leader a run, so they can run side by side.
"""
import json, math, os, sys
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leader_kit as K
from leader_kit import *
from scene_kit import *
from leader_fit import clashes

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F = {f["id"]: f for f in json.load(open(os.path.join(ROOT, "data/factions.json")))["factions"]}
LO, HI = (-.80, -.62, -.01), (.80, .46, 1.78)


def wear(name, field, mat, paint=None, h=.0045, lo=LO, hi=HI): return grow(name, field, lo, hi, h, mat, paint)
def shell(d, t): return np.abs(d)-t
def tint(P, base): return np.repeat((lin(base) if isinstance(base, str) else base)[None], len(P), 0)
def where(c, col, w): w = np.clip(w, 0, 1)[:, None]; return c*(1-w)+(lin(col) if isinstance(col, str) else col)*w


def sleeve(B, p, g, r0, r1, r2, fold=.006, past=0.0):
    """Cloth round an arm: r0 at the shoulder, r1 at the elbow, r2 at the wrist, bunched where the arm bends."""
    sh, (el, wr) = B.shoulder(g), B.arms[g]; end = wr+unit(wr-el)*past; d = join(bone(p, sh, el, r0, r1), bone(p, el, end, r1, r2), .03); ax = unit(wr-el)
    return d-creases(p, el, unit(el-sh)+ax, fold, reach=.13)-creases(p, el*.35+wr*.65, ax, fold*.6, reach=.09, f=1.3)-creases(p, sh*.7+el*.3, unit(el-sh), fold*.4, reach=.10, f=.8)


def cuff(B, p, g, r, half, t=.004, at=0.0):
    el, wr = B.arms[g]; ax = unit(wr-el); q = p-wr-ax*at; u = q@ax; return np.maximum(np.abs(np.linalg.norm(q-u[:, None]*ax, axis=1)-r)-t, np.abs(u)-half)


UNDER = {"boot", "sole", "bootpart", "slacks", "hose", "trews", "suit", "wade", "wraps", "shinbar"}                                            # what is worn next to the leg and foot
IN_HAND = {"charter": {1: ("token",)}, "understory": {-1: ("horn", "bell", "wrap"), 1: ("pet",)}, "halden": {-1: ("handle", "knurl", "jaw")}, "watch": {-1: ("bail", "base", "roof", "pane", "guard", "flame")}, "archive": {-1: ("relic", "vein")}, "tidewright": {-1: ("hook", "grip", "iron", "ferrule", "float", "glowfloat", "fline")}, "quorum": {}, "loft": {-1: ("line", "linegrip", "lineend")}, "sixth": {1: ("mask", "maskbolt", "maskbar", "maskfilter", "maskhandle", "slit")}}      # what the rig hangs on a hand
HELD = {"token", "horn", "handle", "knurl", "bail", "relic", "vein", "hook", "grip", "wrap", "pet", "line", "linegrip", "maskhandle"}                      # what a hand closes round


def hands(B, skin, pose, fat=1.0, size=1.04, nail=None, paint=None, under=0):
    """Both bare hands with the forearm's end, posed by {g: (fingers, palm, options)}. `under` sinks that end into a bare arm sculpted apart."""
    m = skin_mat(.5); nm = flat("nail", lin(skin)*V(1.15, .95, .92) if nail is None else nail, .3)
    for g, (d, n, o) in pose.items():
        el, wr = B.arms[g]; o = dict(o); o.setdefault("size", size); o.setdefault("fat", fat); c0 = lin(skin); D, N, T = hand_at(g, wr, d, n)
        K.GRIPS[g] = (wr, joints(g, wr, d, n, **o))
        def col(P, N=N, c0=c0): c = tint(P, c0); w = np.clip(((P-wr)@N)*40+.2, 0, 1); c = where(c, np.minimum(c0*V(1.25, 1.05, .98)+.03, 1), w*.45); return paint(P, c, g) if paint else c
        K.SKINS.append(("hand", lambda p, g=g, wr=wr, d=d, n=n, o=o: hand(p, g, wr, d, n, **o), lambda p, wr=wr, D=D: (p-wr)@D-.045, set(HELD)))
        grow("hand", lambda p: join(hand(p, g, wr, d, n, **o), B.fore(p, g), .02)+under*step(.045, .085, -(p-wr)@unit(wr-el)), np.minimum(wr, el)-.24, np.maximum(wr, el)+.24, .0026, m, col); nails(g, wr, d, n, nm, **o)


def fitted(f, over, under, region, k=.006):
    """A panel laid on cloth or leather f: from `under` inside it to `over` outside, cut to a region."""
    return meet(np.maximum(f-over, -f-under), region, k)


def shod(B, mat, sole, over=.007, top=.17, edge=.006, crush=.004, paint=None, sole_paint=None):
    """A pair of shoes or boots, each on its own sole."""
    for g in (-1, 1):
        a = B.legs[g][1]; k = B.legs[g][0]; lo, hi = (min(a[0], k[0])-.17, min(a[1], k[1])-.24, -.004), (max(a[0], k[0])+.17, max(a[1], k[1])+.17, top+.02)
        wear("boot", lambda p, g=g: B.shoe(p, g, over, top, crush), mat, paint, .0030, lo, hi); wear("sole", lambda p, g=g: B.sole(p, g, over+edge), sole, sole_paint, .0030, lo, (hi[0], hi[1], .08))
        K.SKINS.append(("foot", lambda p, g=g: B.tread(p, g)-over, lambda p: min(top, .24)-.02-p[:, 2], UNDER))


def calves(B, own=()):
    """Tell the fit check where the legs are, for everything that hangs over them."""
    for g in (-1, 1): K.SKINS.append(("leg", lambda p, g=g: B.limb_leg(p, g), lambda p: .47-p[:, 2], {*UNDER, *own}))


def ring_band(name, c, M, r, h, t, mat, n=96, wob=None):
    """A hoop of flat stock: radius, height, thickness, on the axes of M."""
    a = np.arange(n)*2*math.pi/n; w = wob(a) if wob else 0*a; P = [np.stack([(r+dr)*np.cos(a), (r+dr)*np.sin(a), z+w], 1)@np.asarray(M).T+np.asarray(c) for dr, z in ((0, -h/2), (t, -h/2), (t, h/2), (0, h/2))]; return put(name, np.concatenate(P), [(k*n+i, k*n+(i+1) % n, ((k+1) % 4)*n+(i+1) % n, ((k+1) % 4)*n+i) for k in range(4) for i in range(n)], mat, smooth=False)


# ---- Gear: what people who lived on a ship wear where others wore buttons and lace
def composite(name, col, rough=.42, coat=.35):
    """Molded plate, scuffed: hard, smooth, slightly uneven in its shine."""
    m = Mat(name, col, rough, coat=coat); n = m.noise(11, 8); m.shade(n, .78, 1.10).rough(n, rough+.14, rough-.06); return m.bump(m.noise(90, 5), .0005, .35).m


def weave(name, col=None, rough=.55, coat=.12):
    """Suit fabric: close, smooth, a little shiny."""
    m = Mat(name, col, rough, sheen=.25, coat=coat); m.shade(m.noise(12, 6), .84, 1.10); m.bump(m.noise(24, 5), .0022, .45); return m.bump(m.math("MULTIPLY", m.wave(70, "DIAGONAL"), m.wave(70, "Z")), .0005, .6).m


def clear(H, p, gap=.012): return gap-H.skin(H.loc(p))*H.size                                      # keeps a thing `gap` metres off the face and neck


def undersuit(B, H, mat, paint=None, r=(.064, .053, .041), fat=.011, low=.88, fold=.004, past=-.012):
    """A close suit from the neck seal to the hips, sleeves and all. Returns its field."""
    a = B.arm; d = lambda p: join(join(B.trunk(p)-fat, sleeve(B, p, -1, *(x*a for x in r), fold, past), .035), sleeve(B, p, 1, *(x*a for x in r), fold, past), .035)
    wear("shirt", lambda p: np.maximum.reduce([d(p), low-p[:, 2], clear(H, p, .009)]), mat, paint, .0040); seal(H, d); return d


def seal(H, d, gap=.011, r=.0046):
    """The rolled rim a close suit ends in: a cord laid where cloth `d` comes within `gap` of the neck, so the edge is a made thing."""
    a = np.linspace(-math.pi, math.pi, 120, endpoint=False); out = np.stack([np.sin(a), -np.cos(a), 0*a], 1).astype(np.float32); c = H.at+H.R@V(0, .012, -.175)*H.size; p = np.repeat(c[None].astype(np.float32), 120, 0)+out*.07
    for _ in range(90):                                                         # out from the neck by its own field, up or down by the cloth's
        p = p+out*np.clip(gap-H.throat(mirror(H.own(H.loc(p))))*H.size, -.004, .004)[:, None]*.6; p[:, 2] -= np.clip(d(p), -.004, .004)*.6
    for _ in range(6): p = (np.roll(p, 1, 0)+2*p+np.roll(p, -1, 0))/4
    tube("seal", p, r, composite("sealring", "#2c2f33", .5), True)


def wrap(H, mat, z0, z1, over=.013):
    """A soft roll-neck that lies on the throat: it covers the edge where a coat or suit is cut clear of the neck."""
    top = lambda p: p[:, 2]-z1-.35*np.clip(p[:, 1]+.03, 0, .07)
    wear("neckwrap", lambda p: meet(np.maximum(-clear(H, p, over+.0015*np.sin(p[:, 2]*420)), clear(H, p, .0005)), np.maximum.reduce([z0-p[:, 2], top(p), np.hypot(p[:, 0], p[:, 1]-.022)-.150]), .005), mat, None, .0032, (-.17, -.17, z0-.02), (.17, .20, z1+.06))


def neck(H, mat, r=.098, z0=1.40, z1=1.485, flare=.012, t=.0070, back=.030, lit=None, open_=0):
    """A hard ring that a helmet would lock to, higher behind, with a light in its rim."""
    def f(p): u = np.clip((p[:, 2]-z0)/(z1-z0), 0, 1.4); a = np.arctan2(p[:, 0], -(p[:, 1]-.022)); d = np.hypot(p[:, 0]/1.05, p[:, 1]-.022)-(r+flare*u); return np.maximum(meet(shell(d, t), np.maximum(z0-p[:, 2], p[:, 2]-z1-back*step(.5, 2.4, np.abs(a))), .005), np.maximum(clear(H, p), (open_-np.abs(a))*.1))
    wear("neckring", f, mat, None, .0036, (-.20, -.17, z0-.02), (.20, .20, z1+back+.03))
    if lit: a = np.linspace(-math.pi+open_*0, math.pi, 100); a = a[np.abs(a) > open_+.06]; rr = r+flare*(1+back/(z1-z0)*step(.5, 2.4, np.abs(a)))+t+.0004; tube("necklight", np.stack([rr*1.05*np.sin(a), .022-rr*np.cos(a), z1-.012+back*step(.5, 2.4, np.abs(a))], 1), .0021, lit)
    return f


def litline(f, pts, mat, r=.0018, d=(0, 1, 0), name="seam"): tube(name, drop(f, np.asarray(pts, np.float32), d, .0007), r, mat)


def screen(f, at, half, marks, d=(0, 1, 0), case=None, turn=0.0):
    """An instrument on a suit: a dark pane in a case, with lit marks [(across, up, half width, half height, material)] in it."""
    c = drop(f, np.array([at], np.float32), d, .002)[0]; n = normal(f, c[None], .014)[0]; X = unit(np.cross((0, 0, 1), n)); M = np.stack([X, -n, np.cross(X, -n)], 1)@rot(0, turn, 0); w, h = half; box("screen", c+n*.002, (w+.006, .0065, h+.006), case or composite("case", "#22262b"), .0035, M); box("screen", c+n*.0088, (w, .0008, h), flat("pane", "#050b10", .12, coat=1), 0, M)
    by = {}; [by.setdefault(m, []).append((u, v, a, b)) for u, v, a, b, m in marks]
    for m, q in by.items(): q = np.array(q); V_ = boxes("readout", np.stack([q[:, 0]*w, 0*q[:, 0]-.0004, q[:, 1]*h], 1), np.stack([q[:, 2]*w, 0*q[:, 0]+.0006, q[:, 3]*h], 1), m); v = np.empty(len(V_.data.vertices)*3, np.float32); V_.data.vertices.foreach_get("co", v); V_.data.vertices.foreach_set("co", (v.reshape(-1, 3)@M.T.astype(np.float32)+(c+n*.0100).astype(np.float32)).ravel()); V_.data.update()
    return c, n


def outer_arm(B, g, t, fore=True):
    """A point beside the arm on its outer side, and the direction in to it."""
    sh, (el, wr) = B.shoulder(g), B.arms[g]; a, b = (el, wr) if fore else (sh, el); ax = unit(b-a); o = V(g*1.0, -.45, .35); o = unit(o-ax*(o@ax)); return a+(b-a)*t+o*.20, -o


def strut(name, a, b, r, rod, body):
    """A piston: a bright rod running into a fatter body, an eye at each end."""
    a, b = V(*a), V(*b); m = a+(b-a)*.48; tube(name, [a, b], r*.55, rod); tube(name, [m, b], r, body); ring_band(name, m, frame(b-a), r, .012, .003, rod, 24); balls(name, [a, b], r*1.25, body, 14)


# ---------------------------------------------------------------- Meridian Charter: arbiters, votes, records kept in the open
def charter():
    S = "#8a5a3c"; B = Body({-1: ((-.335, -.050, 1.140), (-.300, -.290, 1.235)), 1: ((.300, .020, 1.110), (.130, -.257, 1.090))}, wide=1.02, deep=1.12, belly=.85, bust=1.0, hips=1.12, arm=1.08, leg=1.06, rise=.030, skirt=(.13, .275))
    H = Head((0, -.045, 1.652), (-.12, .02, .04), 1.13, wide=.98, long=1.08, jaw=.93, chin=1.0, cheek=1.02, full=1, jowl=0, nose=.88, nose_w=1.12, lips=1.35, upper=.80, lower=1.12, bow=.5, mouth=1.10, eye=1.12, lid=.30, smile=.10, beam=(.92, 1.05), age=.62, brow=.7, lift=(2.6, .2), grin=(-.6, 1.0), bag=.45, brow_w=1.05, form=1).build(S, "#5a321a", "#9a3f38", marks=[([(.0245, -.0440)], .0013, (.30, .18, .14), .95)]); H.brows("#3a302c", .8); H.lashes(1.1)
    hm, gm = hair_mat("#1c1614"), hair_mat("#b9b4ad"); gold, blue, cream = metal("gold", "#d9a441"), cloth("blue", "#24507e", 380), cloth("cream", "#e9e2cf", 300, bump=.0004)
    cap(H, "hair", hm, lambda p: H.line(p, .0), (0, .93, -.36), lambda p: .0120+.0190*np.clip((p[:, 2]-.020)/.060, 0, 1)*np.clip((.115-p[:, 1])/.050, .35, 1), grey=("#b9b4ad", lambda p: (p[:, 0] < -.018) & (p[:, 0] > -.040) & (p[:, 2] > .02)), wide=.0100, fade=.017, turn=.9, cols=420, rows=40, seed=1)      # swept back off the brow in one deep wave
    for k, (z, r) in enumerate(((.150, .062), (.186, .050), (.216, .034))):                      # her hair is wound in three coils, a gold pin through them
        a = np.linspace(0, 6.4, 90); c = H.out(np.stack([r*np.cos(a), .042+r*np.sin(a), np.full(90, z)], 1)); K.wound("coil", c, .024-.003*k, hm if k != 1 else gm, _rope(c, .024-.003*k, 1500, 5+k))
    a = np.linspace(0, 2*math.pi, 80, endpoint=False); q = H.out(np.stack([.074*np.cos(a), .042+.074*np.sin(a), np.full(80, .134)], 1)); tube("hairband", q, .0045, gold, True); tube("hairlight", H.out(np.stack([.0785*np.cos(a), .042+.0785*np.sin(a), np.full(80, .134)], 1)), .0018, glow("tally", "#5cc0ff", 6), True)      # a lit band holds them
    ex, ey, ez = H.ex()                                                                            # half-moon glasses, low on the nose
    for sg in (-1, 1): a = np.linspace(math.pi*1.02, math.pi*1.98, 40); rim = np.stack([sg*.0335+.0205*np.cos(a), np.full(40, -.100)+.35*np.abs(.0205*np.cos(a))*0, -.018+.0165*np.sin(a)], 1); rim = np.concatenate([rim, rim[:1]]); tube("rim", H.out(rim), .0011, gold); put("lens", H.out(rim[:-1]), [tuple(range(39))], glass("lens"), smooth=False); tube("temple", H.out(np.array([[sg*.054, -.099, -.018], [sg*.079, -.05, -.004], [sg*.084, .02, .006]])), .0011, gold)
    tube("bridge", H.out(spline([(-.0135, -.100, -.018), (0, -.108, -.013), (.0135, -.100, -.018)], 8)), .0011, gold)
    # A sealed coat to the floor under a hard yoke. Both its edges carry the running tally, live.
    lit, amber, ivory = glow("tally", "#5cc0ff", 7), glow("no", "#ffb648", 7), composite("ivory", "#ddd8ca")
    def gown(p): return B.torso(p)-.026-.010*step(1.15, .8, p[:, 2])-drape(p, .012, 5, .95, .15)
    def edge(z): return .012+.150*np.clip((1.00-z)/.80, 0, 1)**.8                                    # it parts below the waist
    def arms(p): return np.minimum(sleeve(B, p, -1, .080, .070, .053, .007, -.062), sleeve(B, p, 1, .080, .070, .053, .007, -.062))
    coat = lambda p: join(gown(p), arms(p), .03); body = lambda p: K.hollow(np.maximum(coat(p), np.minimum(.112-np.hypot(p[:, 0]/1.04, p[:, 1]-.022), p[:, 2]-1.38)), p, .13, .011, .62, np.maximum(np.maximum(np.abs(p[:, 0]+.01)-edge(p[:, 2]), p[:, 1]), p[:, 2]-1.0))
    def seams(P): x = np.abs(P[:, 0]); c = tint(P, "#24507e"); c = where(c, "#17375a", step(.0, .10, x-.150-.10*step(1.1, .3, P[:, 2]))*.9); c = where(c, "#10263f", ((np.abs(x-.150-.10*step(1.1, .3, P[:, 2])) < .0025) | (np.abs(P[:, 2]-1.105) < .0025))*1.0); return where(c, "#132c47", step(-.004, -.008, gown(P))*(P[:, 2] < .72))
    wear("gown", body, weave("coat"), seams)
    yoke = lambda p: np.maximum(fitted(coat(p), .012, .004, np.maximum.reduce([1.325+.16*np.maximum(0, .10-np.abs(p[:, 0]))-p[:, 2], np.abs(p[:, 0])-.255, .096-np.hypot(p[:, 0], p[:, 1]-.022)]), .008), clear(H, p)); wear("yoke", yoke, ivory, None, .0038, (-.30, -.30, 1.25), (.30, .24, 1.56))
    def lie(z): return .060+.075*step(1.18, 1.44, z)+edge(z)-.012                                   # the strips hang down both edges
    def stole(p): x = np.abs(p[:, 0]); band = np.maximum.reduce([np.abs(x-lie(p[:, 2]))-.031, p[:, 1]-.02, .300-p[:, 2], p[:, 2]-1.300]); return meet(np.maximum(gown(p)-.011, -gown(p)-.002), band, .004)
    wear("stole", stole, Mat("strip", "#0c141d", .16, coat=1).m, None, .0030, (-.30, -.44, .27), (.30, .10, 1.34))
    for sg in (-1, 1):
        for m, rows in ((lit, [k for k in range(15) if (k*7+sg) % 5]), (amber, [k for k in range(15) if not (k*7+sg) % 5])):
            q = np.array([(sg*(lie(np.array([z]))[0]+(i-1.5)*.0100), -.7, z) for k in rows for z in (.345+k*.064,) for i in range(4)], np.float32); q = drop(stole, q, (0, 1, 0), .0004); boxes("mark", q, (.0017, .0012, .0150), m); r = [k for k in rows if k % 3]; [tube("mark", drop(stole, np.array([(sg*lie(np.array([z]))[0]+x*.021, -.7, z+x*.010) for x in np.linspace(-1, 1, 5)], np.float32), (0, 1, 0), .0012), .0015, m) for z in (.345+k*.064 for k in r)]
    # The slates: one for every ward aboard, fanned round a hard ring, each showing how its people voted.
    neck(H, ivory, .100, 1.36, 1.492, .010, lit=lit); on = lambda p: np.minimum(yoke(p), coat(p)); n = 23
    for i in range(n):                                                                               # flat on the breast, standing behind the head
        a = i*2*math.pi/n; o = V(math.sin(a), -math.cos(a), 0); up = step(.55, 2.3, min(a, 2*math.pi-a)); L = .072+.016*((i*5) % 3)/2+.040*up; r = np.array([.121, .121+L*.5, .121+L]); q = drop(on, np.stack([r*o[0]*1.04+o[0]*.15, .022+r*o[1]+o[1]*.15, 1.45-.6*(r-.121)+.20], 1), unit(-o*.6+V(0, 0, -.8)), .0075, .5); lie_ = unit(q[2]-q[0]); bulge = max(0, float((q[1]-(q[0]+q[2])/2)@unit(np.cross(np.cross(lie_, (0, 0, 1)), lie_)))); lift = unit(np.cross(np.cross(lie_, (0, 0, 1)), lie_)); f0, fd = q[0]+lift*bulge, lie_
        c1 = V(.118*o[0]*1.04, .022+.118*o[1], 1.458); d = unit(fd*(1-up)+unit(o+V(0, 0, 1.33))*up); c0 = f0*(1-up)+c1*up; T = V(math.cos(a), math.sin(a), 0); T = unit(T-d*(T@d)); M = np.stack([T, d, np.cross(T, d)], 1); c = c0+d*L/2; box("ballots", c, (.0135+.004*up, L/2, .0024), ivory, .0018, M); k = lit if (i*7) % 5 else amber
        for sd in (-1, 1): box("neckmark", c+d*(L/2-.012)+M[:, 2]*.0026*sd, (.0092+.003*up, .0032, .0009), k, 0, M); box("neckmark", c+d*(L/2-.023)+M[:, 2]*.0026*sd, (.0092 if i % 3 else .0045, .0012, .0009), k, 0, M)
    # Under it: pale suit trousers with a blue seam, and sealed blue boots.
    slacks = lambda p: trousers(B, p, .104, .080, .066, .93); wear("slacks", slacks, weave("slacks"), lambda P: where(tint(P, "#c9cfd4"), "#24507e", np.maximum.reduce([(np.abs(P[:, 1]-(B.legs[g][0][1]*.5+B.legs[g][1][1]*.5)) < .006)*(g*P[:, 0] > g*B.legs[g][0][0]) for g in (-1, 1)])*1.0), .0040, (-.36, -.32, .05), (.36, .32, 1.04)); calves(B)
    shoes = leather("shoes", "#1f4570", .3); shod(B, shoes, leather("sole", "#2a1a12"), .007, .135)
    for g in (-1, 1): wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .007, .135), .004, .001, np.abs(B.step_in(p, g)[:, 1]-.062)-.010, .002), gold, None, .0022, B.legs[g][1]-.16, B.legs[g][1]+.12)
    # The Speaker's instrument: the count, as it stands.
    screen(lambda p: np.minimum(gown(p), stole(p)), (0, -.7, 1.235), (.040, .024), [(-.78+.26*i, -.62+.55*h, .09, .55*h, lit if i != 4 else amber) for i, h in enumerate((.55, .9, .7, 1.0, .35, .8, .6))], case=gold)
    for g in (-1, 1): el, wr = B.arms[g]; wear("cuff", lambda p, g=g: cuff(B, p, g, .0565, .040, .0055, -.050), ivory, None, .0032, wr-.14, wr+.14); ax = unit(wr-el); ring_band("cufflight", wr-ax*.050, frame(ax), .0612, .006, .0018, lit, 48)
    hands(B, S, {-1: (unit((-.45, -.80, .30)), (.15, -.15, 1.0), dict(curl=(10, 16, 12), spread=1.9, thumb=(-.1, -.25), each=(0, 4, 12, 20), stub=.022)), 1: (unit((-.86, -.46, .06)), (-.05, -.12, 1.0), dict(curl=(30, 34, 20), spread=.8, thumb=(-.05, -.1)))}, 1.12)
    tok = V(.050, -.312, 1.138); M = frame((.05, -.80, .60)); lathe("token", [(0, -.003), (.030, -.003), (.032, 0), (.030, .003), (0, .003)], ivory, tok, 48, M); lathe("token", [(.020, .0025), (.024, .0025), (.024, .0040), (.020, .0040), (.020, .0025)], lit, tok, 48, M, False)
    def hall():                                                                                      # the voting chamber: a live board over a ring of desks, and the ground they voted to settle behind it
        steel, dark, pale = composite("steel", "#59626b", .45), composite("dark", "#1e252c", .5), composite("pale", "#c9c6ba"); R = np.random.default_rng(12); blue, gold_, white = glow("b1", "#4fb4ff", 5), glow("g1", "#ffb648", 5), glow("w1", "#dff0ff", 7)
        y = np.linspace(0, 1, 420)[:, None]*np.ones((1, 840)); land = fbm(420, 840, 6, 4); sky = blend([(0, "#e9b48f"), (.35, "#e2c5b8"), (.75, "#7fa3b8"), (1, "#4c7898")], y); cl = np.clip(fbm(420, 840, 7, 11, 6, 2.6)*2.6-1.15, 0, 1)[..., None]; sky = sky*(1-cl*.6)+lin("#fff0e2")*cl*.6; hill = y < .30+.16*fbm(1, 840, 9, 3)[0][None]; far = y < .20+.12*fbm(1, 840, 16, 8)[0][None]; sky = np.where(hill[..., None], lin("#8c4a5e")*(.7+.7*land[..., None])*.9+lin("#e2b8a8")*.18, sky); sky = np.where(far[..., None], lin("#6d2843")*(.6+.9*land[..., None]), sky); card("sky", sky, (0, 26, 3.4), 40, .85)
        for i in range(9):
            a = (i-4)*.30; x, yy = 9.5*math.sin(a), 1+9.5*math.cos(a); tube("rib", spline([(x, yy, -1), (x, yy, 2.6), (x*.93, 1+9.5*math.cos(a)*.92, 4.6), (x*.62, 1+9.5*math.cos(a)*.6, 6.2)], 12), .20, steel); boxes("riblight", [(x*.975, 1+(yy-1)*.975, 1.6)], [(.030, .030, 1.5)], white, yaw=-a)
        a = np.linspace(-1.30, 1.30, 53)[:, None]; z = 3.02+.235*np.arange(9)[None]; r = 8.4; P = np.stack([(r*np.sin(a))*np.ones((1, 9)), (1+r*np.cos(a))*np.ones((1, 9)), np.ones((53, 1))*z], -1).reshape(-1, 3); yaw = np.repeat(-a, 9, 1).ravel(); arc("board", (0, 1), r+.05, r+.35, 2.80, 5.10, -1.36, 1.36, dark, 80); [arc("boardrim", (0, 1), r-.05, r+.40, z0, z0+.10, -1.38, 1.38, steel, 80) for z0 in (2.72, 5.08)]
        v = np.clip(a*.9+.55+.0*z, 0, 1).ravel()+R.normal(0, .16, len(P)); on = R.random(len(P)) > .10                          # every light a ward, counted from the left
        for m, w in ((blue, on & (v < .74)), (gold_, on & (v >= .74))): boxes("cell", P[w], (.155, .02, .085), m, yaw=yaw[w])
        boxes("cell", P[~on], (.155, .02, .085), composite("off", "#2b343c"), yaw=yaw[~on])
        for k in range(4):
            r = 8.2-k*1.15; z = .95-k*.36; arc("tier", (0, 1), r, r+1.2, z-1.3, z, -1.35, 1.35, dark); arc("desk", (0, 1), r-.02, r+.10, z, z+.50, -1.3, 1.3, steel); arc("desktop", (0, 1), r-.10, r+.30, z+.48, z+.53, -1.3, 1.3, pale); arc("deskline", (0, 1), r-.045, r-.02, z+.40, z+.425, -1.3, 1.3, blue if k % 2 else white)
            q = np.linspace(-1.2, 1.2, 25-3*k); n = len(q); C = np.stack([(r+.10)*np.sin(q), 1+(r+.10)*np.cos(q), np.full(n, z+.68)], 1); boxes("terminal", C, (.17, .018, .12), dark, yaw=-q); pick = R.random(n); [boxes("face", C[w]+np.stack([-np.sin(q[w]), -np.cos(q[w]), 0*q[w]], 1)*.022, (.145, .004, .095), m, yaw=-q[w]) for m, w in ((blue, pick < .62), (gold_, pick >= .62))]; arc("seats", (0, 1), r+.62, r+.80, z, z+.78, -1.25, 1.25, composite("seat", "#28384a", .7), 60)
        put("floor", [(-12, -1, -.65), (12, -1, -.65), (12, 12, -.65), (-12, 12, -.65)], [(0, 1, 2, 3)], composite("deck", "#3a424a", .35)); haze("#9fc4e8", (0, 6, 1.6), 18, 5, .7, .20); floor(composite("dais", "#8e949a", .38), 1.9, 1.4, glow("dl", "#7cc8ff", 2.2)); boxes("groove", [(0, .1+k*.24, .0008) for k in range(-6, 7)], [(math.sqrt(max(.01, 1.12**2-(k*.24)**2)), .0035, .001) for k in range(-6, 7)], dark)
    lights = [((-1.6, -2.0, 2.7), 95, .8, "#fff0dc"), ((1.9, 1.3, 2.3), 150, .7, "#7cc0ff"), ((2.0, -2.2, 1.2), 22, 1.6, "#a8c8ee"), ((-2.2, 1.0, 2.2), 70, .7, "#ffc07c")]
    return hall, lights, dict(amb=("#6b7484", .55))


def _rope(c, r, n, seed, turns=5.0):
    """Hair wound into a rope along the points c: (strands, points, 3)."""
    c = np.asarray(c, float); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.cross(T, (0, 0, 1)); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6); Y = np.cross(T, X); R = np.random.default_rng(seed); th = R.random(n)*6.283; q = np.sqrt(.45+.55*R.random(n))*r; u = np.linspace(0, 1, len(c)); tw = th[:, None]+u[None]*turns*6.283; lump = 1+.10*np.sin(tw*2+u[None]*20); return c[None]+X[None]*(np.cos(tw)*lump*q[:, None])[..., None]+Y[None]*(np.sin(tw)*lump*q[:, None])[..., None]


# ---------------------------------------------------------------- The Understory: gardeners who grow what they wear
def understory():
    S = "#d98d78"; B = Body({-1: ((-.345, .015, 1.215), (-.200, -.150, 1.440)), 1: ((.265, -.010, 1.105), (.085, -.250, 1.060))}, wide=.90, deep=.92, bust=.55, hips=1.0, arm=.88, slope=.012, leg=.92, foot=.93, rise=.016, skirt=(.50, .205), legs={-1: ((-.125, -.085, .500), (-.170, -.070), (-.55, -1)), 1: ((.092, -.020, .505), (.098, .030), (.20, -1))})
    H = Head((.012, -.054, 1.640), (.10, .04, -.17), 1.13, wide=.965, long=.94, jaw=.91, chin=.80, cheek=1.0, nose=.88, nose_w=1.02, nose_up=.9, bridge=.80, lips=1.35, upper=1.0, lower=.95, bow=1.0, mouth=1.05, eye=1.38, lid=.38, tilt=.06, smile=.50, brow=.45, brow_y=.35, ears=1.0, lift=(1.2, 2.4), grin=(.2, 1.4), apple=.8, brow_w=1.12, plump=1, beam=(.86, 1.14), form=1); roots = lambda p: np.maximum(H.line(p, -.003), .090-1.95*np.maximum(p[:, 1]+.068, 0)-p[:, 2]); H.build(S, "#4b8f33", "#c0504e", freckles=1.0, flush=1.9, hairc="#7a2a14", under=lambda p: roots(p)); H.brows("#6b3020"); H.lashes()
    hm = hair_mat("#a34a33", .36); under = hair_mat("#7d3324", .4)
    cap(H, "sleek", under, lambda p: roots(p)+.001, (0, .84, -.54), .0070, wide=.0090, fade=.012, turn=.6, cols=250, rows=24, seed=6, reach=.999)      # combed back under the band
    el, wr = B.arms[-1]; palm = wr+unit((.05, -.42, .90))*.15; w = wr; ear = H.out(np.array([[-.086, .010, -.008]]))[0]
    cape = lambda p: np.where(p[:, 2] < 1.56, join(B.torso(p), np.minimum(B.upper(p, -1), B.upper(p, 1)), .07)-.098, 1)      # hair lies on the cape, behind the raised hand and the horn at her ear
    held = lambda p: np.minimum.reduce([bone(p, el, wr, .060, .056), bone(p, wr, palm, .068, .062), bone(p, ear+V(-.02, 0, 0), wr+V(-.006, -.070, .060), .024, .024), bone(p, wr+V(-.006, -.070, .060), V(-.372, -.285, 1.680), .024, .024)])
    def mass(q):                                                               # one soft cloud: it rises a little from the band, spreads past the ears and rests on the shoulders, open round the face
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; a = np.stack([x, y, z], 1); d = join(join(ball(a, (0, .040, .078), (.165, .142, .116)), ball(a, (.105, .058, -.045), (.112, .108, .135)), .06), ball(a, (0, .098, -.050), (.110, .075, .120)), .05); d = d+.0045*np.sin(q[:, 0]*47+2*np.sin(z*31))*np.sin(z*43+y*37)
        front = np.where(z > .078, -.088+1.5*np.maximum(z-.150, 0), np.maximum(-.088+(.078-z)*1.6, -.02+.0*z)); front = np.minimum(front, .004); open_ = front-y-np.maximum(x-.094, 0)*1.1; d = meet(meet(d, open_*.75, .055), -.150-z, .05); w_ = H.out(q).astype(np.float32); return meet(d, -np.minimum(cape(w_), held(w_))/H.size+.010, .035)
    aside = lambda p: np.stack([np.tanh((p[:, 0]-.012)*30)*(.55+1.9*step(.045, .12, p[:, 2])), .35*step(.03, .12, p[:, 2]), .55*step(-.04, -.085, p[:, 1])*step(.06, .10, p[:, 2])*step(.16, .11, p[:, 2])], 1)
    grip = lambda p, r: np.minimum(bone(p, el, wr, r, r), bone(p, wr, palm, r+.002, r-.008)); nape = V(.004, .010, 1.500)
    def tilted(p, tilt, turn): x, y, z = (p-nape).T; x, z = x*math.cos(tilt)-z*math.sin(tilt), z*math.cos(tilt)+x*math.sin(tilt); return (np.stack([x*math.cos(turn)-y*math.sin(turn), x*math.sin(turn)+y*math.cos(turn), z], 1)+nape).astype(np.float32)
    clearof = lambda p: np.minimum.reduce([held(p)+.010, grip(p, .082)]+[grip(tilted(p, tilt, turn), .066) for tilt in (.10, .21) for turn in (-.25, 0, .25)])      # her head tilts toward her hand when she greets: hair stays out of it then too
    crown = [((.045, .010, .185), (-1, .2, 0)), ((-.040, .060, .185), (1, .5, 0)), ((.030, .110, .160), (-1, .3, -.3)), ((-.050, .130, .120), (1, .2, -.5)), ((.010, -.020, .190), (1, -.7, 0)), ((-.010, -.030, .190), (-1, -.7, 0)), ((.015, -.075, .155), (1, -.2, -.1)), ((-.012, -.080, .150), (-1, -.2, -.2)), ((.030, -.050, .175), (-1, -.4, 0))]+[((g*x, y, z), (g*.35, -.1, -1)) for g in (-1, 1) for x, y, z in ((.092, -.020, .050), (.104, .004, .012), (.120, -.004, -.030), (.090, .030, -.040))]      # clumps thrown over the parting, so nothing meets at a point, and beside the face down to the shoulders
    strays = [([(-.070, -.066, .088), (-.088, -.064, .062), (-.086, -.052, .036), (-.094, -.034, .014), (-.090, -.022, -.012)], .015), ([(-.030, -.092, .104), (-.040, -.112, .082), (-.056, -.104, .060), (-.050, -.106, .042), (-.060, -.096, .026)], .010), ([(.012, -.098, .100), (.034, -.114, .086), (.058, -.104, .070), (.074, -.080, .048), (.082, -.066, .020), (.080, -.060, -.004)], .013), ([(-.052, -.090, .092), (-.072, -.092, .070), (-.080, -.070, .044), (-.090, -.052, .020), (-.088, -.030, .006)], .014), ([(-.010, -.100, .104), (-.034, -.114, .096), (-.062, -.104, .084), (-.088, -.080, .064), (-.100, -.060, .036)], .014), ([(.040, -.096, .098), (.066, -.100, .080), (.086, -.076, .062), (.094, -.054, .034), (.090, -.036, .006)], .014), ([(.044, -.090, .090), (.066, -.082, .070), (.080, -.064, .048), (.086, -.048, .022), (.088, -.034, -.006)], .016)]
    K.mane(H, "curls", hm, under, mass, aside, [(28, (.28, .40), (.0170, .0230), .000, .00, .55), (24, (.23, .33), (.0145, .0200), .004, -.05, .88), (8, (.18, .27), (.0095, .0135), .008, -.02, 1.10)], seed=8, over=crown, loose=strays, rest=cape, keep=lambda Q: (clearof(H.out(Q.reshape(-1, 3)).astype(np.float32)).reshape(Q.shape[:2]).min(1) > 0) & ~(((Q[..., 1] < -.030) & (np.abs(Q[..., 0]) < .078) & (Q[..., 2] < .062)) | ((Q[..., 1] < .060) & (np.abs(Q[..., 0]) < .070) & (Q[..., 2] < -.030))).any(1))      # none tangles in her hand, or hangs over the face or throat
    moss, fern, bark = felt("moss", None), Mat("fern", "#5d8a34", .5, sss=.05).m, wood("bark", "#6a4a2e"); R2 = np.random.default_rng(3)
    for i in range(8): a = .15+i*.30; c = H.out(np.array([[.098*math.sin(a), .010-.088*math.cos(a), .088+.012*math.sin(i*2.1)]]))[0]; d = unit((math.sin(a)*1.0, -math.cos(a)*.6+.25, .75+.3*math.sin(i*1.7))); leaf("fern", c, d, (math.sin(a), -math.cos(a), .4), .085+.03*R2.random(), .017, fern, .45, 5, 22, .0008)      # ferns grow from one side of the band
    for i in range(3): a = -1.5-i*.42; c = H.out(np.array([[.104*math.sin(a), .006-.100*math.cos(a), .080]]))[0]; r = .008+.006*R2.random(); lathe("cap", [(.0022, -.012), (.0022, 0), (r, -.001), (r*.92, r*.45), (r*.5, r*.85), (.0005, r*.95)], Mat("cap", "#e3a24b" if i % 2 else "#d9653a", .35, sss=.2, emit=.25).m, c, 20, frame((math.sin(a)*.5, -math.cos(a)*.5, 1)))
    husk, dark, sap = composite("husk", "#d9d3b4"), composite("dark", "#2f3a2a"), glow("sap", "#a6f05a", 5); a = np.linspace(0, 2*math.pi, 90, endpoint=False); out_ = np.stack([np.cos(a), np.sin(a), 0*a], 1); band = np.stack([0*a, .008+0*a, .074-.010*np.sin(a)], 1)+out_*.05; high = .0022+.0075*step(-.35, .25, np.sin(a))      # the band sits on her brow, and over the combed hair behind it
    for _ in range(60): band = band+out_*np.clip(high-H.skin(band.astype(np.float32)), -.004, .004)[:, None]*.8
    band = (np.roll(band, 1, 0)+2*band+np.roll(band, -1, 0))/4; tube("band", H.out(band), .0044, husk, True); tube("bandlight", H.out(band+out_*.0042), .0016, sap, True)
    # A field suit, and over it a shell grown to fit: plates over the shoulders and hips, with moss living in the gaps.
    veins = lambda P: where(tint(P, "#22382f"), "#4f7a4a", .8*step(.10, .0, np.abs(np.sin(P[:, 2]*46+2.2*np.sin(P[:, 0]*21)+1.6*np.sin(P[:, 1]*27)))))
    shift = undersuit(B, H, weave("field"), veins, (.066, .057, .046)); suit = lambda p: trousers(B, p, .090, .063, .052, .98, 1.02, .004); wear("suit", suit, weave("field2"), veins, .0040, (-.36, -.32, .05), (.36, .32, 1.05)); calves(B, {"seam"}); lin_ = shift
    def skirts(p, k): h = (.845, .860)[k]-(.0, .055)[k]*np.abs(p[:, 0])/.2; d = B.trunk(p)-.030-.013*k-.030*step(1.02, .80, p[:, 2]); gap = (.050, .068)[k]-np.abs(p[:, 0]-.012*np.sign(p[:, 1])); return meet(shell(d, .0056), np.maximum.reduce([h-p[:, 2], p[:, 2]-1.035+.03*k, gap]), .010)
    for k in range(2): wear("skirts", lambda p, k=k: skirts(p, k), (felt("skirts", "#4f7a30"), husk)[k], None, .0042)
    a = np.linspace(0, 2*math.pi, 160, endpoint=False); q = np.stack([.5*np.cos(a), .010+.5*np.sin(a), np.full(160, 1.022)], 1).astype(np.float32); inn = -np.stack([np.cos(a), np.sin(a), 0*a], 1).astype(np.float32); [q.__iadd__(inn*(np.minimum(B.trunk(q)-.011, skirts(q, 1))-.008)[:, None]*.7) for _ in range(60)]; tube("girdle", q, .0125, dark, True); tube("girdlelight", q-inn*.0118, .0022, sap, True)
    # Boots of the same shell, moss at the top, a line of light down each leg.
    shod(B, husk, dark, .010, .235, .006, .003)
    for g in (-1, 1):
        k_, a_, _ = B.legs[g]; wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .010, .30), .010+.004*np.sin(p[:, 0]*170)*np.sin(p[:, 1]*160+p[:, 2]*120), .002, np.abs(p[:, 2]-.232)-.017-.007*np.sin(np.arctan2(p[:, 1]-a_[1], p[:, 0]-a_[0])*7), .008), moss, lambda P: where(tint(P, "#5f8a34"), "#b8c050", .5+.5*np.sin(P[:, 0]*150)*np.sin(P[:, 1]*140)-.2), .0032, a_-V(.14, .14, .02), a_+V(.14, .16, .24))
        z = np.linspace(.76, .27, 40); h_ = B.hip(g); x = np.where(z > k_[2], h_[0]+(k_[0]-h_[0])*(h_[2]-z)/(h_[2]-k_[2]), k_[0]+(a_[0]-k_[0])*(k_[2]-z)/(k_[2]-a_[2]))+g*.030; litline(suit, np.stack([x, np.full(40, -.6), z], 1), sap)
        pad = lambda p, k_=k_: fitted(suit(p), .010, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.050, (p[:, 2]-k_[2]+.005)/.074)-1, (p[:, 1]-k_[1]+.01)*12)*.05, .008); wear("kneeplate", pad, husk, None, .0034, k_-V(.12, .20, .12), k_+V(.12, .10, .12))

    def tier(p, k):
        a = np.arctan2(p[:, 1]-.01, p[:, 0]); base = join(B.torso(p), np.minimum(B.upper(p, -1), B.upper(p, 1)), .07); lobes = np.abs(np.sin(a)); end = (1.378, 1.346, 1.300)[k]-(.012, .030, .045)[k]*lobes; flare = step(end+.17, end, p[:, 2]); d = base-.026-.013*(2-k)-.016*flare
        return np.maximum(meet(shell(d, .0054), np.maximum(end-p[:, 2], np.maximum(p[:, 2]-(1.54, 1.425, 1.405)[k], .124-np.hypot(p[:, 0], (p[:, 1]-.012)*np.where(p[:, 1] < .012, .73, 1)))), .004), clear(H, p))
    wear("tier", lambda p: tier(p, 0), husk, None, .0042); wear("tier", lambda p: tier(p, 2), composite("husk2", "#8d9a6a"), None, .0042); wear("tier", lambda p: tier(p, 1), moss, lambda P: where(tint(P, "#5f8a34"), "#b8c050", .5+.5*np.sin(P[:, 0]*70+3*np.sin(P[:, 2]*50))*np.sin(P[:, 1]*60)*1.2-.3), .0042)
    def collar(p):                                                             # the suit's own collar: it stands round the neck, open in front, well under the chin
        l = H.loc(p); th = H.throat(mirror(H.own(l)))*H.size; top = -.126+.022*step(-.02, .05, l[:, 1]); split = .0020+.42*np.maximum(l[:, 2]-top+.026, 0)-np.abs(l[:, 0]); return np.maximum.reduce([meet(shell(th-.0135, .0042), np.maximum(l[:, 2]-top, 1.415-p[:, 2]), .004), np.where(l[:, 1] < 0, split, -1), clear(H, p, .006)])
    wear("collar", collar, dark, None, .0028, H.at+V(-.13, -.14, -.26), H.at+V(.13, .16, -.08)); [litline(collar, np.stack([H.at[0]+g*np.linspace(.0215, .0275, 8), np.full(8, -.6), np.full(8, 1.478)-np.linspace(.004, .024, 8)], 1), sap, .0030) for g in (-1, 1)]
    a = np.linspace(0, 2*math.pi, 84, endpoint=False)                                              # a sealed ring for a mask, with sprigs growing behind it
    lay = lambda x, y, up: drop(lambda p: tier(p, 0), np.stack([x, y, np.full(len(x), 1.60)], 1).astype(np.float32), (0, 0, -1), up, .4)      # on top of the cape, round its neck
    r = .126+.046*np.maximum(0, -np.sin(a))**1.5; q = lay(r*np.cos(a), .012+r*np.sin(a), .010); tube("root", q, .0125, dark, True, 3); tube("root", q+np.stack([.0080*np.cos(a), .0080*np.sin(a), 0*a+.0112], 1), .0024, sap, True, 2)
    inn = q.copy()
    for _ in range(40): d_ = B.torso(inn.astype(np.float32))-.012; inn = inn+V(-1, -1, 0)*np.stack([inn[:, 0], inn[:, 1]-.012, 0*inn[:, 0]], 1)/np.maximum(np.hypot(inn[:, 0], inn[:, 1]-.012), 1e-4)[:, None]*np.clip(d_, 0, .012)[:, None]*.7-V(0, 0, 1)*np.clip(d_, 0, .012)[:, None]*.25
    rows = np.stack([q-V(0, 0, .004)+(inn-q+V(0, 0, .004))*s for s in np.linspace(0, 1, 5)]); rows = np.concatenate([rows, rows[::-1]-np.stack([.0035*np.cos(a), .0035*np.sin(a), 0*a], 1)]); n_ = len(a); put("lining", rows.reshape(-1, 3), [(i*n_+j, (i+1)%10*n_+j, (i+1)%10*n_+(j+1) % n_, i*n_+(j+1) % n_) for i in range(10) for j in range(n_)], dark)      # the ring is sealed to the suit, so nobody looks down inside the cape
    t = -2.9+np.arange(16)*.36; r = .134+.050*np.maximum(0, np.cos(t))**1.5; c = lay(r*np.sin(t), .012-r*np.cos(t), .007); nr = normal(lambda p: tier(p, 0), c, .008)
    for i in range(16): d = V(math.sin(t[i]+.5*math.sin(i*2.7)), -math.cos(t[i]+.5*math.sin(i*2.7)), 0); d = unit(d-nr[i]*(d@nr[i])+nr[i]*(.20-.14*max(0, math.cos(t[i])))); size = .056+.026*R2.random(); math.cos(t[i]) > -.55 and leaf("sprig", c[i], d, nr[i], size, .013, Mat("leaf", "#c8643c" if i % 4 == 0 else "#7fa03c", .5, sss=.05).m, .10, 0, 14, .0012)
    q = drop(lambda p: np.minimum(shift(p), np.minimum.reduce([tier(p, k) for k in range(3)])), np.array([(0, -.6, 1.225)]), (0, 1, 0), .024)[0]                               # a sealed garden the size of an egg
    lathe("vial", [(.0005, -.030), (.014, -.027), (.0215, -.010), (.0215, .008), (.013, .024), (.008, .030)], glass("vial", "#e8fff0"), q, 32); ring_band("stopper", q+V(0, 0, -.004), np.eye(3), .0222, .005, .0022, husk, 40); balls("garden", q+np.array([[math.sin(i*2.4)*.010, math.cos(i*2.4)*.010, -.016+.0022*(i % 5)] for i in range(18)]), .0055, Mat("bright", "#8fd860", .5, emit=1.2).m, 12); lathe("stopper", [(.0085, .026), (.010, .030), (.010, .040), (.004, .043)], husk, q, 20); [tube("cord", spline([q+V(0, 0, .036), q+V(s*.045, .030, .11), V(s*.088, -.070, 1.455)], 12), .0030, dark) for s in (-1, 1)]
    w = B.arms[-1][1]; ear = H.out(np.array([[-.086, .010, -.008]]))[0]                            # a listening dish, grown to shape, held to her ear
    horn = spline([ear+V(.004, 0, 0), ear+V(-.040, -.012, -.004), w+V(-.006, -.070, .060), V(-.330, -.255, 1.600), V(-.372, -.285, 1.680)], 26); u = np.linspace(0, 1, len(horn)); tube("horn", horn, .0115+.004*u, husk, False, 10); ax = unit(V(-.62, -.52, .58)); M = frame(ax); E = horn[-1]; lathe("bell", [(0, -.030), (.030, -.030), (.034, -.012), (.078, .012), (.112, .042), (.116, .046), (.112, .050), (.074, .022), (.030, .004), (0, .000)], husk, E, 56, M, True); [ring_band("bell", E+ax*z, M, r, .0030, .0018, sap, 56) for z, r in ((.0445, .1105), (.0185, .0665))]; tube("horn", [E, E+ax*.070], .0035, dark); balls("bell", [E+ax*.074], .0105, sap, 16); [tube("bell", [E+M@V(.108*math.cos(k), .108*math.sin(k), .046), E+ax*.070], .0018, dark) for k in np.arange(3)*2.094]; [ring_band("wrap", horn[i], frame(horn[i+1]-horn[i-1]), .0117+.004*u[i], .008, .0022, sap) for i in (30, 36, 78, 84)]
    hands(B, S, {-1: (unit((.05, -.42, .90)), (.62, -.62, -.25), dict(curl=(52, 52, 28), spread=.5, thumb=(0, .25))), 1: (unit((-.90, -.32, .20)), (.0, .15, 1.0), dict(curl=(14, 20, 14), spread=1.5, thumb=(-.1, -.2), stub=.012))}, .90)
    p1 = V(-.005, -.290, 1.105); lathe("pet", [(.010, -.006), (.006, .004), (.006, .030), (.030, .026), (.031, .032), (.024, .048), (.010, .056), (.0005, .057)], Mat("pet", "#f0b64e", .4, sss=.3, emit=1.0).m, p1, 32); lamp(tuple(p1+V(0, -.05, .06)), None, 1.2, .03, "#ffc860", "POINT")

    def grove():
        h, w_ = 360, 640; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); x = np.linspace(-1, 1, w_)[None]*np.ones((h, 1)); g = blend([(0, "#17301f"), (.4, "#4c8050"), (.7, "#a9c985"), (1, "#eaf0b8")], y*.8+.25*np.exp(-(x*1.6+.2)**2)); fol = np.clip(fbm(h, w_, 18, 5, 6)*2.4-1.0, 0, 1)[..., None]; g = g*(1-fol*.55)+lin("#1f4a30")*fol*.55; card("far", g, (0, 30, 6), 46, 1.5)
        mossy = Mat("mossy", "#45622c", .95, sheen=.5); mossy.shade(mossy.noise(1.4, 9), .35, 1.7); mossy.bump(mossy.noise(18, 8), .05, .8); bk = Mat("trunk", "#4b3a2c", .9); bk.shade(bk.noise(3, 8, (3, 3, .5)), .45, 1.5); bk.bump(bk.noise(5, 9, (4, 4, .5)), .12, .9); ridge("ground", 1.6, 34, -.9, 1.5, 6, mossy.m, 7, 22, 260, 90); R = np.random.default_rng(12)
        for i, (tx, ty, r) in enumerate(((-3.1, 5.2, .55), (3.4, 6.2, .62), (-5.6, 9, .8), (1.2, 11.5, .7), (6.8, 10.5, .85), (-1.9, 14, .75), (-9, 14, 1.1), (4.0, 16, .9), (10.5, 15, 1.1))):
            t = np.linspace(0, 1, 40); P = np.stack([tx+.45*np.sin(t*4+i)*t, ty+.3*np.cos(t*3+i), -1+t*13], 1); tube("trunk", P, r*(1+1.6*np.exp(-t*14)-.35*t), bk.m, False, 10)
            for k in range(6): a = k*1.05+i; q = np.linspace(0, 1, 14); tube("rootleg", np.stack([tx+np.cos(a)*(r*.7+q*1.7)+.12*np.sin(q*7+k), ty+np.sin(a)*(r*.7+q*1.7), .55-1.25*q**.6], 1), r*.42*(1-q*.85), bk.m, False, 6)
            for k in range(3): z = 1.0+k*.75+R.random()*.4; a = -1.57+(R.random()-.5)*2.2; rr = .34+.25*R.random(); lathe("shelf", [(.02, -.05), (rr*.7, -.035), (rr, 0), (rr*.96, .03), (rr*.5, .10), (.01, .12)], Mat("shelf", "#e0913a" if k % 2 else "#d8b46a", .5, sss=.2, emit=.6).m, (tx+math.cos(a)*r*.85, ty+math.sin(a)*r*.85, z), 30)
        caps = [Mat("mush%d" % k, c, .45, sss=.25, emit=.22) for k, c in enumerate(("#c24a34", "#d8943a", "#5fa890"))]
        for m in caps: m.shade(m.noise(3.2, 3, kind="cell"), 1.9, .75); m.shade(m.noise(14, 7), .7, 1.25); m.bump(m.noise(9, 6), .02)
        caps = [m.m for m in caps]
        for i in range(16): x_, y_ = R.uniform(-6, 6), R.uniform(4, 11); hh = R.uniform(.5, 1.7); r = hh*R.uniform(.30, .5); (abs(x_) > .9 or y_ > 7) and (tube("stalk", spline([(x_, y_, -.6), (x_+.08, y_, hh*.5), (x_+.02, y_, hh)], 8), .05*hh+.02, Mat("stalk", "#e8dcb4", .5, sss=.3, emit=.25).m), lathe("mush", [(.02, -.02*hh), (r*.9, -.10*hh)]+[(r*math.cos(q_)**.8+.001, (-.08+.38*math.sin(q_))*hh) for q_ in np.linspace(0, 1.56, 14)], caps[i % 3], (x_+.02, y_, hh), 36))
        bl = Mat("big", "#4f8a3a", .45, sss=.05); bl.shade(bl.noise(5, 6), .6, 1.4)
        for i in range(34): s = 1 if i % 2 else -1; x_ = s*R.uniform(1.5, 4.5); y_ = R.uniform(2.2, 6); z = R.uniform(-.2, .5); leaf("frond", (x_, y_, z), unit((-s*R.uniform(-.8, .5), -R.uniform(.1, .7), R.uniform(.5, 1.3))), (0, -.6, 1), R.uniform(.8, 1.7), R.uniform(.12, .24), bl.m, .75, 7 if i % 3 else 0, 30, .008)
        for i in range(14): x_ = R.uniform(-5, 5); q = np.linspace(0, 1, 30); tube("vine", np.stack([x_+q*R.uniform(-2, 2), 6+3*np.sin(i)+q, 5.2-R.uniform(1.2, 2.6)*np.sin(q*math.pi)], 1), .022, bk.m)
        balls("spores", np.stack([R.uniform(-4, 4, 90), R.uniform(1.2, 8, 90), R.uniform(.4, 3.2, 90)], 1), R.uniform(.006, .016, 90), glow("spore", "#ffe08a", 14), 8)
        for i in range(5): u = np.linspace(-1, 1, 64)[None]; v = np.linspace(0, 1, 96)[:, None]; a = np.exp(-(u*2.2)**2)*(1-abs(u))*v**.7*.30; o = card("shaft", np.broadcast_to(lin("#f4f2b0"), (96, 64, 3)), (0, 0, 0), 1.5, 1.3, a*np.minimum(1, (1-v)*6)); o.scale = (1, 1, 3.4); o.rotation_euler = (0, .42, 0); o.location = (-3.6+i*1.7, 7.5+i*.4, 3.0)
        haze("#a8d890", (0, 8.5, 1.4), 26, 5, .8, .5); turf = Mat("turf", "#55752f", .95, sheen=.6); turf.shade(turf.noise(5, 9), .35, 1.7); turf.bump(turf.noise(40, 8), .03, .9)
        put("knoll", [((r*(1+.10*math.sin(a*3+1)))*math.cos(a), .15+r*1.05*math.sin(a), -.002-.030*r*r-.5*max(0, r-1.5)**1.4+.012*math.sin(a*5+r*9)*min(1, max(0, r-.45))) for r in np.linspace(.01, 3.4, 40) for a in np.linspace(0, 2*math.pi, 90, endpoint=False)], [(i*90+j, i*90+(j+1) % 90, (i+1)*90+(j+1) % 90, (i+1)*90+j) for i in range(39) for j in range(90)], turf.m)
        for i in range(60): a = R.uniform(0, 6.28); r = R.uniform(.55, 1.7); x_, y_ = r*math.cos(a), .15+r*math.sin(a); leaf("blade", (x_, y_, -.03*r*r-.01), unit((R.normal(0, .4), R.normal(0, .4), 1)), (0, -1, .1), R.uniform(.05, .16), R.uniform(.006, .014), bl.m, .5, 0, 10, .0008)
        for i in range(9): a = 2.2+i*.55; r = R.uniform(.75, 1.4); hh = R.uniform(.05, .14); x_, y_ = r*math.cos(a), .15+r*math.sin(a); tube("stalk", [(x_, y_, -.08), (x_+.006, y_, hh)], .008+.05*hh, Mat("stalk2", "#e8dcb4", .5, sss=.3, emit=.2).m); lathe("mush", [(.01, -.004)]+[(hh*.5*math.cos(q_)**.8+.001, (-.05+.42*math.sin(q_))*hh) for q_ in np.linspace(0, 1.56, 12)], caps[i % 3], (x_+.006, y_, hh), 28)
    lights = [((1.7, -1.7, 2.7), 84, .9, "#ffcf9c"), ((-1.5, 1.5, 2.4), 60, .7, "#d8c070"), ((-2.0, -2.0, 1.1), 16, 1.6, "#e6bcae"), ((1.7, 1.2, 1.8), 60, .7, "#ffc070")]
    return grove, lights, dict(amb=("#75705e", .5))


# ---------------------------------------------------------------- Halden Works: yard crews; everything worn has been worked in
def halden():
    S = "#c08a66"; shaft0, shaft1 = V(-.262, -.262, 1.035), V(-.335, -.227, 1.735); held = grip(-1, shaft0+(shaft1-shaft0)*.36, shaft1-shaft0, (.45, -1, 0), .0165, 1.14, 1.34); B = Body({-1: ((-.385, .030, 1.120), held[0]), 1: ((.385, .070, 1.140), (.332, -.166, 1.016))}, wide=1.22, deep=1.30, belly=1.25, hips=1.14, arm=1.36, slope=-.02, leg=1.26, foot=1.14, rise=.034, skirt=(.47, .215), legs={-1: ((-.150, -.045, .505), (-.190, -.020), (-.45, -1)), 1: ((.150, -.060, .505), (.185, -.035), (.45, -1))})
    H = Head((0, -.070, 1.615), (-.10, .06, -.05), 1.16, wide=1.02, long=1.08, jaw=1.14, chin=1.2, chin_out=.004, cheek=1.12, nose=1.1, nose_w=1.42, bridge=1.35, lips=1.0, eye=1.22, lid=.22, brow=1.5, age=.75, ears=1.1, smile=.32, beam=(1.08, .94), lift=(.2, 2.4), stern=.55, bend=2.4, apple=1.0, bag=.6, brow_w=1.55, form=1).build(S, "#6c7f50", "#a85c4c", flush=1.9, marks=[([(-.0540, -.0130), (-.0430, -.0200), (-.0300, -.0245)], .0012, (1.10, .46, .42), .85), ([(.030, -.020), (.044, -.016)], .0045, (.42, .36, .34), .40), ([(-.020, .050), (-.004, .055)], .0055, (.42, .36, .34), .34)]); H.brows("#4a3a2c", 1.9); H.lashes(.7)
    hm = hair_mat("#5a4634", .38); gm = hair_mat("#a59a8c", .38); rng = np.random.default_rng(5)      # a great beard, combed down and bound with a ring
    def bearded(p): q = mirror(H.own(p)); x, y, z = q.T; cx, _, _, v, *_ = H.mouth(q); hl = .0001+.0078*np.clip(1-(np.clip(x/cx, 0, 1)/.86)**2.2, 0, 1)**.9; stache = np.maximum(np.abs(z+.0465)-.0075, x-.036); jaw = np.maximum.reduce([z-np.where(x > .030, -.052+(x-.052)*1.1, -.076), -z-.125, y-.010, .006-hl-v+.0*z-0.02]); return np.maximum(np.minimum(jaw, stache), -y-.2)
    R, no = seeds(H, bearded, 720, 6, H.skin, own=True); stache = R[:, 2] > -.056; stache &= np.abs(R[:, 0]) < .034; down = lambda p, t: np.stack([p[:, 0]*(2.5-9*t), -.55+1.0*t+0*p[:, 0], -.6-1.0*t+0*p[:, 0]], 1); side = lambda p, t: np.stack([np.sign(p[:, 0])*(1.2-.6*t), -.25+.7*t+0*p[:, 0], -.35-1.1*t+0*p[:, 0]], 1); R[:, 0] += 1e-4
    big = R[~stache]; grey = np.random.default_rng((5, 310308)).random(720*14)[no[~stache]] < .22      # the gray ones are dealt by a generator of their own, a chance to each strand's number
    for m, w in ((hm, ~grey), (gm, grey)): comb(H, "beard", m, big[w], down, .125+.30*np.maximum(0, .05-np.abs(big[w][:, 0])), lambda t: .004+.013*math.sin(t*2.2), n=24, per=40, spread=.0052, clump=.55, wob=.0050, r=.00030, seed=4, tip=.5)
    comb(H, "stache", hm, R[stache], side, .062, lambda t: .006+.008*math.sin(t*2.5), n=16, per=60, spread=.0040, clump=.6, wob=.0012, r=.00030, seed=9, tip=.5, even=True)
    sides = lambda p: np.maximum(H.line(p, -.03), np.where(p[:, 1] < .06, -np.abs(p[:, 0])+.050+.10*np.maximum(p[:, 2]-.05, 0), p[:, 2]-.062)); temple = lambda p: np.minimum(np.maximum.reduce([sides(p), -p[:, 1]-.036, -.050-p[:, 2]]), np.maximum.reduce([np.abs(p[:, 1]+.016)-.019, p[:, 2]-.040, -.062-p[:, 2], .040-np.abs(p[:, 0])])); cap(H, "sides", hm, temple, (0, .92, -.62), .0085, grey=("#a59a8c", .12), wide=.0085, fade=.010, turn=.5, seed=3)      # combed back over the ears to the nape
    hide, brass, steel, iron, rust = leather("hide", "#6b3f22"), metal("brass", "#c99a45"), metal("steel", "#8d9296"), metal("iron", "#33363a", .5), None
    ring = H.out(np.array([[0, -.108, -.205]]))[0]; ring_band("beardring", ring, np.eye(3), .024, .020, .005, brass)
    a = np.linspace(0, 2*math.pi, 90, endpoint=False); band = np.stack([.084*np.cos(a)*1.10, .010+.098*np.sin(a)*1.05, .088+.010*np.sin(a)*-1], 1); band = H.out(band)                      # goggles pushed up on a bare head
    v = np.concatenate([band+V(0, 0, z)+(band-band.mean(0))*k for z, k in ((-.014, -.03), (-.014, .02), (.014, .0), (.014, -.05))]); put("strap", v, [(k*90+i, k*90+(i+1) % 90, ((k+1) % 4)*90+(i+1) % 90, ((k+1) % 4)*90+i) for k in range(4) for i in range(90)], composite("strap", "#24272a"))
    for s in (-1, 1): c = H.out(np.array([[s*.040, -.092, .092]]))[0]; M = frame(H.R@V(s*.22, -1, .34)); lathe("cup", [(.028, -.026), (.036, -.022), (.040, 0), (.044, .004), (.044, .020), (.039, .024), (.035, .022), (.034, .014)], brass, c, 44, M); lathe("pane", [(0, .0185), (.0338, .0160), (.0338, .009), (0, .008)], Mat("pane", "#0e2a22", .05, coat=1).m, c, 36, M); [balls("screw", (c+M@V(.0415*math.cos(k), .0415*math.sin(k), .021))[None], .0028, steel, 8) for k in np.arange(6)*1.047]; ring_band("paneglow", c+M@V(0, 0, .0205), M, .0385, .002, .0022, glow("hot", "#ffa63c", 7), 40)
    # A crew suit under a lifting frame: a yoke that takes the load, pistons down the arms, tiles that take the heat.
    hot, orange = glow("hot", "#ffa63c", 7), composite("orange", "#c2571d", .5, .15)
    def bare(p, g): el, wr = B.arms[g]; return (p-el)@unit(wr-el)-.045
    def shirt(p, body=None): d = (B.trunk if body is None else body)(p)-.014+(.013*step(1.02, .985, p[:, 2]) if body is None else 0)-creases(p, (.0, -.1, 1.02), (0, 0, 1), .005, reach=.25, f=.7); a = [np.maximum(sleeve(B, p, g, .088, .074, .064, .008), bare(p, g)) for g in (-1, 1)]; return join(join(d, a[0], .04), a[1], .04)
    wear("shirt", lambda p: np.maximum.reduce([shirt(p), .90-p[:, 2], clear(H, p, .010)]), weave("shirt"), lambda P: where(tint(P, "#3b3e41"), "#1f2123", step(.06, .0, np.abs(np.sin(P[:, 2]*70)))*(np.abs(P[:, 0]) < .17)*.8))
    for g in (-1, 1): el, wr = B.arms[g]; ax = unit(wr-el); ring_band("roll", el+ax*.040, frame(ax), .0665, .030, .010, orange, 48); ring_band("rolllight", el+ax*.040, frame(ax), .0762, .005, .0016, hot, 48)
    def bib(p): return shirt(p, B.torso)-.010*step(.95, .70, p[:, 2])
    rowz = (1.215, 1.075, .925, .765, .610)
    def apron(p):
        w = .140+.085*step(1.30, 1.05, p[:, 2]); f = bib(p); split = np.maximum(np.abs(p[:, 0])-.004-.10*np.maximum(0, .74-p[:, 2]), p[:, 2]-.74); g = np.minimum.reduce([np.abs(p[:, 2]-z) for z in rowz]+[np.abs(np.abs(p[:, 0])-.075-.02*step(1.2, .7, p[:, 2]))])      # rows of tiles, a joint between them
        return cut(meet(np.maximum(f-.018+.010*step(.0055, .0025, g), -f-.003), np.maximum.reduce([np.abs(p[:, 0])-w, p[:, 1]+.0, p[:, 2]-1.330, .46+.25*np.abs(p[:, 0])-p[:, 2]]), .006), split, .004)
    def tiles(P): i = np.digitize(P[:, 2], sorted(rowz)); j = np.digitize(P[:, 0], (-.09, 0, .09)); c = tint(P, "#55534f")*(.75+.5*((i*7+j*5) % 4)/3)[:, None]; c = where(c, "#c2571d", ((i == 5) | ((i == 2) & (j == 0)))*1.0); return where(c, "#2a1a12", .55*step(.95, .50, P[:, 2]))
    m = Mat("tile", None, .62); m.shade(m.noise(16, 8), .7, 1.15); m.bump(m.noise(120, 5), .0008, .5); wear("apron", apron, m.m, tiles, .0036, (-.32, -.52, .42), (.32, .05, 1.38))
    screen(apron, (-.036, -.7, 1.272), (.026, .018), [(-.7+.35*i, -.55+.5*h, .11, .5*h, hot) for i, h in enumerate((.5, .8, 1.0, .7, .9))], case=iron)
    belt = lambda p: fitted(np.minimum(shirt(p), bib(p)), .024, .004, np.abs(p[:, 2]-.985)-.030, .008); wear("belt", lambda p: np.maximum(belt(p), np.where(p[:, 1] < 0, .205-np.abs(p[:, 0])-.0, -9)), iron, None, .0036, (-.36, -.42, .92), (.36, .36, 1.05))
    # Suit legs with plate at the knee, and boots that have had slag dropped on them.
    trews = lambda p: trousers(B, p, .128, .098, .086, .72, .98, .009); wear("trews", trews, weave("trews"), lambda P: where(tint(P, "#3b3e41"), "#1f2123", .6*np.clip(np.sin(P[:, 0]*31+1)*np.sin(P[:, 2]*17+P[:, 0]*20)*1.6-.2, 0, 1)), .0042, (-.42, -.36, .10), (.42, .36, 1.0)); calves(B)
    bootm = composite("boots", "#2b2d2f", .55, .1); shod(B, bootm, leather("tread", "#17130f", .8), .014, .320, .008, .007)
    for g in (-1, 1):
        k_, a_, t_ = B.legs[g]; up_ = lambda p, g=g: B.shoe(p, g, .014, .320, .007); lo_, hi_ = a_-V(.18, .26, .12), a_+V(.18, .17, .26)
        wear("bootpart", lambda p, g=g: fitted(up_(p, g), .004, .001, .108-B.step_in(p, g)[:, 1]+.25*np.maximum(0, .02-B.step_in(p, g)[:, 2]), .003), metal("toecap", "#8d9296", .38), None, .0026, lo_, hi_)
        for z in (.175, .245, .300): wear("bootpart", lambda p, z=z, g=g: fitted(up_(p, g), .006, .001, np.abs(p[:, 2]-z-.10*(p[:, 1]-a_[1]))-.011, .002), orange if z == .245 else iron, None, .0026, lo_, hi_); c = drop(lambda p, g=g: up_(p, g), np.array([[a_[0]+g*.012, a_[1]-.4, z-.012]]), (0, 1, 0), .006)[0]; lathe("bootpart", [(.013, 0), (.018, 0), (.018, .005), (.013, .005), (.013, 0)], brass, c, 4, frame((0, -1, 0))@rot(.785), False)
        pad = lambda p, k_=k_: fitted(trews(p), .016, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.066, (p[:, 2]-k_[2]+.012)/.088)-1, (p[:, 1]-k_[1]+.02)*12)*.06, .010); wear("kneeplate", pad, orange, None, .0034, k_-V(.14, .22, .14), k_+V(.14, .10, .14)); c = drop(pad, np.array([[k_[0]+x, -.6, k_[2]+z] for x, z in ((-.040, .030), (.040, .030), (-.036, -.055), (.036, -.055))]), (0, 1, 0), .001); [lathe("bolt", [(.007, -.003), (.007, .003), (.004, .005), (0, .005)], brass, q_, 6, frame((0, -1, 0)), False) for q_ in c]
    def yoke(p): d = join(B.trunk(p), np.minimum(B.upper(p, -1), B.upper(p, 1)), .05)-.026; x = np.abs(p[:, 0]); reg = np.maximum.reduce([x-.262, .070-np.hypot(x, p[:, 1]*1.0-.02)+.030, 1.352-p[:, 2]-.10*np.maximum(x-.12, 0)]); return np.maximum(meet(np.maximum(d-.016, -d-.006), reg, .010), .012-H.skin(H.loc(p))*H.size)
    wear("yoke", yoke, orange, None, .0040); bolts = drop(yoke, np.array([[x, -.6, z] for x, z in ((-.225, 1.375), (-.165, 1.370), (-.115, 1.378), (.115, 1.378), (.165, 1.370), (.225, 1.375))]), (0, 1, 0), .001); [lathe("bolt", [(.0115, -.004), (.0115, .005), (.009, .008), (0, .008)], brass, c, 6, frame(n), False) for c, n in zip(bolts, normal(yoke, bolts, .012))]
    neck(H, iron, .104, 1.395, 1.455, .010, back=.020, lit=hot)
    for s in (-1, 1):                                                                                 # the frame: shoulder motor, piston to the elbow, hip motor, piston to the knee
        q, d = outer_arm(B, s, .20, False); a = drop(lambda p, s=s: np.minimum(yoke(p), sleeve(B, p, s, .088, .074, .064, .008)), np.array([q]), d, .010)[0]; el, wr = B.arms[s]; ax = unit(wr-el); e = el+ax*.040-d*.082; lathe("motor", [(0, -.030), (.036, -.030), (.036, .008), (.030, .014), (.018, .014), (.017, .009), (0, .009)], iron, a, 32, frame(-d)); ring_band("motorlight", a-d*.0145, frame(-d), .0195, .002, .0050, hot, 32); strut("piston", a-d*.012, e, .0120, steel, iron)
        h_ = V(s*.30, .010, .985); k_ = B.legs[s][0]; h_ = drop(shirt, np.array([[s*.6, .010, .985]]), (-s, 0, 0), .030)[0]; X = frame((s, 0, 0)); lathe("hipmotor", [(0, -.045), (.050, -.045), (.050, .010), (.043, .018), (.024, .018), (.022, .010), (0, .010)], orange, h_, 36, X); ring_band("motorlight", h_+V(s*.0185, 0, 0), X, .0270, .002, .0060, hot, 36)
        k2 = drop(trews, np.array([[s*.7, k_[1], k_[2]]]), (-s, 0, 0), .020)[0]; lathe("kneeplate", [(0, -.035), (.036, -.035), (.036, .006), (.030, .012), (0, .012)], iron, k2, 30, X); strut("legpiston", h_+V(s*.018, 0, -.02), k2+V(s*.012, 0, .01), .0135, steel, iron); a2 = B.legs[s][1]; b2 = drop(lambda p, s=s: B.shoe(p, s, .014, .320, .007), np.array([[s*.7, a2[1], .270]]), (-s, 0, 0), .012)[0]; strut("shinbar", k2+V(s*.012, 0, -.01), b2, .0100, steel, iron)
    el, wr = B.arms[1]; ax = unit(wr-el)                                                             # the guard: plates on a bare arm, each its own length
    for k, (t0, h_, r) in enumerate(((.62, .034, .051), (.84, .030, .046))): c = el+(wr-el)*t0; ring_band("plate", c, frame(ax), r, h_*1.7, .007, (iron, orange)[k], 40)
    w = B.arms[-1][1]; hd = unit((.62, -.55, .56)); u = unit(shaft1-shaft0); tube("handle", np.linspace(shaft0, shaft1, 24), .0165, iron); [ring_band("knurl", shaft0+u*z, frame(u), .0155, .018, .006, brass, 24) for z in (.015, .13, .50, .60)]       # a powered wrench as long as an arm
    M = frame((0, -1, 0), np.cross(u, (0, -1, 0))); X, Y = M[:, 0], u; jaw = np.array([(-.030, -.02), (-.052, .035), (-.088, .070), (-.090, .118), (-.050, .152), (-.030, .140), (-.050, .100), (-.030, .072), (.020, .072), (.034, .100), (.026, .150), (.052, .160), (.086, .120), (.078, .060), (.046, .020), (.030, -.02)]); o = np.concatenate([shaft1+np.outer(jaw[:, 0], X)+np.outer(jaw[:, 1], Y)+V(0, s*.017, 0) for s in (-1, 1)]); n = len(jaw); tube("jaw", [shaft1-u*.16, shaft1-u*.02], .030, orange); ring_band("jaw", shaft1-u*.060, frame(u), .0300, .010, .0022, hot, 32); ob = put("jaw", o, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], steel, smooth=False); b = ob.modifiers.new("b", "BEVEL"); b.width = .006; b.segments = 3
    D = unit(V(.55, -.62, .15)); hands(B, S, {-1: held[1:], 1: (unit((-.62, -.35, -.62)), (-.35, .75, -.25), dict(curl=(38, 45, 26), spread=.8))}, 1.34, 1.14)

    def foundry():
        dark = Mat("wall", "#3a3a3c", .75, .4); dark.shade(dark.noise(1.2, 9), .4, 1.5); dark.bump(dark.noise(9, 8), .02); hot, st = glow("hot", "#ff7a1e", 22), dark.m; R = np.random.default_rng(4); h, w_ = 300, 600; v = np.linspace(0, 1, h)[:, None]; u = np.linspace(-1, 1, w_)[None]; g = blend([(0, "#ff9a3c"), (.3, "#b8481c"), (.65, "#4a2118"), (1, "#1a1416")], np.clip(v*1.1+.25*np.abs(u)-.1+.25*(fbm(h, w_, 5, 3)-.5), 0, 1)); card("far", g, (0, 26, 5), 40, 1.6)
        for i in range(6):
            for s in (-1, 1): x, y = s*(3.6+.15*i), 3.5+i*3.4; boxes("post", [(x, y, 3), (x, y-.30, 3), (x, y+.30, 3)], [(.05, .30, 4), (.26, .04, 4), (.26, .04, 4)], st); boxes("brace", [(x-s*.8, y, 4.9)], [(.9, .10, .12)], st, yaw=0); balls("worklamp", [(x-s*.45, y-.3, 3.1)], .09, glow("wl", "#ffd890", 16), 14)
            y = 3.5+i*3.4; boxes("truss", [(0, y, 5.3), (0, y, 6.1)], [(4.4, .10, .10), (4.4, .10, .10)], st); [tube("web", [(-4.2+k*1.05, y, 5.3+.8*(k % 2)), (-3.15+k*1.05, y, 6.1-.8*(k % 2))], .05, st) for k in range(8)]
        boxes("floor", [(0, 14, -.9)], [(16, 14, .1)], st); boxes("catwalk", [(2.9, 12, 2.5), (-2.9, 12, 2.0)], [(1.1, 9, .06), (1.1, 9, .06)], st); [tube("rail", [(s*1.85, 3.2, z), (s*1.85, 21, z)], .03, metal("rail", "#c98a2a", .5)) for s, z in ((1, 3.5), (1, 3.05), (-1, 3.0), (-1, 2.55))]
        c = (-1.95, 9.5, 2.65); M = rot(0, 0, .62); lathe("ladle", [(.75, -1.0), (.95, -.8), (1.10, .6), (1.20, .65), (1.20, .85), (1.04, .85), (.95, .2), (.0, .1)], stone("lining", "#5a4a42", 3), c, 48, M); lathe("melt", [(.0, .60), (1.02, .60), (1.02, .58), (0, .55)], hot, c, 40, M); q = np.linspace(0, 1, 30); P = np.stack([-1.15+.62*q, 9.5+0*q, 3.20-3.5*q**1.9], 1); tube("pour", P, .115-.055*q, glow("pour", "#ffb347", 40)); boxes("mould", [(-.5, 9.5, -.45)], [(1.0, .8, .38)], st); balls("splash", np.stack([-.5+R.normal(0, .55, 240), 9.2+R.normal(0, .4, 240), .1+np.abs(R.normal(0, .75, 240))], 1), R.uniform(.008, .028, 240), glow("spark", "#ffd070", 40), 6); [tube("chain", [(c[0]+k, 9.5, 3.3), (c[0]+k*.3, 9.5, 6.3)], .05, st) for k in (-1.1, 1.1)]
        for k in range(3): lathe("roller", [(.0, -1.6), (.42, -1.6), (.42, 1.6), (.0, 1.6)], metal("roll", "#8a7a6c", .35), (3.0, 8+k*1.6, .15), 40, frame((1, 0, 0))); boxes("slab", [(2.9, 9.6, .72)], [(1.1, 2.3, .12)], glow("slab", "#ff5a18", 9))
        P = np.stack([R.uniform(-5, 4, 170), R.uniform(3, 12, 170), R.uniform(.2, 4.2, 170)], 1); [None]; balls("embers", P, R.uniform(.004, .013, 170), glow("ember", "#ff9a40", 40), 6); lamp((-1.2, 8.4, 2.4), None, 520, .5, "#ff8a30", "POINT"); lamp((2.6, 7.6, 2.0), None, 300, .5, "#ff7a28", "POINT"); haze("#d8713a", (0, 11, 1.6), 24, 6, .5, .30); haze("#6a7f90", (0, 6.5, 4.6), 18, 4, .35, .25); plate = Mat("plate", "#5a5450", .42, .85); plate.shade(plate.noise(3, 9), .45, 1.4); plate.bump(plate.noise(30, 6), .004); floor(plate.m, 2.1, 1.2, metal("lip", "#c98a2a", .5)); T = [(x*.16+(.08 if j % 2 else 0), .1+j*.08, .001) for x in range(-13, 14) for j in range(-26, 27) if math.hypot(x*.16, j*.08) < 1.15]; [boxes("treadplate", T[i::2], (.030, .006, .0035), plate.m, yaw=.785 if i else -.785) for i in (0, 1)]
    lights = [((-1.9, -1.9, 2.3), 135, .8, "#ffe0bc"), ((1.8, 1.2, 1.7), 170, .7, "#ff8436"), ((2.1, -1.9, 1.5), 26, 1.4, "#8fb4d8"), ((-2.0, 1.2, 2.2), 110, .7, "#ff9c50")]
    return foundry, lights, dict(amb=("#4a4a55", .45))


# ---------------------------------------------------------------- The Long Watch: six generations awake so others could sleep
def watch():
    S = "#5d3b28"; B = Body({-1: ((-.290, .030, 1.120), (-.215, -.245, 1.205)), 1: ((.255, .075, 1.115), (.105, -.175, 1.060))}, wide=1.0, deep=.96, arm=.95, slope=.004, leg=.94, rise=.030, skirt=(.30, .245))
    H = Head((0, -.030, 1.665), (.10, .02, .03), 1.10, wide=.94, long=1.13, jaw=.96, chin=1.05, cheek=.90, gaunt=.45, nose=1.10, nose_w=1.05, bridge=1.15, hook=.5, lips=.95, eye=1.04, lid=.55, brow=1.3, age=1.15, smile=-.10, beam=(1.10, .82), ears=1.12, lift=(-.4, 1.8), grin=(1.2, 0), stern=.9, bag=1.0, brow_w=1.55, form=1).build(S, "#7a6a50", "#6e3b34", marks=[([(-.0400, .0460), (-.0375, .0260), (-.0385, .0150)], .0013, (2.1, 1.7, 1.55), .85), ([(-.0400, -.0130), (-.0430, -.0290)], .0013, (2.1, 1.7, 1.55), .85)]); H.brows("#c9c5bf", 1.6); H.lashes(.6)
    wm = hair_mat("#cfccc6", .4); cap(H, "crop", wm, lambda p: H.line(p, .004), (0, .80, .60), .0125, wool=1.0, fade=.014, cols=320, rows=58, seed=5)      # a close white crop of tight curls
    def goat(p): q = mirror(H.own(p)); x, y, z = q.T; return np.maximum(np.maximum.reduce([z+.074+.6*np.maximum(x-.018, 0)*-1, -z-.120, x-.058]), y+.012)
    cap(H, "beard", wm, goat, (0, -.45, -.90), lambda p: .0085+.0110*np.clip((-.070-p[:, 2])/.035, 0, 1), wool=.85, fade=.007, cols=260, rows=52, seed=6, mid=(0, -.030, -.045)); K.mustache(H, wm)
    navy, red, silver, black = "#1d2438", "#b3271e", metal("silver", "#b9bfc8", .25), composite("black", "#17191e", .38)
    # A pressure coat built like a bulwark: a collar to the ears, a heat cape over one shoulder, frost on the fabric, a red light for every hour awake.
    ember, pale, slate = glow("ember", "#ff4a30", 7), glow("pale", "#a9d4ff", 5), composite("slate", "#39435a")
    def coat(p): d = B.torso(p)-.026-.008*step(1.1, .8, p[:, 2]); d = d-drape(p, .020, 7, 1.08, .40); arm = [sleeve(B, p, g, .072, .064, .056, .008) for g in (-1, 1)]; return join(join(d, arm[0], .03), arm[1], .03)
    def lapel(p): e = .050+.055*step(.9, 1.36, p[:, 2]); return meet(np.maximum(coat(p)-.012, -coat(p)-.004), np.maximum.reduce([-p[:, 0]-e, p[:, 0]-.085-.03*step(1.0, 1.3, p[:, 2]), p[:, 1], p[:, 2]-1.40, .930-p[:, 2]]), .006)
    vent = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]-.015)-.004-.26*np.clip(.95-p[:, 2], 0, 1), p[:, 1]), p[:, 2]-.95)                                      # it falls open below the belt, so they can climb
    frost = lambda P, c: where(c, "#8f9bb0", .26*step(1.30, 1.47, P[:, 2]+.012*np.sin(P[:, 0]*23)*np.sin(P[:, 1]*19)))
    ribs = lambda P: where(tint(P, navy), "#10141f", (((np.abs(((P[:, 2]*14) % 1)-.5) < .022) & (P[:, 2] < 1.36))*1.0)*.7)
    wear("coat", lambda p: K.hollow(coat(p), p, .30, .013, .58, vent(p)), weave("coat"), lambda P: frost(P, where(ribs(P), red, step(-.0085, -.0115, coat(P))*(P[:, 2] < .90)))); wear("front", lapel, composite("front", None), lambda P: frost(P, where(tint(P, "#262f48"), "#aab2c0", (np.abs(P[:, 0]+(.050+.055*step(.9, 1.36, P[:, 2]))-.006) < .0032)*1.0)), .0036, (-.2, -.45, .90), (.2, .05, 1.45))
    for i in range(5): c = drop(lapel, np.array([[.006, -.6, .985+.077*i]]), (0, 1, 0), .001)[0]; M = frame(normal(lapel, c[None], .02)[0]); box("button", c, (.034, .0085, .0055), slate, .003, M); box("button", c+M[:, 2]*.0056, (.024, .0016, .0008), ember, 0, M)      # five lit clasps
    # A belt, uniform trousers with a lamp-red seam, and ice boots strapped to the knee.
    belt = lambda p: fitted(np.minimum(coat(p), lapel(p)), .007, .010, np.abs(p[:, 2]-1.015-.03*p[:, 0])-.021, .004); wear("belt", belt, black, None, .0032, (-.34, -.42, .95), (.34, .34, 1.08)); c = drop(belt, np.array([[.015, -.7, 1.015]]), (0, 1, 0), .001)[0]; lathe("buckle", [(.024, -.002), (.034, -.002), (.034, .006), (.024, .006), (.024, -.002)], silver, c, 4, frame((0, -1, 0))@rot(.785), False)
    slops = lambda p: trousers(B, p, .100, .074, .062, .62, .98, .006); wear("slacks", slops, weave("slacks"), lambda P: where(tint(P, "#2a3350"), red, np.maximum.reduce([(np.abs(P[:, 1]-B.legs[g][0][1]) < .008)*(g*(P[:, 0]-B.legs[g][0][0]) > .03) for g in (-1, 1)])*1.0), .0040, (-.36, -.32, .14), (.36, .32, 1.0)); calves(B)
    shod(B, composite("ice boot", "#1d2027", .34), composite("sole", "#33373f", .7), .011, .435, .006, .006)
    for g in (-1, 1):
        k_, a_, _ = B.legs[g]; up_ = lambda p, g=g: B.shoe(p, g, .011, .435, .006); lo_, hi_ = np.minimum(a_, k_)-V(.13, .24, .1), np.maximum(a_, k_)+V(.13, .16, .02); lo_[2] = .06; hi_[2] = .46
        for z in (.150, .280, .400): wear("bootpart", lambda p, z=z, g=g: fitted(up_(p, g), .005, .001, np.abs(p[:, 2]-z)-.010, .002), slate, None, .0026, lo_, hi_); c = drop(lambda p, g=g: up_(p, g), np.array([[a_[0]+(k_[0]-a_[0])*(z-.1)/.4+g*.020, -.6, z]]), (0, 1, 0), .005)[0]; box("bootpart", c, (.012, .003, .011), silver, .002)
    def collar(p):
        a = np.arctan2(p[:, 0], -(p[:, 1]-.022)); t = np.clip((p[:, 2]-1.44)/.23, 0, 1); r = .100+.062*t**1.2+.020*np.cos(a)*t; gap = step(.30, .62, np.abs(a)); top = 1.515+.155*step(.35, 1.25, np.abs(a))+.018*np.cos(a*2); d = np.hypot(p[:, 0]/1.05, p[:, 1]-.022)-r; return meet(shell(d, .0072), np.maximum.reduce([1.425-p[:, 2], p[:, 2]-top, (.40+.30*t-np.abs(a))*.10]), .005)
    wear("collar", collar, composite("collar", None), lambda P: where(tint(P, "#222b44"), red, step(-.001, .002, (.100+.062*np.clip((P[:, 2]-1.44)/.23, 0, 1)**1.2+.020*np.cos(np.arctan2(P[:, 0], -(P[:, 1]-.022)))*np.clip((P[:, 2]-1.44)/.23, 0, 1))-np.hypot(P[:, 0]/1.05, P[:, 1]-.022))), .0036)
    def cape(p): d = join(B.torso(p), sleeve(B, p, 1, .080, .080, .075, 0), .09)-.048; e = 1.045+.02*np.sin(p[:, 0]*30); d = d-.030*step(1.38, 1.05, p[:, 2])-.013*np.sin(np.arctan2(p[:, 1]-.02, p[:, 0]-.10)*9+np.sin(p[:, 2]*9))*step(1.42, 1.15, p[:, 2]); return meet(shell(d, .0062), np.maximum.reduce([e-p[:, 2], .10-np.hypot(p[:, 0], p[:, 1]-.022), .045+.32*(1.46-p[:, 2])*.55-p[:, 0]]), .005)
    inside = lambda P: step(-.002, -.0055, join(B.torso(P), sleeve(B, P, 1, .080, .080, .075, 0), .09)-.048-.030*step(1.38, 1.05, P[:, 2])-.013*np.sin(np.arctan2(P[:, 1]-.02, P[:, 0]-.10)*9+np.sin(P[:, 2]*9))*step(1.42, 1.15, P[:, 2]))
    wear("cape", cape, weave("cape", None, .42, .3), lambda P: frost(P, where(where(tint(P, "#161c2e"), red, inside(P)), "#aab2c0", step(.010, .007, np.abs(P[:, 2]-1.062-.02*np.sin(P[:, 0]*30)))*(1-inside(P)))))
 
    # A chest instrument, two hoses from it to the collar, and a clamp that holds the cape.
    c, n = screen(coat, (-.150, -.7, 1.262), (.034, .040), [(0, .72, .8, .10, ember)]+[(-.55+.37*i, -.05, .11, .34*h, pale) for i, h in enumerate((.5, 1, .7, .9))]+[(-.4+.4*i, -.72, .10, .10, ember if i == 1 else pale) for i in range(3)], case=slate)
    for i, (x, e) in enumerate(((-.016, (-.112, 1.452)), (.014, (-.086, 1.432)))): b = drop(lambda p: np.minimum(coat(p), lapel(p)), np.array([[e[0], -.6, e[1]]]), (0, 1, 0), .004)[0]; tube("hose", spline([c+V(x, -.004, .040), c+V(x, -.022, .080), (c+b)/2+V(.004, -.026, .05), b], 14), .0065, black)
    q = drop(lambda p: np.minimum(coat(p), cape(p)), np.array([[.092, -.6, 1.405]]), (0, 1, 0), .006)[0]; M = frame(normal(cape, q[None], .02)[0]); lathe("clasp", [(0, -.010), (.030, -.010), (.030, .004), (.024, .010), (.017, .010), (.015, .005), (0, .005)], silver, q, 36, M); lathe("clasp", [(0, .0048), (.0135, .0048), (.0135, .0060), (0, .0060)], ember, q, 28, M)
    for g in (-1, 1): wear("cuff", lambda p, g=g: cuff(B, p, g, .060, .036, .006, -.045), slate, None, .0032, B.arms[g][1]-.13, B.arms[g][1]+.13); el, wr = B.arms[g]; [ring_band("stripe", wr-unit(wr-el)*z, frame(wr-el), .0680, .005, .0024, ember if z == .020 else silver, 48) for z in (.020, .032)]
    m = black                                                                                       # gloved hands: one holds the lamp, one rests on the coat
    for g, d, n, o in ((-1, unit((.18, -.86, -.12)), unit((.35, .10, -.9)), dict(curl=(62, 70, 40), spread=.35, thumb=(-.1, .4))), (1, unit((-.88, -.36, .10)), (-.15, .9, -.2), dict(curl=(26, 34, 20), spread=.6))): K.GRIPS[g] = (B.arms[g][1], joints(g, B.arms[g][1], d, n, size=1.07, fat=1.12, **o)); grow("glove", lambda p: join(hand(p, g, B.arms[g][1], d, n, size=1.07, fat=1.12, **o), B.fore(p, g), .02), B.arms[g][1]-.24, B.arms[g][1]+.24, .0028, m)
    w = B.arms[-1][1]; L = w+V(.018, -.098, -.030); h0 = L+V(0, 0, -.205); a = np.linspace(-.35, math.pi+.35, 30); tube("bail", np.stack([h0[0]+.072*np.cos(a), np.full(30, h0[1]), h0[2]+.085+.120*np.sin(a)], 1), .0042, silver)                                       # the watch light, never let go out
    lathe("base", [(0, -.092), (.056, -.092), (.062, -.086), (.062, -.066), (.050, -.060), (0, -.060)], slate, h0, 40); lathe("roof", [(0, .058), (.050, .058), (.062, .064), (.062, .084), (.052, .094), (.030, .098), (0, .098)], slate, h0, 40); lathe("pane", [(.046, -.060), (.046, .058)], glass("pane", "#ffe9d0"), h0, 40); [box("guard", h0+V(.056*math.cos(k), .056*math.sin(k), 0), (.005, .0035, .062), slate, .0015, rot(k)) for k in np.arange(4)*math.pi/2+.6]; lathe("flame", [(0, -.056), (.020, -.056), (.020, .054), (0, .054)], glow("flame", "#ff9a4a", 20), h0, 24); [ring_band("guard", h0+V(0, 0, z), np.eye(3), .0200, .004, .012, silver, 32) for z in (-.03, 0, .03)]; lamp(tuple(h0+V(0, -.09, .02)), None, 7, .04, "#ff9550", "POINT")

    def deck():
        h, w_ = 480, 960; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); x = np.linspace(-1, 1, w_)[None]*np.ones((h, 1)); sky = blend([(0, "#5f87a0"), (.30, "#2c4a6c"), (.65, "#131f3d"), (1, "#080d20")], y); R = np.random.default_rng(21); st = R.random((h, w_)); sky = sky+((st > .9985)*R.random((h, w_))**2*2.2)[..., None]*np.clip(y*2-.5, 0, 1)[..., None]
        for k, (c, z0, amp) in enumerate((("#4fe0a8", .52, .10), ("#58b8e8", .62, .08), ("#a070e0", .70, .07))): ln = z0+amp*np.sin(x*3.2+k*1.7)+.05*np.sin(x*9+k); t = y-ln; ray = .55+.45*fbm(1, w_, 46, 30+k, 3)[0][None]; sky = sky+lin(c)*(np.where(t > 0, np.exp(-t*6.5), np.exp(t*45))*ray*.75)[..., None]
        px, py, pr = .56, .66, .17; rr = np.hypot((x-px)*w_/h/1.0, (y-py)*2)/ (pr*2); on = rr < 1; nz = np.sqrt(np.clip(1-rr**2, 0, 1)); nx = (x-px)*w_/h/(pr*2); ny = (y-py)*2/(pr*2); lit = np.clip(-.72*nx+.35*ny+.55*nz, 0, 1); band = .5+.5*np.sin(ny*17+2.2*fbm(h, w_, 9, 40)); pl = (blend([(0, "#8a5a48"), (.5, "#c99a78"), (1, "#e8d2b0")], band)*lit[..., None]*1.5); sky = np.where(on[..., None], pl+lin("#0b1228"), sky); card("sky", sky, (0, 60, 13), 92, 1.25)
        ice = Mat("ice", "#a9c4d8", .35, coat=.4); ice.shade(ice.noise(.5, 10), .45, 1.35); ice.bump(ice.noise(3, 9), .10); ridge("ice1", 13, 70, -2.2, 5.5, 3, ice.m, 9, 16, 320, 60, 1.6); ridge("ice2", 30, 100, -2, 11, 8, ice.m, 8, 20, 320, 60, 1.7); boxes("plain", [(0, 20, -2.6)], [(60, 40, .2)], ice.m); beam = glow("beacon", "#ff5a3a", 30); [ (tube("mast", [(x_, y_, -2), (x_, y_, z_)], .06, metal("mast", "#555c66", .5)), balls("light", [(x_, y_, z_+.1)], .14, beam, 12)) for x_, y_, z_ in ((-6, 17, 2.6), (-11, 24, 4.4), (4.2, 21, 2.7))]
        hull = Mat("hull", "#343c4a", .55, .6); hull.shade(hull.noise(2, 8), .55, 1.3); hull.bump(hull.noise(14, 7), .006); hl = hull.m
        for i in range(7): x_ = -5.1+i*1.7; tube("rib", spline([(x_*1.0, 4.6-.02*x_*x_, -.6), (x_*1.0, 4.9-.02*x_*x_, 1.7), (x_*.92, 4.3, 3.6), (x_*.7, 2.6, 4.7)], 14), .085, hl); boxes("riblight", [(x_, 4.50-.02*x_*x_, .82)], [(.030, .02, .13)], glow("rl", "#ff4a30", 7))
        for z in (.62, 2.75): tube("sill", spline([(-6.4, 3.7, z), (-3, 4.72, z), (0, 4.9, z), (3, 4.72, z), (6.4, 3.7, z)], 14), .10, hl)
        boxes("bank", [(x_, 4.15-.02*x_*x_, .18) for x_ in np.linspace(-4.6, 4.6, 9)], (.50, .32, .52), hl); R = np.random.default_rng(2); C = [(x_+dx, 3.80-.02*x_*x_, .35+dz) for x_ in np.linspace(-4.6, 4.6, 9) for dx in np.linspace(-.34, .34, 6) for dz in (0, .10, .20)]; pick = R.random(len(C)); [boxes("lamps", [c for c, k in zip(C, pick) if a <= k < b], (.028, .012, .016), glow("pl", col, 6)) for a, b, col in ((0, .30, "#ff5038"), (.30, .55, "#ffb050"), (.55, .70, "#6fc8ff"))]; boxes("floor", [(0, 3, -.75)], [(9, 4, .1)], hl); lathe("chair", [(.0, -.6), (.12, -.6), (.10, .2), (.36, .3), (.36, .4), (0, .42)], black, (2.3, 2.7, .0), 28); haze("#7fb0cc", (0, 11, .8), 40, 4, .6, .5); floor(hl, 1.9, 1.2, glow("lampring", "#ff5a3a", 2.2)); boxes("tread", [(0, .1+k*.11, .002) for k in range(-9, 10)], [(math.sqrt(max(.01, 1.05**2-(k*.11)**2)), .012, .003) for k in range(-9, 10)], hull.m)
    lights = [((-1.5, -2.2, 2.2), 120, .8, "#e6ecf6"), ((1.7, 1.4, 2.5), 170, .7, "#6fd8d0"), ((2.1, -1.8, 1.3), 22, 1.5, "#8aa4d8"), ((-1.9, 1.3, 2.3), 120, .7, "#88b0f0")]
    return deck, lights, dict(amb=("#2c3850", .7))


# ---------------------------------------------------------------- Tellurian Archive: they read by torchlight and dig before they build
def archive():
    S = "#a8734f"; B = Body({-1: ((-.285, .000, 1.115), (-.125, -.235, 1.205)), 1: ((.285, .000, 1.115), (.120, -.235, 1.130))}, wide=.92, deep=.94, bust=.7, hips=1.04, arm=.90, slope=.010, leg=.95, rise=.020, skirt=(.46, .215), legs={-1: ((-.092, -.020, .500), (-.105, .030), (-.24, -1)), 1: ((.120, -.090, .498), (.150, -.085), (.42, -1))})
    H = Head((0, -.045, 1.625), (.14, .10, .05), 1.11, wide=.89, long=1.14, jaw=.92, chin=.88, cheek=1.0, nose=.98, nose_w=.95, bridge=1.0, hook=.4, lips=1.0, upper=.66, lower=.95, bow=.6, mouth=.92, eye=1.02, tilt=.05, lid=.30, age=.45, brow=.65, smile=-.05, beam=(.90, 1.08), lift=(3.2, -.2), grin=(-.2, 3.2), bag=.35, brow_w=1.10, form=1).build(S, "#553218", "#a0403a", marks=[([(-.0290, -.0480)], .0012, (.26, .16, .14), .95)]); H.brows("#1a1412", 1.1); H.lashes(1.2)
    hm, gm = hair_mat("#15100f", .28), hair_mat("#c4beb8")
    cap(H, "sleek", hm, lambda p: H.line(p, -.002), (.05, .84, -.54), lambda p: .0165*(1-.72*np.exp(-((p[:, 0]-.012)/.0030)**2)*np.clip((p[:, 2]-.04)/.03, 0, 1)*np.clip((.05-p[:, 1])/.05, 0, 1)), grey=("#c4beb8", lambda p: (p[:, 0] > .014) & (p[:, 0] < .031) & (p[:, 1] < .06) & (p[:, 2] > .02)), wide=.0065, fade=.010, turn=.4, cols=400, rows=40, seed=3, reach=.99)      # parted, and drawn back smooth to the coil
    b0 = H.out(np.array([[.02, .090, -.060]]))[0]; pts = [b0, b0+V(.078, .026, -.026), V(.156, -.062, 1.484), V(.182, -.184, 1.312), V(.156, -.216, 1.130), V(.146, -.226, 1.000)]; braid("braid", pts, .025, hm, 8, 420, .00030); braid("braid2", [p+V(.004, -.004, 0) for p in map(np.asarray, pts)], .0255, gm, 8, 26, .00032, 9); brass, jade, plum = metal("brass", "#c49a55"), Mat("jade", "#2f8f88", .15, coat=1, sss=.1).m, None
    P = spline(pts, 40); [ring_band("bind", P[i], frame(P[i+1]-P[i-1]), .0225, .018, .004, brass, 40) for i in (74, 128, 176)]
    # Reading lenses on arms, hinged to a band: one down, two swung clear.
    a = np.linspace(0, 2*math.pi, 100, endpoint=False); bd = np.stack([.0905*np.cos(a)*.99, .008+.108*np.sin(a), .062-.030*np.sin(a)*-1*.4], 1); tube("band", H.out(bd), .0036, brass, True); ex, ey, ez = H.ex()
    for i, (c, tilt, r) in enumerate((((.0325, -.108, .000), 0, .0225), ((.062, -.100, .070), .7, .0175), ((.092, -.070, .074), 1.2, .0145))): c = H.out(np.array([c], np.float32))[0]; M = frame(H.R@V(.45*tilt, -1, .55*tilt)); w = np.arange(44)*2*math.pi/44; tube("ring", c+np.stack([(r+.0008)*np.cos(w), (r+.0008)*np.sin(w), 0*w], 1)@M.T, .0017, brass, True); lathe("lens", [(0, -.0008), (r, -.0004), (r, .0004), (0, .0014)], glass("lens", "#dff6f0"), c, 36, M); hub = H.out(np.array([[.081, -.045, .052]], np.float32))[0]; tube("stalk", spline([hub, (hub+c)/2+H.R@V(.012, -.012, .010), c+M[:, 0]*(r if i == 0 else -r)*1.0], 10), .0014, brass)
    lathe("hub", [(0, -.004), (.011, -.004), (.013, 0), (.011, .006), (.004, .009), (0, .009)], brass, H.out(np.array([[.081, -.045, .052]], np.float32))[0], 28, frame(H.R@V(1, -.4, .1)))
    for s in (-1, 1): e = H.lobe(s, .0085); tube("hoop", [e+V(0, 0, .003), e+V(0, 0, -.018)], .0010, brass); [balls("core", (e+V(0, 0, -.020-.011*k))[None], .0062-.0008*k, m, 18) for k, m in enumerate((jade, brass, flat("shell", "#e3d6c1", .3)))]
    # A long sealed coat, open at the throat over a pale suit, its hem lit where the seven strata used to be sewn.
    cyan, warm, plate_ = glow("cyan", "#6ff0dc", 6), glow("warm", "#ffc070", 5), composite("plate", "#c9b48e"); strata = ("#e8dcc4", "#c98a4a", "#8c3f3a", "#5fa8a0", "#d8c49a", "#a3546a")
    wear("shift", lambda p: np.maximum.reduce([B.trunk(p)-.006, .86-p[:, 2], clear(H, p, .008)]), weave("shift"), lambda P: where(tint(P, "#cfc6b6"), "#8d8577", (np.abs(np.abs(P[:, 0])-.035) < .002)*1.0), .0036, (-.26, -.24, .85), (.26, .22, 1.56)); seal(H, lambda p: B.trunk(p)-.006)
    def robe(p): return B.torso(p)-.020-drape(p, .010, 6, 1.10, .60)-.012*step(1.15, .8, p[:, 2])
    def fall(p): return .660-.19*step(-.06, .10, p[:, 1])+.020*np.sin(np.arctan2(p[:, 1], p[:, 0])*2)                                                          # cut to the knee before, long behind
    def cut_(p): x = p[:, 0]-.030*step(1.30, .95, p[:, 2]); return np.maximum((.012+.105*step(1.16, 1.44, p[:, 2])+.10*step(.98, .60, p[:, 2]))-np.abs(x), p[:, 1]-.02)                # parted at the throat and below the belt
    def outer(p): d = join(robe(p), np.minimum(sleeve(B, p, -1, .064, .058, .050, .007, -.03), sleeve(B, p, 1, .064, .058, .050, .007, -.03)), .03); v = np.where(p[:, 1] < .02, cut_(p), -9); return np.maximum.reduce([d, v, clear(H, p), .080-np.hypot(p[:, 0], p[:, 1]-.022)])
    def pattern(P):
        c = tint(P, "#5d2f4d"); c = where(c, "#3b1c31", (np.abs(P[:, 2]-1.02) < .003)*1.0+(np.abs(np.abs(P[:, 0])-.165) < .0025)*(P[:, 2] > 1.02)); u = P[:, 2]-fall(P)
        for i, k in enumerate(strata): c = where(c, k, (np.abs(u-.020-.017*i) < (.0055, .0030)[i % 2])*1.0)
        return where(c, "#c9b48e", step(.010, .006, np.abs(cut_(P)+.006))*(P[:, 1] < .02)*(P[:, 2] > .70))
    wear("outer", lambda p: K.hollow(outer(p), p, fall(p), .010, .62), weave("outer"), pattern, .0040); a = np.linspace(0, 2*math.pi, 120, endpoint=False)
    def lapel(p): a = np.arctan2(p[:, 0], -(p[:, 1]-.022)); u = np.clip((p[:, 2]-1.42)/.13, 0, 1); d = np.hypot(p[:, 0]/1.05, p[:, 1]-.022)-(.102+.020*u); return np.maximum(meet(shell(d, .0062), np.maximum.reduce([1.405-p[:, 2], p[:, 2]-1.490-.050*step(.7, 2.2, np.abs(a)), (.62-np.abs(a))*.10]), .005), clear(H, p))
    wear("collar", lapel, plate_, None, .0036, (-.2, -.17, 1.38), (.2, .2, 1.58)); on = lambda p: np.minimum(outer(p), B.trunk(p)-.006)
    # The bandolier: twelve memory cores, each a library, worn where they can be reached.
    t = np.linspace(0, 1, 40); O = np.stack([-.150+.285*t, np.full(40, -.7), 1.405-.320*t], 1); line = drop(on, O, (0, 1, 0), .006); up_ = normal(on, line, .02); d = np.gradient(line, axis=0); strap = np.concatenate([line+up_*z+s_*w for z, s_, w in ((0, unitrows(np.cross(d, up_)), .026), (.006, unitrows(np.cross(d, up_)), .026), (.006, unitrows(np.cross(d, up_)), -.026), (0, unitrows(np.cross(d, up_)), -.026))]); put("bandolier", strap, [(((k+1) % 4)*40+i, ((k+1) % 4)*40+i+1, k*40+i+1, k*40+i) for k in range(4) for i in range(39)]+[(120, 80, 40, 0), (79, 119, 159, 39)], composite("strap", "#2b2023"), smooth=False)
    for i in range(9):
        k = 3+i*4; c = line[k]+up_[k]*.017
        if min(np.linalg.norm(c-B.arms[g][1]-V(g*-.02, -.02, .03)) for g in (-1, 1)) < .085: continue                      # clear of the hands
        ax = unitrows(np.cross(d, up_))[k]; M = frame(ax); lathe("core", [(0, -.022), (.0100, -.022), (.0100, .022), (0, .022)], (cyan, warm, cyan, cyan, warm)[i % 5], c, 20, M); [lathe("corecap", [(0, -.007), (.0128, -.007), (.0128, .005), (.010, .007), (0, .007)], plate_, c+ax*z, 20, M) for z in (-.022, .022)]
    # A forearm reader, a belt with a lit latch, suit trousers and hard digging boots.
    for g in (1,): q, dd = outer_arm(B, g, .50); el, wr = B.arms[g]; c, n = screen(lambda p: sleeve(B, p, g, .064, .058, .050, .007, -.03), q, (.024, .040), [(0, .74, .8, .08, warm)]+[(0, .42-.27*i, .8*w_, .045, cyan) for i, w_ in enumerate((.9, .55, .75, .35, .6))], d=dd, case=plate_)
    for g in (-1, 1): wear("cuff", lambda p, g=g: cuff(B, p, g, .0515, .020, .0050, -.040), plate_, None, .0032, B.arms[g][1]-.13, B.arms[g][1]+.13)
    slacks = lambda p: trousers(B, p, .098, .074, .060, .74, .98, .005); wear("slacks", slacks, weave("slacks"), lambda P: where(tint(P, "#8f8577"), "#5d5549", (np.abs(P[:, 2]-.62-.1*np.abs(P[:, 0])) < .003)*1.0), .0040, (-.36, -.32, .10), (.36, .32, 1.0)); calves(B, {"seam"}); shod(B, composite("digboot", "#4a3a34", .5, .1), composite("sole", "#231c1a", .7), .010, .300, .006, .004)
    for g in (-1, 1): k_, a_, _ = B.legs[g]; wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .010, .300, .004), .006, .001, np.maximum(np.abs(p[:, 2]-.225)-.062, (p[:, 1]-a_[1]-(k_[1]-a_[1])*.4)), .008), plate_, None, .0028, np.minimum(a_, k_)-V(.13, .18, 0), np.maximum(a_, k_)+V(.13, .13, 0)); wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .010, .300, .004), .005, .001, np.abs(B.step_in(p, g)[:, 1]-.085)-.012, .002), plate_, None, .0026, a_-V(.16, .24, .10), a_+V(.16, .16, .1)); wear("kneeplate", lambda p, k_=k_: fitted(slacks(p), .010, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.050, (p[:, 2]-k_[2])/.070)-1, (p[:, 1]-k_[1]+.01)*12)*.05, .008), plate_, None, .0034, k_-V(.12, .20, .12), k_+V(.12, .10, .12))
    belt = lambda p: fitted(np.minimum(robe(p), B.torso(p)-.012), .008, .012, np.abs(p[:, 2]-1.045)-.022, .004); wear("belt", belt, composite("belt", "#2b2023"), None, .0032, (-.3, -.42, 1.0), (.3, .35, 1.13)); screen(belt, (.030, -.7, 1.045), (.022, .013), [(-.5+.5*i, 0, .14, .6, cyan) for i in range(3)], case=plate_)
    ink = lambda P, c, g: where(c, "#20243a", .75*step(.115, .150, np.linalg.norm(P-B.arms[g][1], axis=1))*(g < 0)) if g < 0 else c
    hands(B, S, {-1: (unit((.62, -.62, .42)), unit((.55, .25, .60)), dict(curl=(34, 36, 22), spread=1.0, thumb=(0, .15))), 1: (unit((-.72, -.62, .05)), unit((-.10, .10, 1.0)), dict(curl=(20, 26, 18), spread=1.2, thumb=(-.05, -.10)))}, .92, 1.04, None, ink)
    c = V(-.010, -.345, 1.245); M = frame((.25, -.1, 1)); lathe("relic", [(0, -.055), (.020, -.052), (.034, -.030), (.037, 0), (.032, .030), (.018, .052), (0, .056)], Mat("relic", "#143c3c", .12, coat=1).m, c, 7, M, False)                                                     # something older than they are, still warm
    for k in range(7): t = np.linspace(-1, 1, 14); aa = k*2*math.pi/7+t*.8; r = .0385*np.sqrt(np.clip(1-(t*.86)**2, 0, 1)); tube("vein", np.stack([r*np.cos(aa), r*np.sin(aa), t*.046], 1)@M.T+c, .0014, glow("vein", "#6ff0dc", 16))
    lamp(tuple(c+V(0, -.02, .10)), None, .9, .05, "#7af0e0", "POINT")

    def stacks():                                                                                    # the core vault: Earth's libraries in racks of light, the dig beyond the lock
        R = np.random.default_rng(8); fr, dk, lite = composite("frame", "#6a5743", .45), composite("dark", "#241d20", .5), composite("lite", "#b8a27e"); cols = ("#5fe8d4", "#ffb868", "#7fd0ff"); C, Ck = [], []
        for s in (-1, 1):
            for bay in range(6):
                y0 = 2.6+bay*2.3; x0 = s*2.35; boxes("upright", [(x0+s*.22, y0-1.12, 3)], [(.36, .10, 4.2)], fr); boxes("uplight", [(x0-s*.150, y0-1.12, 2.2)], [(.008, .022, 2.6)], glow("ul", "#ffc98a", 3)); boxes("back", [(x0+s*.52, y0, 3)], [(.04, 1.1, 4)], dk)
                for sh in range(9):
                    z = -.7+sh*.72; boxes("shelf", [(x0+s*.22, y0, z)], [(.34, 1.05, .045)], fr)
                    for k in range(8): C.append((x0+s*.10, y0-.90+k*.257, z+.32)); Ck.append(9 if R.random() < .10 else (bay*2+sh+(k > 3)*(s > 0)) % 5)
        C, Ck = np.array(C), np.array(Ck); live = Ck < 9; lathe_ = lambda name, prof, m, P: [put(name, np.concatenate([np.stack([np.outer(np.array(prof)[:, 0], np.cos(t)), np.outer(np.array(prof)[:, 0], np.sin(t)), np.repeat(np.array(prof)[:, 1:2], 14, 1)], -1).reshape(-1, 3)+c for c in P]), [(i*len(prof)*14+a*14+b, i*len(prof)*14+a*14+(b+1) % 14, i*len(prof)*14+(a+1)*14+(b+1) % 14, i*len(prof)*14+(a+1)*14+b) for i in range(len(P)) for a in range(len(prof)-1) for b in range(14)], m)] if len(P) else None; t = np.arange(14)*2*math.pi/14
        lathe_("seat", [(.001, -.27), (.105, -.27), (.105, -.18), (.075, -.16), (.001, -.16)], dk, C); lathe_("lid", [(.001, .16), (.080, .16), (.095, .19), (.095, .25), (.001, .26)], lite, C[live])
        for i, c in enumerate(cols): lathe_("core", [(.001, -.17), (.066, -.17), (.066, .17), (.001, .17)], glow("core%d" % i, c, (2.6, 2.2, 2.0)[i]), C[live & (np.array([0, 0, 1, 0, 2])[np.minimum(Ck, 4)] == i)])
        h, w_ = 300, 300; v = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); sky = blend([(0, "#e8b070"), (.5, "#f6dca8"), (1, "#a9b8b0")], v); dune = v < .26+.10*fbm(1, w_, 4, 5)[0][None]; rock = v < (.30+.42*np.clip(np.abs(np.linspace(-1, 1, w_))-.35, 0, 1)**.5*(fbm(1, w_, 9, 6)[0]*1.4))[None]; sky = np.where(rock[..., None], lin("#b5683c")*(.6+.8*fbm(h, w_, 9, 7, 5, 5)[..., None]), sky); sky = np.where(dune[..., None], lin("#d99a58")*(.7+.6*fbm(h, w_, 5, 9, 5, 3)[..., None]), sky); card("sky", sky, (0, 26, 3.6), 11, 1.5)
        t2 = np.linspace(0, 2*math.pi, 73); ring = lambda r, y_: np.stack([r*np.cos(t2), np.full(73, y_), 2.35+r*np.sin(t2)], 1)                                        # the lock: a round door, standing open
        for name, r0, r1, y0, y1, m in (("wall", 1.95, 8, 16.6, 17.2, dk), ("lock", 1.80, 2.35, 16.2, 16.8, fr), ("lockrim", 1.76, 1.90, 16.0, 16.4, lite)): V_ = np.concatenate([ring(r0, y0), ring(r1, y0), ring(r1, y1), ring(r0, y1)]); put(name, V_, [(k*73+i, k*73+i+1, ((k+1) % 4)*73+i+1, ((k+1) % 4)*73+i) for k in range(4) for i in range(72)], m, smooth=False)
        tube("locklight", ring(2.10, 16.15)[:-1], .035, glow("ll", "#5fe8d4", 7), True); [lathe("lockbolt", [(0, 0), (.09, 0), (.09, .08), (0, .09)], lite, (2.13*math.cos(k), 16.2, 2.35+2.13*math.sin(k)), 6, frame((0, -1, 0)), False) for k in np.arange(12)*math.pi/6+.26]
        [(boxes("vault", [(0, 1.5+k*2.3, 5.2)], [(2.7, .12, .12)], fr), boxes("vaultlight", [(0, 1.5+k*2.3, 5.06)], [(1.1, .035, .012)], glow("vl", "#ffdcae", 9)), lamp((0, 1.5+k*2.3, 4.9), None, 40, .3, "#ffcf96", "POINT")) for k in range(7)]
        boxes("floor", [(0, 9, -.86)], [(3, 9, .06)], composite("flags", "#4a3f3b", .28)); [boxes("rail", [(s*.95, 9, -.79)], [(.030, 8, .012)], glow("rl", "#5fe8d4", 4)) for s in (-1, 1)]; haze("#ffd8a0", (0, 12, 1.8), 8, 6, .8, .35); floor(composite("landing", "#8a7866", .4), 1.75, 1.2, glow("li", "#7ff0dc", 2)); balls("dust", np.stack([R.uniform(-1.8, 1.8, 60), R.uniform(1, 9, 60), R.uniform(.6, 3.2, 60)], 1), R.uniform(.003, .006, 60), glow("dust", "#ffe0a8", 6), 6)
    lights = [((-1.8, -1.8, 2.6), 100, .8, "#ffe8cc"), ((1.6, 1.5, 2.5), 140, .7, "#ffb868"), ((2.0, -2.0, 1.2), 20, 1.5, "#ffdcc0"), ((-1.7, 1.4, 2.3), 120, .7, "#6fe8d8")]
    return stacks, lights, dict(amb=("#6a5440", .5))


# ---------------------------------------------------------------- Tidewright League: they ran the ship's water; the sea is a street
def tidewright():
    S = "#cf9d74"; s0, s1 = V(-.412, -.312, .005), V(-.418, -.286, 2.08); held = grip(-1, s0+(s1-s0)*.625, s1-s0, (.16, -1, .0), .0140, 1.10, 1.26); B = Body({-1: ((-.415, .045, 1.125), held[0]), 1: ((.385, .065, 1.165), (.300, -.134, 1.022))}, wide=1.12, deep=1.14, belly=1.02, hips=1.06, arm=1.24, slope=-.008, leg=1.16, foot=1.08, rise=.030, skirt=(.60, .215), legs={-1: ((-.170, -.070, .505), (-.235, -.040), (-.60, -1)), 1: ((.128, -.030, .505), (.160, .020), (.35, -1))})
    H = Head((0, -.050, 1.612), (-.16, -.02, .07), 1.15, wide=.99, long=1.07, jaw=1.08, chin=1.08, cheek=1.18, nose=.93, nose_w=1.31, bridge=.85, lips=1.1, upper=.85, mouth=1.08, eye=1.12, tilt=.10, lid=.28, smile=.55, age=.55, brow=.95, lift=(2.2, 3.6), grin=(1.0, 2.0), beam=(.95, 1.08), apple=1.3, bag=.4, brow_w=1.45, form=1).build(S, "#5a3a20", "#a8574a", stubble=.35, hairc="#17171a", flush=2.0); H.brows("#141316", 1.7); H.lashes(.7)
    hm = hair_mat("#121114", .25); cap(H, "pulled", hm, lambda p: np.maximum(H.line(p, .018), .030+0*p[:, 0]-p[:, 2]), (0, .42, .90), .0060, wide=.0052, fade=.006, turn=.15, seed=5)      # wet, and pulled up hard to the knot
    kc = H.out(np.array([[0, .062, .142]]))[0]; [K.wound("knot", c, .017, hm, _rope(c, .017, 1200, 11+k), 5) for k, a in enumerate((np.linspace(0, 6.5, 60), np.linspace(1, 7.4, 60))) for c in [kc+np.stack([.030*np.cos(a)*(1-.2*k), .024*np.sin(a), np.full(60, .012*k)+.006*np.sin(a*2)], 1)]]
    a = np.linspace(0, 1, 40); tails = np.stack([kc+V(math.cos(t0)*.03, .02+math.sin(t0)*.02, .02)+np.outer(a, V(math.cos(t0)*.14, .07, .055+.03*math.sin(t0*3)))+np.outer(a*a, V(.05, 0, -.13)) for t0 in np.random.default_rng(2).random(500)*6.28]); strands("spray", tails, .00030, hm, .4)                                                         # a wet topknot, thrown by the wind
    def chin(p): q = mirror(H.own(p)); x, y, z = q.T; return np.maximum(np.maximum.reduce([z+.080, -z-.118, x-.020]), y+.02)
    if K.LIVE: K.mustache(H, hm)
    cap(H, "goatee", hm, chin, (0, -.35, -.93), lambda p: .0060+.0170*np.clip((-.082-p[:, 2])/.030, 0, 1)*np.clip(1-np.abs(p[:, 0])/.022, 0, 1)**.6, wide=.0100, fade=.006, turn=.1, cols=220, rows=40, seed=6, mid=(0, -.045, -.075), even=True)
    for s in (-1, 1): e = H.lobe(s, .0065); a = np.linspace(0, 6.283, 40, endpoint=False); tube("hoop", e+np.stack([0*a, .013*np.cos(a), -.010+.013*np.sin(a)], 1), .0019, metal("g", "#e0b050"), True)
    brass, orange, teal = metal("brass", "#cda04c"), None, None
    # A pressure suit as smooth as a seal, a hard float ring in nine cells, a breather, and lights that show under water.
    aqua, sun, hull_ = glow("aqua", "#5ff0dc", 6), glow("sun", "#ffb648", 7), composite("hull", "#d8d3c4")
    def vest(p): return np.maximum(np.maximum.reduce([B.trunk(p)-.010, .88-p[:, 2], .010-H.skin(H.loc(p))*H.size]), np.abs(p[:, 0])-.205+.10*np.maximum(0, p[:, 2]-1.40))
    def scales(P): x = np.abs(P[:, 0]); c = tint(P, "#10474a"); c = where(c, "#1b7f7a", (x > .128+.05*step(1.1, 1.35, P[:, 2]))*1.0); c = where(c, "#0a2c30", ((np.abs(((P[:, 2]*22) % 1)-.5) < .07) & (x < .10) & (P[:, 2] < 1.24))*1.0); return where(c, "#d8d3c4", (np.abs(x-.128-.05*step(1.1, 1.35, P[:, 2])) < .0035)*1.0)
    wear("vest", vest, Mat("neo", None, .38, coat=.25).m, scales, .0036); 
    cells = []                                                                                       # the float collar: seven cells, each cinched to the next
    for i in range(9): a = -2.35+i*.5875; cells.append((V(.150*math.sin(a), .006-.135*math.cos(a)-.012*(abs(a) < 1), 1.452-.062*math.cos(a)), a))
    def floats(p):
        d = np.full(len(p), 9., np.float32)
        for i, (c, a) in enumerate(cells): t = V(math.cos(a), math.sin(a), 0); d = join(d, path(p, [c-t*.044, c-t*.014, c+t*.014, c+t*.044], [.032, .052, .052, .032]), .006)
        return d-.0016*np.sin(np.arctan2(p[:, 0], -p[:, 1])*62)*step(.02, .0, d)
    wear("float", floats, composite("rubber", "#dd6a30", .45, .3), None, .0036); [box("floatlight", drop(floats, (c+V(math.sin(a), -math.cos(a), .25)*.08)[None], -V(math.sin(a), -math.cos(a), .25)/math.sqrt(1.0625), .0004)[0], (.013, .0022, .0045), sun, .001, np.stack([V(math.cos(a), math.sin(a), 0), V(math.sin(a), -math.cos(a), 0), V(0, 0, 1)], 1)) for i, (c, a) in enumerate(cells) if i % 2 == 0]
    for i in range(8): (c, a), (e, b) = cells[i], cells[i+1]; m = (c+e)/2; t = unit(e-c); ring_band("cinch", m, frame(t), .0345, .012, .004, composite("web", "#262b2f"), 40)
    web = composite("web2", "#262b30"); belt = lambda p: fitted(B.torso(p), .016, .004, np.abs(p[:, 2]-1.000)-.024, .006); wear("belt", belt, web, None, .0036, (-.36, -.40, .93), (.36, .36, 1.07))
    for s in (-1, 1): P = np.array([[s*x, -.7, z] for x, z in spline([(.088, 1.350), (.108, 1.26), (.104, 1.15), (.080, 1.030)], 14)]); q = drop(vest, P, (0, 1, 0), .003); boxes("web", q, (.013, .003, .0075), web)
    for i, x in enumerate((-.185, -.115, .115, .185)): c = drop(belt, np.array([[x, -.7, 1.0]]), (0, 1, 0), .008)[0]; box("ballast", c, (.026, .016, .030), hull_ if i % 2 else composite("ballast", "#dd6a30"), .006, frame((0, 0, 1), np.cross((0, 0, 1), normal(belt, c[None], .02)[0])))
    c = drop(vest, np.array([[0, -.7, 1.205]]), (0, 1, 0), .004)[0]; M = frame(normal(vest, c[None], .02)[0])                # the breather: a drum on the breastbone, a hose over each shoulder
    lathe("drum", [(0, -.012), (.056, -.012), (.056, .016), (.050, .026), (.036, .028), (.034, .020), (0, .020)], hull_, c, 48, M); ring_band("drumlight", c+M[:, 2]*.0215, M, .0265, .003, .0055, aqua, 48); lathe("drum", [(0, .018), (.018, .018), (.016, .030), (0, .032)], composite("cap", "#dd6a30"), c, 6, M, False)
    for s in (-1, 1): t = np.linspace(0, 1, 26); O = np.stack([s*(.050+.095*np.sin(t*1.9)), np.full(26, -.8), 1.205+.165*t**1.2], 1); q = drop(lambda p: np.minimum(vest(p), floats(p)), O, (0, 1, 0), .016); q[0] = c+V(s*.050, -.004, 0); tube("breath", spline(q[::3], 10), .0125, composite("hose", "#1c2226", .6)); K_ = spline(q[::3], 10); [ring_band("rib", K_[i], frame(K_[i+1]-K_[i-1]), .0125, .004, .0022, composite("hose2", "#39434a"), 20) for i in range(4, len(K_)-4, 4)]
    screen(vest, (-.004, -.7, 1.092), (.034, .015), [(-.75+.25*i, -.6+.5*h, .07, .5*h, aqua) for i, h in enumerate((.3, .55, .8, 1, .8, .55, .3))], case=web)
    # Suit legs with a lit line down each, orange guards, and short sea boots.
    wade = lambda p: trousers(B, p, .110, .084, .064, .95, .99, .005); wear("wade", wade, weave("neo2", None, .45, .25), lambda P: where(tint(P, "#10474a"), "#1b7f7a", np.maximum.reduce([(np.abs(P[:, 1]-B.legs[g][0][1]-.01) < .009)*(g*(P[:, 0]-B.legs[g][0][0]) > .03) for g in (-1, 1)])*1.0), .0042, (-.44, -.36, .06), (.42, .36, 1.0)); calves(B, {"wade", "seam"})
    for g in (-1, 1):
        k_, a_, _ = B.legs[g]; z = np.linspace(.80, .26, 40); h_ = B.hip(g); x = np.where(z > k_[2], h_[0]+(k_[0]-h_[0])*(h_[2]-z)/(h_[2]-k_[2]), k_[0]+(a_[0]-k_[0])*(k_[2]-z)/(k_[2]-a_[2]))+g*.042; litline(wade, np.stack([x, np.full(40, -.7), z], 1)[np.abs(z-k_[2]) > .095], aqua, .0020) if False else [litline(wade, np.stack([x, np.full(40, -.7), z], 1)[w], aqua, .0020) for w in (z > k_[2]+.095, z < k_[2]-.095)]
        wear("kneeplate", lambda p, k_=k_: fitted(wade(p), .014, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.058, (p[:, 2]-k_[2]+.005)/.082)-1, (p[:, 1]-k_[1]+.01)*12)*.055, .009), composite("guard", "#dd6a30"), None, .0034, k_-V(.14, .22, .13), k_+V(.14, .10, .13))
        wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .012, .235, .004), .004, .001, np.minimum(np.abs(p[:, 2]-.222)-.012, .118-B.step_in(p, g)[:, 1]), .003), hull_, None, .0028, a_-V(.18, .27, .12), a_+V(.18, .18, .15))
    shod(B, composite("seaboot", "#dd6a30", .42, .4), hull_, .012, .235, .008, .004)
    def inked(P, c, g):                                                                              # a tide table, tattooed round both arms
        el, wr = B.arms[g]; ax = unit(wr-el); u = (P-el)@ax; r = P-el-u[:, None]*ax; s = unit(np.cross(ax, (0, 1, 0))); a = np.arctan2(r@s, r@np.cross(ax, s)); w = .009*np.sin(a*4); on = np.zeros(len(P))
        for z, t in ((.075, .0045), (.095, .0020), (.115, .0060), (.140, .0020), (.158, .0040)): on = np.maximum(on, (np.abs(u-z-w) < t)*1.0)
        return where(c, "#1d3a48", on*.8)
    def arm_ink(P, g):
        c = inked(P, tint(P, S), g); sh, el = B.shoulder(g), B.arms[g][0]; ax = unit(el-sh); u = (P-sh)@ax; r = P-sh-u[:, None]*ax; s = unit(np.cross(ax, (0, 1, 0))); a = np.arctan2(r@s, r@np.cross(ax, s)); on = (np.abs(((u*28+.45*np.abs(np.sin(a*3))) % 1)-.5) < .13)*(u > .06)*(u < .21); return where(c, "#1d3a48", on*.75)
    for g in (-1, 1): grow("arm", lambda p, g=g: B.limb(p, g), np.minimum(np.minimum(B.shoulder(g), B.arms[g][0]), B.arms[g][1])-.10, np.maximum(np.maximum(B.shoulder(g), B.arms[g][0]), B.arms[g][1])+.10, .0032, skin_mat(.42), lambda P, g=g: arm_ink(P, g)); wear("shoulder", lambda p, g=g: np.maximum(join(B.upper(p, g), B.torso(p)-.002, .03)+.0022*step(.195, .225, g*p[:, 0]), .150-g*p[:, 0]), skin_mat(.42), lambda P, g=g: arm_ink(P, g), .0036, (min(.14*g, .34*g), -.2, 1.2), (max(.14*g, .34*g), .2, 1.52))
    hands(B, S, {-1: held[1:], 1: (unit((-.36, -.50, -.62)), (-.42, .72, -.25), dict(curl=(9, 11, 8), spread=.9))}, 1.26, 1.10, None, inked, .0022)
    tube("hook", np.linspace(s0, s1, 40), .0140, composite("spar", "#23464a", .35)); [ring_band("grip", s0+(s1-s0)*z, frame(s1-s0), .0142, .012, .0028, web, 30) for z in np.arange(.575, .675, .0066)]; [ring_band("grip", s0+(s1-s0)*z, frame(s1-s0), .0142, .010, .0022, aqua, 30) for z in (.50, .515, .74, .86)]; a = np.linspace(-.3, 3.4, 26); tube("iron", np.stack([-.418+.045-.045*np.cos(a), np.full(26, -.288), 1.945+.05*np.sin(a)+.0*a], 1), .0075*np.linspace(1.2, .5, 26), hull_); lathe("ferrule", [(.0145, -.05), (.020, -.045), (.020, .04), (.012, .07), (.001, .15)], hull_, (-.4176, -.2878, 1.935), 24); lathe("float", [(0, -.052), (.020, -.050), (.040, -.024), (.040, .024), (.020, .050), (0, .052)], glass("gl", "#8fe0d8"), (-.316, -.285, 1.865), 30); [ring_band("ferrule", (-.316, -.285, 1.865+z), np.eye(3), .0400, .007, .003, hull_, 40) for z in (-.022, .022)]; balls("glowfloat", [(-.316, -.285, 1.865)], .020, glow("fl", "#ffb060", 12), 14); tube("fline", spline([(-.418, -.288, 1.95), (-.366, -.288, 1.945), (-.316, -.285, 1.915)], 8), .0040, hull_)

    def dock():
        h, w_ = 460, 920; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); x = np.linspace(-1, 1, w_)[None]*np.ones((h, 1)); sky = blend([(0, "#ffcf8a"), (.12, "#ff9a5e"), (.32, "#e0688a"), (.60, "#5f5aa0"), (1, "#20305e")], y); sx, sy = -.30, .115; r = np.hypot((x-sx)*2, y-sy); sky = sky+lin("#ffd890")*(np.exp(-r*5)*1.3)[..., None]+lin("#fff4d0")*(step(.062, .054, r)*7)[..., None]; cl = np.clip(fbm(h, w_, 6, 14, 6, 3.4)*2.8-1.30, 0, 1)*np.clip(y*4-.2, 0, 1); lit = blend([(0, "#ffb870"), (.5, "#f0708a"), (1, "#7a6aa8")], y); sky = sky*(1-cl[..., None]*.85)+lit*(cl*.85)[..., None]; mo = np.hypot((x-.52)*2, y-.72); mlit = np.clip(.9-(x-.52)*5-.3*(y-.72)*6, .1, 1.2); sky = np.where((mo < .12)[..., None], lin("#c8d8e0")*(mlit*.7)[..., None]+sky*.25, sky); card("sky", sky, (0, 90, 17.4), 150, 1.35)
        sea = Mat("sea", "#0e5a62", .07, coat=.6); sea.bump(sea.noise(.9, 6, (1, 2.6, 1)), .16, .9); sea.bump(sea.noise(7, 5, (1, 2.4, 1)), .03, .8); put("sea", [(-90, 1, -1.0), (90, 1, -1.0), (90, 90, -1.0), (-90, 90, -1.0)], [(0, 1, 2, 3)], sea.m); plank = composite("plank", "#5f6c70", .5); line = glow("line", "#5ff0dc", 5); boxes("dock", [(1.9, 2.2+i*.30, -.45) for i in range(26)], (1.9, .135, .035), plank, yaw=.06); [(tube("pile", [(x_, y_, -2), (x_, y_, z_)], .12, plank), lathe("pilelight", [(.121, -.05), (.132, -.05), (.132, .05), (.121, .05), (.121, -.05)], line, (x_, y_, z_-.12), 28)) for x_, y_, z_ in ((.1, 3, .45), (.0, 5.2, .6), (.2, 7.6, .4), (3.7, 4, .7))]; boxes("edge", [(s_, 5.8, -.405) for s_ in (.12, 3.68)], [(.02, 3.9, .010)], line); R = np.random.default_rng(6); win = glow("win", "#ffc56a", 10); tin = [Mat("tin%d" % i, c, .55).m for i, c in enumerate(("#1f7a78", "#d8693a", "#eadfc8", "#b8493a", "#3f8f9a"))]
        for i in range(24):                                                                          # a harbor street of raft houses on stilts
            s = 1 if i % 3 else -1; x_ = s*R.uniform(3.2, 11) if s > 0 else -R.uniform(4.6, 12); y_ = R.uniform(9, 27); w, d, hh = R.uniform(.7, 1.3), R.uniform(.7, 1.1), R.uniform(.7, 1.9); z0 = R.uniform(-.1, .5); m = tin[i % 5]; yaw = R.uniform(-.25, .25); boxes("house", [(x_, y_, z0+hh)], [(w, d, hh)], m, yaw=yaw); [tube("stilt", [(x_+a*w*.8, y_+b*d*.8, -2), (x_+a*w*.8, y_+b*d*.8, z0)], .07, plank) for a in (-1, 1) for b in (-1, 1)]; boxes("deck", [(x_, y_-.2, z0-.05)], [(w+.35, d+.5, .05)], plank, yaw=yaw)
            t = np.linspace(-1, 1, 12); P = np.concatenate([np.stack([x_+t*(w+.22), np.full(12, y_+b*(d+.25)), z0+2*hh+.42*(1-t*t)+.02], 1) for b in (-1, 1)]); put("roof", P, [(k, k+1, 13+k, 12+k) for k in range(11)], tin[(i+2) % 5]).modifiers.new("t", "SOLIDIFY").thickness = .07
            for k in range(int(hh/.55)+1): [boxes("window", [(x_+a*w*.45, y_-d-.03, z0+.55+k*1.05)], [(.15, .03, .20)], win, yaw=0) for a in (-1, 1) if R.random() < .75]
        for x_, y_, H_, col in ((-2.7, 12, 5.2, "#e8743b"), (-5.8, 19, 6.4, "#eadfc8"), (1.3, 24, 5.6, "#1f8d86"), (-1.0, 34, 6.0, "#e0a03c")):                     # boats going home
            u, v = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 16)); w = H_*.42*(1-v*.86)*u; sail = np.stack([x_+w, y_-.50*np.sin(u*math.pi)*(1-v*.6), .1+v*H_*.92], -1).reshape(-1, 3); put("sail", sail, [(r_*16+c_, r_*16+c_+1, (r_+1)*16+c_+1, (r_+1)*16+c_) for r_ in range(15) for c_ in range(15)], cloth("sailcloth", col, 30, sheen=.2)).modifiers.new("t", "SOLIDIFY").thickness = .02; tube("mast", [(x_, y_, -.9), (x_, y_, H_+.2)], .05, plank); grow("hull", lambda p, x_=x_, y_=y_, H_=H_: np.maximum(ball(p, (x_+H_*.12, y_, -.45), (H_*.36, .62, .62)), p[:, 2]+.32), (x_-H_*.3, y_-.8, -1.2), (x_+H_*.6, y_+.8, -.2), .07, tin[2]); balls("nav", [(x_, y_, H_+.25)], .06, win, 8)
        lamp((-6, 3, 3.5), (-2, 14, 2.5), 900, 1.5, "#ffb070"); lamp((3, 4, 4), (1, 20, 2), 700, 1.5, "#ff9a78"); [(tube("pylon", spline([(x_, y_, -1), (x_, y_, z_*.7), (x_-dx*.25, y_, z_*.95), (x_-dx, y_, z_)], 10), .055, plank), boxes("pylonlight", [(x_-dx, y_, z_-.05)], [(.30, .05, .018)], glow("bulb", "#ffd8a0", 16))) for x_, y_, z_, dx in ((4.2, 6.6, 3.3, .7), (4.6, 10.4, 3.6, .7), (-1.9, 9.5, 3.4, -.7))]; ridge("isle", 60, 120, -1.5, 7, 5, stone("isle", "#5a4a6a", 1), 6, 10, 240, 20, 1.6); haze("#ff9a78", (0, 40, 1.0), 90, 7, .8, .5); boxes("stage", [(0, -1.45+i*.205, -.035) for i in range(17)], [(1.75+.10*math.sin(i*2.3), .097, .035) for i in range(17)], plank); boxes("beam", [(s*1.2, .2, -.16) for s in (-1, 1)], (.09, 1.8, .09), plank); [(lathe("pilecap", [(.0, -1.6), (.10, -1.6), (.10, .30), (.13, .32), (.13, .40), (.10, .42), (0, .42)], plank, (s*1.72, y_, 0), 28), lathe("caplight", [(.1005, .20), (.112, .20), (.112, .25), (.1005, .25), (.1005, .20)], line, (s*1.72, y_, 0), 28)) for s in (-1, 1) for y_ in (.0, 1.75)]; boxes("stageedge", [(s*1.60, .18, .0045) for s in (-1, 1)], [(.012, 1.72, .003)], line); boxes("nails", [(s*1.2+d_, -1.45+i*.205, .001) for i in range(17) for s in (-1, 1) for d_ in (-.03, .03)], (.006, .006, .0015), composite("nail", "#2a3236"))
    lights = [((-1.9, -1.6, 2.2), 80, .8, "#ffcf9a"), ((1.8, 1.3, 2.0), 110, .7, "#c08ae8"), ((2.1, -1.9, 1.2), 24, 1.5, "#8fb8d8"), ((-1.9, 1.2, 1.8), 170, .7, "#ff9a50")]
    return dock, lights, dict(amb=("#6a6a8a", .55))


def unitrows(a): return a/np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-6)


# ---------------------------------------------------------------- The Quorum: nine people who think together, one of them speaking
def quorum():
    S = "#e2b79c"; B = Body({-1: ((-.265, -.030, 1.120), (-.075, -.225, 1.180)), 1: ((.265, -.030, 1.120), (.075, -.225, 1.180))}, wide=.90, deep=.86, bust=.45, hips=.92, arm=.84, slope=.016, leg=.86, foot=.92, rise=.034, skirt=(.04, .30), legs={-1: ((-.070, -.075, .502), (-.060, -.090), (-.14, -1)), 1: ((.082, -.010, .505), (.092, .040), (.32, -1))})
    H = Head((0, -.035, 1.660), (.0, .03, 0), 1.10, wide=.89, long=1.10, skull=1.06, jaw=.84, chin=.82, cheek=.95, nose=.85, nose_w=.88, lips=1.10, upper=1.10, lower=.92, bow=1.15, mouth=.90, eye=1.12, lid=.56, brow=.5, smile=.12, ears=.85, lift=(1.2, 2.6), grin=(1.8, -1.0), brow_w=.85, form=1)
    teal = lin("#7fd0c0"); lines = [[(.020, -.084, .062), (.030, -.066, .098), (.052, -.010, .118), (.050, .060, .100)], [(.052, -.062, .020), (.070, -.030, .036), (.078, .010, .066), (.066, .060, .070)], [(.056, -.058, .004), (.072, -.036, -.016), (.066, -.016, -.044), (.052, .010, -.080), (.044, .020, -.13)]]
    H.build(S, "#6fb8c8", "#b06a72"); H.brows("#cfc7b8", .7); H.lashes(1.3); hm = hair_mat("#d9d2c4", .3); gl, pearl, white = glow("thread", "#7ff0dc", 9), Mat("pearl", "#d8d2ec", .18, .35, coat=1).m, None
    cap(H, "down", hm, lambda p: H.line(p, .006), (0, .86, -.52), lambda p: .0070+.0050*np.clip(p[:, 2]/.08, 0, 1), wide=.0068, fade=.014, turn=.6, seed=8)      # swept straight back
    for s in (-1, 1):                                                                                # the implant: fine lines of light set in the skin
        for L in lines: q = spline([(s*x, y, z) for x, y, z in L], 16).astype(np.float32); o = q*V(1.8, 1.8, 1.0)+V(0, -.0, 0); t = np.linalg.norm(o-q, axis=1); d = unitrows(q-o); p = o.copy()
        for L in lines:
            q = spline([(s*x, y, z) for x, y, z in L], 16).astype(np.float32)
            for _ in range(20): q = q-normal(H.skin, q)*(H.skin(q)-.0002)[:, None]
            tube("line", H.out(q), .00115, gl); balls("node", H.out(q[[0, -1]]), .0034, gl, 12)
    # Nine nodes on a halo, one lit brighter: hers. Filaments run from it to the collar.
    c = H.out(np.array([[0, .060, .070]]))[0]; a = np.linspace(-2.05, 2.05, 9); N = np.stack([c[0]+.255*np.sin(a), np.full(9, c[1]+.03), c[2]+.235*np.cos(a)], 1); t = np.linspace(-2.2, 2.2, 90); tube("halo", np.stack([c[0]+.255*np.sin(t), np.full(90, c[1]+.03), c[2]+.235*np.cos(t)], 1), .0042, pearl); tube("halo2", np.stack([c[0]+.235*np.sin(t), np.full(90, c[1]+.036), c[2]+.215*np.cos(t)], 1), .0018, gl)
    for i, n in enumerate(N): r = .026 if i == 4 else .0195; balls("glass", n[None], r, Mat("orb", "#c9b8f0", .08, coat=1, emit=.5).m, 32); balls("core", (n+V(0, -r*.55, 0))[None], r*.62, glow("core", "#9ffbe8" if i == 4 else "#b79cf0", 22 if i == 4 else 6), 24); ring_band("set", n, frame((0, -1, 0)), r*1.02, .012, .004, pearl, 40); k = c+(n-c)*.40+V(0, .01, 0); tube("filament", spline([n, (n+k)/2+V(0, .02, 0), k], 10), .0011, gl)
    # A gown cast in one piece: pleats fanning from the breastbone, a collar of nine unequal fins, light leaking between them.
    def gown(p): a = np.arctan2(p[:, 0], p[:, 2]-1.17); r = np.hypot(p[:, 0], p[:, 2]-1.17); f = np.abs(((a*15/math.pi) % 1)-.5)*2; front = step(.05, -.05, p[:, 1]); d = B.torso(p)-.017-(.0085+.010*step(.35, 1.0, r))*(f-.45)*step(.035, .11, r)*front-.016*step(1.08, .74, p[:, 2]); return d-drape(p, .022, 9, .9, .1)*(1-front)
    def sweep(p): return .70+.35*np.abs(p[:, 0])-.67*step(-.17, .10, p[:, 1])+.02*np.sin(p[:, 0]*30)                              # cut to the thigh in front, to the floor behind
    def body(p): return join(gown(p), np.minimum(sleeve(B, p, -1, .056, .058, .040, .0035), sleeve(B, p, 1, .056, .058, .040, .0035)), .035)
    def dye(P): r = np.hypot(P[:, 0], P[:, 2]-1.17); c = where(tint(P, "#e6e4ee"), "#8d78c8", step(.10, .40, r)); return where(c, "#4a3a86", step(.30, .52, r))
    wear("gown", lambda p: K.hollow(body(p), p, sweep(p), .009, .80), Mat("satin", None, .32, sheen=.5, coat=.15).m, lambda P: where(dye(P), "#8fe0d2", .8*step(-.004, -.007, gown(P))*(P[:, 2] < .8)), .0038)
    # Under it, a pearl suit with one line of light down each leg into the boot.
    suit = lambda p: trousers(B, p, .078, .056, .042, .98, .95, .0015); wear("suit", suit, Mat("suit", "#6a58a8", .34, .1, coat=.5, sheen=.3).m, None, .0034, (-.32, -.32, .05), (.32, .32, .97)); calves(B, {"seam"}); shod(B, Mat("bootpearl", "#efedf6", .22, coat=.8).m, Mat("bootsole", "#4a3a86", .3, coat=.5).m, .008, .400, .003, .0015)
    for g in (-1, 1):
        k_, a_, t_ = B.legs[g]; on = lambda p, g=g: np.minimum(suit(p), B.shoe(p, g, .008, .400, .0015)); z = np.linspace(.86, .135, 60); h_ = B.hip(g); x = np.where(z > k_[2], h_[0]+(k_[0]-h_[0])*(h_[2]-z)/(h_[2]-k_[2]), k_[0]+(a_[0]-k_[0])*(k_[2]-z)/(k_[2]-a_[2]))+g*.022; tube("seam", drop(on, np.stack([x, np.full(60, -.6), z], 1), (0, 1, 0), .0004), .0017, gl)
        wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .008, .400, .0015), .004, .001, np.abs(p[:, 2]-.388+.35*(p[:, 1]-k_[1]))-.007, .002), pearl, None, .0026, np.minimum(a_, k_)-V(.1, .12, -.2), np.maximum(a_, k_)+V(.1, .12, 0))
    for i in range(9):
        s = (i-4)/4; a = s*2.15; b = V(.118*math.sin(a), .024+.088*math.cos(a), 1.425); d = unit((math.sin(a)*.62+.25*s, math.cos(a)*.20, 1.0-.30*abs(s))); L = .345-.150*abs(s)+(.030 if i % 2 else 0); up = unit((math.sin(a), math.cos(a), -.2)); o = leaf("fin", b, d, up, L, .074-.018*abs(s), Mat("fin", "#efedf6" if i % 2 else "#a996dc", .25, coat=.6, sss=.15).m, -.16, 0, 26, .0030); e = b+np.outer(np.linspace(.1, .92, 20), d)*L+np.outer(.16*L*np.linspace(.1, .92, 20)**2, up); tube("rib", e+up*-.001, .0015, gl)
    q = drop(gown, np.array([[0, -.6, 1.17]]), (0, 1, 0), .004)[0]; lathe("heart", [(0, -.004), (.026, -.004), (.030, .0), (.027, .006), (.019, .008), (.018, .004), (0, .004)], pearl, q, 9, frame((0, -1, .05)), False); balls("spark", (q+V(0, -.006, 0))[None], .012, glow("heart", "#9ffbe8", 14), 20)
    for g in (-1, 1): el, wr = B.arms[g]; ax = unit(wr-el); [ring_band("bangle", wr-ax*z, frame(ax), r, .0065, .004, m, 48) for z, r, m in ((.030, .0405, pearl), (.044, .0425, gl), (.058, .0445, pearl))]
    o = dict(curl=(15, 20, 12), spread=1.2, thumb=(.05, -.05), size=1.02); hands(B, S, {-1: (unit((.30, -.55, .78)), unit((.90, -.05, -.30)), o), 1: (unit((-.30, -.55, .78)), unit((-.90, -.05, -.30)), o)}, .82, 1.02, lin("#b8a8e0"))
    for z in (0,): p1 = V(0, -.340, 1.348); balls("thought", p1[None], .020, glow("th", "#b8fff0", 14), 28); [tube("orbit", p1+(np.stack([np.cos(t), np.sin(t), 0*t], 1)*(.036+.008*k))@rot(0, .9+k, k).T, .0009, gl, True) for k, t in enumerate([np.linspace(0, 6.283, 60, endpoint=False)]*3)]; lamp(tuple(p1+V(0, -.03, .02)), None, 2.2, .04, "#9ff0e0", "POINT")

    def commons():
        h, w_ = 360, 720; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); x = np.linspace(-1, 1, w_)[None]*np.ones((h, 1)); sky = blend([(0, "#8f7ac0"), (.35, "#c9a4cc"), (.7, "#8a8ad0"), (1, "#3a3a7a")], y); f = fbm(h, w_, 5, 17, 6, 2)[..., None]; sky = sky*(.55+.8*f); hl = step(.012, -.012, y-.22-.14*fbm(1, w_, 10, 4)[0][None])[..., None]; sky = sky*(1-hl)+lin("#5a3f88")*(.7+.6*f)*hl; card("sky", sky, (0, 40, 7), 62, 1.3)
        w = Mat("shell", "#cfcbe0", .35, coat=.4); w.shade(w.noise(1.5, 6), .8, 1.1); wh = w.m; fl = Mat("floor", "#4a4468", .10, coat=1).m; put("floor", [(-20, -1, -.8), (20, -1, -.8), (20, 30, -.8), (-20, 30, -.8)], [(0, 1, 2, 3)], fl)
        for i in range(9):                                                                           # nine seats of light, one for each of them; the middle is hers and stands empty
            a = (i-4)*.33; r = 9.0; X, Y = r*math.sin(a), 1.0+r*math.cos(a); on = i != 4; lathe("seat", [(.0, -.8), (.80, -.8), (.74, -.62), (.52, -.50), (.46, -.30), (.52, -.20), (0, -.2)], wh, (X, Y, 0), 44); t = np.linspace(0, 1, 40); 
            for s in (-1, 1): tube("petal", np.stack([X+s*(.62*np.sin(t*math.pi)**.8)*math.cos(a), Y-s*(.62*np.sin(t*math.pi)**.8)*math.sin(a), -.55+t*4.3], 1), .055*(1-.6*t), wh); tube("petallight", np.stack([X+s*(.54*np.sin(t*math.pi)**.8)*math.cos(a), Y-s*(.54*np.sin(t*math.pi)**.8)*math.sin(a)-.03, -.55+t*4.2], 1), .014, glow("pl", "#7ff0dc" if on else "#b79cf0", 7))
            if on: grow("mind", lambda p, X=X, Y=Y: join(join(ball(p, (X, Y, 1.62), (.115, .125, .155)), bone(p, (X, Y, 1.35), (X, Y, 1.5), .06, .05), .05), join(ball(p, (X, Y, 1.12), (.25, .15, .28)), ball(p, (X, Y, .30), (.36, .26, .75)), .18), .08), (X-.45, Y-.35, -.5), (X+.45, Y+.35, 1.9), .030, Mat("mind", "#8d7cc4", .5, sss=.2, emit=.35).m); balls("crown", [(X+.30*math.sin(b), Y+.05, 1.70+.30*math.cos(b)) for b in np.linspace(-1.9, 1.9, 9)], .032, glow("cr", "#a8f0e4", 9), 12)
            tube("link", spline([(X, Y, 3.6), (X*.6, 1+Y*.62, 4.3), (0, 4.6, 4.9)], 14), .016, glow("link", "#9fe8e0", 5))
        lathe("chandelier", [(.02, -.5), (.30, -.36), (.52, 0), (.30, .36), (.02, .5)], Mat("ch", "#d8ccff", .1, coat=1, emit=2.2).m, (0, 4.6, 4.9), 9, None, False); [tube("vault", np.stack([13*np.cos(t)*math.cos(k*.0)+0*t, np.full(50, 4+k*3.2), -.8+8.5*np.sin(t)], 1), .16, wh) for k in range(5) for t in [np.linspace(0, math.pi, 50)]]; R = np.random.default_rng(5); balls("motes", np.stack([R.uniform(-5, 5, 120), R.uniform(1.5, 10, 120), R.uniform(0, 4, 120)], 1), R.uniform(.005, .014, 120), glow("mote", "#c8b0ff", 14), 8); haze("#b79ae0", (0, 7.5, .2), 26, 4, .9, .55); haze("#a4c86a", (0, 16, -.1), 44, 3, .8, .5); floor(Mat("disc", "#b9b0d8", .16, coat=1).m, 1.8, .5, glow("discring", "#8ff0de", 3))
    lights = [((-1.6, -2.1, 2.5), 74, .9, "#f2e4ff"), ((1.7, 1.4, 2.4), 130, .7, "#7ff0dc"), ((2.0, -2.0, 1.2), 24, 1.5, "#a8b4f0"), ((-1.8, 1.3, 2.3), 110, .7, "#b48cf0")]
    return commons, lights, dict(amb=("#6a6490", .6))


def loft():
    """Teodora Quill, First Pilot: born where there was no floor. A light pressure suit, fans folded on the back, one hand still on a grab line out of habit."""
    S = "#6e4632"; l0, l1 = V(-.345, -.125, 1.860), V(-.345, -.120, 2.75); held = grip(-1, l0, (1, 0, 0), (0, -.30, 1), .0115, 1.05, 1.0); B = Body({-1: ((-.385, -.015, 1.500), held[0]), 1: ((.300, .045, 1.130), (.405, -.110, .945))}, wide=.96, deep=.90, bust=.45, hips=.95, arm=.90, slope=.006, leg=.90, foot=.95, rise=.022, skirt=(.50, .16), legs={-1: ((-.085, -.030, .500), (-.080, .030), (-.20, -1)), 1: ((.125, -.085, .500), (.165, -.045), (.38, -1))})
    H = Head((0, -.045, 1.655), (-.13, .05, -.06), 1.11, wide=.91, long=1.12, jaw=.90, chin=.95, chin_out=.002, cheek=1.02, gaunt=.25, nose=1.12, nose_w=1.08, bridge=1.20, hook=.45, lips=1.12, upper=.85, lower=1.05, bow=.8, mouth=1.04, eye=1.16, eye_gap=1.03, lid=.34, tilt=.05, smile=.22, age=.55, brow=.75, brow_a=.10, lift=(3.4, .4), grin=(.2, 2.2), beam=(.88, 1.10), bag=.3, brow_w=1.05, form=1).build(S, "#8a6a2c", "#8a3f3c", flush=1.2, marks=[([(.0360, .0420), (.0440, .0330)], .0010, (1.7, 1.4, 1.3), .8)]); H.brows("#1d1512", 1.0); H.lashes(1.0)
    hm = hair_mat("#1d1613", .35); cap(H, "crop", hm, lambda p: H.line(p, -.002), (.30, .70, .60), lambda p: .0042+.0245*np.clip((p[:, 2]-.030)/.055, 0, 1)*np.clip((.10-p[:, 1])/.07, .25, 1), wide=.0080, wool=.35, fade=.012, turn=1.1, cols=420, rows=46, seed=4)      # cropped at the sides, a full crest swept over: hair that never floats into a visor
    pale, slate, coral = composite("pale", "#c3d0dc"), composite("slate", "#33424f"), composite("coral", "#ff7a4d", .42, .3); lit, blue, white = glow("lit", "#ff8a55", 7), glow("blue", "#a9dcff", 6), composite("bone", "#e8edf0", .38)
    # The suit: pale where the sun strikes, dark where a limb folds, and a bearing ring at every joint.
    def panels(P): x = np.abs(P[:, 0]); s = x-.108-.05*step(1.05, 1.32, P[:, 2]); c = where(tint(P, "#a8b9c9"), "#33424f", (s > 0)*(P[:, 2] < 1.36)*(x < .26)*1.0); c = where(c, "#ff7a4d", (np.abs(s) < .0032)*(P[:, 2] < 1.36)*1.0); return where(c, "#33424f", (P[:, 2] < 1.036)*1.0)
    a_ = B.arm; r_ = (.068, .058, .046); body = lambda p: join(join(B.trunk(p)-.013, sleeve(B, p, -1, *(x*a_ for x in r_), .005, -.012), .035), sleeve(B, p, 1, *(x*a_ for x in r_), .005, -.012), .035); wear("shirt", lambda p: np.maximum.reduce([body(p), .88-p[:, 2], clear(H, p, .010)]), weave("suit"), panels, .0040, LO, (.80, .46, 1.90))
    wrap(H, knit("liner", "#5b6b79"), 1.395, 1.500, .0145); neck(H, slate, .100, 1.425, 1.490, .014, back=.028, lit=lit)
    for g in (-1, 1):
        el, wr = B.arms[g]; sh = B.shoulder(g); ax, up = unit(wr-el), unit(el-sh)
        for c, d, r in ((sh+(el-sh)*.40, up, .0640), (el+(wr-el)*.20, ax, .0575)): ring_band("bearing", c, frame(d), r, .016, .0055, white, 56); ring_band("bearing", c, frame(d), r+.0050, .0045, .0016, coral, 56)
        wear("cuff", lambda p, g=g: cuff(B, p, g, .0465, .026, .005, -.034), slate, None, .0030, wr-.12, wr+.12); ring_band("cufflight", wr-ax*.018, frame(ax), .0512, .0035, .0012, lit, 48)
    # The harness: four webs to one round buckle on the breastbone, and a load ring at each hip where the fans take the weight.
    web = composite("web", "#26323c", .55, .15); hub = V(0, 0, 1.235)
    def straps(p):
        x = np.abs(p[:, 0]); up = np.abs((x-.012)-(p[:, 2]-1.235)*.62)*.85; dn = np.abs((x-.012)+(p[:, 2]-1.235)*.66)*.83; w = np.where(p[:, 2] > 1.235, up, dn)-.0155; return meet(fitted(body(p), .006, .003, w, .003), np.maximum.reduce([.985-p[:, 2], p[:, 2]-1.600, clear(H, p, .030)]), .003)
    wear("harness", straps, web, None, .0032, (-.34, -.34, .96), (.34, .34, 1.60)); belt = lambda p: fitted(body(p), .010, .004, np.abs(p[:, 2]-.985)-.021, .005); wear("belt", belt, web, None, .0034, (-.34, -.38, .93), (.34, .34, 1.04))
    c = drop(lambda p: np.minimum(body(p), straps(p)), np.array([[0, -.7, 1.235]]), (0, 1, 0), .003)[0]; M = frame(normal(body, c[None], .03)[0]); lathe("buckle", [(0, -.010), (.034, -.010), (.034, .004), (.030, .010), (.022, .011), (.020, .006), (0, .006)], white, c, 48, M); ring_band("buckle", c+M[:, 2]*.0085, M, .0225, .003, .0045, lit, 48); [box("buckle", c+M@V(.027*math.cos(k), .027*math.sin(k), .0105), (.0050, .0022, .0012), coral, .0004, M@rot(k)) for k in (np.arange(4)+.5)*math.pi/2]
    screen(body, (.086, -.7, 1.300), (.022, .014), [(-.6+.4*i, -.5+.5*h, .10, .5*h, blue) for i, h in enumerate((.4, .9, .65, 1.0))], case=slate)
    # Close legs with a dark inside, and soft boots with a grip strap over the toes: feet that were used as hands.
    legs = lambda p: trousers(B, p, .090, .068, .052, .95, .99, .005)
    def inner(P): return where(where(tint(P, "#a8b9c9"), "#33424f", np.maximum.reduce([(g*(P[:, 0]-B.legs[g][0][0]) < -.018)*(g*P[:, 0] > 0)*1.0 for g in (-1, 1)])), "#33424f", step(.94, .95, P[:, 2]))
    wear("suit", legs, weave("suitleg"), inner, .0040, (-.36, -.36, .06), (.38, .32, 1.0)); calves(B, {"seam"}); shod(B, composite("boots", "#33424f", .5, .2), composite("tread", "#ff7a4d", .55), .009, .270, .006, .004)
    for g in (-1, 1):
        k_, a, t_ = B.legs[g]; up_ = lambda p, g=g: B.shoe(p, g, .009, .270, .004); lo_, hi_ = a-V(.18, .27, .12), a+V(.18, .18, .22)
        wear("bootpart", lambda p, g=g: fitted(up_(p), .004, .001, np.abs(B.step_in(p, g)[:, 1]-.075)-.012, .002), coral, None, .0026, lo_, hi_); wear("bootpart", lambda p: fitted(up_(p), .005, .001, np.abs(p[:, 2]-.248)-.011, .002), white, None, .0026, lo_, hi_)
        wear("kneeplate", lambda p, k_=k_: fitted(legs(p), .010, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.046, (p[:, 2]-k_[2]+.004)/.070)-1, (p[:, 1]-k_[1]+.01)*12)*.05, .007), white, None, .0032, k_-V(.12, .20, .12), k_+V(.12, .10, .12))
    # The fans, folded: five spars a side from a hub on each shoulder blade, cloth stretched between them.
    pack = lambda p: fitted(B.trunk(p), .046, .006, np.maximum(np.abs(p[:, 0])-.105, np.maximum(np.abs(p[:, 2]-1.270)-.120, (.05-p[:, 1])*3)), .014); wear("pack", pack, slate, None, .0040, (-.20, .02, 1.10), (.20, .34, 1.44)); sail = [cloth("sail%d" % i, q, 300, .55, .3, .0004, (.94, 1.05)) for i, q in enumerate(("#ff7a4d", "#e8edf0"))]
    for g in (-1, 1):
        h0 = V(g*.085, .195, 1.330); ang = np.radians((10, 27, 45, 64, 84)); L = (.640, .690, .660, .580, .470); X = frame(V(0, 1, 0)); lathe("fanhub", [(0, -.030), (.042, -.030), (.042, .012), (.034, .020), (0, .020)], white, h0, 40, X); ring_band("fanhublight", h0+V(0, .0205, 0), X, .0230, .002, .005, lit, 36); t = np.linspace(0, 1, 18)
        rib = lambda a, l, u: h0+np.outer(u*l, V(g*math.sin(a), 0, math.cos(a)))+np.stack([0*u, .012+.055*u*u, 0*u], 1)      # each spar leans back as it rises
        for a, l in zip(ang, L): tube("fanspar", rib(a, l, t), .0062-.0032*t, white, res=3); balls("fantip", rib(a, l, np.array([1.0])), .0060, lit, 10)
        for i in range(4):
            u, w = np.meshgrid(np.linspace(.13, .97, 20), np.linspace(0, 1, 9), indexing="ij"); a = ang[i]+(ang[i+1]-ang[i])*w; l = L[i]+(L[i+1]-L[i])*w; e = u*(1-.16*np.sin(w*math.pi)*u*u); d = np.stack([h0[0]+g*np.sin(a)*e*l, h0[1]+.012+.055*e*e+.020*np.sin(w*math.pi)*u, h0[2]+np.cos(a)*e*l], -1).reshape(-1, 3); f = [(r*9+c_, r*9+c_+1, (r+1)*9+c_+1, (r+1)*9+c_) for r in range(19) for c_ in range(8)]; put("fan", d, f if g > 0 else [q[::-1] for q in f], sail[i % 2]).modifiers.new("t", "SOLIDIFY").thickness = .0045
    hands(B, S, {-1: held[1:], 1: (unit((.30, -.42, -.82)), (-.72, .30, -.45), dict(curl=(13, 17, 11), spread=1.0, thumb=(.05, -.02)))}, .92, 1.05)
    top = l0+V(0, .002, .150); tube("line", [top, l1], .0085, composite("cord", "#ff7a4d", .6, .1)); tube("linegrip", spline([top, l0+V(-.040, .001, .100), l0+V(-.066, 0, .030), l0+V(-.062, 0, 0), l0, l0+V(.062, 0, 0), l0+V(.066, 0, .030), l0+V(.040, .001, .100), top], 9), .0112, slate); lathe("lineend", [(0, -.030), (.015, -.026), (.019, -.006), (.017, .020), (.010, .028), (0, .028)], white, top, 28)      # a grab handle, as the spine had every arm's length

    def aerie():
        h, w_ = 460, 920; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); x = np.linspace(-1, 1, w_)[None]*np.ones((h, 1)); sky = blend([(0, "#ffd9b8"), (.16, "#e6cfd2"), (.36, "#93b4d2"), (.70, "#4a77a8"), (1, "#1f3f6e")], y); sx, sy = .44, .30; r = np.hypot((x-sx)*2, y-sy); sky = sky+lin("#ffe6c0")*(np.exp(-r*6)*.9)[..., None]+lin("#fff6e4")*(step(.040, .034, r)*5)[..., None]
        cl = np.clip(fbm(h, w_, 5, 31, 6, 3.6)*2.7-1.25, 0, 1)*np.clip(y*4-.6, 0, 1); sky = sky*(1-cl[..., None]*.8)+blend([(0, "#ffd0a8"), (.5, "#f4e6e6"), (1, "#c2d6ea")], y)*(cl*.8)[..., None]; mo = np.hypot((x+.50)*2, y-.74); sky = np.where((mo < .17)[..., None], sky*.55+lin("#dfe8f2")*(np.clip(.25+(x+.50)*4-.5*(y-.74)*5, .05, 1)*.55)[..., None], sky); card("sky", sky, (0, 90, 16), 150, 1.25)
        for i, (y_, z_, hh, col) in enumerate(((16, -4.2, 2.0, "#f4e4dc"), (28, -4.6, 3.2, "#e6d6dc"), (46, -5.0, 5.0, "#c8cfe0"))): ridge("cloud%d" % i, y_, 120, z_, hh, 11+i, Mat("cloud%d" % i, col, .95, sss=.3, emit=.25).m, 9-2*i, 9, 260, 26, .8)      # the ground is under there somewhere
        rock = stone("spire", "#5e5562", 1); hull, dark, rail = composite("mast", "#b9c6d2", .4), composite("mastdark", "#33424f", .5), glow("raillight", "#ff8a55", 8); win = glow("win", "#ffd9a0", 9); R = np.random.default_rng(12)
        for x_, y_, H_, r in ((-3.6, 9, 7.6, .20), (4.0, 12, 8.6, .24), (-8.4, 20, 10, .30), (9.4, 24, 9.5, .30), (1.3, 30, 9.0, .30)):                                             # the masts, strung together, with rooms hung on them like fruit
            tube("mast", [(x_, y_, -7), (x_, y_, H_*.5), (x_, y_, H_)], np.array([r, r*.8, r*.25]), hull); balls("masttop", [(x_, y_, H_+.1)], .09, rail, 12)
            for k in range(3):
                z = -.6+k*H_*.26+R.uniform(-.2, .2); q = r*(3.6-.6*k); th = np.linspace(.18, math.pi-.10, 26); lathe("pod", np.stack([q*np.sin(th)**.62, -q*1.0*np.cos(th)*np.where(th < math.pi/2, 1.15, .72)], 1), hull if k % 2 else dark, (x_, y_, z), 56); [lathe("podband", [(q*.985, e-.05*q), (q*1.03, e-.05*q), (q*1.03, e+.05*q), (q*.985, e+.05*q), (q*.985, e-.05*q)], dark if k % 2 else hull, (x_, y_, z), 56) for e in (-.24*q, .24*q)]; a = np.arange(18)*2*math.pi/18; boxes("podwindow", np.stack([x_+q*1.0*np.cos(a), y_+q*1.0*np.sin(a), 0*a+z+q*.05], 1)[R.random(18) < .8], (q*.07, q*.07, q*.075), win)
                b = q*1.9; [tube("boom", [(x_, y_, z+q*.8), (x_+s*b*1.7, y_-.2, z+q*1.25)], .030, dark) for s in (-1, 1)]
        for (x0, y0, z0), (x1, y1, z1) in (((-3.6, 9, 5.8), (4.0, 12, 6.4)), ((-3.6, 9, 2.6), (4.0, 12, 1.6)), ((-8.4, 20, 7), (-3.6, 9, 6.4)), ((9.4, 24, 7), (4.0, 12, 7.4))): t = np.linspace(0, 1, 40); C = np.stack([x0+(x1-x0)*t, y0+(y1-y0)*t, z0+(z1-z0)*t-.7*np.sin(t*math.pi)], 1); tube("cable", C, .020, dark); balls("cablelight", C[4::5], .035, win, 8)
        for x_, y_, z_, s, k in ((-1.7, 11, 3.6, .85, .25), (2.3, 17, 4.7, 1.0, -.3), (-5.6, 17, 4.6, 1.1, .1), (6.2, 15, 2.8, .8, -.2)):                                             # gliders with the same fans, open
            for g in (-1, 1): u = np.linspace(0, 1, 9); P = np.concatenate([np.stack([x_+g*u*s*1.5, y_+.15*u, z_+s*(.30*np.sin(u*2.2)+k*g*u)], 1), np.stack([x_+g*u*s*1.35, y_+s*(.75-.45*u), z_+s*(.22*np.sin(u*2.2)+k*g*u-.05)], 1)]); f = [(i, i+1, 10+i, 9+i) for i in range(8)]; put("wing", P, f if g > 0 else [q[::-1] for q in f], sail[g > 0]).modifiers.new("t", "SOLIDIFY").thickness = .03
            tube("body", [(x_, y_-.35*s, z_), (x_, y_+.1, z_-.03), (x_, y_+1.0*s, z_)], np.array([.03, .10, .02])*s, hull)
        deck = composite("deck", "#8d9cab", .45, .3); floor(deck, 1.75, .5, glow("deckring", "#ff8a55", 3)); boxes("tread", [(0, .1+k*.16, .0015) for k in range(-9, 10)], [(math.sqrt(max(.01, 1.50**2-(k*.16)**2)), .006, .0025) for k in range(-9, 10)], dark); lathe("keel", [(0, -3.2), (.10, -3.1), (.30, -1.6), (1.1, -.62), (1.55, -.5), (0, -.5)], dark, (0, .1, 0), 48)
        a = np.linspace(-1.15, 1.15, 37); rx = lambda z, r=1.62: np.stack([r*np.sin(a), .1+r*np.cos(a), 0*a+z], 1); [tube("rail", rx(z), r, hull) for z, r in ((.98, .024), (.52, .014))]; boxes("post", rx(.49)[::6], (.018, .018, .49), dark); boxes("postlight", rx(.86)[::6]-V(0, .021, 0), (.007, .004, .050), rail); tube("arm", spline([(-1.45, .95, 0), (-1.55, 1.0, 1.6), (-1.15, .60, 2.62), (-.335, -.120, 2.78)], 16), .034, hull); haze("#ffdcc4", (0, 14, -1.6), 60, 5, .8, .6)
    lights = [((-1.7, -2.0, 2.4), 92, .9, "#eaf1fa"), ((1.9, 1.3, 2.1), 190, .7, "#ffb27a"), ((2.0, -2.0, 1.2), 24, 1.5, "#ffc9a8"), ((-1.9, 1.3, 2.2), 110, .7, "#8fc0f0")]
    return aerie, lights, dict(amb=("#6f86a4", .6))


def sixth():
    """Marek Ondura, Door Captain: cut a way out of a burning deck in year ninety, and still carries the door on one shoulder and the mask in one hand."""
    S = "#a9765f"; p0 = V(.420, -.125, .800); held = grip(1, p0, (-1, 0, 0), (0, -.38, -1), .0125, 1.14, 1.30); B = Body({-1: ((-.400, -.030, 1.150), (-.238, -.285, 1.100)), 1: ((.350, .050, 1.140), held[0])}, wide=1.16, deep=1.16, belly=.92, hips=1.08, arm=1.24, slope=.010, leg=1.16, foot=1.12, rise=.036, skirt=(.64, .205), legs={-1: ((-.145, -.055, .505), (-.185, -.020), (-.42, -1)), 1: ((.135, -.030, .505), (.160, .015), (.40, -1))})
    H = Head((0, -.066, 1.618), (.12, .05, .05), 1.15, wide=.98, long=1.12, jaw=1.09, chin=1.06, cheek=.96, gaunt=.55, nose=1.02, nose_w=1.30, bridge=1.12, bend=-3.0, lips=.92, upper=.66, lower=.90, bow=.4, mouth=1.02, eye=1.03, lid=.55, tilt=-.05, smile=-.10, brow=1.45, brow_y=-.25, age=1.20, stern=.95, bag=1.0, ears=1.08, lift=(-.6, 1.4), grin=(1.6, -.2), beam=(1.08, .90), brow_w=1.35, form=1).build(S, "#5f7480", "#96584c", stubble=.85, hairc="#4b4643", flush=1.1, marks=[([(.0560, -.0180), (.0590, -.0400), (.0530, -.0620), (.0440, -.0850)], .0105, (1.22, .86, .80), .55), ([(.0470, -.0150), (.0500, -.0420), (.0420, -.0660)], .0011, (.80, .50, .46), .55), ([(-.0300, .0420), (-.0265, .0300), (-.0275, .0200)], .0014, (1.35, .98, .90), .85)]); H.brows("#4f4844", 1.7); H.lashes(.6)      # the pale side of the jaw is a graft, forty years healed
    hm = hair_mat("#66615d", .6); cap(H, "crop", hm, lambda p: H.line(p, .012), (.12, .62, .78), .0050, wide=.0036, wool=.75, fade=.018, turn=.4, cols=400, rows=56, seed=9)      # cropped close by their own hand
    rust, iron, bar = composite("rust", "#7c3526", .55, .2), metal("iron", "#4a4644", .5), metal("bar", "#a7a19a", .3); amber, hot = glow("amber", "#ffb000", 6), glow("hot", "#ff7a28", 8); yellow, dark = composite("yellow", "#e6a413", .45, .3), composite("dark", "#1d1a1a", .5, .25)
    # A fire coat, short and heavy, with bands that shine back a lamp, closed over to one side.
    base = lambda p: B.torso(p)-.028-.010*step(1.15, .8, p[:, 2])-drape(p, .009, 6, 1.02, .62)
    def coat(p): d = base(p); a = [sleeve(B, p, g, .096, .082, .070, .009, -.030) for g in (-1, 1)]; return join(join(d, a[0], .035), a[1], .035)
    slit = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]+.060)-.003-.20*np.clip(.90-p[:, 2], 0, 1), p[:, 1]), p[:, 2]-.90)
    def dye(P):
        c = where(tint(P, "#4a2a22"), "#2a1916", step(.86, .66, P[:, 2])*.7); t = np.zeros(len(P))
        for g in (-1, 1): sh, (el, wr) = B.shoulder(g), B.arms[g]; ax = unit(wr-el); u = (P-el)@ax; near = np.linalg.norm(P-el-u[:, None]*ax, axis=1) < .115; t = np.maximum(t, (np.abs(u-.105) < .013)*near*(g*P[:, 0] > .20))
        t = np.maximum(t, (np.abs(P[:, 2]-.735) < .015)*(np.abs(P[:, 0]) < .30)*1.0); return where(where(c, "#ffb000", t*.9), "#1d1a1a", (np.abs(t-.5) < .2)*1.0)
    wear("coat", lambda p: np.maximum(K.hollow(coat(p), p, .640, .012, .22, slit(p)), clear(H, p, .014)), weave("coat", None, .7, .05), dye)
    lap = lambda p: meet(np.maximum(coat(p)-.012, -coat(p)-.004), np.maximum.reduce([np.abs(p[:, 0]+.006-.03*(p[:, 2]-1.1))-.074, p[:, 1], p[:, 2]-1.405, .900-p[:, 2]]), .006); wear("front", lap, dark, None, .0036, (-.2, -.50, .87), (.2, .05, 1.45))
    for z in (.955, 1.050, 1.345): c = drop(lap, np.array([[-.052+.03*(z-1.1), -.7, z]]), (0, 1, 0), .001)[0]; M = frame(normal(lap, c[None], .02)[0]); box("button", c, (.024, .011, .006), iron, .003, M); box("button", c+M[:, 2]*.0062, (.015, .0022, .0009), amber, 0, M)
    def collar(p): a = np.arctan2(p[:, 0], -(p[:, 1]-.022)); t = np.clip((p[:, 2]-1.42)/.14, 0, 1.3); d = np.hypot(p[:, 0]/1.07, p[:, 1]-.022)-(.112+.030*t); return np.maximum(meet(shell(d, .0085), np.maximum.reduce([1.400-p[:, 2], p[:, 2]-1.470-.070*step(.5, 1.6, np.abs(a)), (.42-np.abs(a))*.11]), .007), clear(H, p, .008))
    wrap(H, knit("hood", "#2b2624"), 1.355, 1.462, .0175); wear("collar", collar, weave("collar", "#2a1916", .7, .05), None, .0036, (-.24, -.20, 1.38), (.24, .24, 1.58)); under_ = lambda p: B.trunk(p)-.010; wear("shirt", lambda p: np.maximum.reduce([under_(p), 1.30-p[:, 2], clear(H, p, .008)]), knit("jersey", "#3a3532"), None, .0036, (-.26, -.30, 1.28), (.26, .26, 1.56))
    # On the left shoulder, the piece of the door they cut: hull plate, still scorched along the cut, their number on it.
    arm_ = lambda p: join(coat(p), B.upper(p, 1)-.030, .03); cut_ = lambda p: np.maximum.reduce([.138-p[:, 0]+.12*np.maximum(0, 1.36-p[:, 2]), 1.262-p[:, 2]+.05*np.sin(p[:, 1]*26), np.abs(p[:, 1]-.004)-.125, clear(H, p, .034)]); plate = lambda p: fitted(arm_(p), .027, -.008, cut_(p), .008)
    wear("pauldron", plate, composite("doorplate", None, .55, .15), lambda P: where(tint(P, "#6a5a50")*(.80+.30*np.sin(P[:, 1]*31+1.3*np.sin(P[:, 2]*44))*np.sin(P[:, 2]*37+P[:, 0]*22))[:, None], "#120d0c", step(-.024, -.002, cut_(P))*.95), .0036, (.08, -.24, 1.20), (.44, .24, 1.56))
    N6 = spline([(.022, .046), (-.006, .040), (-.021, .012), (-.022, -.018), (-.008, -.038), (.012, -.036), (.022, -.018), (.014, -.002), (-.004, .000), (-.020, -.010)], 8); face = unit((.30, -.92, .24)); X6 = unit(np.cross((0, 0, 1), -face)); X6 = X6 if X6[0] > 0 else -X6; Y6 = unit(np.cross(X6, face)); Y6 = Y6 if Y6[2] > 0 else -Y6; o6 = B.shoulder(1)*.62+B.arms[1][0]*.38+V(-.012, 0, .018)+face*.30; tube("six", drop(plate, np.array([o6+X6*a*1.25+Y6*b*1.25 for a, b in N6]), -face, .0008), .0052, yellow, res=3)
    bolts = drop(plate, np.array([B.shoulder(1)+V(x, y_, .30) for x, y_ in ((-.010, -.095), (-.010, .095), (.075, -.090), (.075, .090))]), (0, 0, -1), .001); [lathe("platebolt", [(.0100, -.004), (.0100, .004), (.0075, .007), (0, .007)], bar, c, 6, frame(n), False) for c, n in zip(bolts, normal(plate, bolts, .012))]
    # Across the chest, the valve wheel that would not turn from their side.
    sash = lambda p: fitted(np.minimum(coat(p), lap(p)), .008, .004, np.maximum(np.abs((p[:, 0]+.010)*.76+(p[:, 2]-1.195)*.65)-.026, np.maximum(1.045-p[:, 2], p[:, 2]-1.435)), .004); wear("harness", sash, dark, None, .0034, (-.34, -.42, 1.02), (.34, .34, 1.46))
    c = drop(lambda p: np.minimum(sash(p), lap(p)), np.array([[-.010, -.7, 1.195]]), (0, 1, 0), .016)[0]; M = frame(normal(coat, c[None], .06)[0]); a = np.linspace(0, 2*math.pi, 64, endpoint=False); tube("tool", c+np.stack([.057*np.cos(a), .057*np.sin(a), 0*a+.004], 1)@M.T, .0088, yellow, True); [tube("tool", [c+M@V(.014*math.cos(k), .014*math.sin(k), .008), c+M@V(.054*math.cos(k), .054*math.sin(k), .004)], .0062, yellow) for k in np.arange(5)*2*math.pi/5+.31]; lathe("tool", [(0, -.016), (.022, -.016), (.022, .008), (.017, .014), (.009, .014), (.009, .008), (0, .008)], iron, c, 32, M)
    belt = lambda p: fitted(np.minimum(coat(p), lap(p)), .010, .006, np.abs(p[:, 2]-1.000)-.027, .005); wear("belt", belt, dark, None, .0034, (-.40, -.48, .94), (.40, .38, 1.06)); c = drop(belt, np.array([[.020, -.8, 1.000]]), (0, 1, 0), .001)[0]; M = frame(normal(belt, c[None], .03)[0]); box("buckle", c, (.038, .024, .006), iron, .004, M); box("buckle", c+M[:, 2]*.006, (.022, .0045, .0014), hot, .0005, M)
    for x_ in (.115, .165): c = drop(belt, np.array([[x_, -.8, .985]]), (0, 1, 0), .010)[0]; tube("charge", [c+V(0, 0, -.036), c+V(0, 0, .040)], .0150, yellow if x_ < .14 else rust); ring_band("charge", c+V(0, 0, .024), np.eye(3), .0150, .006, .0024, iron, 24)
    # Padded work trousers with the same shining band, plate on the shins, boots that kicked a hatch open.
    slops = lambda p: trousers(B, p, .122, .094, .082, .74, .98, .009); wear("trews", slops, weave("trews", None, .7, .05), lambda P: where(tint(P, "#2b2725"), "#ffb000", (np.abs(P[:, 2]-.345) < .014)*.9), .0042, (-.42, -.38, .10), (.42, .36, 1.0)); calves(B); shod(B, composite("boots", "#241f1e", .5, .15), leather("tread", "#110e0d", .8), .014, .300, .008, .007)
    for g in (-1, 1):
        k_, a, _ = B.legs[g]; up_ = lambda p, g=g: B.shoe(p, g, .014, .300, .007); lo_, hi_ = a-V(.18, .28, .12), a+V(.18, .18, .24); wear("bootpart", lambda p, g=g: fitted(up_(p), .005, .001, .100-B.step_in(p, g)[:, 1]+.25*np.maximum(0, .02-B.step_in(p, g)[:, 2]), .003), rust, None, .0026, lo_, hi_)
        for z in (.170, .272): wear("bootpart", lambda p, z=z: fitted(up_(p), .006, .001, np.abs(p[:, 2]-z)-.011, .002), iron, None, .0026, lo_, hi_)
        wear("kneeplate", lambda p, k_=k_: fitted(slops(p), .015, .002, np.maximum(np.maximum(np.abs(p[:, 0]-k_[0])-.055, np.abs(p[:, 2]-k_[2]+.005)-.075+.5*np.maximum(0, np.abs(p[:, 0]-k_[0])-.025)), (p[:, 1]-k_[1]+.01)), .009), rust, None, .0034, k_-V(.14, .24, .13), k_+V(.14, .10, .13))
    hands(B, S, {-1: (unit((.68, -.68, -.24)), (.60, .78, -.18), dict(curl=(16, 26, 18), spread=.6, thumb=(.0, .10))), 1: held[1:]}, 1.28, 1.13)
    # The mask, by its strap handle: rust plate, a slot of thick glass, two filters.
    m0 = p0+V(0, -.012, -.205); w_ = lambda z: .088-.042*step(-.010, -.125, z)-.008*step(.08, .13, z)
    def mask(p): q = p-m0; d = np.hypot(q[:, 0], (q[:, 1]-.040)*1.15)-.104+.030*step(-.02, -.13, q[:, 2]); return meet(shell(d, .0042), np.maximum.reduce([np.abs(q[:, 0])-w_(q[:, 2]), q[:, 1]-.012, np.abs(q[:, 2])-.128]), .006)
    window = lambda p: np.maximum(np.abs((p-m0)[:, 0])-.058, np.abs((p-m0)[:, 2]-.040)-.017); wear("mask", lambda p: cut(mask(p), window(p), .003), composite("maskplate", None, .5, .25), lambda P: where(tint(P, "#7c3526"), "#1d1210", .8*step(.010, .002, np.minimum(window(P), 9))+.5*step(-.06, -.13, (P-m0)[:, 2])), .0030, m0-.17, m0+.17)
    on = lambda x_, z_, l=.001: drop(mask, np.array([m0+V(x_, -.40, z_)]), (0, 1, 0), l)[0]; g_ = np.linspace(-.060, .060, 15); arc_ = lambda z_: np.stack([m0[0]+g_, m0[1]+.040-np.sqrt(.0985**2-g_**2)/1.15, 0*g_+m0[2]+z_], 1); n_ = 15; Q = np.concatenate([arc_(.022), arc_(.058)]); put("slit", Q, [(i, i+1, n_+i+1, n_+i) for i in range(n_-1)], Mat("slitglass", "#2a1404", .1, coat=1).m).modifiers.new("t", "SOLIDIFY").thickness = .003; boxes("maskbar", [arc_(.040)[i]-V(0, .0030, 0) for i in (2, 4, 6, 8, 10, 12)], (.0062, .0010, .0080), amber)
    for s in (-1, 1): c = on(s*.036, -.060, 0); M = frame(normal(mask, c[None], .015)[0]); lathe("maskfilter", [(0, -.010), (.026, -.010), (.026, .012), (.021, .017), (0, .017)], dark, c, 32, M); [box("maskfilter", c+M@V(0, k*.011, .0175), (.013, .0018, .0010), bar, 0, M) for k in (-1, 0, 1)]
    for x_, z_ in ((-.070, .105), (.070, .105), (-.072, -.004), (.072, -.004), (-.032, -.112), (.032, -.112)): c = on(x_, z_, 0); lathe("maskbolt", [(.0068, -.003), (.0068, .002), (.0045, .0042), (0, .0046)], bar, c, 14, frame(normal(mask, c[None], .012)[0]))
    t = np.linspace(0, 1, 30); tube("maskhandle", spline([m0+V(-.078, .010, .100), p0+V(-.082, .004, -.030), p0+V(-.064, 0, 0), p0, p0+V(.064, 0, 0), p0+V(.082, .004, -.030), m0+V(.078, .010, .100)], 10), .0118, dark)

    def breach():
        wall, seamm, ribm = Mat("wall", "#2c2523", .55, .5), metal("seam", "#191514", .6), composite("rib", "#5a2a22", .55, .15); wall.shade(wall.noise(1.4, 9), .45, 1.35); wall.bump(wall.noise(9, 8), .010); wl = wall.m; F_ = frame((0, -1, 0)); c = (0, 3.6, 1.45); R = np.random.default_rng(6)
        ring_band("bulkhead", c, F_, 1.62, .20, 8.0, wl, 120); a = np.linspace(0, 2*math.pi, 220, endpoint=False); rag = 1.60+.018*np.sin(a*23)+.012*np.sin(a*57+1); tube("cutedge", np.stack([c[0]+rag*np.cos(a), 0*a+c[1]-.03, c[2]+rag*np.sin(a)], 1), .030, glow("cut", "#ff8a30", 9), True); tube("cutslag", np.stack([c[0]+(rag+.075)*np.cos(a), 0*a+c[1]-.02, c[2]+(rag+.075)*np.sin(a)], 1), .060+.018*np.sin(a*31), seamm, True)      # the way out, still hot
        h, w_ = 360, 720; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); x = np.linspace(-1, 1, w_)[None]*np.ones((h, 1)); sky = blend([(0, "#ffd28a"), (.25, "#ff9a4a"), (.55, "#c4553a"), (1, "#3f2338")], y); r = np.hypot((x-.10)*2, y-.24); sky = sky+lin("#ffe9b8")*(np.exp(-r*6)*1.6)[..., None]+lin("#fff4dc")*(step(.060, .050, r)*6)[..., None]; cl = np.clip(fbm(h, w_, 6, 23, 6, 4)*2.6-1.2, 0, 1); sky = sky*(1-cl[..., None]*.6)+lin("#7a3038")*(cl*.6)[..., None]; card("sky", sky, (0, 60, 12), 80, .7)
        for i, (y_, hh, col) in enumerate(((16, 1.7, "#2e1a1a"), (26, 3.6, "#5a2c26"), (42, 7.0, "#8a4a38"))): ridge("hill%d" % i, y_, 70, -1.6, hh, 40+i, stone("hill%d" % i, col, 1), 8, 9, 240, 24, 1.3)
        for i in range(5): y_ = 5.0+i*1.6; tube("hoop", np.stack([(1.95+.02*i)*np.cos(a), 0*a+y_, c[2]+(1.95+.02*i)*np.sin(a)], 1), .11, ribm, True); boxes("hooplight", [(s*1.80, y_-.10, c[2]+z_) for s in (-1, 1) for z_ in (-.25, .55)], (.03, .03, .20), glow("hl", "#ffb000", 9))
        boxes("ramp", [(0, 4.2+k*.42, -.22) for k in range(20)], (1.15, .19, .05), seamm); boxes("rampedge", [(s*1.17, 8.2, -.16) for s in (-1, 1)], (.02, 4.2, .015), glow("re", "#ffb000", 5))
        for k in range(14): b = k*2*math.pi/14+.1; boxes("plate", [(c[0]+2.55*math.cos(b), c[1]-.05, c[2]+2.55*math.sin(b))], [(.10, .045, .10)], ribm); lathe("rivet", [(.075, -.02), (.075, .02), (.05, .05), (0, .05)], metal("rivet", "#6d645e", .45), (c[0]+2.05*math.cos(b+.2), c[1]-.02, c[2]+2.05*math.sin(b+.2)), 12, F_)
        for x_ in (-3.1, 3.1, -4.9, 4.9): boxes("column", [(x_, 3.35, 1.6)], [(.16, .22, 2.6)], ribm); boxes("columnlight", [(x_, 3.12, z_) for z_ in (.4, 1.5, 2.6)], (.045, .012, .22), glow("cl", "#ffb000", 5))
        for i in range(5): z_ = 3.55+.13*i; tube("pipe", [(-7, 3.2-.08*i, z_), (7, 3.2-.08*i, z_+.10*math.sin(i))], .045+.012*(i % 3), (seamm, ribm)[i % 2])
        D = frame(unit((.62, -.72, .30))); dc = (2.55, 2.35, .92); lathe("door", [(0, -.10), (1.26, -.10), (1.30, -.06), (1.30, .05), (1.24, .09), (.95, .09), (.92, .05), (.30, .05), (.28, .12), (0, .12)], wl, dc, 72, D, False); ring_band("dooredge", dc, D, 1.302, .10, .010, glow("de", "#ff5a14", 1.6), 90); lathe("doorhub", [(0, .1), (.16, .1), (.16, .20), (0, .22)], seamm, dc, 24, D); [tube("dog", [np.asarray(dc)+D@V(.24*math.cos(b), .24*math.sin(b), .10), np.asarray(dc)+D@V(1.12*math.cos(b), 1.12*math.sin(b), .10)], .045, ribm) for b in np.arange(5)*2*math.pi/5+.4]      # the door itself, where it fell
        boxes("crate", [(-2.5, 2.4, .34), (-3.2, 2.7, .34), (-2.75, 2.5, .90)], [(.36, .32, .34), (.30, .32, .34), (.30, .28, .22)], composite("crate", "#6b2f22", .6, .1)); boxes("cratelight", [(-2.5, 2.07, .50), (-2.75, 2.21, .95)], (.20, .008, .018), glow("crl", "#ffb000", 6)); balls("ember", np.stack([R.normal(0, 1.6, 90), R.uniform(1.5, 3.4, 90), R.uniform(0, 3.3, 90)], 1), R.uniform(.004, .011, 90), glow("em", "#ff8a30", 24), 8)
        fl = Mat("deckplate", "#2a2422", .42, .6); fl.shade(fl.noise(3, 8), .6, 1.3); fl.bump(fl.noise(30, 6), .003); boxes("deck", [(0, 1.0, -.26)], [(8, 2.5, .10)], fl.m); floor(fl.m, 1.75, .2, glow("deckring", "#ffb000", 2.6)); boxes("tread", [(0, .1+k*.15, .0015) for k in range(-9, 10)], [(math.sqrt(max(.01, 1.45**2-(k*.15)**2)), .010, .0025) for k in range(-9, 10)], seamm); lamp((0, 5.2, 2.4), (0, 2, 0), 420, 1.6, "#ff9a50"); haze("#c8602c", (0, 9, .6), 20, 4, .5, .4)
    lights = [((-1.6, -2.2, 2.2), 100, .8, "#ffe2c0"), ((1.7, 1.4, 2.2), 230, .7, "#ff8a3c"), ((2.1, -1.9, 1.2), 20, 1.5, "#c98a70"), ((-1.8, 1.3, 2.3), 150, .7, "#ffae5a")]
    return breach, lights, dict(amb=("#4a3630", .6))


def main(who=None):
    a = sys.argv[sys.argv.index("--")+1:]; look, only = "--look" in a, "place" if "--place" in a else True
    for id in [x for x in a if x in F]:
        bpy.ops.wm.read_factory_settings(use_empty=True); K.FINE = 1.8 if look or only == "place" else 1.0; K.SKINS.clear(); place, lights, o = (who or globals())[id](); bpy.context.view_layer.update(); person = [x for x in bpy.data.objects if x.type != "LIGHT"]; "--close" in a or place(); rest = [x for x in bpy.data.objects if x not in person and x.type != "LIGHT"]
        for at, w, s, c in lights: lamp(at, (0, 0, 1.25), w*1.5, s*1.5, c)
        lamp((-1.1, -3.6, 1.0), (0, 0, .45), 55, 1.8, lights[0][3]); lamp((1.5, 1.7, .9), (0, 0, .5), 60, .9, lights[1][3])                                                     # light that reaches the boots
        out = os.path.join(os.environ.get("EXO_LOOK", "/tmp"), id); fit = clashes(person, K.SKINS); [print("CLIP", id, *x) for x in fit]
        if "--fit" in a: json.dump(dict(clips=fit), open(out+"-fit.json", "w")); continue
        if "--close" in a:                                                                              # one spot from the front, 0.4 m high: a hand, a collar, a boot
            at = [float(x) for x in a[a.index("--close")+1].split(",")]; shoot(person, rest, out+"-close", size=(560, 560), samples=20, plates=False, look=at, eye=(at[0]+.25, at[1]-2.2, at[2]+.12), high=.42, blur=16, amb=o["amb"]); continue
        if only == "place": [bpy.data.objects.remove(x) for x in person]; person = []                  # the live figure casts its own shadow
        shoot(person, rest, out, size=(960, 540) if look else (1600, 900), samples=24 if look else 40, plates=not look and only, **o); h = K.HEADS[0]; sc = bpy.context.scene; c, t = (world_to_camera_view(sc, sc.camera, Vector([float(x) for x in h.at+V(0, 0, z*h.size)])) for z in (.03, .16)); json.dump(dict(clips=fit, head=[round(c.x, 4), round(1-c.y, 4), round(t.y-c.y, 4)]), open(out+"-fit.json", "w")); print("DONE", id, len(person), "pieces", len(rest), "in the place")


if __name__ == "__main__": main()
