"""The seven leaders, each in a place of their own (openspec change factions).

It owns docs/mockups/people/<faction>-place.webp and -person.webp (two plates of one Cycles render, layered by the Factions
page) and <faction>.webp (the head and shoulders used on buttons and panels). A leader is one function: a face, a pose, an
outfit cut for that person and nobody else, and the scene. An outfit comes from what the faction does and believes, never
from a nation or a body (CLAUDE.md section 7). Sculptors are in leader_kit.py and scene_kit.py.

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


UNDER = {"boot", "sole", "bootpart", "slacks", "hose", "trews", "suit", "wade", "wraps"}                                            # what is worn next to the leg and foot
HELD = {"token", "horn", "handle", "knurl", "bail", "relic", "vein", "hook", "grip", "wrap", "pet"}                      # what a hand closes round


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


# ---------------------------------------------------------------- Meridian Charter: arbiters, votes, records kept in the open
def charter():
    S = "#8a5a3c"; B = Body({-1: ((-.335, -.050, 1.140), (-.300, -.290, 1.235)), 1: ((.300, .020, 1.110), (.130, -.257, 1.090))}, wide=1.02, deep=1.12, belly=.85, bust=1.0, hips=1.12, arm=1.08, leg=1.06, rise=.030, skirt=(.13, .275))
    H = Head((0, -.045, 1.652), (-.12, .02, .04), 1.13, wide=.98, long=1.08, jaw=.95, chin=1.0, cheek=1.12, jowl=.55, nose=.86, nose_w=1.12, lips=1.35, eye=1.12, lid=.30, smile=.75, age=.75, brow=.7).build(S, "#4a2b18", "#8e3a35"); H.brows("#3a302c", .8); H.lashes(1.1)
    hm, gm = hair_mat("#1c1614"), hair_mat("#b9b4ad"); gold, blue, cream = metal("gold", "#d9a441"), cloth("blue", "#24507e", 380), cloth("cream", "#e9e2cf", 300, bump=.0004)
    up = lambda p, t: np.stack([p[:, 0]*-1.2, .9+0*t*p[:, 1], 1.1-1.6*t+0*p[:, 0]], 1); R = seeds(H, lambda p: H.line(p, .002), 620, 2); streak = np.abs(R[:, 0]+.030) < .013
    for m, w in ((hm, ~streak), (gm, streak)): comb(H, "hair", m, R[w], lambda p, t: np.stack([-(p[:, 0])*4-.0, .55+0*p[:, 0], np.where(p[:, 1] < .02, .9, .35)-1.0*(p[:, 2] > .125)], 1), .15, lambda t: .004+.030*math.sin(t*2.6), per=46, spread=.0055, clump=.35, wob=.002)
    for k, (z, r) in enumerate(((.150, .062), (.186, .050), (.216, .034))):                      # her hair is wound in three coils, a gold pin through them
        a = np.linspace(0, 6.4, 90); c = H.out(np.stack([r*np.cos(a), .042+r*np.sin(a), np.full(90, z)], 1)); strands("coil", _rope(c, .024-.003*k, 1500, 5+k), .00030, hm if k != 1 else gm, .9)
    for sg in (-1, 1): tube("pin", H.out(np.array([[sg*.02, .02, .200], [sg*.115, -.015, .262]])), .0024, gold); balls("pinhead", H.out(np.array([[sg*.115, -.015, .262]])), .0085, gold, 20)
    ex, ey, ez = H.ex()                                                                            # half-moon glasses, low on the nose
    for sg in (-1, 1): a = np.linspace(math.pi*1.02, math.pi*1.98, 40); rim = np.stack([sg*.0335+.0205*np.cos(a), np.full(40, -.100)+.35*np.abs(.0205*np.cos(a))*0, -.018+.0165*np.sin(a)], 1); rim = np.concatenate([rim, rim[:1]]); tube("rim", H.out(rim), .0011, gold); put("lens", H.out(rim[:-1]), [tuple(range(39))], glass("lens"), smooth=False); tube("temple", H.out(np.array([[sg*.054, -.099, -.018], [sg*.079, -.05, -.004], [sg*.084, .02, .006]])), .0011, gold)
    tube("bridge", H.out(spline([(-.0135, -.100, -.018), (0, -.108, -.013), (.0135, -.100, -.018)], 8)), .0011, gold)
    # A judge's gown of deep pleats, let into a wide yoke; a collar of folded ballots stands round the neck.
    def gown(p): d = B.torso(p)-.026; a = np.arctan2(p[:, 1], p[:, 0]); pl = np.abs(((a*13/math.pi) % 1)-.5)*2; return d-(.012*step(1.36, 1.26, p[:, 2])+.012*step(1.0, .3, p[:, 2]))*(pl-.4)-.010*step(1.15, .8, p[:, 2])
    def edge(z): return .012+.150*np.clip((1.00-z)/.80, 0, 1)**.8                                    # the gown parts below the waist
    def arms(p): return np.minimum(sleeve(B, p, -1, .078, .100, .124, .010, -.075), sleeve(B, p, 1, .078, .100, .118, .010, -.05))
    def hollow(p): return np.minimum.reduce([bone(p, B.arms[g][0]*.45+B.arms[g][1]*.55, B.arms[g][1]+unit(B.arms[g][1]-B.arms[g][0])*.14, .054, .134) for g in (-1, 1)])
    body = lambda p: K.hollow(cut(join(gown(p), arms(p), .03), hollow(p), .006), p, .13, .011, .62, np.maximum(np.maximum(np.abs(p[:, 0]+.01)-edge(p[:, 2]), p[:, 1]), p[:, 2]-1.0)); wear("gown", body, cloth("gown", None, 380), lambda P: where(where(tint(P, "#24507e"), "#16324f", np.maximum(step(.0, .012, -hollow(P)+.004), step(-.004, -.008, gown(P))*(P[:, 2] < .72))), "#d9a441", ((np.abs(P[:, 2]-.165) < .009) | (np.abs(P[:, 2]-.190) < .003))*1.0))
    def lie(z): return .060+.075*step(1.18, 1.44, z)+edge(z)-.012                                   # it hangs down both edges of the gown
    def stole(p): x = np.abs(p[:, 0]); band = np.maximum.reduce([np.abs(x-lie(p[:, 2]))-.041, p[:, 1]-.10, .300-.45*np.abs(x-lie(p[:, 2]))-p[:, 2]]); return meet(np.maximum(gown(p)-.013, -gown(p)-.002), band, .004)
    def marks(P):                                                                                  # tallies: four strokes and a bar, in blue thread, down both sides
        c = tint(P, "#ebe4d2"); x = np.abs(P[:, 0])-lie(P[:, 2]); u = ((P[:, 2]*17) % 1); row = np.abs(u-.5) < .33; s = np.abs(((x+.022)/.0110) % 1-.5) < .16; on = row & s & (np.abs(x) < .0225); slash = np.abs(x-(u-.5)*.060) < .0020; edge = np.abs(np.abs(x)-.0345) < .0022; return where(where(c, "#1f4a77", (on | (slash & row))*1.0), "#c9922f", edge*1.0)
    wear("stole", stole, cloth("stole", None, 300, bump=.0003), marks, .0030, (-.30, -.44, .24), (.30, .10, 1.52))
    n = 60; on = lambda p: join(B.torso(p)-.0405, arms(p)-.004, .06); jaw = lambda p: H.skin(H.loc(p))*H.size    # the ballots: two ranks of folded slips. Each slip follows the shoulders outward from the neck, so it lies on them wherever they turn down
    for k, (long, up, m) in enumerate(((.112, .0095, cream), (.070, .0185, cloth("cream2", "#f6f1e4", 300, bump=.0003)))):
        a = (np.arange(n*2)+.5*k)*math.pi/n; ruck = np.where(np.arange(n*2) % 2, .013, .0)[:, None]; out = np.stack([np.cos(a), np.sin(a), 0*a], 1); q = drop(on, np.stack([.086*np.cos(a), .014+.080*np.sin(a), np.full(n*2, 1.60)], 1), (0, 0, -1), .001, .5); q[:, 2] = np.minimum(q[:, 2], 1.452); rows = []
        for i, t in enumerate(np.linspace(0, 1, 8)):
            nr = normal(on, q, .012); lift = up+.010*(1-t)**2+ruck*(.35+.65*t); rows.append(q+nr*lift+V(0, 0, .010*(1-t)**2)); d = out+V(0, 0, -.25); d = d-nr*(d*nr).sum(1, keepdims=True); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); q = (q+d*long/7).astype(np.float32); q = q-normal(on, q, .006)*(on(q)*.9)[:, None]
        P = np.stack(rows); P[..., 2] -= np.maximum(0, .012-jaw(P.reshape(-1, 3).astype(np.float32)).reshape(P.shape[:2]))*(P[..., 2] > 1.40)
        put("ballots", P.reshape(-1, 3), [(i*n*2+j, i*n*2+(j+1) % (n*2), (i+1)*n*2+(j+1) % (n*2), (i+1)*n*2+j) for i in range(7) for j in range(n*2)], m, smooth=False).modifiers.new("t", "SOLIDIFY").thickness = .0018
    # Under the gown: cream trousers with a vote's blue stripe, and blue walking shoes with a gold bar.
    slacks = lambda p: trousers(B, p, .108, .088, .082, .93); wear("slacks", slacks, cloth("slacks", None, 300, bump=.0004), lambda P: where(tint(P, "#e6dcc4"), "#24507e", np.maximum.reduce([(np.abs(P[:, 1]-(B.legs[g][0][1]*.5+B.legs[g][1][1]*.5)) < .006)*(g*P[:, 0] > g*B.legs[g][0][0]) for g in (-1, 1)])*1.0), .0040, (-.36, -.32, .05), (.36, .32, 1.04)); calves(B)
    shoes = leather("shoes", "#1f4570", .3); shod(B, shoes, leather("sole", "#2a1a12"), .007, .135)
    for g in (-1, 1): wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .007, .135), .004, .001, np.abs(B.step_in(p, g)[:, 1]-.062)-.010, .002), gold, None, .0022, B.legs[g][1]-.16, B.legs[g][1]+.12)
    # The voters' chain: a disc for every ward aboard, each stamped yes or no.
    a = np.linspace(-1.12, 1.12, 11); o = np.stack([.205*np.sin(a), np.full(11, -.6), 1.395-.150*np.cos(a)*1.0+.02], 1); at = drop(lambda p: np.minimum(gown(p), stole(p)), o, (0, 1, 0), .010); nrm = normal(gown, at, .02); tube("chain", spline(at+nrm*.002, 10), .0028, gold)
    for i, (q, m) in enumerate(zip(at, nrm)): M = frame(m); lathe("disc", [(0, -.003), (.0205, -.003), (.0225, 0), (.0225, .004), (.0190, .0055), (.0180, .0035), (.0, .0035)], gold, q, 40, M); box("vote", q+m*.0045, (.0095, .0022, .0016), flat("ink", "#1d3f66", .4), 0, M@rot(.785)); (i % 3 != 1) and box("vote", q+m*.0045, (.0022, .0095, .0016), flat("ink", "#1d3f66", .4), 0, M@rot(.785))
    hands(B, S, {-1: (unit((-.45, -.80, .30)), (.15, -.15, 1.0), dict(curl=(10, 16, 12), spread=1.9, thumb=(-.1, -.25), each=(0, 4, 12, 20))), 1: (unit((-.86, -.46, .06)), (-.05, -.12, 1.0), dict(curl=(30, 34, 20), spread=.8, thumb=(-.05, -.1)))}, 1.12)
    tok = V(.050, -.312, 1.138); M = frame((.05, -.80, .60)); lathe("token", [(0, -.003), (.030, -.003), (.032, 0), (.030, .003), (0, .003)], gold, tok, 48, M)
    for g, at, r2, past in ((-1, .079, .124, -.075), (1, .054, .118, -.05)): el, wr = B.arms[g]; ax = unit(wr-el); wear("hem", lambda p: fitted(sleeve(B, p, g, .078, .100, r2, .010, past), .0035, .003, np.abs((p-wr)@ax+at)-.009, .002), gold, None, .0030, wr-.20, wr+.17)      # a gold band sewn on, so it follows the cloth

    def hall():
        oak, pale, brass = wood("oak", "#6a4427"), stone("pale", "#d8cbb2", 2), metal("brass", "#b98a3c", .35); R = np.random.default_rng(12); warm = glow("warm", "#ffbf70", 14); shade = cloth("shade", "#2c5f4a"); robes = [cloth("robe%d" % i, c) for i, c in enumerate(["#2b5f98", "#e2d9c4", "#8c3a34", "#3f6a55", "#c7953c", "#4c4668", "#7a5a44"])]; faces = [Mat("face%d" % i, c, .55, sss=.1).m for i, c in enumerate(["#5a3524", "#8f5a3c", "#c08a66", "#dcae8c", "#3c241a"])]; hairs = [Mat("hair%d" % i, c, .7).m for i, c in enumerate(["#17120f", "#3a261a", "#8b8680", "#6e4424", "#d8d2c6"])]
        y = np.linspace(0, 1, 420)[:, None]*np.ones((1, 840)); land = fbm(420, 840, 6, 4); sky = blend([(0, "#e9b48f"), (.35, "#e2c5b8"), (.75, "#7fa3b8"), (1, "#4c7898")], y); cl = np.clip(fbm(420, 840, 7, 11, 6, 2.6)*2.6-1.15, 0, 1)[..., None]; sky = sky*(1-cl*.6)+lin("#fff0e2")*cl*.6; hill = y < .30+.16*fbm(1, 840, 9, 3)[0][None]; far = y < .20+.12*fbm(1, 840, 16, 8)[0][None]; sky = np.where(hill[..., None], lin("#8c4a5e")*(.7+.7*land[..., None])*.9+lin("#e2b8a8")*.18, sky); sky = np.where(far[..., None], lin("#6d2843")*(.6+.9*land[..., None]), sky); card("sky", sky, (0, 26, 5.2), 40, 1.15)
        for i in range(9):
            a = (i-4)*.30; x, yy = 9.5*math.sin(a), 1+9.5*math.cos(a); lathe("column", [(.52, -1), (.52, -.6), (.40, -.45), (.36, 0), (.33, 3.6), (.42, 3.8), (.50, 4.0), (.50, 4.3)], pale, (x, yy, .4), 28)
            if i < 8: a2 = a+.15; X, Y = 9.6*math.sin(a2), 1+9.6*math.cos(a2); t = np.linspace(0, math.pi, 24); w = 1.22; tube("arch", np.stack([X+w*np.cos(t)*math.cos(a2), Y-w*np.cos(t)*math.sin(a2), 4.0+1.1*np.sin(t)], 1), .10, brass); [tube("mullion", [(X+k*.61*math.cos(a2), Y-k*.61*math.sin(a2), 0), (X+k*.61*math.cos(a2), Y-k*.61*math.sin(a2), 5)], .035, brass) for k in (-1, 0, 1)]
            if i in (3, 5): flag = cloth("flag", "#1d4f86", 120); u, v = np.meshgrid(np.linspace(-.5, .5, 30), np.linspace(0, 3.0, 20)); X, Y = 8.6*math.sin(a), 1+8.6*math.cos(a); P = np.stack([X+u*math.cos(a), Y-u*math.sin(a)-.10*np.sin(u*20), 4.6-v-.18*np.abs(u)*(v > 2.9)], -1).reshape(-1, 3); put("banner", P, [(r*30+c, r*30+c+1, (r+1)*30+c+1, (r+1)*30+c) for r in range(19) for c in range(29)], flag).modifiers.new("t", "SOLIDIFY").thickness = .02; lathe("sun", [(0, 0), (.30, 0), (.30, .03), (.22, .03), (.22, 0)], brass, (X, Y-.14, 3.4), 40, frame((-math.sin(a), -math.cos(a), 0)))
        for k in range(5):
            r = 8.6-k*1.05; z = 1.15-k*.34; arc("tier", (0, 1), r, r+1.1, z-1.2, z, -1.35, 1.35, stone("step", "#a58d72", 3)); arc("desk", (0, 1), r, r+.06, z, z+.52, -1.3, 1.3, oak); arc("desktop", (0, 1), r-.06, r+.28, z+.50, z+.55, -1.3, 1.3, oak); a = np.linspace(-1.2, 1.2, 15-k); [lathe("lampshade", [(.012, .55), (.012, .68), (.10, .66), (.085, .72), (.02, .75)], shade, (r*math.sin(q), 1+r*math.cos(q), z), 16) for q in a]; balls("lampglow", np.stack([r*np.sin(a), 1+r*np.cos(a), np.full(len(a), z+.655)], 1), .030, warm)
            for q in np.linspace(-1.12, 1.12, 21-2*k)+R.normal(0, .012, 21-2*k):                       # the assembly, seated, no two alike
                h = R.uniform(-.05, .05); X, Y = (r+.40)*math.sin(q), 1+(r+.40)*math.cos(q); lathe("delegate", [(.001, .02), (.24, .05), (.25, .42), (.23, .60+h), (.13, .70+h), (.055, .74+h), (.052, .80+h)], robes[R.integers(len(robes))], (X, Y, z), 18); balls("head", [(X-.02*math.sin(q), Y-.02*math.cos(q), z+.90+h)], .115, faces[R.integers(len(faces))], 18); balls("hair", [(X+.02*math.sin(q), Y+.03*math.cos(q), z+.935+h)], .120, hairs[R.integers(len(hairs))], 18)
        put("floor", [(-12, -1, -.65), (12, -1, -.65), (12, 12, -.65), (-12, 12, -.65)], [(0, 1, 2, 3)], stone("floor", "#8d7862", 2)); arc("ring", (0, 1), 6.4, 6.8, 5.0, 5.2, -3.14, 3.14, brass, 90); haze("#ffd9a8", (0, 6, 2.0), 18, 5, 1.0, .22); floor(stone("dais", "#cdbb9c", 3), 1.9, 1.4, brass)
    lights = [((-1.6, -2.0, 2.7), 85, .8, "#ffe2c0"), ((1.9, 1.3, 2.3), 120, .7, "#a8c8f0"), ((2.0, -2.2, 1.2), 22, 1.6, "#bcd0ee"), ((-2.2, 1.0, 2.2), 60, .7, "#ffb984")]
    return hall, lights, dict(amb=("#6b7484", .55))


def _rope(c, r, n, seed, turns=5.0):
    """Hair wound into a rope along the points c: (strands, points, 3)."""
    c = np.asarray(c, float); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.cross(T, (0, 0, 1)); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6); Y = np.cross(T, X); R = np.random.default_rng(seed); th = R.random(n)*6.283; q = np.sqrt(.45+.55*R.random(n))*r; u = np.linspace(0, 1, len(c)); tw = th[:, None]+u[None]*turns*6.283; lump = 1+.10*np.sin(tw*2+u[None]*20); return c[None]+X[None]*(np.cos(tw)*lump*q[:, None])[..., None]+Y[None]*(np.sin(tw)*lump*q[:, None])[..., None]


# ---------------------------------------------------------------- The Understory: gardeners who grow what they wear
def understory():
    S = "#dba98a"; B = Body({-1: ((-.345, .015, 1.215), (-.200, -.150, 1.440)), 1: ((.265, -.010, 1.105), (.085, -.250, 1.060))}, wide=.90, deep=.92, bust=.55, hips=1.0, arm=.88, slope=.012, leg=.92, foot=.93, rise=.016, skirt=(.50, .205), legs={-1: ((-.125, -.085, .500), (-.170, -.070), (-.55, -1)), 1: ((.092, -.020, .505), (.098, .030), (.20, -1))})
    H = Head((.012, -.056, 1.626), (.10, .04, -.17), 1.13, wide=.92, long=1.025, jaw=.86, chin=.82, cheek=1.06, nose=.78, nose_up=1, bridge=.85, lips=1.15, eye=1.20, lid=.22, tilt=.06, smile=.55, brow=.55, ears=1.12).build(S, "#4f7a3a", "#b8544a", freckles=.75); H.brows("#8a3f1c", .9); H.lashes()
    hm = hair_mat("#a8431a", .36); R = seeds(H, lambda p: H.line(p, -.004), 535, 4); ph = np.random.default_rng(7).random((535, 2))*6.28                      # a cloud of loose copper curls
    def curl(p, t): n = normal(H.scalp, p, .01); out = n*(1.0-.9*t); a = t*15+ph[:len(p), 0]; return out+np.stack([np.cos(a)*.95+p[:, 0]*5, np.sin(a)*.95+.35, np.cos(a+1.3)*.55-1.35*t], 1)
    comb(H, "curls", hm, R, curl, .30, lambda t: .006+.030*min(1, t*3), n=48, per=34, spread=.0040, clump=.45, wob=.0016, r=.00025, seed=8, tip=.6)
    moss, fern, bark = felt("moss", None), Mat("fern", "#5d8a34", .5, sss=.05).m, wood("bark", "#6a4a2e"); R2 = np.random.default_rng(3)
    for i in range(15): a = -2.5+i*.36; c = H.out(np.array([[.098*math.sin(a), .010-.088*math.cos(a), .088+.012*math.sin(i*2.1)]]))[0]; d = unit((math.sin(a)*1.0, -math.cos(a)*.6+.25, .75+.3*math.sin(i*1.7))); leaf("fern", c, d, (math.sin(a), -math.cos(a), .4), .085+.03*R2.random(), .017, fern, .45, 5, 22, .0008)      # a crown of live ferns and small caps
    for i in range(7): a = -1.5+i*.50; c = H.out(np.array([[.104*math.sin(a), .006-.100*math.cos(a), .080]]))[0]; r = .008+.006*R2.random(); lathe("cap", [(.0022, -.012), (.0022, 0), (r, -.001), (r*.92, r*.45), (r*.5, r*.85), (.0005, r*.95)], Mat("cap", "#e3a24b" if i % 2 else "#d9653a", .35, sss=.2, emit=.25).m, c, 20, frame((math.sin(a)*.5, -math.cos(a)*.5, 1)))
    # A mantle felted from living moss, three ragged tiers cut like leaves, over a shift of root linen.
    def lin_(p): return B.torso(p)-.012-.0035*np.sin(np.arctan2(p[:, 1], p[:, 0])*26+np.sin(p[:, 2]*20))*step(1.38, 1.2, p[:, 2])
    def shift(p): return np.minimum(join(lin_(p), np.minimum(sleeve(B, p, -1, .062, .056, .040, .006), sleeve(B, p, 1, .062, .056, .040, .006)), .03), 9)
    def torn(p, z, n, deep): return z-deep*np.abs(np.sin(np.arctan2(p[:, 1]-.01, p[:, 0])*n+z*9))**.7                                                                     # an edge cut like leaves
    wear("shift", lambda p: K.hollow(shift(p)-drape(p, .010, 9, 1.0, .5), p, torn(p, .56, 6.5, .035)), cloth("shift", "#d3c49a", 210, bump=.0010))
    def skirts(p, k): e = (.66, .80)[k]; h = torn(p, e, 4.5+k, .070); d = B.torso(p)-.030-.012*k-.030*step(e+.22, e-.04, p[:, 2])-.008*np.sin(np.arctan2(p[:, 1], p[:, 0])*15+k)*step(e+.25, e, p[:, 2]); return meet(shell(d, .0052), np.maximum(h-p[:, 2], p[:, 2]-1.035+.03*k), .004)
    for k in range(2): wear("skirts", lambda p, k=k: skirts(p, k), felt("skirts", None), lambda P, k=k: where(tint(P, ("#35552a", "#4f7433")[k]), "#a8b04a", .5+.5*np.sin(P[:, 0]*70+3*np.sin(P[:, 2]*50))*np.sin(P[:, 1]*60+k)*1.2-.3), .0042)
    a = np.linspace(0, 2*math.pi, 160, endpoint=False); q = np.stack([.5*np.cos(a), .010+.5*np.sin(a), np.full(160, 1.030)], 1).astype(np.float32); inn = -np.stack([np.cos(a), np.sin(a), 0*a], 1).astype(np.float32); [q.__iadd__(inn*(np.minimum(lin_(q), skirts(q, 1))-.010)[:, None]*.7) for _ in range(60)]                 # a girdle of two living roots
    for k in range(2): tw = a*9+k*math.pi; tube("girdle", q+np.stack([.006*np.cos(tw)*np.cos(a), .006*np.cos(tw)*np.sin(a), .010*np.sin(tw)], 1), .0085, bark, True)
    # Knitted leaf-fiber leggings, a vine that climbs them, and boots grown from bark with moss at the top.
    hose = lambda p: trousers(B, p, .088, .058, .046, .98, .9, .004); wear("hose", hose, knit("hose", "#8a9a4c"), None, .0036, (-.36, -.32, .05), (.36, .32, .94)); calves(B, {"vine", "sprout"}); bk = Mat("barkboot", "#5c4029", .8); bk.shade(bk.noise(30, 8, (3, 3, .5)), .45, 1.5); bk.bump(bk.noise(46, 9, (4, 4, .5)), .006, 1); shod(B, bk.m, wood("sole", "#3a2a1c"), .010, .235, .006, .006)
    for g in (-1, 1):
        k_, a_, _ = B.legs[g]; wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .010, .30), .010+.004*np.sin(p[:, 0]*170)*np.sin(p[:, 1]*160+p[:, 2]*120), .002, np.abs(p[:, 2]-.232)-.020-.008*np.sin(np.arctan2(p[:, 1]-a_[1], p[:, 0]-a_[0])*7), .008), moss, lambda P: where(tint(P, "#5f8a34"), "#b8c050", .5+.5*np.sin(P[:, 0]*150)*np.sin(P[:, 1]*140)-.2), .0032, a_-V(.14, .14, .02), a_+V(.14, .16, .24))
        t = np.linspace(0, 1, 60); c = a_+(k_-a_)*(.42+.56*t)[:, None]; w_ = t*13+g; inn = -np.stack([np.cos(w_), np.sin(w_), 0*w_], 1).astype(np.float32); one = lambda p, g=g: legging(B, p, g, .088, .058, .046, .98, .004); q = (c-inn*.12).astype(np.float32); [q.__iadd__(inn*(one(q)-.003)[:, None]*.7) for _ in range(60)]; tube("vine", q, .0042*(1-.4*t), bark)
        for i in range(5, 59, 6): leaf("sprout", q[i], unit((math.cos(w_[i]), math.sin(w_[i]), .5)), (0, 0, 1), .040, .010, fern, .4, 0, 12, .0008)

    def tier(p, k):
        a = np.arctan2(p[:, 1]-.01, p[:, 0]); base = join(B.torso(p), np.minimum(B.upper(p, -1), B.upper(p, 1)), .07); lobes = np.abs(np.sin(a*(5+k)+k*1.3)); end = (1.395, 1.315, 1.225)[k]-.050*lobes**.7+.10*np.maximum(0, np.abs(p[:, 0])-.17)*0; flare = step(end+.17, end, p[:, 2]); d = base-.030-.013*(2-k)-.026*flare-.007*np.sin(a*17+k)*flare
        return np.maximum(meet(shell(d, .0050), np.maximum(end-p[:, 2], np.maximum(p[:, 2]-1.54, .088-np.hypot(p[:, 0], p[:, 1]-.012))), .004), .012-H.skin(H.loc(p))*H.size)
    cols = ("#6f8f3d", "#4f7433", "#35552a")
    for k in range(3): wear("tier", lambda p, k=k: tier(p, k), moss, lambda P, k=k: where(tint(P, cols[k]), "#a8b04a", .5+.5*np.sin(P[:, 0]*70+3*np.sin(P[:, 2]*50))*np.sin(P[:, 1]*60+k)*1.2-.3), .0042)
    a = np.linspace(0, 2*math.pi, 84, endpoint=False)                                              # a rolled collar of twisted root, with sprigs tucked in
    lay = lambda x, y, up: drop(lambda p: tier(p, 0), np.stack([x, y, np.full(len(x), 1.60)], 1).astype(np.float32), (0, 0, -1), up, .4)      # on top of the cape, round its neck
    for k in range(3): tw = a*11+k*2.094; r = .112+.040*np.maximum(0, -np.sin(a))**1.5+.009*np.cos(tw); tube("root", lay(r*np.cos(a), .012+r*np.sin(a), .006)+np.stack([0*a, 0*a, .007+.008*np.sin(tw)], 1), .0080, bark, True, 2)
    t = -2.9+np.arange(16)*.36; r = .118+.044*np.maximum(0, np.cos(t))**1.5; c = lay(r*np.sin(t), .012-r*np.cos(t), .007); nr = normal(lambda p: tier(p, 0), c, .008)
    for i in range(16): d = V(math.sin(t[i]+.5*math.sin(i*2.7)), -math.cos(t[i]+.5*math.sin(i*2.7)), 0); d = unit(d-nr[i]*(d@nr[i])+nr[i]*(.20-.14*max(0, math.cos(t[i])))); leaf("sprig", c[i], d, nr[i], .056+.026*R2.random(), .013, Mat("leaf", "#c8643c" if i % 4 == 0 else "#7fa03c", .5, sss=.05).m, .10, 0, 14, .0012)
    q = drop(lambda p: np.minimum(shift(p), np.minimum.reduce([tier(p, k) for k in range(3)])), np.array([(0, -.6, 1.225)]), (0, 1, 0), .024)[0]                               # a sealed garden the size of an egg
    lathe("vial", [(.0005, -.030), (.014, -.027), (.0215, -.010), (.0215, .008), (.013, .024), (.008, .030)], glass("vial", "#e8fff0"), q, 32); balls("garden", q+np.array([[math.sin(i*2.4)*.010, math.cos(i*2.4)*.010, -.016+.0022*(i % 5)] for i in range(18)]), .0055, Mat("bright", "#8fd860", .5, emit=1.2).m, 12); lathe("stopper", [(.0085, .026), (.010, .030), (.010, .040), (.004, .043)], bark, q, 20); [tube("cord", spline([q+V(0, 0, .036), q+V(s*.045, .030, .11), V(s*.088, -.070, 1.455)], 12), .0022, leather("cord", "#4a3423")) for s in (-1, 1)]
    w = B.arms[-1][1]; ear = H.out(np.array([[-.086, .010, -.008]]))[0]                            # a listening horn, grown to shape, held to her ear
    horn = spline([ear+V(.004, 0, 0), ear+V(-.040, -.012, -.004), w+V(-.006, -.070, .060), V(-.330, -.255, 1.620), V(-.400, -.300, 1.735)], 26); u = np.linspace(0, 1, len(horn)); tube("horn", horn, .0105+.012*u+.062*u**5, bark, False, 10); ax = unit(horn[-1]-horn[-6]); M = frame(ax); lathe("bell", [(.0, -.036), (.054, -.026), (.084, -.004), (.098, .012), (.102, .020), (.096, .022), (.080, .004), (.050, -.018), (.0, -.028)], bark, horn[-1], 56, M, True); [ring_band("wrap", horn[i], frame(horn[i+1]-horn[i-1]), .0112+.012*u[i], .010, .003, metal("copper", "#c8643c", .3)) for i in (30, 36, 78)]
    hands(B, S, {-1: (unit((.05, -.42, .90)), (.62, -.62, -.25), dict(curl=(52, 52, 28), spread=.5, thumb=(0, .25))), 1: (unit((-.90, -.32, .20)), (.0, .15, 1.0), dict(curl=(14, 20, 14), spread=1.5, thumb=(-.1, -.2)))}, .90)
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
    lights = [((-1.8, -1.6, 2.8), 78, .9, "#fff0c4"), ((1.5, 1.5, 2.4), 120, .7, "#c8f08c"), ((2.0, -2.0, 1.1), 18, 1.6, "#b8d8c0"), ((-1.7, 1.2, 1.8), 50, .7, "#ffd080")]
    return grove, lights, dict(amb=("#5f7a5c", .5))


# ---------------------------------------------------------------- Halden Works: yard crews; everything worn has been worked in
def halden():
    S = "#c08a66"; shaft0, shaft1 = V(-.262, -.262, 1.035), V(-.335, -.227, 1.735); held = grip(-1, shaft0+(shaft1-shaft0)*.36, shaft1-shaft0, (.45, -1, 0), .0165, 1.14, 1.34); B = Body({-1: ((-.385, .030, 1.120), held[0]), 1: ((.385, .070, 1.140), (.332, -.166, 1.016))}, wide=1.22, deep=1.30, belly=1.25, hips=1.14, arm=1.36, slope=-.02, leg=1.26, foot=1.14, rise=.034, skirt=(.47, .215), legs={-1: ((-.150, -.045, .505), (-.190, -.020), (-.45, -1)), 1: ((.150, -.060, .505), (.185, -.035), (.45, -1))})
    H = Head((0, -.070, 1.615), (-.10, .06, -.05), 1.16, wide=1.02, long=1.08, jaw=1.14, chin=1.2, chin_out=.004, cheek=1.12, nose=1.1, nose_w=1.42, bridge=1.35, lips=1.0, eye=1.22, lid=.22, brow=1.5, age=.5, ears=1.1, smile=.45).build(S, "#5c6a48", "#a85c4c"); H.brows("#4a3a2c", 1.9); H.lashes(.7)
    hm = hair_mat("#5a4634", .38); gm = hair_mat("#a59a8c", .38); rng = np.random.default_rng(5)      # a great beard, combed down and bound with a ring
    def bearded(p): q = mirror(H.own(p)); x, y, z = q.T; _, cz, _, v, _, hu, hl, on = H.mouth(q); top = -.030-.55*np.maximum(-y-.055, 0)+.30*np.maximum(y+.03, 0)*0; stache = np.maximum(np.abs(z+.0465)-.0075, x-.036); jaw = np.maximum.reduce([z-np.where(x > .030, -.052+(x-.052)*1.1, -.076), -z-.125, y-.010, .006-hl-v+.0*z-0.02]); return np.maximum(np.minimum(jaw, stache), -y-.2)
    R = seeds(H, bearded, 720, 6, H.skin); stache = R[:, 2] > -.056; stache &= np.abs(R[:, 0]) < .034; down = lambda p, t: np.stack([p[:, 0]*(2.5-9*t), -.55+1.0*t+0*p[:, 0], -.6-1.0*t+0*p[:, 0]], 1); side = lambda p, t: np.stack([np.sign(p[:, 0])*(1.2-.6*t), -.25+.7*t+0*p[:, 0], -.35-1.1*t+0*p[:, 0]], 1); R[:, 0] += 1e-4
    big = R[~stache]; grey = rng.random(len(big)) < .22
    for m, w in ((hm, ~grey), (gm, grey)): comb(H, "beard", m, big[w], down, .125+.30*np.maximum(0, .05-np.abs(big[w][:, 0])), lambda t: .004+.013*math.sin(t*2.2), n=24, per=40, spread=.0052, clump=.55, wob=.0050, r=.00030, seed=4, tip=.5)
    comb(H, "stache", hm, R[stache], side, .062, lambda t: .006+.008*math.sin(t*2.5), n=16, per=60, spread=.0040, clump=.6, wob=.0012, r=.00030, seed=9, tip=.5)
    Rs = seeds(H, lambda p: np.maximum(H.line(p, -.03), np.where(p[:, 1] < .06, -np.abs(p[:, 0])+.050+.10*np.maximum(p[:, 2]-.05, 0), p[:, 2]-.062)), 320, 3); comb(H, "sides", hm, Rs, lambda p, t: np.stack([p[:, 0]*4, .8+0*p[:, 0], -.5+0*p[:, 0]], 1), .028, lambda t: .004+.006*t, n=8, per=70, spread=.005, clump=.2, r=.00026, seed=3)
    hide, brass, steel, iron, rust = leather("hide", "#6b3f22"), metal("brass", "#c99a45"), metal("steel", "#8d9296"), metal("iron", "#33363a", .5), None
    ring = H.out(np.array([[0, -.108, -.205]]))[0]; ring_band("beardring", ring, np.eye(3), .024, .020, .005, brass)
    a = np.linspace(0, 2*math.pi, 90, endpoint=False); band = np.stack([.084*np.cos(a)*1.10, .010+.098*np.sin(a)*1.05, .088+.010*np.sin(a)*-1], 1); band = H.out(band)                      # goggles pushed up on a bare head
    v = np.concatenate([band+V(0, 0, z)+(band-band.mean(0))*k for z, k in ((-.014, -.03), (-.014, .02), (.014, .0), (.014, -.05))]); put("strap", v, [(k*90+i, k*90+(i+1) % 90, ((k+1) % 4)*90+(i+1) % 90, ((k+1) % 4)*90+i) for k in range(4) for i in range(90)], hide)
    for s in (-1, 1): c = H.out(np.array([[s*.040, -.092, .092]]))[0]; M = frame(H.R@V(s*.22, -1, .34)); lathe("cup", [(.028, -.026), (.036, -.022), (.040, 0), (.044, .004), (.044, .020), (.039, .024), (.035, .022), (.034, .014)], brass, c, 44, M); lathe("pane", [(0, .0185), (.0338, .0160), (.0338, .009), (0, .008)], Mat("pane", "#0e2a22", .05, coat=1).m, c, 36, M); [balls("screw", (c+M@V(.0415*math.cos(k), .0415*math.sin(k), .021))[None], .0028, steel, 8) for k in np.arange(6)*1.047]
    # A work shirt with the sleeves shoved up, a cast yoke bolted to a hide apron, and one mechanic's arm guard.
    def bare(p, g): el, wr = B.arms[g]; return (p-el)@unit(wr-el)-.045
    def shirt(p, body=None): d = (B.trunk if body is None else body)(p)-.014+(.013*step(1.02, .985, p[:, 2]) if body is None else 0)-creases(p, (.0, -.1, 1.02), (0, 0, 1), .006, reach=.25, f=.7); a = [np.maximum(sleeve(B, p, g, .094, .080, .066, .011), bare(p, g)) for g in (-1, 1)]; return join(join(d, a[0], .04), a[1], .04)
    wear("shirt", lambda p: np.maximum.reduce([shirt(p), .90-p[:, 2], .010-H.skin(H.loc(p))*H.size]), cloth("shirt", None, 260, bump=.0010), lambda P: where(tint(P, "#b4532a"), "#5e2a18", .45*np.clip(np.sin(P[:, 0]*23+2)*np.sin(P[:, 2]*19+P[:, 0]*30)*1.6-.3, 0, 1)))
    for g in (-1, 1): el, wr = B.arms[g]; ax = unit(wr-el); wear("roll", lambda p, g=g: join(np.abs(np.hypot(np.linalg.norm((p-el-ax*.040)-((p-el-ax*.040)@ax)[:, None]*ax, axis=1)-.066, ((p-el-ax*.040)@ax)))-.013-.0025*np.sin(np.arctan2(p[:, 0]-el[0], p[:, 2]-el[2])*5+((p-el)@ax)*300), np.full(len(p), 9.), .001), cloth("roll", "#8e3f20", 260, bump=.0010), None, .0035, el-.16, el+.18)
    def bib(p): return shirt(p, B.torso)-.010*step(.95, .70, p[:, 2])
    def apron(p): w = .150+.090*step(1.30, 1.05, p[:, 2]); f = bib(p); split = np.maximum(np.abs(p[:, 0])-.004-.10*np.maximum(0, .74-p[:, 2]), p[:, 2]-.74); return cut(meet(np.maximum(f-.013, -f-.003), np.maximum.reduce([np.abs(p[:, 0])-w, p[:, 1]+.0, p[:, 2]-1.340, .46+.25*np.abs(p[:, 0])-p[:, 2]]), .006), split, .004)
    wear("apron", apron, hide, None, .0036, (-.32, -.52, .42), (.32, .05, 1.38)); pk = lambda p: meet(np.maximum(bib(p)-.030, -bib(p)), np.maximum(np.abs(p[:, 0]+.0)-.085, np.abs(p[:, 2]-1.02)-.060), .010); wear("pocket", pk, leather("pocket", "#553019"), None, .0030, (-.12, -.55, .93), (.12, -.1, 1.10))
    q = drop(pk, np.array([[x, -.7, 1.055] for x in (-.052, -.022, .012, .046)]), (0, 1, 0), -.008)
    for i, c in enumerate(q): M = frame((.06*(i-1.5), -.10, 1)); lathe("tool", [(.006, -.03), (.006, .055+.012*(i % 2)), (.009 if i % 2 else .004, .060), (.009 if i % 2 else .004, .088), (.001, .092)], (steel, brass, iron, steel)[i], c, 20, M)
    # Canvas trousers with plate at the knee, tucked into boots that have had slag dropped on them.
    denim = cloth("canvas", None, 240, bump=.0012); trews = lambda p: trousers(B, p, .128, .098, .086, .72, .98, .009); wear("trews", trews, denim, lambda P: where(tint(P, "#4a4d4a"), "#26241f", .6*np.clip(np.sin(P[:, 0]*31+1)*np.sin(P[:, 2]*17+P[:, 0]*20)*1.6-.2, 0, 1)), .0042, (-.42, -.36, .10), (.42, .36, 1.0)); calves(B)
    bootm = leather("boots", "#3a2618", .5); shod(B, bootm, leather("tread", "#17130f", .8), .014, .320, .008, .007)
    for g in (-1, 1):
        k_, a_, t_ = B.legs[g]; up_ = lambda p, g=g: B.shoe(p, g, .014, .320, .007); lo_, hi_ = a_-V(.18, .26, .12), a_+V(.18, .17, .26)
        wear("bootpart", lambda p, g=g: fitted(up_(p, g), .004, .001, .108-B.step_in(p, g)[:, 1]+.25*np.maximum(0, .02-B.step_in(p, g)[:, 2]), .003), metal("toecap", "#8d9296", .38), None, .0026, lo_, hi_)
        for z in (.175, .245, .300): wear("bootpart", lambda p, z=z, g=g: fitted(up_(p, g), .006, .001, np.abs(p[:, 2]-z-.10*(p[:, 1]-a_[1]))-.011, .002), hide, None, .0026, lo_, hi_); c = drop(lambda p, g=g: up_(p, g), np.array([[a_[0]+g*.012, a_[1]-.4, z-.012]]), (0, 1, 0), .006)[0]; lathe("bootpart", [(.013, 0), (.018, 0), (.018, .005), (.013, .005), (.013, 0)], brass, c, 4, frame((0, -1, 0))@rot(.785), False)
        pad = lambda p, k_=k_: fitted(trews(p), .016, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.066, (p[:, 2]-k_[2]+.012)/.088)-1, (p[:, 1]-k_[1]+.02)*12)*.06, .010); wear("kneeplate", pad, iron, None, .0034, k_-V(.14, .22, .14), k_+V(.14, .10, .14)); c = drop(pad, np.array([[k_[0]+x, -.6, k_[2]+z] for x, z in ((-.040, .030), (.040, .030), (-.036, -.055), (.036, -.055))]), (0, 1, 0), .001); [lathe("bolt", [(.007, -.003), (.007, .003), (.004, .005), (0, .005)], brass, q_, 6, frame((0, -1, 0)), False) for q_ in c]
    def yoke(p): d = join(B.trunk(p), np.minimum(B.upper(p, -1), B.upper(p, 1)), .05)-.026; x = np.abs(p[:, 0]); reg = np.maximum.reduce([x-.262, .070-np.hypot(x, p[:, 1]*1.0-.02)+.030, 1.352-p[:, 2]-.10*np.maximum(x-.12, 0)]); return np.maximum(meet(np.maximum(d-.016, -d-.006), reg, .010), .012-H.skin(H.loc(p))*H.size)
    wear("yoke", yoke, metal("cast", "#50555a", .42), None, .0040); bolts = drop(yoke, np.array([[x, -.6, z] for x, z in ((-.225, 1.375), (-.165, 1.370), (-.115, 1.378), (.115, 1.378), (.165, 1.370), (.225, 1.375))]), (0, 1, 0), .001); [lathe("bolt", [(.0115, -.004), (.0115, .005), (.009, .008), (0, .008)], brass, c, 6, frame(n), False) for c, n in zip(bolts, normal(yoke, bolts, .012))]
    for s in (-1, 1): c = drop(apron, np.array([[s*.128, -.7, 1.300]]), (0, 1, 0), .004)[0]; M = frame((0, -1, .1)); lathe("buckle", [(.017, 0), (.024, 0), (.024, .006), (.017, .006), (.017, 0)], brass, c, 4, M@rot(.785), False); P = drop(lambda p: np.minimum(apron(p), yoke(p)), np.array([[s*(.128+.02*t), -.7, 1.305+.085*t] for t in np.linspace(0, 1, 16)]), (0, 1, 0), .004); [boxes("belt", P, (.012, .003, .0045), hide)]
    el, wr = B.arms[1]; ax = unit(wr-el)                                                             # the guard: plates riveted to a sleeve, each its own length
    for k, (t0, h_, r) in enumerate(((.36, .040, .056), (.62, .034, .051), (.84, .030, .046))): c = el+(wr-el)*t0; ring_band("plate", c, frame(ax), r, h_*1.7, .007, (iron, steel, metal("painted", "#d9a02e", .5))[k], 40)
    w = B.arms[-1][1]; hd = unit((.62, -.55, .56)); u = unit(shaft1-shaft0); tube("handle", np.linspace(shaft0, shaft1, 24), .0165, iron); [ring_band("knurl", shaft0+u*z, frame(u), .0155, .018, .006, brass, 24) for z in (.015, .13, .50, .60)]       # a yard wrench as long as an arm
    M = frame((0, -1, 0), np.cross(u, (0, -1, 0))); X, Y = M[:, 0], u; jaw = np.array([(-.030, -.02), (-.052, .035), (-.088, .070), (-.090, .118), (-.050, .152), (-.030, .140), (-.050, .100), (-.030, .072), (.020, .072), (.034, .100), (.026, .150), (.052, .160), (.086, .120), (.078, .060), (.046, .020), (.030, -.02)]); o = np.concatenate([shaft1+np.outer(jaw[:, 0], X)+np.outer(jaw[:, 1], Y)+V(0, s*.017, 0) for s in (-1, 1)]); n = len(jaw); ob = put("jaw", o, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], steel, smooth=False); b = ob.modifiers.new("b", "BEVEL"); b.width = .006; b.segments = 3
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
    H = Head((0, -.030, 1.665), (.10, .02, .03), 1.10, wide=.94, long=1.13, jaw=.96, chin=1.05, cheek=.90, gaunt=.45, nose=1.35, nose_w=1.1, bridge=1.2, hook=1, lips=.95, eye=1.04, lid=.55, brow=1.3, age=1, smile=-.15, ears=1.12).build(S, "#6a5a44", "#6e3b34"); H.brows("#c9c5bf", 1.6); H.lashes(.6)
    wm = hair_mat("#cfccc6", .4); R = seeds(H, lambda p: H.line(p, .004), 420, 5); comb(H, "crop", wm, R, lambda p, t: np.stack([p[:, 0]*3, .6+0*p[:, 0], -.25+4*np.maximum(p[:, 2]-.09, 0)], 1)+.42*np.sin(p*260+t*3), .030, lambda t: .002+.007*t, n=9, per=90, spread=.006, clump=.1, wob=.003, r=.00026, tip=.6)
    def goat(p): q = mirror(H.own(p)); x, y, z = q.T; return np.maximum(np.minimum(np.maximum(np.abs(z+.047)-.006, x-.030), np.maximum.reduce([z+.074+.6*np.maximum(x-.018, 0)*-1, -z-.120, x-.058])), y+.012)
    comb(H, "beard", wm, seeds(H, goat, 330, 6, H.skin), lambda p, t: np.stack([np.sign(p[:, 0])*(p[:, 2] > -.056)*1.0, -.35+0*p[:, 0], -.9+0*p[:, 0]], 1)+.26*np.sin(p*300+t*4), .038, lambda t: .003+.007*t, n=10, per=60, spread=.0042, clump=.3, wob=.002, r=.00026, tip=.5)
    navy, red, silver, black = "#1d2438", "#b3271e", metal("silver", "#b9bfc8", .25), leather("black", "#15161a", .35)
    # A greatcoat built like a bulwark: a collar to the ears lined in lamp red, a storm cape over one shoulder, frost on the cloth.
    def coat(p): d = B.torso(p)-.026-.008*step(1.1, .8, p[:, 2]); d = d-drape(p, .020, 7, 1.08, .40); arm = [sleeve(B, p, g, .072, .064, .056, .008) for g in (-1, 1)]; return join(join(d, arm[0], .03), arm[1], .03)
    def lapel(p): e = .050+.055*step(.9, 1.36, p[:, 2]); return meet(np.maximum(coat(p)-.012, -coat(p)-.004), np.maximum.reduce([-p[:, 0]-e, p[:, 0]-.085-.03*step(1.0, 1.3, p[:, 2]), p[:, 1], p[:, 2]-1.40, .930-p[:, 2]]), .006)
    vent = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]-.015)-.004-.26*np.clip(.95-p[:, 2], 0, 1), p[:, 1]), p[:, 2]-.95)                                      # it falls open below the belt, so they can climb
    frost = lambda P, c: where(c, "#8f9bb0", .30*step(1.32, 1.46, P[:, 2]-.1*np.abs(np.sin(P[:, 0]*90)*np.sin(P[:, 1]*80))))
    wear("coat", lambda p: K.hollow(coat(p), p, .30, .011, .58, vent(p)), felt("coat", None), lambda P: frost(P, where(tint(P, navy), red, step(-.004, -.008, coat(P))*(P[:, 2] < .90)))); wear("front", lapel, felt("front", None), lambda P: frost(P, where(tint(P, "#262f48"), "#aab2c0", (np.abs(P[:, 0]+(.050+.055*step(.9, 1.36, P[:, 2]))-.006) < .0032)*1.0)), .0036, (-.2, -.45, .90), (.2, .05, 1.45))
    q = drop(lapel, np.array([[s*(.040+.018*i/5)+.006, -.6, .965+.077*i] for i in range(6) for s in (-1, 1)]), (0, 1, 0), .001); [lathe("button", [(.0125, -.003), (.0135, .001), (.0115, .005), (.0095, .004), (.007, .007), (0, .008)], silver, c, 28, frame(n)) for c, n in zip(q, normal(lapel, q, .02))]
    # A belt, uniform trousers with a lamp-red seam, and ice boots strapped to the knee.
    belt = lambda p: fitted(np.minimum(coat(p), lapel(p)), .007, .010, np.abs(p[:, 2]-1.015-.03*p[:, 0])-.021, .004); wear("belt", belt, black, None, .0032, (-.34, -.42, .95), (.34, .34, 1.08)); c = drop(belt, np.array([[.015, -.7, 1.015]]), (0, 1, 0), .001)[0]; lathe("buckle", [(.024, -.002), (.034, -.002), (.034, .006), (.024, .006), (.024, -.002)], silver, c, 4, frame((0, -1, 0))@rot(.785), False)
    slops = lambda p: trousers(B, p, .100, .074, .062, .62, .98, .006); wear("slacks", slops, felt("slacks", None), lambda P: where(tint(P, "#2a3350"), red, np.maximum.reduce([(np.abs(P[:, 1]-B.legs[g][0][1]) < .008)*(g*(P[:, 0]-B.legs[g][0][0]) > .03) for g in (-1, 1)])*1.0), .0040, (-.36, -.32, .14), (.36, .32, 1.0)); calves(B)
    shod(B, leather("ice boot", "#15161a", .30), leather("sole", "#2a2c30", .8), .011, .435, .006, .006)
    for g in (-1, 1):
        k_, a_, _ = B.legs[g]; up_ = lambda p, g=g: B.shoe(p, g, .011, .435, .006); lo_, hi_ = np.minimum(a_, k_)-V(.13, .24, .1), np.maximum(a_, k_)+V(.13, .16, .02); lo_[2] = .06; hi_[2] = .46
        for z in (.150, .280, .400): wear("bootpart", lambda p, z=z, g=g: fitted(up_(p, g), .005, .001, np.abs(p[:, 2]-z)-.010, .002), leather("strap", "#3a3f4a", .5), None, .0026, lo_, hi_); c = drop(lambda p, g=g: up_(p, g), np.array([[a_[0]+(k_[0]-a_[0])*(z-.1)/.4+g*.020, -.6, z]]), (0, 1, 0), .005)[0]; box("bootpart", c, (.012, .003, .011), silver, .002)
    def collar(p):
        a = np.arctan2(p[:, 0], -(p[:, 1]-.022)); t = np.clip((p[:, 2]-1.44)/.23, 0, 1); r = .100+.062*t**1.2+.020*np.cos(a)*t; gap = step(.30, .62, np.abs(a)); top = 1.515+.155*step(.35, 1.25, np.abs(a))+.018*np.cos(a*2); d = np.hypot(p[:, 0]/1.05, p[:, 1]-.022)-r; return meet(shell(d, .0072), np.maximum.reduce([1.425-p[:, 2], p[:, 2]-top, (.40+.30*t-np.abs(a))*.10]), .005)
    wear("collar", collar, felt("collar", None), lambda P: where(tint(P, "#222b44"), red, step(-.001, .002, (.100+.062*np.clip((P[:, 2]-1.44)/.23, 0, 1)**1.2+.020*np.cos(np.arctan2(P[:, 0], -(P[:, 1]-.022)))*np.clip((P[:, 2]-1.44)/.23, 0, 1))-np.hypot(P[:, 0]/1.05, P[:, 1]-.022))), .0036)
    def cape(p): d = join(B.torso(p), sleeve(B, p, 1, .080, .080, .075, 0), .09)-.048; e = 1.045+.02*np.sin(p[:, 0]*30); d = d-.030*step(1.38, 1.05, p[:, 2])-.013*np.sin(np.arctan2(p[:, 1]-.02, p[:, 0]-.10)*9+np.sin(p[:, 2]*9))*step(1.42, 1.15, p[:, 2]); return meet(shell(d, .0062), np.maximum.reduce([e-p[:, 2], .10-np.hypot(p[:, 0], p[:, 1]-.022), .045+.32*(1.46-p[:, 2])*.55-p[:, 0]]), .005)
    inside = lambda P: step(.003, -.003, join(B.torso(P), sleeve(B, P, 1, .080, .080, .075, 0), .09)-.048-.030*step(1.38, 1.05, P[:, 2])-.013*np.sin(np.arctan2(P[:, 1]-.02, P[:, 0]-.10)*9+np.sin(P[:, 2]*9))*step(1.42, 1.15, P[:, 2]))
    wear("cape", cape, felt("cape", None), lambda P: frost(P, where(where(tint(P, "#161c2e"), red, inside(P)), "#aab2c0", step(.010, .007, np.abs(P[:, 2]-1.062-.02*np.sin(P[:, 0]*30)))*(1-inside(P)))))
    sash = [(-.150, 1.452), (-.10, 1.40), (.02, 1.36), (.115, 1.395)]; q = drop(lambda p: np.minimum(np.minimum(coat(p), lapel(p)), cape(p)), np.array([[x, -.6, z] for x, z in spline(sash, 14)]), (0, 1, 0), .008); 
    for k in range(3): tw = np.arange(len(q))*.75+k*2.09; tube("cord", q+np.stack([0*tw, -.004*np.cos(tw), .005*np.sin(tw)], 1), .0040, silver)
    for c in (q[0], q[-1]): lathe("clasp", [(0, -.004), (.021, -.004), (.024, 0), (.021, .006), (.013, .009), (.011, .005), (0, .005)], silver, c, 36, frame((0, -1, .3))); balls("spark", (c+V(0, -.006, .002))[None], .0085, glow("clasp", "#ff4a30", 3), 18)
    for i in range(4): c = drop(coat, np.array([[-.150, -.6, 1.315-.020*i]]), (0, 1, 0), .003)[0]; box("bar", c, (.024, .002, .0052), (silver, flat("r", red, .5), silver, flat("b", "#5f8fb8", .5))[i], .0015, frame((0, -1, .1)))                            # one bar for each watch of the day
    for g in (-1, 1): wear("cuff", lambda p, g=g: cuff(B, p, g, .060, .036, .006, -.045), felt("cuff", "#2c3654"), None, .0032, B.arms[g][1]-.13, B.arms[g][1]+.13); el, wr = B.arms[g]; [ring_band("stripe", wr-unit(wr-el)*z, frame(wr-el), .0640, .005, .003, silver, 48) for z in (.020, .032)]
    m = black                                                                                       # gloved hands: one holds the lamp, one rests on the coat
    for g, d, n, o in ((-1, unit((.18, -.86, -.12)), unit((.35, .10, -.9)), dict(curl=(62, 70, 40), spread=.35, thumb=(-.1, .4))), (1, unit((-.88, -.36, .10)), (-.15, .9, -.2), dict(curl=(26, 34, 20), spread=.6))): K.GRIPS[g] = (B.arms[g][1], joints(g, B.arms[g][1], d, n, size=1.07, fat=1.12, **o)); grow("glove", lambda p: join(hand(p, g, B.arms[g][1], d, n, size=1.07, fat=1.12, **o), B.fore(p, g), .02), B.arms[g][1]-.24, B.arms[g][1]+.24, .0028, m)
    w = B.arms[-1][1]; L = w+V(.018, -.098, -.030); h0 = L+V(0, 0, -.205); a = np.linspace(-.35, math.pi+.35, 30); tube("bail", np.stack([h0[0]+.072*np.cos(a), np.full(30, h0[1]), h0[2]+.085+.120*np.sin(a)], 1), .0042, silver)                                       # the watch lamp, never let go out
    lathe("base", [(0, -.092), (.062, -.092), (.066, -.084), (.058, -.074), (.052, -.068), (.052, -.062), (0, -.062)], silver, h0, 40); lathe("roof", [(.058, .062), (.062, .068), (.050, .080), (.030, .098), (.012, .106), (.012, .118), (0, .120)], silver, h0, 40); lathe("pane", [(.047, -.062), (.050, 0), (.047, .062)], glass("pane", "#ffe9d0"), h0, 40); [tube("guard", [h0+V(.054*math.cos(k), .054*math.sin(k), -.066), h0+V(.054*math.cos(k), .054*math.sin(k), .066)], .0026, silver) for k in np.arange(6)*math.pi/3]; lathe("flame", [(.001, -.052), (.016, -.032), (.018, -.008), (.010, .022), (.001, .048)], glow("flame", "#ff9a4a", 26), h0, 24); lamp(tuple(h0+V(0, -.09, .02)), None, 7, .04, "#ff9550", "POINT")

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
    H = Head((0, -.045, 1.625), (.14, .10, .05), 1.11, wide=.89, long=1.14, jaw=.92, chin=.88, cheek=1.0, nose=1.15, nose_w=.95, bridge=1.05, hook=.8, lips=1.2, eye=1.02, tilt=.05, lid=.30, age=.45, brow=.65, smile=.35).build(S, "#3a2418", "#8c4038"); H.brows("#1a1412", 1.1); H.lashes(1.2)
    hm, gm = hair_mat("#15100f", .28), hair_mat("#c4beb8"); R = seeds(H, lambda p: H.line(p, -.002), 640, 6); part = lambda p, t: unitrows(np.stack([.018-p[:, 0]*.6, .100-p[:, 1], -.050-p[:, 2]], 1))+np.stack([np.sign(p[:, 0]+.012)*.30*max(0, 1-t*3), 0*p[:, 0], 0*p[:, 0]], 1); st = (R[:, 0] > -.004) & (R[:, 0] < .020) & (R[:, 1] < .0)
    for m, w in ((hm, ~st), (gm, st)): comb(H, "sleek", m, R[w], part, np.linalg.norm(R[w]-V(.018, .10, -.05), axis=1)*1.22, lambda t: .005+.010*math.sin(t*2.8), n=22, per=44, spread=.0050, clump=.15, wob=.0015, r=.00024, seed=3)
    b0 = H.out(np.array([[.02, .090, -.060]]))[0]; pts = [b0, b0+V(.078, .026, -.026), V(.156, -.062, 1.484), V(.182, -.184, 1.312), V(.156, -.216, 1.130), V(.146, -.226, 1.000)]; braid("braid", pts, .025, hm, 8, 420, .00030); braid("braid2", [p+V(.004, -.004, 0) for p in map(np.asarray, pts)], .0255, gm, 8, 26, .00032, 9); brass, jade, plum = metal("brass", "#c49a55"), Mat("jade", "#2f8f88", .15, coat=1, sss=.1).m, None
    P = spline(pts, 40); [ring_band("bind", P[i], frame(P[i+1]-P[i-1]), .0225, .018, .004, brass, 40) for i in (74, 128, 176)]
    # Reading lenses on arms, hinged to a band: one down, two swung clear.
    a = np.linspace(0, 2*math.pi, 100, endpoint=False); bd = np.stack([.0905*np.cos(a)*.99, .008+.108*np.sin(a), .062-.030*np.sin(a)*-1*.4], 1); tube("band", H.out(bd), .0036, brass, True); ex, ey, ez = H.ex()
    for i, (c, tilt, r) in enumerate((((.0325, -.108, .000), 0, .0225), ((.062, -.100, .070), .7, .0175), ((.092, -.070, .074), 1.2, .0145))): c = H.out(np.array([c], np.float32))[0]; M = frame(H.R@V(.45*tilt, -1, .55*tilt)); w = np.arange(44)*2*math.pi/44; tube("ring", c+np.stack([(r+.0008)*np.cos(w), (r+.0008)*np.sin(w), 0*w], 1)@M.T, .0017, brass, True); lathe("lens", [(0, -.0008), (r, -.0004), (r, .0004), (0, .0014)], glass("lens", "#dff6f0"), c, 36, M); hub = H.out(np.array([[.081, -.045, .052]], np.float32))[0]; tube("stalk", spline([hub, (hub+c)/2+H.R@V(.012, -.012, .010), c+M[:, 0]*(r if i == 0 else -r)*1.0], 10), .0014, brass)
    lathe("hub", [(0, -.004), (.011, -.004), (.013, 0), (.011, .006), (.004, .009), (0, .009)], brass, H.out(np.array([[.081, -.045, .052]], np.float32))[0], 28, frame(H.R@V(1, -.4, .1)))
    for s in (-1, 1): e = H.out(np.array([[s*.084, .004, -.044]], np.float32))[0]; tube("hook", [e+V(0, 0, .006), e+V(0, 0, -.016)], .0010, brass); [balls("core", (e+V(0, 0, -.020-.011*k))[None], .0062-.0008*k, m, 18) for k, m in enumerate((jade, brass, flat("shell", "#e3d6c1", .3)))]
    # Robes laid like strata: seven cloths, each cut lower than the last, so every edge shows the one beneath.
    strata = ("#e8dcc4", "#c98a4a", "#8c3f3a", "#5fa8a0", "#d8c49a", "#a3546a", "#532f47")
    def robe(p): return B.torso(p)-.016-drape(p, .014, 8, 1.16, .60)-.012*step(1.15, .8, p[:, 2])
    def fall(p, k): s = .475+.036*k+.010*np.sin(np.arctan2(p[:, 1], p[:, 0])*3+k); return np.where(k == 6, s-.30*step(-.06, .10, p[:, 1]), s)                      # each hem shows the one beneath, and the coat falls long behind
    def layer(p, k): x = np.abs(p[:, 0]-.012*(k % 2)); v = 1.455-.052*k-(x*1.75 if k else 0)*1.0; edge = x-(.022+.0205*k)*(1+.0*k)-.46*np.maximum(p[:, 2]-(1.385-.028*k), 0)*0; vee = np.maximum(p[:, 2]-1.54, (.018+.021*k)*step(1.10, 1.42, p[:, 2])+.004*k-x+.0); d = robe(p)-.0042*k-.0030*k*step(1.0, .7, p[:, 2]); return meet(np.maximum(d, -d-.012), np.maximum(np.maximum(.074-np.hypot(p[:, 0], p[:, 1]-.022), np.where(p[:, 1] > .03, p[:, 2]-1.54, vee)), fall(p, k)-p[:, 2]), .003)
    wear("shift", lambda p: np.maximum(B.trunk(p)-.003, np.maximum(p[:, 2]-1.385-.95*np.abs(p[:, 0])-2.2*np.maximum(np.abs(p[:, 0])-.045, 0), .86-p[:, 2])), cloth("shift", "#f1e8d6", 420, bump=.0003), None, .0036, (-.26, -.24, .85), (.26, .22, 1.56))      # a linen shift under them all
    for k, c in enumerate(strata[:-1]): wear("layer", lambda p, k=k: layer(p, k), cloth("l%d" % k, c, 420, sheen=.5, bump=.0004), None, .0032, (-.30, -.42, .42), (.30, .36, 1.56))
    def outer(p): return join(layer(p, 6), np.minimum(sleeve(B, p, -1, .070, .092, .135, .010, -.055), sleeve(B, p, 1, .070, .092, .135, .010, -.055)), .025)
    def mouth(p): return np.minimum.reduce([bone(p, B.arms[g][0]*.5+B.arms[g][1]*.5, B.arms[g][1]+unit(B.arms[g][1]-B.arms[g][0])*.06, .055, .150) for g in (-1, 1)])
    def pattern(P):                                                                                  # a section through the ground, woven in at the sleeves and hem
        c = tint(P, strata[6]); s = np.maximum(step(.13, .02, np.linalg.norm(P-B.arms[-1][1], axis=1)-.06), step(.13, .02, np.linalg.norm(P-B.arms[1][1], axis=1)-.06)); g = np.where(P[:, 0] < 0, -1, 1); u = np.where(g < 0, (P-B.arms[-1][1])@unit(B.arms[-1][1]-B.arms[-1][0]), (P-B.arms[1][1])@unit(B.arms[1][1]-B.arms[1][0]))+.007*np.sin(P[:, 0]*60)+.005*np.sin(P[:, 2]*90)
        for z, w, col in ((-.125, .004, "#c49a55"), (-.108, .008, "#a3546a"), (-.092, .003, "#e8dcc4"), (-.080, .007, "#5fa8a0"), (-.068, .003, "#c49a55")): c = where(c, col, (np.abs(u-z) < w)*(s > -1)*(np.minimum(np.linalg.norm(P-B.arms[-1][1], axis=1), np.linalg.norm(P-B.arms[1][1], axis=1)) < .23)*1.0)
        c = where(c, strata[6], step(.007, .004, layer(P, 6))*(P[:, 1] > -9)); return where(c, "#c98a4a", step(-.004, .004, -mouth(P)+.001)*1.0)      # the coat's own body is plain
    wear("outer", lambda p: cut(outer(p), mouth(p), .006), cloth("outer", None, 420, sheen=.5, bump=.0004), pattern, .0040); wear("under", lambda p: np.minimum(sleeve(B, p, -1, .046, .050, .043, .003), sleeve(B, p, 1, .046, .050, .043, .003)), cloth("under", "#e8dcc4", 420), None, .0034)
    # Trousers gathered into linen wraps, for ground that gets into everything, and digging boots.
    slacks = lambda p: trousers(B, p, .104, .090, .074, .60, .9, .010); wear("slacks", slacks, cloth("slacks", "#cdb68c", 260, bump=.0008), None, .0040, (-.36, -.32, .14), (.36, .32, .95)); calves(B); shod(B, leather("digboot", "#7a4a28", .5), leather("sole", "#2e2018", .7), .009, .175, .006, .005)
    for g in (-1, 1): k_, a_, _ = B.legs[g]; ax = unit(k_-a_); wear("wraps", lambda p, g=g: np.maximum(B.shin(p, g)-.010-.0045*np.abs(np.sin((p[:, 2]+.10*g*(p[:, 0]-a_[0])+.05*(p[:, 1]-a_[1]))*95)), np.maximum(.140-p[:, 2], p[:, 2]-.345)), cloth("wraps", "#e3d6bb", 300, bump=.0008), None, .0030, np.minimum(a_, k_)-V(.11, .11, 0), np.maximum(a_, k_)+V(.11, .13, 0)); [wear("bootpart", lambda p, g=g, z=z: fitted(B.shoe(p, g, .009, .175, .005), .004, .001, np.abs(p[:, 2]-z-.35*(p[:, 1]-a_[1]+.04))-.007, .002), leather("strap", "#4a2c18"), None, .0026, a_-V(.12, .2, .08), a_+V(.12, .12, .1)) for z in (.100, .140)]
    def belt(p): q = p.copy(); q[:, 2] = 1.050; d = robe(q)-.0275; return meet(np.maximum(d-.006, -d-.02), np.abs(p[:, 2]-1.065)-.040, .005)
    wear("belt", belt, leather("belt", "#5a3626"), None, .0032, (-.3, -.42, 1.0), (.3, .35, 1.13)); q = drop(belt, np.array([[x, -.6, 1.065] for x in (-.10, -.05, .0, .05, .10)]), (0, 1, 0), .008)
    for i, c in enumerate(q): cc = ("#c98a4a", "#5fa8a0", "#d8c49a", "#8c3f3a", "#5a6a8a")[i]; lathe("sample", [(0, -.036), (.0095, -.036), (.0095, .036), (0, .036)], stone("core%d" % i, cc, 60), c, 24); [ring_band("cap", c+V(0, 0, z), np.eye(3), .0095, .007, .0025, brass, 24) for z in (-.033, .033)]
    ink = lambda P, c, g: where(c, "#20243a", .75*step(.115, .150, np.linalg.norm(P-B.arms[g][1], axis=1))*(g < 0)) if g < 0 else c
    hands(B, S, {-1: (unit((.62, -.62, .42)), unit((.55, .25, .60)), dict(curl=(34, 36, 22), spread=1.0, thumb=(0, .15))), 1: (unit((-.72, -.62, .05)), unit((-.10, .10, 1.0)), dict(curl=(20, 26, 18), spread=1.2, thumb=(-.05, -.10)))}, .92, 1.04, None, ink)
    c = V(-.010, -.345, 1.245); M = frame((.25, -.1, 1)); lathe("relic", [(0, -.055), (.020, -.052), (.034, -.030), (.037, 0), (.032, .030), (.018, .052), (0, .056)], Mat("relic", "#143c3c", .12, coat=1).m, c, 7, M, False)                                                     # something older than they are, still warm
    for k in range(7): t = np.linspace(-1, 1, 14); aa = k*2*math.pi/7+t*.8; r = .0385*np.sqrt(np.clip(1-(t*.86)**2, 0, 1)); tube("vein", np.stack([r*np.cos(aa), r*np.sin(aa), t*.046], 1)@M.T+c, .0014, glow("vein", "#6ff0dc", 16))
    lamp(tuple(c+V(0, -.02, .10)), None, .9, .05, "#7af0e0", "POINT")

    def stacks():
        R = np.random.default_rng(8); tim = wood("timber", "#5a3a24"); bk = Mat("books", None, .75); bk.shade(bk.noise(30, 4), .7, 1.2); cols = [lin(c) for c in ("#7a4a63", "#5a6a6a", "#a3763f", "#8c3f3a", "#c9b68c", "#3f4a5c", "#6d5a36", "#4b7a74")]; C, Hs, K_, Q, G = [], [], [], [], []
        for s in (-1, 1):
            for bay in range(6):
                y0 = 2.6+bay*2.3; x0 = s*(2.35+.0*bay); boxes("upright", [(x0+s*.25, y0-1.12, 3)], [(.34, .06, 4.2)], tim)
                for sh in range(9):
                    z = -.7+sh*.72; boxes("shelf", [(x0+s*.25, y0, z)], [(.32, 1.1, .030)], tim); y = y0-1.0
                    if (bay+sh*2+(s > 0)) % 4 == 1:
                        for k in range(8): G.append((x0+s*.06, y0-.95+k*.27, z+.17))
                        continue
                    while y < y0+1.0:
                        w = R.uniform(.022, .060); hh = R.uniform(.20, .30); 
                        if R.random() > .06: C.append((x0+s*.16, y+w, z+.03+hh)); Hs.append((.17+R.uniform(-.02, .02), w*.94, hh)); K_.append(cols[R.integers(8)]*R.uniform(.6, 1.2))
                        y += 2*w
        boxes("bookrun", C, Hs, bk.m, np.array(K_)); g = np.array(G); [boxes("cores", g[i::3], (.17, .10, .10), stone("cs%d" % i, c, 14)) for i, c in enumerate(("#b08a5c", "#6d8f8a", "#8a5648"))]; balls("corelight", g+np.array([-.0, 0, 0])*0+np.where(g[:, :1] > 0, -1, 1)*np.array([[.18, 0, 0]]), .030, glow("cl", "#7fe0d0", 5), 10)
        h, w_ = 300, 300; v = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); sky = blend([(0, "#e8b070"), (.5, "#f6dca8"), (1, "#a9b8b0")], v); dune = v < .26+.10*fbm(1, w_, 4, 5)[0][None]; rock = v < (.30+.42*np.clip(np.abs(np.linspace(-1, 1, w_))-.35, 0, 1)**.5*(fbm(1, w_, 9, 6)[0]*1.4))[None]; sky = np.where(rock[..., None], lin("#b5683c")*(.6+.8*fbm(h, w_, 9, 7, 5, 5)[..., None]), sky); sky = np.where(dune[..., None], lin("#d99a58")*(.7+.6*fbm(h, w_, 5, 9, 5, 3)[..., None]), sky); card("sky", sky, (0, 26, 3.6), 11, 1.9)
        wall = stone("sandstone", "#b58a5e", 2); t = np.linspace(0, math.pi, 40); inn = np.concatenate([[(1.75, -1)], np.stack([1.75*np.cos(t), 3.0+1.9*np.sin(t)], 1), [(-1.75, -1)]]); out = np.concatenate([[(6, -1)], np.stack([6*np.cos(t), 3.0+5*np.sin(t)], 1), [(-6, -1)]]); n = len(inn); V_ = np.concatenate([np.stack([q_[:, 0], np.full(n, y_), q_[:, 1]], 1) for y_ in (16.6, 17.4) for q_ in (inn, out)]); put("arch", V_, [(i, i+1, n+i+1, n+i) for i in range(n-1)]+[(2*n+i, 2*n+i+1, i+1, i) for i in range(n-1)], wall, smooth=False); [tube("vault", np.stack([2.65*np.cos(t), np.full(40, 1.5+k*2.3), 4.7+1.7*np.sin(t)], 1), .14, tim) for k in range(7)]
        boxes("floor", [(0, 9, -.86)], [(3, 9, .06)], stone("flags", "#8a6a4a", 3)); boxes("runner", [(0, 9, -.79)], [(.75, 8, .012)], cloth("run", "#7a2f48", 60)); [(tube("cable", [(x_, y_, 6), (x_, y_, z_+.16)], .010, brass), lathe("shade", [(.03, .16), (.16, .02), (.17, 0), (.15, .0), (.02, .14)], brass, (x_, y_, z_), 30), balls("bulb", [(x_, y_, z_)], .065, glow("bulb", "#ffc46a", 30), 14), lamp((x_, y_, z_-.15), None, 45, .1, "#ffb860", "POINT")) for x_, y_, z_ in ((-1.05, 4.4, 2.5), (1.15, 6.4, 2.75), (-1.0, 8.8, 2.7), (1.0, 11.4, 2.8))]
        for s in (-1, 1): tube("ladder", [(1.75+s*.0, 6.2+s*.22, -.8), (2.0, 6.2+s*.22, 4.6)], .03, tim)
        [tube("rung", [(1.75+.25*k/12, 5.98, -.8+5.4*k/12), (1.75+.25*k/12, 6.42, -.8+5.4*k/12)], .018, tim) for k in range(1, 12)]; haze("#ffd8a0", (0, 12, 1.8), 8, 6, 1.0, .45); floor(stone("landing", "#a5835c", 4), 1.75, 1.2, brass); boxes("cellar", [(s*(2.1+.5*k), 1.6+.3*k, -.45+.3*k) for s in (-1, 1) for k in range(2)], (.34, .26, .26), tim); balls("dust", np.stack([R.uniform(-1.8, 1.8, 90), R.uniform(1, 9, 90), R.uniform(.6, 3.2, 90)], 1), R.uniform(.003, .007, 90), glow("dust", "#ffe0a8", 6), 6)
    lights = [((-1.8, -1.8, 2.6), 100, .8, "#ffe0b4"), ((1.6, 1.5, 2.5), 130, .7, "#ffc070"), ((2.0, -2.0, 1.2), 20, 1.5, "#ffdcc0"), ((-1.7, 1.4, 2.3), 80, .7, "#ffe0b0")]
    return stacks, lights, dict(amb=("#6a5440", .5))


# ---------------------------------------------------------------- Tidewright League: they ran the ship's water; the sea is a street
def tidewright():
    S = "#cf9d74"; s0, s1 = V(-.412, -.312, .005), V(-.418, -.286, 2.08); held = grip(-1, s0+(s1-s0)*.625, s1-s0, (.16, -1, .0), .0140, 1.10, 1.26); B = Body({-1: ((-.415, .045, 1.125), held[0]), 1: ((.385, .065, 1.165), (.300, -.134, 1.022))}, wide=1.12, deep=1.14, belly=1.02, hips=1.06, arm=1.24, slope=-.008, leg=1.16, foot=1.08, rise=.030, skirt=(.60, .215), legs={-1: ((-.170, -.070, .505), (-.235, -.040), (-.60, -1)), 1: ((.128, -.030, .505), (.160, .020), (.35, -1))})
    H = Head((0, -.050, 1.612), (-.16, -.02, .07), 1.15, wide=.99, long=1.07, jaw=1.08, chin=1.08, cheek=1.18, nose=.92, nose_w=1.32, bridge=.85, lips=1.1, eye=1.12, tilt=.10, lid=.28, smile=1.0, age=.4, brow=.95).build(S, "#3b2a1c", "#a8574a", stubble=.25, hairc="#17171a"); H.brows("#141316", 1.7); H.lashes(.7)
    hm = hair_mat("#121114", .25); R = seeds(H, lambda p: np.maximum(H.line(p, .004), .030+0*p[:, 0]-p[:, 2]), 460, 5); comb(H, "pulled", hm, R, lambda p, t: unitrows(np.stack([-p[:, 0], .070-p[:, 1], .150-p[:, 2]], 1)), .125, lambda t: .004+.006*t, n=18, per=60, spread=.0052, clump=.3, wob=.001, r=.00026)
    kc = H.out(np.array([[0, .070, .165]]))[0]; [strands("knot", _rope(kc+np.stack([.030*np.cos(a)*(1-.2*k), .024*np.sin(a), np.full(60, .012*k)+.006*np.sin(a*2)], 1), .017, 1200, 11+k), .00030, hm, .9) for k, a in enumerate((np.linspace(0, 6.5, 60), np.linspace(1, 7.4, 60)))]
    a = np.linspace(0, 1, 40); tails = np.stack([kc+V(math.cos(t0)*.03, .02+math.sin(t0)*.02, .02)+np.outer(a, V(math.cos(t0)*.14, .07, .055+.03*math.sin(t0*3)))+np.outer(a*a, V(.05, 0, -.13)) for t0 in np.random.default_rng(2).random(500)*6.28]); strands("spray", tails, .00030, hm, .4)                                                         # a wet topknot, thrown by the wind
    def chin(p): q = mirror(H.own(p)); x, y, z = q.T; return np.maximum(np.minimum(np.maximum(np.abs(z+.047)-.0055, np.abs(x-.018)-.016), np.maximum.reduce([z+.082, -z-.118, x-.020])), y+.02)
    comb(H, "goatee", hm, seeds(H, chin, 260, 6, H.skin), lambda p, t: np.stack([np.sign(p[:, 0])*(p[:, 2] > -.056)*1.3-p[:, 0]*12*(p[:, 2] < -.07), -.35+.3*t+0*p[:, 0], np.where(p[:, 2] > -.064, -.75+.5*t, -.8)], 1), .040, lambda t: .003+.005*t, n=10, per=55, spread=.0040, clump=.6, wob=.0012, r=.00028, tip=.4)
    for s in (-1, 1): e = H.out(np.array([[s*.093, .002, -.036]], np.float32))[0]; a = np.linspace(0, 6.283, 40, endpoint=False); tube("hoop", e+np.stack([0*a, .013*np.cos(a), -.010+.013*np.sin(a)], 1), .0019, metal("g", "#e0b050"), True)
    brass, orange, teal = metal("brass", "#cda04c"), None, None
    # A sealskin-smooth pressure vest, a float collar of fat orange cells, a slicker tied off the shoulder, rope everywhere.
    def vest(p): return np.maximum(np.maximum.reduce([B.trunk(p)-.010, .88-p[:, 2], .010-H.skin(H.loc(p))*H.size]), np.abs(p[:, 0])-.205+.10*np.maximum(0, p[:, 2]-1.40))
    def scales(P): z = P[:, 2]*30; x = np.abs(P[:, 0])*22; c = tint(P, "#12605f"); c = where(c, "#1f8d86", (np.sin(z*2+np.sin(x*2)*1.6) > .55)*1.0); c = where(c, "#eadfc8", (np.abs(np.abs(P[:, 0])-.128) < .0045)*1.0); return where(c, "#0c3438", (np.abs(P[:, 0]) < .007)*1.0)
    wear("vest", vest, Mat("neo", None, .38, coat=.25).m, scales, .0036); zip_ = drop(vest, np.array([[0, -.6, z] for z in np.arange(1.0, 1.40, .0085)]), (0, 1, 0), .001); boxes("zip", zip_, (.0055, .003, .0028), brass)
    cells = []                                                                                       # the float collar: seven cells, each cinched to the next
    for i in range(9): a = -2.35+i*.5875; cells.append((V(.150*math.sin(a), .006-.135*math.cos(a)-.012*(abs(a) < 1), 1.452-.062*math.cos(a)), a))
    def floats(p):
        d = np.full(len(p), 9., np.float32)
        for i, (c, a) in enumerate(cells): t = V(math.cos(a), math.sin(a), 0); d = join(d, path(p, [c-t*.044, c-t*.014, c+t*.014, c+t*.044], [.032, .052, .052, .032]), .006)
        return d-.0016*np.sin(np.arctan2(p[:, 0], -p[:, 1])*62)*step(.02, .0, d)
    wear("float", floats, Mat("rubber", "#e8743b", .42, coat=.35).m, None, .0036); 
    for i in range(8): (c, a), (e, b) = cells[i], cells[i+1]; m = (c+e)/2; t = unit(e-c); ring_band("cinch", m, frame(t), .0345, .012, .004, cloth("web", "#2a2f33", 200), 40)
    for s in (-1, 1): P = np.array([[s*x, -.7, z] for x, z in spline([(.082, 1.360), (.100, 1.27), (.105, 1.15), (.060, 1.075)], 12)]); q = drop(vest, P, (0, 1, 0), .003); boxes("web", q, (.013, .003, .0075), cloth("web2", "#262b30", 200)); lathe("ring", [(.013, -.002), (.018, -.002), (.018, .002), (.013, .002), (.013, -.002)], brass, q[14]+V(0, -.007, 0), 32, frame((0, -1, .1)))
    def tied(p): d = B.torso(p)-.030; z = p[:, 2]-(.985+.055*np.sin(np.arctan2(p[:, 1], p[:, 0])*2+.4)); return d-.020*np.exp(-(z/.05)**2)-.012*np.sin(z*95+3*np.sin(np.arctan2(p[:, 1], p[:, 0])*3))*np.exp(-(z/.09)**2)
    wear("slicker", lambda p: K.hollow(meet(tied(p)-drape(p, .012, 6, .98, .62), p[:, 2]-1.045-.030*np.sin(p[:, 0]*14), .02), p, .645+.045*np.sin(np.arctan2(p[:, 1], p[:, 0])*2+1.0), .010, .24), Mat("oil", "#e9d9a8", .32, coat=.5).m, None, .0044, (-.40, -.50, .56), (.40, .42, 1.12)); kn = drop(tied, np.array([[.050, -.7, 1.005]]), (0, 1, 0), 0)[0]; tail = lambda p, x, z: np.maximum(path((p-kn)*V(1, 2.8, 1), [(0, -.05, 0), (x*.5, -.075, z*.45), (x, -.060, z)], [.014, .030, .044])-.0045*np.sin((p[:, 0]-kn[0]-x*(p[:, 2]-kn[2])/z)*230), kn[2]+z+.35*np.abs(p[:, 0]-kn[0]-x)-p[:, 2]); wear("knot", lambda p: join(ball(p, kn+V(0, -.012, 0), (.034, .026, .027)), np.minimum(tail(p, .070, -.200), tail(p, -.050, -.165)), .010), Mat("oil2", "#e9d9a8", .32, coat=.5).m, None, .0040, kn-.26, kn+.18)
    # Wading trousers rolled to the calf, bare inked shins, and short orange sea boots.
    wade = lambda p: trousers(B, p, .120, .094, .092, .30, .98, .008); wear("wade", wade, Mat("neo2", None, .42, coat=.2).m, lambda P: where(tint(P, "#12484c"), "#eadfc8", np.maximum.reduce([(np.abs(P[:, 1]-B.legs[g][0][1]-.01) < .009)*(g*(P[:, 0]-B.legs[g][0][0]) > .03) for g in (-1, 1)])*1.0), .0042, (-.44, -.36, .28), (.42, .36, 1.0)); calves(B, {"wade", "rolled"})
    for g in (-1, 1):
        k_, a_, _ = B.legs[g]; ax = unit(a_-k_); e = k_+(a_-k_)*.30; wear("rolled", lambda p: np.hypot(np.linalg.norm((p-e)-((p-e)@ax)[:, None]*ax, axis=1)-.094, ((p-e)@ax)*.62)-.013-.0018*np.sin(((p-e)@ax)*330), Mat("neo3", "#eadfc8", .6).m, None, .0034, e-.15, e+.15)
        def marked(P, g=g, k_=k_, a_=a_): u = (P-a_)@unit(k_-a_); a = np.arctan2(P[:, 1]-a_[1], P[:, 0]-a_[0]); on = np.maximum.reduce([(np.abs(u-z-.010*np.sin(a*4)) < t)*1.0 for z, t in ((.165, .003), (.182, .006), (.200, .003))]); return where(tint(P, S), "#1d3a48", on*.8)
        grow("calf", lambda p, g=g: np.maximum(np.maximum(B.shin(p, g), p[:, 2]-.44), .14-p[:, 2]), np.minimum(a_, k_)-V(.10, .12, 0), np.maximum(a_, k_)+V(.10, .13, 0), .0030, skin_mat(.42), marked)
        wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .012, .235, .004), .004, .001, np.minimum(np.abs(p[:, 2]-.222)-.012, .118-B.step_in(p, g)[:, 1]), .003), Mat("bootcream", "#eadfc8", .4, coat=.3).m, None, .0028, a_-V(.18, .27, .12), a_+V(.18, .18, .15))
    shod(B, Mat("seaboot", "#d8602c", .36, coat=.5).m, Mat("bootsole", "#eadfc8", .5).m, .012, .235, .008, .004)
    rope = cloth("rope", "#cbb78c", 300, bump=.0014); field = lambda p: np.minimum(np.minimum(vest(p), floats(p)), tied(p))
    for k in range(4):                                                                               # a coil of line worn shoulder to hip
        t = np.linspace(0, 1, 60); O = np.stack([.190-.330*t+.020*k-.012*k*t, np.full(60, -.8), 1.445-.430*t+.012*k-(.040+.020*k)*np.sin(t*math.pi)], 1); q = drop(lambda p: np.minimum(field(p), B.upper(p, 1)-.02), O, (0, 1, 0), .010+.005*(k % 2))
        for s in range(3): tw = np.arange(60)*1.5+s*2.09; tube("line", q+np.stack([.004*np.cos(tw), .004*np.sin(tw), .004*np.cos(tw)], 1), .0068, rope)
    def inked(P, c, g):                                                                              # a tide table, tattooed round both arms
        el, wr = B.arms[g]; ax = unit(wr-el); u = (P-el)@ax; r = P-el-u[:, None]*ax; s = unit(np.cross(ax, (0, 1, 0))); a = np.arctan2(r@s, r@np.cross(ax, s)); w = .009*np.sin(a*4); on = np.zeros(len(P))
        for z, t in ((.075, .0045), (.095, .0020), (.115, .0060), (.140, .0020), (.158, .0040)): on = np.maximum(on, (np.abs(u-z-w) < t)*1.0)
        return where(c, "#1d3a48", on*.8)
    def arm_ink(P, g):
        c = inked(P, tint(P, S), g); sh, el = B.shoulder(g), B.arms[g][0]; ax = unit(el-sh); u = (P-sh)@ax; r = P-sh-u[:, None]*ax; s = unit(np.cross(ax, (0, 1, 0))); a = np.arctan2(r@s, r@np.cross(ax, s)); on = (np.abs(((u*28+.45*np.abs(np.sin(a*3))) % 1)-.5) < .13)*(u > .06)*(u < .21); return where(c, "#1d3a48", on*.75)
    for g in (-1, 1): grow("arm", lambda p, g=g: B.limb(p, g), np.minimum(np.minimum(B.shoulder(g), B.arms[g][0]), B.arms[g][1])-.10, np.maximum(np.maximum(B.shoulder(g), B.arms[g][0]), B.arms[g][1])+.10, .0032, skin_mat(.42), lambda P, g=g: arm_ink(P, g)); wear("shoulder", lambda p, g=g: np.maximum(join(B.upper(p, g), B.torso(p)-.002, .03)+.0022*step(.195, .225, g*p[:, 0]), .150-g*p[:, 0]), skin_mat(.42), lambda P, g=g: arm_ink(P, g), .0036, (min(.14*g, .34*g), -.2, 1.2), (max(.14*g, .34*g), .2, 1.52))
    hands(B, S, {-1: held[1:], 1: (unit((-.36, -.50, -.62)), (-.42, .72, -.25), dict(curl=(9, 11, 8), spread=.9))}, 1.26, 1.10, None, inked, .0022)
    tube("hook", np.linspace(s0, s1, 40), .0140, wood("ash", "#b98f5e")); [ring_band("grip", s0+(s1-s0)*z, frame(s1-s0), .0142, .012, .004, rope, 30) for z in np.arange(.575, .675, .0066)]; a = np.linspace(-.3, 3.4, 26); tube("iron", np.stack([-.418+.045-.045*np.cos(a), np.full(26, -.288), 1.945+.05*np.sin(a)+.0*a], 1), .0075*np.linspace(1.2, .5, 26), brass); lathe("ferrule", [(.0145, -.05), (.018, -.045), (.018, .04), (.010, .07), (.001, .15)], brass, (-.4176, -.2878, 1.935), 24); lathe("float", [(.012, -.05), (.034, -.03), (.040, 0), (.034, .03), (.012, .05)], glass("gl", "#8fe0d8"), (-.316, -.285, 1.865), 30); balls("glowfloat", [(-.316, -.285, 1.865)], .016, glow("fl", "#ffb060", 12), 14); tube("fline", spline([(-.418, -.288, 1.95), (-.366, -.288, 1.945), (-.316, -.285, 1.915)], 8), .0022, rope)

    def dock():
        h, w_ = 460, 920; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); x = np.linspace(-1, 1, w_)[None]*np.ones((h, 1)); sky = blend([(0, "#ffcf8a"), (.12, "#ff9a5e"), (.32, "#e0688a"), (.60, "#5f5aa0"), (1, "#20305e")], y); sx, sy = -.30, .115; r = np.hypot((x-sx)*2, y-sy); sky = sky+lin("#ffd890")*(np.exp(-r*5)*1.3)[..., None]+lin("#fff4d0")*(step(.062, .054, r)*7)[..., None]; cl = np.clip(fbm(h, w_, 6, 14, 6, 3.4)*2.8-1.30, 0, 1)*np.clip(y*4-.2, 0, 1); lit = blend([(0, "#ffb870"), (.5, "#f0708a"), (1, "#7a6aa8")], y); sky = sky*(1-cl[..., None]*.85)+lit*(cl*.85)[..., None]; mo = np.hypot((x-.52)*2, y-.72); mlit = np.clip(.9-(x-.52)*5-.3*(y-.72)*6, .1, 1.2); sky = np.where((mo < .12)[..., None], lin("#c8d8e0")*(mlit*.7)[..., None]+sky*.25, sky); card("sky", sky, (0, 90, 17.4), 150, 1.35)
        sea = Mat("sea", "#0e5a62", .07, coat=.6); sea.bump(sea.noise(.9, 6, (1, 2.6, 1)), .16, .9); sea.bump(sea.noise(7, 5, (1, 2.4, 1)), .03, .8); put("sea", [(-90, 1, -1.0), (90, 1, -1.0), (90, 90, -1.0), (-90, 90, -1.0)], [(0, 1, 2, 3)], sea.m); plank = wood("plank", "#7a5c40"); boxes("dock", [(1.9, 2.2+i*.30, -.45) for i in range(26)], (1.9, .135, .035), plank, yaw=.06); [tube("pile", [(x_, y_, -2), (x_+.03, y_, z_)], .10, plank) for x_, y_, z_ in ((.1, 3, .35), (.0, 5.2, .5), (.2, 7.6, .3), (3.7, 4, .6))]; R = np.random.default_rng(6); win = glow("win", "#ffc56a", 10); tin = [Mat("tin%d" % i, c, .55).m for i, c in enumerate(("#1f7a78", "#d8693a", "#eadfc8", "#b8493a", "#3f8f9a"))]
        for i in range(24):                                                                          # a harbor street of raft houses on stilts
            s = 1 if i % 3 else -1; x_ = s*R.uniform(3.2, 11) if s > 0 else -R.uniform(4.6, 12); y_ = R.uniform(9, 27); w, d, hh = R.uniform(.7, 1.3), R.uniform(.7, 1.1), R.uniform(.7, 1.9); z0 = R.uniform(-.1, .5); m = tin[i % 5]; yaw = R.uniform(-.25, .25); boxes("house", [(x_, y_, z0+hh)], [(w, d, hh)], m, yaw=yaw); [tube("stilt", [(x_+a*w*.8, y_+b*d*.8, -2), (x_+a*w*.8, y_+b*d*.8, z0)], .07, plank) for a in (-1, 1) for b in (-1, 1)]; boxes("deck", [(x_, y_-.2, z0-.05)], [(w+.35, d+.5, .05)], plank, yaw=yaw)
            t = np.linspace(-1, 1, 12); P = np.concatenate([np.stack([x_+t*(w+.22), np.full(12, y_+b*(d+.25)), z0+2*hh+.42*(1-t*t)+.02], 1) for b in (-1, 1)]); put("roof", P, [(k, k+1, 13+k, 12+k) for k in range(11)], tin[(i+2) % 5]).modifiers.new("t", "SOLIDIFY").thickness = .07
            for k in range(int(hh/.55)+1): [boxes("window", [(x_+a*w*.45, y_-d-.03, z0+.55+k*1.05)], [(.15, .03, .20)], win, yaw=0) for a in (-1, 1) if R.random() < .75]
        for x_, y_, H_, col in ((-2.7, 12, 5.2, "#e8743b"), (-5.8, 19, 6.4, "#eadfc8"), (1.3, 24, 5.6, "#1f8d86"), (-1.0, 34, 6.0, "#e0a03c")):                     # boats going home
            u, v = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 16)); w = H_*.42*(1-v*.86)*u; sail = np.stack([x_+w, y_-.50*np.sin(u*math.pi)*(1-v*.6), .1+v*H_*.92], -1).reshape(-1, 3); put("sail", sail, [(r_*16+c_, r_*16+c_+1, (r_+1)*16+c_+1, (r_+1)*16+c_) for r_ in range(15) for c_ in range(15)], cloth("sailcloth", col, 30, sheen=.2)).modifiers.new("t", "SOLIDIFY").thickness = .02; tube("mast", [(x_, y_, -.9), (x_, y_, H_+.2)], .05, plank); grow("hull", lambda p, x_=x_, y_=y_, H_=H_: np.maximum(ball(p, (x_+H_*.12, y_, -.45), (H_*.36, .62, .62)), p[:, 2]+.32), (x_-H_*.3, y_-.8, -1.2), (x_+H_*.6, y_+.8, -.2), .07, tin[2]); balls("nav", [(x_, y_, H_+.25)], .06, win, 8)
        lamp((-6, 3, 3.5), (-2, 14, 2.5), 900, 1.5, "#ffb070"); lamp((3, 4, 4), (1, 20, 2), 700, 1.5, "#ff9a78"); t = np.linspace(0, 1, 40); [ (tube("string", np.stack([xa+(xb-xa)*t, np.full(40, y_), z_-.7*np.sin(t*math.pi)], 1), .010, plank), balls("bulbs", np.stack([xa+(xb-xa)*t[2::4], np.full(10, y_), z_-.09-.7*np.sin(t[2::4]*math.pi)], 1), .055, glow("bulb", "#ffc870", 16), 10)) for xa, xb, y_, z_ in ((.1, 4.4, 5.6, 2.9), (1.8, 7.0, 8.4, 3.6), (-5, -1.4, 8.8, 2.8))]; ridge("isle", 60, 120, -1.5, 7, 5, stone("isle", "#5a4a6a", 1), 6, 10, 240, 20, 1.6); haze("#ff9a78", (0, 40, 1.0), 90, 7, .8, .5); boxes("stage", [(0, -1.45+i*.205, -.035) for i in range(17)], [(1.75+.10*math.sin(i*2.3), .097, .035) for i in range(17)], plank); boxes("beam", [(s*1.2, .2, -.16) for s in (-1, 1)], (.09, 1.8, .09), plank); [lathe("pilecap", [(.0, -1.6), (.13, -1.6), (.12, .34), (.10, .38), (0, .39)], plank, (s*1.72, y_, 0), 20) for s in (-1, 1) for y_ in (.0, 1.75)]; boxes("nails", [(s*1.2+d_, -1.45+i*.205, .001) for i in range(17) for s in (-1, 1) for d_ in (-.03, .03)], (.006, .006, .0015), metal("nail", "#4a4744", .6))
    lights = [((-1.9, -1.6, 2.2), 80, .8, "#ffcf9a"), ((1.8, 1.3, 2.0), 110, .7, "#c08ae8"), ((2.1, -1.9, 1.2), 24, 1.5, "#8fb8d8"), ((-1.9, 1.2, 1.8), 170, .7, "#ff9a50")]
    return dock, lights, dict(amb=("#6a6a8a", .55))


def unitrows(a): return a/np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-6)


# ---------------------------------------------------------------- The Quorum: nine people who think together, one of them speaking
def quorum():
    S = "#e2b79c"; B = Body({-1: ((-.265, -.030, 1.120), (-.075, -.225, 1.180)), 1: ((.265, -.030, 1.120), (.075, -.225, 1.180))}, wide=.90, deep=.86, bust=.45, hips=.92, arm=.84, slope=.016, leg=.86, foot=.92, rise=.034, skirt=(.04, .30), legs={-1: ((-.070, -.075, .502), (-.060, -.090), (-.14, -1)), 1: ((.082, -.010, .505), (.092, .040), (.32, -1))})
    H = Head((0, -.035, 1.660), (.0, .03, 0), 1.10, wide=.89, long=1.10, skull=1.06, jaw=.84, chin=.82, cheek=.95, nose=.85, nose_w=.88, lips=1.0, eye=1.16, lid=.42, brow=.5, smile=.4, ears=.85)
    teal = lin("#7fd0c0"); lines = [[(.020, -.084, .062), (.030, -.066, .098), (.052, -.010, .118), (.050, .060, .100)], [(.052, -.062, .020), (.070, -.030, .036), (.078, .010, .066), (.066, .060, .070)], [(.056, -.058, .004), (.072, -.036, -.016), (.066, -.016, -.044), (.052, .010, -.080), (.044, .020, -.13)]]
    H.build(S, "#6fb8c8", "#b06a72"); H.brows("#cfc7b8", .7); H.lashes(1.3); hm = hair_mat("#d9d2c4", .3); gl, pearl, white = glow("thread", "#7ff0dc", 9), Mat("pearl", "#d8d2ec", .18, .35, coat=1).m, None
    comb(H, "down", hm, seeds(H, lambda p: H.line(p, .006), 420, 8), lambda p, t: np.stack([p[:, 0]*5*(1-t), .9+0*p[:, 0], np.where(p[:, 1] < .0, .55, -.15)-1.1*np.maximum(p[:, 1]-.03, 0)/.06], 1), .085, lambda t: .002+.007*math.sin(t*2.7), n=16, per=90, spread=.006, clump=.05, r=.00020, tip=.6)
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


def main():
    a = sys.argv[sys.argv.index("--")+1:]; look, only = "--look" in a, "place" if "--place" in a else True
    for id in [x for x in a if x in F]:
        bpy.ops.wm.read_factory_settings(use_empty=True); K.FINE = 1.8 if look else 1.0; K.SKINS.clear(); place, lights, o = globals()[id](); bpy.context.view_layer.update(); person = [x for x in bpy.data.objects if x.type != "LIGHT"]; "--close" in a or place(); rest = [x for x in bpy.data.objects if x not in person and x.type != "LIGHT"]
        for at, w, s, c in lights: lamp(at, (0, 0, 1.25), w*1.5, s*1.5, c)
        lamp((-1.1, -3.6, 1.0), (0, 0, .45), 55, 1.8, lights[0][3]); lamp((1.5, 1.7, .9), (0, 0, .5), 60, .9, lights[1][3])                                                     # light that reaches the boots
        out = os.path.join(os.environ.get("EXO_LOOK", "/tmp"), id); fit = clashes(person, K.SKINS); [print("CLIP", id, *x) for x in fit]
        if "--fit" in a: json.dump(dict(clips=fit), open(out+"-fit.json", "w")); continue
        if "--close" in a:                                                                              # one spot from the front, 0.4 m high: a hand, a collar, a boot
            at = [float(x) for x in a[a.index("--close")+1].split(",")]; shoot(person, rest, out+"-close", size=(560, 560), samples=20, plates=False, look=at, eye=(at[0]+.25, at[1]-2.2, at[2]+.12), high=.42, blur=16, amb=o["amb"]); continue
        if only == "place": [bpy.data.objects.remove(x) for x in person]; person = []                  # the live figure casts its own shadow
        shoot(person, rest, out, size=(960, 540) if look else (1600, 900), samples=24 if look else 40, plates=not look and only, **o); h = K.HEADS[0]; sc = bpy.context.scene; c, t = (world_to_camera_view(sc, sc.camera, Vector([float(x) for x in h.at+V(0, 0, z*h.size)])) for z in (.03, .16)); json.dump(dict(clips=fit, head=[round(c.x, 4), round(1-c.y, 4), round(t.y-c.y, 4)]), open(out+"-fit.json", "w")); print("DONE", id, len(person), "pieces", len(rest), "in the place")


if __name__ == "__main__": main()
