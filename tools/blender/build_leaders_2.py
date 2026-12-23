"""The seven leaders, second set (openspec change factions): the same seven people, taken again as grown adults.

Owner, 2026-12-22, of a reference council screen: "did you look at these leaders? make another batch so I can compare the two
sets". Set 1 is build_leaders.py and stays as it is. Set 2 keeps a face's true proportions, plain dark clothes with one made
thing near the face, and one strong light in a dark place. It owns docs/mockups/people/2/. Sculptors are shared with set 1.

Run: as build_leaders.py, with `--set 2` on rig_leaders.py for the live figures.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leader_kit as K
import build_leaders as ONE
from leader_kit import *
from scene_kit import *
from build_leaders import *

IN_HAND = {"charter": {1: ("token",)}, "understory": {}, "halden": {}, "watch": {}, "archive": {1: ("relic", "vein")}, "tidewright": {}, "quorum": {}}
REAL = dict(real=1, eye=.94, eye_gap=.96, mouth=.92, brow=.8, full=.72, brow_w=.8, brow_a=.28, ears=.92)        # what every face of this set starts from
DOWN = lambda g, out=0.0, fwd=0.0: ((g*(.246+out), .046, 1.118), (g*(.262+out), -.040-fwd, .862))


def easy(g, fwd=0.0, curl=(20, 27, 16)): return (unit((g*.03, -.20-fwd, -1)), (-g*.93, .28, 0), dict(curl=curl, spread=.30, thumb=(.12, .06), each=(-6, 0, 4, 9)))


def face(at, turn, size, skin, iris, **k):
    b = {x: k.pop(x) for x in ("lip", "stubble", "hairc", "under", "freckles", "extra") if x in k}; h = Head(at, turn, size, **{**REAL, **k}); u = b.get("under"); b["under"] = (lambda p: u(h, p)) if u else None; return h.build(skin, iris, **b)


def back(at, low=0.0):
    """Hair drawn back over the head toward one point."""
    return lambda p, t: unitrows(V(*at)-p)+V(0, 0, low)*t


def stand(H, mat, r, z0, z1, flare, t, open_=0.0, back=.0, name="neckring", soft=.004):
    """A standing collar that follows the neck itself, open in front by an angle. `r` less .061 is the air between them."""
    def f(p): u = np.clip((p[:, 2]-z0)/(z1-z0), 0, 1.3); a = np.arctan2(p[:, 0], -(p[:, 1]-.012)); d = H.throat(mirror(H.own(H.loc(p))))*H.size-(r-.061+flare*u**1.5); top = z1+back*step(.3, 2.2, np.abs(a)); return np.maximum(meet(shell(d, t), np.maximum.reduce([z0-p[:, 2], p[:, 2]-top, (open_*(.4+.6*u)-np.abs(a))*r]), soft), clear(H, p, .006))
    wear(name, f, mat, None, .0030, (-.24, -.24, z0-.02), (.24, .24, z1+back+.03)); return f


def sleeves(B, p, r=(.066, .056, .045), fold=.006, past=-.012): a = B.arm; return np.minimum(*(sleeve(B, p, g, *(x*a for x in r), fold, past) for g in (-1, 1)))


def over(d, B, p, *a): return join(d, trousers(B, p, *a)-.015, .035)                # a skirt that rests on the knees under it


def backdrop(cols, seed, strength=1.0, spot=(.5, .55, .5), wide=44, at=(0, 24, 5)):
    """A wall of painted color: two tones worked over each other in broad strokes, lightest behind the head."""
    h, w = 360, 640; y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None]; a = fbm(h, w, 5, seed, 6)[..., None]; b = fbm(h, w, 26, seed+3, 5, .35)[..., None]; g = np.exp(-(((x-spot[0])/spot[2])**2+((y-spot[1])/spot[2])**2))[..., None]; k = np.clip(a*.9+b*.5-.25+.35*g, 0, 1); card("sky", (lin(cols[0])*(1-k)+lin(cols[1])*k)*(.35+.95*g), at, wide, strength)


# ---------------------------------------------------------------- Ilse Varga-Okoro, Speaker
def charter():
    S = "#7d5038"; B = Body({-1: DOWN(-1, .034, .02), 1: ((.262, .030, 1.120), (.160, -.215, 1.060))}, wide=.92, deep=.98, belly=.45, bust=.85, hips=1.05, arm=.94, leg=1.0, slope=.012, rise=.022, skirt=(.15, .235))
    grown = lambda h, p: h.line(p, .013); H = face((0, -.040, 1.612), (-.16, .02, .02), 1.03, S, "#3a2115", wide=.95, long=1.06, jaw=.88, chin=.94, ears=.84, brow_w=.6, nose=.95, nose_w=1.18, bridge=1.0, lips=1.22, lid=.55, age=.95, smile=.12, cheek=.98, lip="#7a3b36", hairc="#57524d", under=grown); H.brows("#5a534d", .6); H.lashes(1.0)
    dark, gray, pale = hair_mat("#3d3835", .4), hair_mat("#8d8780", .4), hair_mat("#b8b2aa", .4); R = seeds(H, lambda p: H.line(p, .001), 900, 2); n = np.random.default_rng(3).random(len(R)); front = R[:, 1] < -.02
    for m, w in ((pale, front & (n < .55)), (gray, (front & (n >= .55)) | (~front & (n < .5))), (dark, ~front & (n >= .5))): comb(H, "hair", m, R[w], back((0, .125, -.010)), np.linalg.norm(R[w]-V(0, .118, -.010), axis=1)*1.10+.01, lambda t: .0045+.006*math.sin(t*2.9), n=20, seed=2)
    kc = H.out(np.array([[0, .122, -.006]]))[0]; a = np.linspace(0, 11.4, 110); u = np.linspace(0, 1, 110); strands("knot", _rope(kc+np.stack([.030*(1-.55*u)*np.cos(a), .004+.024*u, .030*(1-.55*u)*np.sin(a)], 1), .0135, 1400, 5), .0003, gray)
    # One coat to the floor, closed on the left, the count running down its edge.
    lit, amber, ink, cream = glow("tally", "#8fc9f0", 4), glow("no", "#ffb861", 4), weave("ink", None, .72, .02), weave("cream", "#cfc6b2", .7, .02)
    body = lambda p: over(B.torso(p)-.022-drape(p, .012, 6, 1.02, .2)-.010*step(1.1, .75, p[:, 2]), B, p, .100, .074, .060, .95); coat = lambda p: join(body(p), sleeves(B, p, (.070, .061, .052), .007, -.028), .03); edge = lambda z: .030+.095*step(1.02, 1.42, z)
    gown = lambda p: np.minimum(K.hollow(coat(p), p, .13, .011, .5), 9); wear("gown", lambda p: np.maximum.reduce([gown(p), p[:, 2]-1.450-.035*step(-.02, .05, p[:, 1]), np.minimum(.074-np.hypot(p[:, 0], p[:, 1]-.022), p[:, 2]-1.38)]), ink, lambda P: where(tint(P, "#22344b"), "#131f30", (np.abs(P[:, 2]-1.06) < .0016)*(P[:, 0] < 0)*1.0))
    flap = lambda p: meet(np.maximum(coat(p)-.0075, -coat(p)-.004), np.maximum.reduce([p[:, 0]-edge(p[:, 2]), -.21-p[:, 0]+.0*p[:, 2], p[:, 1]-.0+.0*p[:, 0], .15-p[:, 2], p[:, 2]-1.50, .122-np.hypot(p[:, 0], p[:, 1]-.022)]), .006); wear("lapel", flap, ink, lambda P: where(tint(P, "#263a53"), "#7c8a94", (np.abs(P[:, 0]-edge(P[:, 2])+.006) < .0016)*1.0), .0036, (-.24, -.42, .14), (.20, .06, 1.48))
    z = np.linspace(.62, 1.385, 34); q = drop(flap, np.stack([edge(z)-.017, 0*z-.7, z], 1), (0, 1, 0), .0004); w = np.arange(34) % 6 == 4; [boxes("mark", q[k], (.0052, .0010, .0016), m) for m, k in ((lit, ~w), (amber, w))]
    stand(H, cream, .073, 1.405, 1.487, .004, .0042, .10, .012); stand(H, weave("ink2", "#1b2a3e", .72, .02), .092, 1.400, 1.478, .024, .0062, .40, .028, "collar", .006)
    slacks = lambda p: trousers(B, p, .100, .074, .060, .95); wear("slacks", slacks, weave("slacks", "#171d26", .8, 0)); calves(B); shod(B, leather("shoes", "#15171b", .35), leather("sole", "#0e0d0d"), .006, .12)
    d = unit((-.80, -.50, .10)); pn = V(-.05, -.15, 1.0); hands(B, S, {-1: easy(-1), 1: (d, pn, dict(curl=(16, 24, 18), spread=.5, thumb=(-.05, -.15), stub=.03))}, .98, .98)
    pn = unit(pn-d*(d@pn)); M = np.stack([np.cross(d, pn), d, pn], 1); c = B.arms[1][1]+d*.108+pn*.027; box("token", c, (.036, .056, .0032), flat("slate", "#0b1016", .12, coat=1), .0025, M); [box("token", c+M@V(-.022+.0088*i, -.040+.034*h, .0036), (.0030, .034*h, .0005), amber if i == 4 else lit, 0, M) for i, h in enumerate((.6, .95, .75, 1, .4, .85))]
    def hall():
        backdrop(("#10161c", "#4b5a62"), 3, 1.0, (.50, .60, .42)); stone_, brass = stone("pier", "#59605f", 1.2), glow("vote", "#f2b56a", 2.4)
        for x in (-5.2, -2.9, 2.9, 5.2): box("pier", (x, 8, 2), (.55, .5, 5), stone_, .05)
        R = np.random.default_rng(4); P = np.array([(x, 7.45, z) for x in (-5.2, -2.9, 2.9, 5.2) for z in np.arange(.4, 4, .26)]); on = R.random(len(P)); boxes("cell", P[on < .55], (.30, .02, .035), brass); boxes("cell", P[(on >= .55) & (on < .8)], (.30, .02, .035), glow("nay", "#6fa8cc", 1.6)); floor(stone("flag", "#3c4142", 3), 2.2, 1.2)
        put("ground", [(-14, -2, -.4), (14, -2, -.4), (14, 24, -.4), (-14, 24, -.4)], [(0, 1, 2, 3)], stone("g", "#3a4449", 1)); t = np.linspace(-1.1, 1.1, 60)
        for i in range(4): R_ = 11+i*1.3; tube("tier", np.stack([R_*np.sin(t), 2+R_*np.cos(t), np.full(60, .05+.42*i)], 1), .13, stone("tier", "#4d585c", 1.5)); tube("tierlight", np.stack([(R_-.14)*np.sin(t), 2+(R_-.14)*np.cos(t), np.full(60, .16+.42*i)], 1), .012, brass)       # benches for everyone, one behind the other
        haze("#7d93a0", (0, 9.5, .9), 26, 4.5, .55, .5)
    return hall, [((-1.9, -2.2, 2.7), 105, .7, "#ffe2bd"), ((1.7, 1.3, 2.4), 95, .6, "#86b4dc"), ((2.2, -2.0, 1.4), 8, 1.6, "#90a8c0"), ((-2.0, 1.2, 2.1), 30, .7, "#ffcf98")], dict(amb=("#4a5563", .28))


_rope = ONE._rope


# ---------------------------------------------------------------- Wren Achterberg, First Listener
def understory():
    S = "#c99a7e"; B = Body({-1: DOWN(-1, .020, .02), 1: DOWN(1, .010, .05)}, wide=.88, deep=.90, bust=.45, hips=.98, arm=.88, slope=.016, leg=.92, foot=.93, rise=.022, skirt=(.60, .19))
    H = face((.006, -.050, 1.600), (.26, .03, -.09), 1.00, S, "#5d6b45", wide=.93, long=1.06, jaw=.86, chin=.90, brow_w=.6, nose=1.02, nose_w=.92, bridge=1.05, lips=.88, lid=.40, age=.55, smile=.05, cheek=1.0, brow=.7, freckles=.35, lip="#a0604f", hairc="#6b4a32", under=lambda h, p: h.line(p, .0)); H.brows("#5b3f2b", .6); H.lashes(1.0)
    a_, b_ = hair_mat("#5f4330", .4), hair_mat("#8a6a4c", .4); R = seeds(H, lambda p: H.line(p, -.004), 900, 4); n = np.random.default_rng(5).random(len(R)); part = lambda p, t: unitrows(V(0, .118, -.055)-p)+np.stack([np.where(p[:, 0] > .018, 1., -1.)*.55*max(0, 1-t*2.4), 0*p[:, 0], 0*p[:, 0]], 1)
    for m, w in ((b_, n < .38), (a_, n >= .38)): comb(H, "hair", m, R[w], part, np.linalg.norm(R[w]-V(0, .118, -.055), axis=1)*1.16+.012, lambda t: .006+.011*math.sin(t*2.7), n=22, seed=6)
    kc = H.out(np.array([[0, .122, -.060]]))[0]; t = np.linspace(0, 1, 30); g = np.random.default_rng(7); P = np.stack([kc+np.stack([(x*.022+x*.02*t+.006*np.sin(t*6+k)), .014*np.sin(t*3.0)+y*.012, -.25*t*(.8+.35*g.random())], 1) for k, (x, y) in enumerate(g.uniform(-1, 1, (46, 2)))]); swathes("hair", P[:, ::3], np.broadcast_to(V(0, 1, .1), P[:, ::3].shape), .0075, .0040, a_, 5, 3); ring_band("band", kc+V(0, .002, -.008), frame((0, .1, 1)), .020, .014, .004, leather("tie", "#2b2a20"), 40)
    # A grown listening shell behind the ear, one stem to the temple. All else is a working coat.
    bone_, sap = Mat("bone", "#cdc3a4", .5, sss=.1, coat=.2).m, glow("sap", "#a9e08a", 4); e = V(-.0800, .024, .002); M = frame(H.R@V(-.86, .34, .12)); lathe("cap", [(0, -.010), (.019, -.008), (.026, -.001), (.0245, .005), (.017, .0095), (.0165, .0075), (.009, .0060), (.004, .010), (0, .0105)], bone_, H.out(e[None]*V(H.k["wide"], 1, 1)+V(-.0085, .016, .012))[0], 40, M); q = spline([(-.079, .026, .030), (-.080, .000, .040), (-.0755, -.030, .034), (-.066, -.056, .020)], 14).astype(np.float32)*V(H.k["wide"], 1, 1)
    for _ in range(20): q = q-normal(H.skin, q)*(H.skin(q)-.0022)[:, None]
    tube("line", H.out(q), np.linspace(.0036, .0020, len(q)), bone_); balls("node", H.out(q[-1:]), .0036, sap, 14)
    shirt = undersuit(B, H, weave("wool", "#4d5a3c", .9, 0), None, (.056, .048, .040), .010, .90); stand(H, weave("roll", "#566444", .9, 0), .074, 1.400, 1.476, .010, .0095, 0, .018, "neckring", .010)
    body = lambda p: join(np.maximum(B.trunk(p)-.024-.012*step(1.0, .80, p[:, 2])-drape(p, .006, 5, 1.0, .75), 0-9), sleeves(B, p, (.069, .060, .050), .008, -.006), .03); gap = lambda p: np.minimum((.036+.06*step(1.18, 1.44, p[:, 2])+.05*step(.98, .74, p[:, 2]))-np.abs(p[:, 0]-.006), .01-p[:, 1])
    coat = lambda p: np.maximum.reduce([body(p), gap(p), -shirt(p)+.0015, .765-p[:, 2]-.015*np.cos(p[:, 0]*9), .088-np.hypot(p[:, 0], p[:, 1]-.022), clear(H, p)]); worn = lambda P: where(where(tint(P, "#3a3a2a"), "#23241a", (np.abs(np.abs(P[:, 0])-.155) < .0018)*(P[:, 2] > 1.0)*1.0), "#5a5238", .45*np.clip(np.sin(P[:, 0]*31)*np.sin(P[:, 2]*23+1)*np.sin(P[:, 1]*27), 0, 1)); wear("outer", coat, leather("waxed", None, .62), worn)
    for sg in (-1, 1):
        for z0, z1 in ((.835, .955), (1.215, 1.300)): x0 = .115 if z0 < 1 else .105; wear("pocket", lambda p: fitted(body(p), .0085, .003, np.maximum.reduce([np.abs(p[:, 0]*sg-x0)-(.048 if z0 < 1 else .036), z0-p[:, 2], p[:, 2]-z1, p[:, 1]]), .005), leather("waxed2", "#403f2d", .62), None, .0034, (-.24, -.34, z0-.02), (.24, .05, z1+.02))
    trews = lambda p: trousers(B, p, .094, .068, .056, .82, .98); wear("trews", trews, weave("drill", "#2a2b22", .85, 0), None, .0042, (-.36, -.32, .05), (.36, .32, 1.02)); calves(B); shod(B, leather("boots", "#3a2a1d", .5), leather("sole", "#17130f"), .009, .24)
    hands(B, S, {-1: easy(-1, .05), 1: easy(1, .1, (28, 34, 20))}, .95, .95, paint=lambda P, c, g: where(c, "#8a6650", .25*np.clip(np.sin(P[:, 0]*210)*np.sin(P[:, 2]*170), 0, 1)))
    def grove():
        backdrop(("#0e1612", "#56684a"), 11, 1.0, (.56, .62, .40)); bk = Mat("trunk", "#33302a", .9); bk.shade(bk.noise(3, 8, (3, 3, .5)), .45, 1.5); bk.bump(bk.noise(5, 9, (4, 4, .5)), .12, .9); R = np.random.default_rng(6)
        for i, (x, y, r) in enumerate(((-2.7, 6, .34), (2.9, 7, .42), (-5, 10, .6), (4.9, 11, .55), (-1.5, 15, .4), (1.4, 17, .42), (7.5, 13, .7), (-7.5, 14, .7))): t = np.linspace(0, 1, 40); tube("trunk", np.stack([x+.5*np.sin(t*4+i)*t, y+0*t, -1+t*13], 1), r*(1+1.8*np.exp(-t*12)-.3*t), bk.m, False, 10)
        fr = Mat("frond", "#7a3340", .55, sss=.1); fr.shade(fr.noise(5, 6), .5, 1.4)
        for i in range(40): s = 1 if i % 2 else -1; leaf("frond", (s*R.uniform(1.4, 5), R.uniform(2.6, 7), R.uniform(-.3, .2)), unit((-s*R.uniform(-.9, .3), -R.uniform(.1, .6), R.uniform(.5, 1.2))), (0, -.6, 1), R.uniform(.6, 1.3), R.uniform(.07, .15), fr.m, .8, 0, 24, .008)
        haze("#93a67a", (0, 9, 1.0), 26, 4.5, .7, .55); m = Mat("moss", "#3b4226", .95, sheen=.5); m.shade(m.noise(5, 9), .35, 1.7); m.bump(m.noise(40, 8), .03, .9); floor(m.m, 2.4, 1.0); ridge("ground", 2.4, 34, -.6, .7, 6, m.m, 7, 16, 200, 60)
    return grove, [((-1.7, -2.1, 2.9), 92, .8, "#fff0cc"), ((1.6, 1.4, 2.4), 80, .6, "#b9cf9a"), ((2.2, -2.0, 1.3), 7, 1.6, "#9ab09a"), ((-1.9, 1.2, 2.0), 30, .7, "#e8b090")], dict(amb=("#4d5a4a", .28))


# ---------------------------------------------------------------- Tomas Reyes-Lindqvist, Shift Steward
def halden():
    S = "#b07d5e"; B = Body({-1: DOWN(-1, .070, .02), 1: DOWN(1, .072, .03)}, wide=1.16, deep=1.18, belly=.95, hips=1.08, arm=1.22, slope=-.008, leg=1.16, foot=1.10, rise=.034, skirt=(.60, .20), legs={-1: ((-.130, -.045, .505), (-.165, -.020), (-.35, -1)), 1: ((.130, -.050, .505), (.165, -.030), (.35, -1))})
    H = face((0, -.050, 1.622), (.14, .05, .02), 1.06, S, "#4f5a4c", wide=1.02, long=1.02, jaw=.97, chin=1.04, full=.62, nose=1.02, nose_w=1.30, bridge=1.35, hook=.6, lips=.85, lid=.55, age=.55, smile=.04, cheek=1.0, brow=1.1, ears=.98, stubble=.62, hairc="#3a3029", lip="#8f5648", under=lambda h, p: h.line(p, .010)*1.0+.0); H.brows("#33291f", 1.35); H.lashes(.5)
    comb(H, "crop", hair_mat("#40352c", .5), seeds(H, lambda p: H.line(p, .010), 1100, 5), lambda p, t: np.stack([p[:, 0]*4, .35+0*p[:, 0], -.5+0*p[:, 2]], 1), .016, lambda t: .0010+.0022*t, n=6, seed=4)
    char, rust, steel, black = weave("char", None, .85, 0), composite("rust", "#8a4526", .6, .1), metal("steel", "#7f8488", .42), Mat("rubber", "#15161a", .6).m; hot = glow("hot", "#ff9a3c", 4)
    shirt = undersuit(B, H, char, lambda P: tint(P, "#3a3a3c"), (.066, .056, .047), .012, .90, .009); hem = lambda p: .900+.02*np.cos(np.arctan2(p[:, 1], p[:, 0])*2)
    vest = lambda p: np.maximum.reduce([meet(B.trunk(p)-.034+.0045*np.abs(np.sin(p[:, 2]*46))**.35-.0045, np.abs(p[:, 0])-.205-.03*step(1.3, 1.1, p[:, 2]), .012), hem(p)-p[:, 2], .134-.050*step(.0, .08, p[:, 1])-np.hypot(p[:, 0], p[:, 1]-.022), clear(H, p), -shirt(p)+.001]); wear("vest", vest, leather("hide", None, .6), lambda P: where(where(tint(P, "#4b3a2d"), "#2c221b", (np.abs(np.abs(P[:, 0])-.110) < .002)*1.0), "#6e543e", .5*np.clip(np.sin(P[:, 0]*37+1)*np.sin(P[:, 2]*29)*np.sin(P[:, 1]*31), 0, 1)))
    q = np.stack([np.full(40, .0), np.full(40, -.7), np.linspace(.93, 1.33, 40)], 1); tube("zip", drop(vest, q, (0, 1, 0), .002), .0042, steel)
    # A respirator rests on a hard collar: the one thing nobody on the yard floor takes off.
    neck(H, rust, .100, 1.395, 1.468, .016, .0080, .022); stand(H, black, .079, 1.40, 1.472, .004, .005, 0, .010, "neckseal"); mk = lambda p: ball(p, (0, -.158, 1.405), (.050, .040, .038)); wear("mask", mk, black, None, .0030, (-.09, -.23, 1.33), (.09, -.09, 1.47)); lathe("disc", [(0, .0), (.024, 0), (.026, .004), (.026, .012), (.021, .015), (.019, .011), (0, .011)], steel, (0, -.194, 1.404), 32, frame((0, -1, -.1)))
    for s in (-1, 1): d = unit((s*.75, -.62, -.18)); c = V(s*.052, -.170, 1.392); lathe("drum", [(0, 0), (.026, 0), (.029, .006), (.029, .038), (.026, .044), (.020, .044), (.018, .040), (0, .040)], rust, c, 36, frame(d)); ring_band("glowring", c+d*.030, frame(d), .0292, .0035, .0012, hot, 40); tube("cord", spline([(s*.045, -.140, 1.415), (s*.085, -.115, 1.440), (s*.108, -.050, 1.450)], 10), .0065, black)
    belt = lambda p: fitted(np.minimum(vest(p), B.trunk(p)-.030), .006, .012, np.abs(p[:, 2]-.952)-.024, .004); wear("belt", belt, leather("belt", "#1d1714", .5), None, .0034, (-.34, -.42, .90), (.34, .34, 1.0)); c = drop(belt, np.array([(0, -.7, .952)]), (0, 1, 0), .003)[0]; box("buckle", c, (.024, .004, .019), steel, .003)
    slacks = lambda p: trousers(B, p, .102, .080, .070, .90, .99, .009); wear("slacks", slacks, weave("canvas", "#2b2b2d", .9, 0)); calves(B); shod(B, leather("boots", "#231d19", .55), black, .013, .21); [wear("bootpart", lambda p, g=g: fitted(B.shoe(p, g, .013, .21), .0045, .002, .082-B.step_in(p, g)[:, 1], .005), steel, None, .0030, B.legs[g][1]-V(.20, .30, .13), B.legs[g][1]+V(.20, .2, .08)) for g in (-1, 1)]
    hands(B, S, {-1: easy(-1, 0, (34, 40, 24)), 1: easy(1, .05, (26, 32, 20))}, 1.18, 1.05, paint=lambda P, c, g: where(c, "#4a3a30", .35*np.clip(np.sin(P[:, 0]*190)*np.sin(P[:, 2]*150+1), 0, 1)))
    def yard():
        backdrop(("#120d0b", "#6b3a22"), 21, 1.0, (.46, .56, .38)); ir = Mat("iron", "#4a3f39", .65, .5); ir.shade(ir.noise(2, 9), .4, 1.6); ir.bump(ir.noise(8, 9), .03); melt = glow("melt", "#ff7a2a", 9)
        for i, x in enumerate((-6.4, -3.5, 3.3, 6.2)): lathe("vessel", [(1.15, -1), (1.15, 2.7), (1.3, 2.75), (1.3, 3.0), (.8, 4.2), (.5, 6)], ir.m, (x, 8.5+i % 2, 0), 48); lathe("band", [(1.17, .9), (1.24, .9), (1.24, 1.1), (1.17, 1.1), (1.17, .9)], ir.m, (x, 8.5+i % 2, 0), 48)
        boxes("melt", [(-3.5, 7.35, 1.5), (3.3, 8.3, 1.9)], [(.16, .02, .44), (.13, .02, .34)], melt); box("beam", (0, 9, 4.4), (12, .3, .28), ir.m, .02); haze("#c2622c", (0, 7, .8), 24, 4, .8, .4); floor(ir.m, 2.3, 1.0); put("ground", [(-14, -2, -.35), (14, -2, -.35), (14, 24, -.35), (-14, 24, -.35)], [(0, 1, 2, 3)], ir.m)
    return yard, [((-1.8, -2.2, 2.6), 100, .7, "#ffe0b8"), ((1.7, 1.3, 2.2), 120, .6, "#ff8a42"), ((2.2, -2.0, 1.3), 7, 1.6, "#b09a90"), ((-1.9, 1.3, 2.1), 30, .7, "#ff9c5a")], dict(amb=("#5a4a42", .26))


# ---------------------------------------------------------------- Anders Mbeki-Holm, Watch Captain
def watch():
    S = "#4a2f22"; B = Body({-1: DOWN(-1, .050, .02), 1: DOWN(1, .050, .035)}, wide=1.0, deep=.95, arm=.96, hips=.96, slope=.0, leg=.96, rise=.030, skirt=(.27, .225))
    def scar(p, q, c, mix): x, y, z = p.T; w = np.exp(-(((x+.030+.10*(z-.02))/.0011)**2))*step(.062, .050, z)*step(-.046, -.034, z)*(y < -.03)*(np.abs(z) > .010); return mix(c, c*V(1.55, 1.45, 1.4), w*.8)
    H = face((0, -.034, 1.640), (.17, .0, .015), 1.04, S, "#4b3626", wide=.94, long=1.10, jaw=.98, chin=1.04, nose=1.10, nose_w=1.28, bridge=1.1, lips=1.10, lid=.75, age=1.0, gaunt=.25, smile=-.12, cheek=.95, brow=1.15, ears=.96, stubble=.0, hairc="#8b8781", lip="#5e3630", under=lambda h, p: h.line(p, .008), extra=scar); H.brows("#a09b94", 1.1); H.lashes(.4)
    wm = hair_mat("#b5b0a8", .55); comb(H, "crop", wm, seeds(H, lambda p: H.line(p, -.006), 760, 5), lambda p, t: np.stack([p[:, 0]*4, .4+0*p[:, 0], .1-.5*(p[:, 1] > .05)], 1)+.5*np.sin(p*260+t*3), .015, lambda t: .0012+.0034*t, n=6, seed=5)
    def jaw(p): q = mirror(H.own(p)); x, y, z = q.T; _, _, _, v, _, hu, hl, on = H.mouth(q); st = np.maximum(np.abs(z+.0465)-.0050, x-.030); ch = np.maximum.reduce([z+.076-.75*np.maximum(x-.024, 0), -z-.112, y-.012]); return np.maximum(np.minimum(st, ch), -y-.2)
    F = seeds(H, jaw, 420, 6, H.skin); comb(H, "beard", wm, F, lambda p, t: np.stack([np.sign(p[:, 0])*(p[:, 2] > -.056)*.9, -.20+0*p[:, 0], -.9+0*p[:, 0]], 1), .020, lambda t: .0014+.0042*t, n=7, seed=6, even=True)
    navy, plate, iron, ember = weave("navy", None, .8, 0), composite("plate", "#2a2f38", .5, .2), metal("iron", "#5b6067", .45), glow("ember", "#ff4d30", 5)
    body = lambda p: over(B.torso(p)-.028-drape(p, .016, 7, 1.0, .35)-.006*step(1.1, .8, p[:, 2]), B, p, .094, .070, .060, .8); coat = lambda p: join(body(p), sleeves(B, p, (.074, .064, .055), .008, -.012), .03); vent = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]-.030)-.003-.16*np.clip(.90-p[:, 2], 0, 1), p[:, 1]), p[:, 2]-.90)
    wear("coat", lambda p: np.maximum(K.hollow(coat(p), p, .27, .012, .60, vent(p)), np.minimum(.080-np.hypot(p[:, 0], p[:, 1]-.022), p[:, 2]-1.38)), navy, lambda P: where(tint(P, "#232a37"), "#12161e", (np.abs(np.abs(P[:, 0])-.150) < .0016)*(P[:, 2] > 1.02)*1.0))
    lapel = lambda p: meet(np.maximum(coat(p)-.0085, -coat(p)-.004), np.maximum.reduce([-p[:, 0]-.085-.05*step(1.05, 1.35, p[:, 2]), p[:, 0]-.030, p[:, 1], p[:, 2]-1.425, .905-p[:, 2]]), .006); wear("lapel", lapel, navy, lambda P: tint(P, "#28303f"), .0036, (-.22, -.42, .88), (.10, .05, 1.45))
    for i in range(4): c = drop(lapel, np.array([(-.012-.0*i, -.7, 1.02+.098*i)]), (0, 1, 0), .001)[0]; lathe("button", [(0, -.002), (.012, -.002), (.013, .002), (.010, .005), (0, .004)], iron, c, 28, frame(normal(lapel, c[None], .02)[0]))
    # A collar like a bulwark, up to the ears, and a red light that has not gone out since landing.
    stand(H, leather("lining", "#5d1c16", .6), .083, 1.395, 1.520, .020, .0040, .42, .050, "neckring"); stand(H, plate, .091, 1.380, 1.525, .026, .0058, .46, .058, "collar", .006); wear("yoke", lambda p: np.maximum(fitted(coat(p), .011, .003, np.maximum.reduce([1.385+.10*np.maximum(0, .16-np.abs(p[:, 0]))-p[:, 2], np.abs(p[:, 0])-.232, .102-np.hypot(p[:, 0], p[:, 1]-.022)]), .007), clear(H, p)), plate, None, .0036, (-.28, -.28, 1.30), (.28, .24, 1.54))
    c = drop(lapel, np.array([(-.078, -.7, 1.330)]), (0, 1, 0), .001)[0]; M = frame(normal(lapel, c[None], .02)[0]); box("bar", c, (.021, .0065, .0050), iron, .0022, M); box("bar", c+M[:, 2]*.0054, (.016, .0028, .0008), ember, 0, M)
    belt = lambda p: fitted(np.minimum(coat(p), lapel(p)), .006, .010, np.abs(p[:, 2]-.985)-.022, .004); wear("belt", belt, leather("belt", "#101216", .5), None, .0034, (-.24, -.42, .93), (.24, .34, 1.04)); c = drop(belt, np.array([(.012, -.7, .985)]), (0, 1, 0), .002)[0]; box("buckle", c, (.021, .0036, .017), iron, .003)
    slacks = lambda p: trousers(B, p, .094, .070, .060, .8); wear("slacks", slacks, weave("trouser", "#181c25", .85, 0)); calves(B); shod(B, leather("boots", "#121317", .4), Mat("rubber", "#0d0e11", .7).m, .011, .36)
    gl = leather("glove", "#17181b", .5); K.GRIPS.clear(); hands(B, S, {-1: easy(-1, 0, (30, 36, 22)), 1: easy(1, .02, (24, 30, 18))}, 1.06, 1.02)
    def post():
        backdrop(("#080d14", "#3c5263"), 31, 1.0, (.52, .55, .40)); w = Mat("wall", "#39434b", .8); w.shade(w.noise(1.5, 9), .45, 1.4); w.bump(w.noise(9, 9), .03); snow = Mat("snow", "#8fa3b0", .9); snow.shade(snow.noise(2, 9), .6, 1.2)
        ridge("peaks", 17, 40, .4, 3.6, 8, snow.m, 6, 6, 260, 30, 1.6); box("sill", (0, 5.2, -.10), (9, .35, .62), w.m, .04); box("lintel", (0, 5.2, 4.1), (9, .35, .85), w.m, .04); [box("mullion", (x, 5.2, 2), (.24, .35, 3), w.m, .03) for x in (-5.0, -2.2, 2.2, 5.0)]; boxes("watchlight", [(-2.2, 4.83, 2.5), (2.2, 4.83, 2.5)], (.035, .01, .17), glow("w", "#ff5a34", 4)); R = np.random.default_rng(3); balls("flake", np.stack([R.uniform(-6, 6, 160), R.uniform(6.5, 14, 160), R.uniform(0, 5, 160)], 1), R.uniform(.008, .022, 160), glow("flake", "#c8dcec", 2.0), 6)
        floor(w.m, 2.4, 1.0); put("ground", [(-14, -2, -.35), (14, -2, -.35), (14, 6, -.35), (-14, 6, -.35)], [(0, 1, 2, 3)], w.m)
    return post, [((-1.8, -2.1, 2.7), 120, .7, "#eef0f0"), ((1.6, 1.4, 2.4), 130, .6, "#7fb0dc"), ((2.2, -2.0, 1.3), 9, 1.6, "#8aa0b8"), ((-1.9, 1.2, 2.0), 34, .7, "#ff9a78")], dict(amb=("#46525f", .30))


# ---------------------------------------------------------------- Sunniva Rao, Keeper
def archive():
    S = "#a4775a"; B = Body({-1: DOWN(-1, .006, .02), 1: ((.255, .030, 1.105), (.130, -.215, 1.100))}, wide=.85, deep=.90, bust=.55, hips=1.0, arm=.86, slope=.024, leg=.93, rise=.018, skirt=(.10, .215))
    H = face((0, -.052, 1.578), (-.24, .05, .04), .99, S, "#33221a", wide=.92, long=1.08, jaw=.90, chin=.90, nose=1.12, nose_w=1.0, brow_w=.6, bridge=1.05, hook=.7, lips=.86, lid=.70, age=1.5, jowl=.35, gaunt=.25, smile=.10, cheek=.98, brow=.75, ears=.96, lip="#8a5148", hairc="#a09a93", under=lambda h, p: h.line(p, .002)); H.brows("#77706a", .7); H.lashes(.45)
    wm, gm = hair_mat("#cbc6be", .4), hair_mat("#96908a", .4); R = seeds(H, lambda p: H.line(p, .0), 900, 6); n = np.random.default_rng(9).random(len(R)); go = lambda p, t: unitrows(V(0, .062, .128)-p)+np.stack([np.sign(p[:, 0]+1e-4)*.75*max(0, 1-t*2.2), 0*p[:, 0], -.35*max(0, 1-t*2.0)+0*p[:, 0]], 1)
    for m, w in ((wm, n < .62), (gm, n >= .62)): comb(H, "hair", m, R[w], go, np.linalg.norm(R[w]-V(0, .062, .128), axis=1)*1.16+.01, lambda t: .0045+.007*math.sin(t*2.8), n=22, seed=3)
    kc = H.out(np.array([[0, .066, .124]]))[0]; a = np.linspace(0, 13.5, 130); u = np.linspace(0, 1, 130); strands("knot", _rope(kc+np.stack([.040*(1-.6*u)*np.cos(a), .036*(1-.6*u)*np.sin(a)+.010*u, .002+.040*u], 1), .0150, 1400, 8), .0003, wm)
    # A thin band reads for her: one clear lens at the temple, one thread of light.
    brass, amber = metal("brass", "#9c7c4a", .38), glow("amber", "#ffb964", 4); a = np.linspace(-2.6, 2.6, 80); q = np.stack([.088*np.sin(a), .012-.106*np.cos(a), .056+.012*np.cos(a)], 1).astype(np.float32)
    for _ in range(25): q = q-normal(H.scalp, q)*(H.scalp(q)-.0105)[:, None]*V(1, 1, 0)
    tube("band", H.out(q), .0026, brass); c = H.out(q[60:61])[0]; o_ = unit(c-H.out(np.array([[0, .0, .05]]))[0]); lathe("hub", [(0, -.003), (.0115, -.003), (.0130, 0), (.0115, .005), (.009, .005), (.0085, .003), (0, .003)], brass, c, 32, frame(o_)); lathe("hubglow", [(0, .0031), (.0080, .0031), (.006, .0052), (0, .0060)], amber, c, 28, frame(o_))
    plum, lining = weave("plum", None, .75, 0), weave("lining", "#c2b49a", .8, 0); wear("shirt", lambda p: np.maximum.reduce([B.trunk(p)-.007, 1.10-p[:, 2], p[:, 2]-1.440, clear(H, p, .008)]), lining, None, .0040, (-.26, -.24, 1.08), (.26, .22, 1.52)); stand(H, lining, .070, 1.390, 1.462, .003, .0040, .0, .012)
    body = lambda p: over(B.torso(p)-.022-drape(p, .013, 7, 1.0, .15)-.008*step(1.1, .75, p[:, 2]), B, p, .092, .070, .058, .95); coat = lambda p: join(body(p), sleeves(B, p, (.070, .066, .062), .008, -.028), .03)
    wear("gown", lambda p: np.maximum.reduce([K.hollow(coat(p), p, .10, .011, .6), np.minimum.reduce([.062*step(1.13, 1.42, p[:, 2])-np.abs(p[:, 0])+.0*p[:, 1], -p[:, 1]+.02, p[:, 2]-1.13]), p[:, 2]-1.450-.035*step(-.02, .05, p[:, 1]), np.minimum(.078-np.hypot(p[:, 0], p[:, 1]-.022), p[:, 2]-1.38)]), plum, lambda P: tint(P, "#3d2233"))
    W = .021
    def trimmed(p): z = p[:, 2]; l = np.abs(p[:, 0]-(.012+.082*np.clip((z-1.10)/.34, 0, 1)))-W; r = np.abs(p[:, 0]+(-.012+.106*np.clip((z-1.10)/.34, 0, 1)))-W; down = np.maximum(np.abs(p[:, 0]-.012)-W, z-1.11); return meet(np.maximum(coat(p)-.0075, -coat(p)-.004), np.maximum.reduce([np.minimum(np.minimum(np.maximum(l, 1.09-z), np.maximum(r, 1.09-z)), down), p[:, 1]-.02, z-1.462, .11-z, .080-np.hypot(p[:, 0], p[:, 1]-.022)]), .004)
    def woven(P): u = np.floor(P[:, 2]*95).astype(int); v = np.floor((P[:, 0]+1)*150).astype(int); c = tint(P, "#8a6a45"); c = where(c, "#c9b58c", ((u*7+v*3) % 5 < 2)*.7); c = where(c, "#4a6e6c", (u % 9 == 4)*.9); return where(c, "#2a1822", (u % 9 == 0)*.9)
    wear("stole", trimmed, weave("border", None, .8, 0), woven, .0032, (-.18, -.42, .10), (.18, .05, 1.53))
    sash = lambda p: fitted(np.minimum(coat(p), trimmed(p)), .006, .012, np.abs(p[:, 2]-1.045-.006*np.sin(p[:, 0]*20))-.032, .006); wear("belt", sash, weave("sash", "#241620", .8, 0), None, .0036, (-.22, -.40, .98), (.22, .30, 1.10))
    slacks = lambda p: trousers(B, p, .092, .070, .058, .95); wear("slacks", slacks, weave("trouser", "#2a2026", .85, 0)); calves(B); shod(B, leather("shoes", "#2b1c17", .45), leather("sole", "#120d0b"), .006, .10)
    d = unit((-.82, -.40, .18)); pn = V(-.02, -.10, 1.0); hands(B, S, {-1: easy(-1), 1: (d, pn, dict(curl=(26, 34, 22), spread=.35, thumb=(-.05, -.05), stub=.025))}, .90, .92); pn = unit(pn-d*(d@pn)); ax = unit(np.cross(d, pn)); M = frame(ax); c = B.arms[1][1]+d*.085+pn*.041      # a memory core, still warm
    lathe("relic", [(0, -.050), (.017, -.050), (.019, -.046), (.019, -.036), (.015, -.034)], brass, c, 32, M); lathe("relic", [(.015, .034), (.019, .036), (.019, .046), (.017, .050), (0, .050)], brass, c, 32, M); lathe("vein", [(0, -.034), (.0135, -.034), (.0135, .034), (0, .034)], amber, c, 28, M); [ring_band("relic", c+ax*z, M, .0138, .0022, .0014, brass, 32) for z in (-.017, 0, .017)]; lamp(tuple(c+V(0, -.06, .05)), None, .8, .03, "#ffb964", "POINT")
    def stacks():
        backdrop(("#120b0c", "#5b3d34"), 41, .9, (.52, .58, .36)); wd = Mat("rack", "#3c2c27", .7); wd.shade(wd.noise(2, 8), .5, 1.4); R = np.random.default_rng(5); gl = [glow("c%d" % i, c, e) for i, (c, e) in enumerate((("#ffb25c", 3.0), ("#ffcf90", 1.6), ("#7fb8ac", 1.4)))]; off = Mat("spent", "#241c1b", .4, coat=.5).m
        for s in (-1, 1):
            for k in range(4):
                x, y = s*(2.35+k*.30), 4.2+k*3.0; box("rack", (x+s*.9, y, 2.3), (.75, .32, 3.4), wd.m, .02); P = np.array([(x+s*(.24+.125*i), y-.34, .05+.42*j) for i in range(11) for j in range(11)]); r = R.random(len(P)); [boxes("core", P[m], (.030, .02, .145), t) for m, t in ((r < .16, gl[0]), ((r >= .16) & (r < .30), gl[1]), ((r >= .30) & (r < .36), gl[2]), (r >= .36, off))]
        haze("#a06a48", (0, 9, 1.4), 18, 5, .6, .35); st = stone("flag", "#372c29", 3); floor(st, 2.3, 1.0); put("ground", [(-14, -2, -.35), (14, -2, -.35), (14, 24, -.35), (-14, 24, -.35)], [(0, 1, 2, 3)], st)
    return stacks, [((-1.7, -2.2, 2.6), 98, .8, "#ffe6c4"), ((1.7, 1.3, 2.3), 85, .6, "#e8a878"), ((2.2, -2.0, 1.3), 7, 1.6, "#a89aa8"), ((-1.9, 1.2, 2.0), 28, .7, "#a8c8c0")], dict(amb=("#5a4c4c", .28))


# ---------------------------------------------------------------- Mateus Koh, Harbormaster
def tidewright():
    S = "#b98660"; B = Body({-1: DOWN(-1, .038, .01), 1: DOWN(1, .036, .04)}, wide=1.06, deep=1.02, belly=.0, hips=.94, arm=1.10, slope=.0, leg=1.04, rise=.026, skirt=(.60, .19), legs={-1: ((-.118, -.050, .505), (-.150, -.030), (-.40, -1)), 1: ((.112, -.030, .505), (.140, .010), (.35, -1))})
    H = face((0, -.044, 1.625), (.21, .02, -.02), 1.02, S, "#2c1c14", wide=.98, long=1.03, jaw=.96, chin=.98, full=.66, nose=.90, nose_w=1.12, bridge=.92, lips=1.02, lid=.62, tilt=.05, age=.30, smile=.16, cheek=1.05, brow=.85, stubble=.16, hairc="#17161a", lip="#96594b", under=lambda h, p: h.line(p, .0)); H.brows("#151316", 1.15); H.lashes(.6)
    hm = hair_mat("#141317", .26); top = lambda p: np.maximum(H.line(p, .0), np.where(p[:, 1] < .075, np.maximum(np.abs(p[:, 0])-.056, .035-p[:, 2]), .02)); R = seeds(H, top, 620, 5); comb(H, "hair", hm, R, lambda p, t: np.stack([-p[:, 0]*2, 1+0*p[:, 0], .35-1.9*np.maximum(p[:, 1]-.02, 0)/.08], 1), .105, lambda t: .007+.016*math.sin(min(1, t*1.2)*2.6), n=16, seed=5)
    side = lambda p: np.maximum(H.line(p, .0), -top(p)); comb(H, "crop", hm, seeds(H, side, 600, 3), lambda p, t: np.stack([p[:, 0]*4, .8+0*p[:, 0], -.6+0*p[:, 0]], 1), .015, lambda t: .0008+.0018*t, n=6, seed=3)
    # A dive suit and a breathing collar: four gill plates that open under water.
    aqua, shell_, neo, sail = glow("aqua", "#7fe6d6", 4), composite("shell", "#a9a490", .45, .3), Mat("neo", None, .48, coat=.12).m, weave("sail", None, .75, .05)
    pan = lambda P: where(where(tint(P, "#173a3c"), "#0c2224", (np.abs(P[:, 0]) > .125+.045*step(1.05, 1.36, P[:, 2]))*1.0), "#3d6a68", (np.abs(np.abs(P[:, 0])-.125-.045*step(1.05, 1.36, P[:, 2])) < .0016)*1.0); shirt = undersuit(B, H, neo, pan, (.066, .061, .046), .0095, .88, .003, .0)
    stand(H, Mat("seal", "#0d1a1c", .5).m, .076, 1.400, 1.474, .002, .0055, 0, .008); 
    stand(H, shell_, .087, 1.398, 1.482, .0, .0062, 0, .020, "collar")
    for z in (1.424, 1.450): stand(H, aqua, .0955, z, z+.0068, .0, .0036, 0, .020*(z-1.398)/.084, "necklight", .001)
    # A yoke of sailcloth over both shoulders, buttoned down to nothing: what a harbor hangs a line from.
    low = lambda p: np.where(p[:, 1] < .02, 1.285-.34*np.maximum(0, .085-np.abs(p[:, 0])), 1.300)
    yoke = lambda p: np.maximum(fitted(shirt(p), .0085, .0032, np.maximum.reduce([low(p)-p[:, 2], np.abs(p[:, 0])-.222, .106-.034*step(.0, .08, p[:, 1])-np.hypot(p[:, 0], p[:, 1]-.022)]), .006), clear(H, p)); wear("yoke", yoke, sail, lambda P: where(tint(P, "#b3a585"), "#b4552a", (P[:, 2]-low(P) < .009)*1.0), .0034, (-.27, -.28, 1.20), (.27, .24, 1.54))
    for sg in (-1, 1): c = drop(yoke, np.array([(sg*.105, -.7, 1.325)]), (0, 1, 0), .001)[0]; ring_band("ring", c+V(0, -.004, 0), frame(normal(yoke, c[None], .02)[0]), .0115, .0036, .0022, shell_, 32)
    strap = lambda p: fitted(shirt(p), .006, .010, np.abs(p[:, 2]-1.012)-.019, .004); wear("belt", strap, leather("belt", "#14191a", .5), None, .0034, (-.26, -.38, .97), (.24, .34, 1.06)); c = drop(strap, np.array([(-.03, -.7, 1.012)]), (0, 1, 0), .002)[0]; box("buckle", c, (.022, .004, .016), shell_, .003)
    suit = lambda p: trousers(B, p, .090, .062, .050, 1.0, .98, .003); wear("suit", suit, neo, lambda P: where(tint(P, "#173a3c"), "#0c2224", np.maximum.reduce([(g*P[:, 0] > g*B.legs[g][0][0]+.022)*(np.abs(P[:, 0]) > .05) for g in (-1, 1)])*1.0)); calves(B); shod(B, Mat("boot", "#10292a", .5, coat=.1).m, Mat("rubber", "#15181a", .7).m, .009, .19)
    hands(B, S, {-1: easy(-1), 1: easy(1, .05, (30, 36, 22))}, 1.06, 1.02)
    def quay():
        h, w = 360, 640; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w)); cl = np.clip(fbm(h, w, 6, 51, 6, 2.8)*2.2-.75, 0, 1)[..., None]; sky = blend([(0, "#b9765c"), (.14, "#8d6a68"), (.45, "#35515a"), (1, "#101d24")], y); card("sky", sky*(1-cl*.7)+lin("#18262c")*cl*.7, (0, 40, 8.6), 62, .85)
        sea = Mat("sea", "#12343a", .16, coat=1); sea.bump(sea.noise(1.6, 9, (1, 3, 1)), .10, .8); put("sea", [(-60, 3.5, -.45), (60, 3.5, -.45), (60, 40, -.45), (-60, 40, -.45)], [(0, 1, 2, 3)], sea.m); hull = Mat("hull", "#1d2a2d", .7).m
        for x, y_, k in ((-5.5, 13, 1.0), (4.6, 17, 1.25), (9, 22, 1.2)): box("hull", (x, y_, -.1), (1.5*k, .5, .30*k), hull, .1); tube("mast", [(x, y_, 0), (x+.1, y_, 4.6*k)], .05*k, hull); put("sail", [(x+.12, y_, .7*k), (x+1.7*k, y_, .8*k), (x+.12, y_, 4.3*k), (x+.12, y_+.05, .7*k), (x+1.7*k, y_+.05, .8*k), (x+.12, y_+.05, 4.3*k)], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], Mat("cloth", "#7c4a34", .8).m, smooth=False); balls("lamp", [(x, y_-.6, .75*k)], .05, glow("lamp", "#ffc070", 14))
        haze("#c08668", (0, 26, .6), 60, 5, .5, .5); d = Mat("deck", "#3a3532", .65); d.shade(d.noise(3, 8, (1, 8, 1)), .5, 1.4); floor(d.m, 2.4, 1.2); boxes("rail", [(x, 3.0, .0) for x in np.arange(-6, 6.1, 1.5)], (.045, .045, .62), hull); tube("rail", [(-7, 3.0, .62), (7, 3.0, .62)], .035, hull)
    return quay, [((-1.8, -2.1, 2.6), 96, .7, "#ffe4c4"), ((1.7, 1.3, 2.0), 115, .6, "#ff9f70"), ((2.2, -2.0, 1.3), 9, 1.6, "#7fa0a8"), ((-1.9, 1.2, 2.2), 40, .7, "#78b8c0")], dict(amb=("#4a5a60", .30))


# ---------------------------------------------------------------- Ada-of-Nine, Present Voice
def quorum():
    S = "#d3a78f"; B = Body({-1: DOWN(-1, .008, .01), 1: DOWN(1, .008, .01)}, wide=.87, deep=.84, bust=.30, hips=.90, arm=.82, slope=.016, leg=.88, foot=.92, rise=.020, skirt=(.30, .195))
    H = face((0, -.036, 1.618), (-.10, -.01, .0), 1.00, S, "#6d8a92", wide=.91, long=1.06, skull=1.02, jaw=.88, chin=.88, nose=.92, nose_w=.90, bridge=.95, lips=1.02, lid=.50, age=.0, smile=.02, cheek=1.0, brow=.55, ears=.88, lip="#b0685f", hairc="#8b7a6a", under=lambda h, p: h.line(p, .002)); H.brows("#7d6a58", .65); H.lashes(.8)
    comb(H, "crop", hair_mat("#9a8a78", .5), seeds(H, lambda p: H.line(p, .002), 1100, 8), lambda p, t: np.stack([p[:, 0]*4, .5+0*p[:, 0], -.3+0*p[:, 0]], 1), .012, lambda t: .0006+.0016*t, n=6, seed=8)
    # Nine points of light set in the skin, brow to nape. One is hers and burns brighter.
    pearl, soft, own = Mat("pearl", "#b9b4c4", .3, .4, coat=.5).m, glow("eight", "#b9a8ec", 3), glow("hers", "#c8fff2", 9); a = np.linspace(-.05, 2.35, 9); q = np.stack([-.10*np.sin(a+.55), .010-.13*np.cos(a+.55), .052+.022*np.sin(a*1.2)], 1).astype(np.float32); f = lambda p: H.skin(p)
    for _ in range(40): q = q-normal(f, q)*f(q)[:, None]
    n = normal(H.scalp, q, .01); C = H.out(q+n*.0022)
    for i in range(9): r = .0050 if i != 1 else .0066; lathe("node", [(r*1.55, -.006), (r*1.55, .0), (r*1.25, .0014), (r*1.02, .0010), (r*1.0, -.006)], pearl, C[i], 28, frame(H.R@n[i])); lathe("node", [(0, -.004), (r, -.004), (r, .0004), (r*.6, .0016), (0, .0020)], own if i == 1 else soft, C[i], 24, frame(H.R@n[i]))
    t = np.linspace(-.05, 2.35, 90); l = np.stack([-.10*np.sin(t+.55), .010-.13*np.cos(t+.55), .052+.022*np.sin(t*1.2)], 1).astype(np.float32)
    for _ in range(40): l = l-normal(f, l)*(f(l)-.0016)[:, None]
    tube("line", H.out(l), .0011, pearl)
    # One close column of pale cloth, one fold of violet that belongs to all nine.
    pale = weave("pale", None, .7, .03); body = lambda p: over(B.torso(p)-.017-drape(p, .008, 6, .95, .35), B, p, .084, .060, .048, .98, .98, .003); coat = lambda p: join(body(p), sleeves(B, p, (.066, .061, .047), .005, -.012), .03); wear("coat", lambda p: np.maximum.reduce([K.hollow(coat(p), p, .30, .009, .55), p[:, 2]-1.450-.035*step(-.02, .05, p[:, 1])-.034*step(.062, .088, np.abs(p[:, 0])), np.minimum(.070-np.hypot(p[:, 0], p[:, 1]-.022), p[:, 2]-1.38)]), pale, lambda P: where(tint(P, "#a5a3ab"), "#73717c", (np.abs(P[:, 0]-.0) < .0014)*(P[:, 1] < 0)*1.0)); wear("under", lambda p: np.maximum.reduce([B.trunk(p)-.007, 1.34-p[:, 2], p[:, 2]-1.475, clear(H, p, .008)]), weave("pale3", "#98969f", .7, .03)); stand(H, weave("pale2", "#adabb4", .7, .03), .0725, 1.400, 1.496, .002, .0045, 0, .012)
    ang = math.radians(33); ca, sa = math.cos(ang), math.sin(ang); u_ = lambda p: p[:, 0]*ca+(p[:, 2]-1.26)*sa*np.where(p[:, 1] < .02, 1, 1); 
    def fold(p): w = u_(p); k = np.abs(((w*62) % 1)-.5)*2; return np.maximum(meet(np.maximum(coat(p)-.0060-.0050*k, -coat(p)-.003), np.abs(w)-.058, .004), np.maximum.reduce([clear(H, p), .074-np.hypot(p[:, 0], p[:, 1]-.022), np.abs(p[:, 0])-.205, np.abs(p[:, 2]-1.24)-.27]))
    wear("stole", fold, weave("violet", None, .6, .05), lambda P: where(tint(P, "#54407c"), "#33264f", (np.abs(((u_(P)*62) % 1)-.5) < .16)*1.0), .0028, (-.24, -.34, .94), (.24, .30, 1.53))
    suit = lambda p: trousers(B, p, .084, .060, .048, .98, .98, .003); wear("suit", suit, weave("leg", "#5d5a68", .75, 0)); calves(B); shod(B, leather("shoes", "#6d6a78", .4), leather("sole", "#2b2932"), .006, .11); hands(B, S, {-1: easy(-1, 0, (14, 20, 12)), 1: easy(1, 0, (16, 22, 14))}, .92, .92)
    def chapel():
        backdrop(("#0f0d18", "#5a5378"), 61, 1.0, (.50, .62, .36)); w = Mat("rib", "#48445a", .55); w.shade(w.noise(2, 8), .6, 1.25); a = np.linspace(-2.5, 2.5, 90); tube("ring", np.stack([2.1*np.sin(a), np.full(90, 6.5), 1.75+2.1*np.cos(a)], 1), .055, w.m); tube("ringlight", np.stack([2.03*np.sin(a), np.full(90, 6.46), 1.75+2.03*np.cos(a)], 1), .010, glow("rl", "#a99be0", 2.5)); a = np.linspace(-2.1, 2.1, 9); balls("orb", np.stack([2.1*np.sin(a), np.full(9, 6.42), 1.75+2.1*np.cos(a)], 1), .10, glow("orb", "#c4b6f0", 2.0), 24)
        for s in (-1, 1):
            for k in range(4): t = np.linspace(0, 1, 30); tube("arch", np.stack([s*(3.6+k*.9-2.6*t**2.4), np.full(30, 8.0+k*2.2), -1+7.5*t], 1), .16, w.m)
        haze("#8f86b8", (0, 8, .9), 22, 4.5, .55, .45); floor(Mat("pool", "#2c2a3a", .22, coat=.6).m, 2.4, 1.0); put("ground", [(-14, -2, -.35), (14, -2, -.35), (14, 24, -.35), (-14, 24, -.35)], [(0, 1, 2, 3)], w.m)
    return chapel, [((-1.8, -2.1, 2.7), 88, .8, "#fff0e4"), ((1.7, 1.3, 2.4), 105, .6, "#a898f0"), ((2.2, -2.0, 1.3), 7, 1.6, "#a8a4c4"), ((-1.9, 1.2, 2.1), 34, .7, "#9ad8d0")], dict(amb=("#565468", .30))


if __name__ == "__main__": ONE.main(globals())
