"""Five more leaders of set 1, each in a place of their own (openspec change factions, task 1.10c).

It owns the sculpts of Bastian Roe, Liriope Sandh, Domenico Asante, Halima Trevanion and Eleven, and nothing else: the sculptors and the
nine leaders in build_leaders.py are used as they are. The same rules hold: gear that comes from what a faction does and believes,
never from a nation, a look or a body (CLAUDE.md sections 1 and 7).

Run: as build_leaders.py, with this file in its place. rig_leaders.py finds these five by itself.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leader_kit as K
import build_leaders as ONE
from leader_kit import *
from scene_kit import *
from build_leaders import *
from build_leaders import _rope

IN_HAND = {"wakened": {-1: ("flask", "flasklid", "flasklight", "flaskband")}, "remade": {}, "carriers": {1: ("slate", "slatelight", "handle", "slateedge")}, "outbound": {}, "attendants": {}}      # what the rig hangs on a hand


def along(p, a, b): return (p-a)@unit(b-a)                                   # how far down a limb a point is


def arms(B, p, r, fold=.006, past=-.012): return np.minimum(sleeve(B, p, -1, *r, fold, past), sleeve(B, p, 1, *r, fold, past))


def on(f, x, z, lift=.001, d=(0, 1, 0)):
    """The point of a garment in front of (x, z), and the axes of its surface there."""
    c = drop(f, np.array([[x, -.8, z]]), d, lift)[0]; return c, frame(normal(f, c[None], .02)[0])


def port(name, c, M, r, case, lit):
    """A round socket with a lit ring in it."""
    lathe(name, [(0, -.010), (r, -.010), (r, .004), (r*.86, .009), (r*.62, .009), (r*.56, .003), (0, .003)], case, c, 36, M); ring_band("portlight", c+M[:, 2]*.0062, M, r*.66, .0022, r*.12, lit, 40)


def booted(B, mat, tread, over, top, trim, crush=.005):
    """Boots with a strap at the ankle and one at the top."""
    shod(B, mat, tread, over, top, .007, crush)
    for g in (-1, 1):
        a = B.legs[g][1]; up_ = lambda p, g=g: B.shoe(p, g, over, top, crush)
        for z in (.150, top-.026): wear("bootpart", lambda p, z=z, up_=up_: fitted(up_(p), .005, .001, np.abs(p[:, 2]-z)-.011, .002), trim, None, .0026, a-V(.18, .28, .12), a+V(.18, .18, top-.03))


# ---------------------------------------------------------------- The Wakened: four thousand slept the whole way
def past_ears(H, p, high):
    """Where combed hair grows, kept off the ears: a strand that runs through one comes out as a spike."""
    return np.maximum(H.line(p, high), np.where(np.abs(p[:, 0]) > .045, .031-np.hypot((p[:, 1]-.016)*1.1, p[:, 2]+.016), -1))


def salt(share, seed):
    """Gray hairs dealt one by one all over, so close crops go salt and pepper, never striped."""
    return lambda p: np.random.default_rng(seed).random(len(p)) < share


def wakened():
    """Bastian Roe, First Up: the first berth to open. Still in the quilted sleep suit with its heat lines lit, sockets on the chest where the berth fed it, and something hot to hand to the next one."""
    S = "#c79a80"; f0 = V(-.262, -.330, 1.105); held = grip(-1, f0, (0, 0, 1), (.45, -1, 0), .0265, 1.10, 1.18); held[3].update(each=(0, 0, 0, -12))
    B = Body({-1: ((-.375, .020, 1.125), held[0]), 1: ((.365, .000, 1.130), (.275, -.255, 1.075))}, wide=1.10, deep=1.14, belly=.85, hips=1.08, arm=1.14, slope=.012, leg=1.10, foot=1.06, rise=.028, skirt=(.60, .205), legs={-1: ((-.120, -.030, .505), (-.140, .015), (-.30, -1)), 1: ((.135, -.060, .505), (.170, -.030), (.42, -1))})
    H = Head((0, -.056, 1.628), (.10, .05, .05), 1.14, wide=.93, long=1.12, jaw=.84, chin=.98, cheek=1.02, full=0, gaunt=.35, nose=1.04, nose_w=1.18, bridge=.95, nose_up=.25, lips=1.02, upper=.85, bow=.7, mouth=1.00, eye=1.18, lid=.46, tilt=-.10, smile=.22, brow=1.05, brow_a=-.12, age=.80, bag=1.0, ears=1.08, lift=(4.2, .4), grin=(-.4, 3.0), beam=(.94, 1.10), apple=1.0, brow_w=1.30, form=1).build(S, "#5b7f8c", "#a8604f", stubble=.70, hairc="#8a6b4a", flush=1.9, marks=[([(-.0560, .0230)], .0042, (1.16, .82, .78), .55), ([(.0560, .0235)], .0042, (1.16, .82, .78), .55), ([(.0200, .0480), (.0310, .0450)], .0012, (1.3, 1.0, .95), .7)]); H.brows("#7a5c3e", 1.5); H.lashes(.8)      # two pale rounds at the temples, where the berth listened
    hm = hair_mat("#6b4e34", .5); cap(H, "hair", hm, lambda p: past_ears(H, p, .006), (-.55, .62, .30), lambda p: .0110+.0170*np.clip((p[:, 2]-.020)/.060, 0, 1), grey=("#a89a8a", .08), wide=.0100, wool=.05, fade=.016, turn=1.3, cols=420, rows=42, seed=21)      # a hundred and forty years of pillow
    ice, slate, bone = composite("ice", "#cfe4ea"), composite("slate", "#3b5560"), composite("bone", "#e9e4da", .45); heat, dim = glow("heat", "#ffa468", 7), glow("dim", "#ffb98c", 3.5)
    # The suit: air held in quilted bands, so a body keeps its own heat. Every third seam carries a warm line.
    step_ = .056; puff = lambda t: .0115*np.sqrt(np.abs(np.sin(t*math.pi/step_)))
    def coat(p):
        d = B.torso(p)-.022-puff(p[:, 2]-1.4)-.004*step(1.1, .85, p[:, 2]); r = (.082, .073, .058)
        for g in (-1, 1):
            sh, (el, wr) = B.shoulder(g), B.arms[g]; u = np.where(along(p, el, wr) > 0, along(p, el, wr), along(p, sh, el)-np.linalg.norm(el-sh)); d = join(d, sleeve(B, p, g, *r, .003, -.030)-puff(u)*.8*step(.05, .15, np.abs(p[:, 0]-0)), .035)
        return d
    slit = lambda p: np.maximum(np.maximum(np.abs(p[:, 0])-.003-.22*np.clip(.86-p[:, 2], 0, 1), p[:, 1]), p[:, 2]-.86)
    def dye(P): x = np.abs(P[:, 0]); c = tint(P, "#bcd4dc"); c = where(c, "#8fb0bc", step(.0045, .001, puff(P[:, 2]-1.4))*(x < .24)*.8); yoke = P[:, 2]-1.300-.28*np.maximum(0, x-.05); c = where(c, "#3b5560", (yoke > 0)*(x < .28)*1.0); return where(c, "#ffb27a", (np.abs(yoke) < .0045)*(x < .28)*1.0)
    wear("coat", lambda p: np.maximum(K.hollow(coat(p), p, .690, .014, .20, slit(p)), clear(H, p, .014)), weave("quilt", None, .62, .10), dye, .0040); wear("shirt", lambda p: np.maximum.reduce([B.trunk(p)-.011, 1.28-p[:, 2], clear(H, p, .008)]), knit("jersey", "#6f8791"), None, .0038, (-.26, -.30, 1.26), (.26, .28, 1.56))
    for z in (1.288, 1.120, .952):                                                                   # the heat lines, round the front from side to side
        x = np.linspace(-.150, .150, 60); x = x[np.abs(x) > .034]; [litline(coat, np.stack([q, 0*q-.7, 0*q+z], 1), heat, .0026, name="seamlight") for q in (x[x < 0], x[x > 0])]
    # A collar like a rolled blanket, two rolls deep, that a person can pull their chin into.
    wrap(H, knit("hood", "#6f8791"), 1.380, 1.488, .0165)
    def roll(p): a = np.arctan2(p[:, 0], -(p[:, 1]-.022)); d = np.hypot(p[:, 0]/1.08, p[:, 1]-.026); back = .042*step(.5, 2.3, np.abs(a)); q = [np.hypot(d-r, (p[:, 2]-z-back*k)*1.05)-t for r, z, t, k in ((.139, 1.424, .0285, .6), (.128, 1.466, .0215, 1.0))]; return np.maximum(join(q[0], q[1], .008), clear(H, p, .006))
    wear("collar", roll, weave("collar", None, .6, .1), lambda P: where(tint(P, "#3b5560"), "#cfe4ea", step(1.444, 1.452, P[:, 2]-.030*step(-.04, .10, P[:, 1]))), .0036, (-.24, -.20, 1.36), (.24, .24, 1.58))
    for s in (-1, 1): c, M = on(coat, s*.098, 1.232, .004); port("port", c, M, .0235, bone, heat)
    c, M = on(coat, -.098, 1.232, .012); c2, _ = on(coat, .098, 1.232, .012); t = np.linspace(-1, 1, 40); loop = np.stack([.098*t, 0*t-.7, 1.232-.100*(1-t*t)], 1); hose = drop(coat, loop, (0, 1, 0), .013); hose[0], hose[-1] = c, c2; tube("hose", spline(hose[::3], 6), .0082, bone); [ring_band("hosering", hose[i], frame(hose[i+1]-hose[i-1]), .0084, .010, .0026, slate, 28) for i in (3, 36)]      # the feed line, joined back on itself
    screen(coat, (.098, -.7, 1.145), (.028, .013), [(q+u, v, w, h, dim) for q in (-.66, -.22, .22) for u, v, w, h in ((-.13, 0, .028, .62), (.13, 0, .028, .62), (0, .60, .15, .10), (0, -.60, .15, .10))]+[(.72, 0, .034, .70, heat)], case=slate)      # 0001
    belt = lambda p: fitted(coat(p), .009, .010, np.abs(p[:, 2]-.980)-.023, .005); wear("belt", belt, slate, None, .0034, (-.42, -.46, .93), (.42, .38, 1.03)); c, M = on(belt, 0, .980); box("buckle", c, (.036, .022, .006), bone, .004, M); box("buckle", c+M[:, 2]*.0062, (.022, .0040, .0012), heat, .0004, M)
    for g in (-1, 1): el, wr = B.arms[g]; ax = unit(wr-el); wear("cuff", lambda p, g=g: cuff(B, p, g, .0640, .024, .0065, -.046), slate, None, .0030, wr-.14, wr+.14); ring_band("cufflight", wr-ax*.046, frame(ax), .0702, .0040, .0014, heat, 48)
    legs = lambda p: trousers(B, p, .116, .092, .078, .80, .98, .003)-puff(p[:, 2])*.75; wear("trews", legs, weave("quiltleg", None, .62, .10), lambda P: where(tint(P, "#3b5560"), "#28404a", step(.0045, .001, puff(P[:, 2]))*.9), .0042, (-.42, -.38, .10), (.42, .36, 1.0)); calves(B)
    booted(B, weave("bootie", "#bcd4dc", .6, .1), composite("tread", "#ffb27a", .6), .015, .290, slate, .006)
    hands(B, S, {-1: held[1:], 1: (unit((-.30, -.93, .06)), (-.18, -.02, 1.0), dict(curl=(14, 20, 13), spread=1.25, thumb=(-.05, -.12), stub=.030))}, 1.14, 1.10)
    lathe("flask", [(0, -.128), (.029, -.128), (.0330, -.122), (.0330, -.090), (.0186, -.077), (.0186, .054), (.0270, .063), (.0270, .074), (0, .074)], slate, f0, 44); lathe("flasklid", [(0, .074), (.0275, .074), (.0310, .080), (.0310, .108), (.0270, .116), (0, .116)], bone, f0, 44); ring_band("flasklight", f0+V(0, 0, .0745), np.eye(3), .0276, .0055, .0022, heat, 44); ring_band("flaskband", f0+V(0, 0, -.105), np.eye(3), .0328, .012, .0018, bone, 44)

    def hall():
        w = Mat("wall", "#22343c", .55, .3); w.shade(w.noise(1.4, 8), .55, 1.3); w.bump(w.noise(12, 6), .006); shell_, inner, frost = composite("berth", "#c4d6dc", .4, .4), composite("inner", "#4a3a34", .7), Mat("frost", "#e8f6fb", .7, sss=.2).m; warm, cold = glow("bw", "#ffb074", 9), glow("bc", "#7fc4d8", 2.2); R = np.random.default_rng(31)
        boxes("back", [(0, 17, 4)], [(14, .3, 7)], w.m); prof = np.linspace(0, 2*math.pi, 72, endpoint=False); se = lambda a, rx, rz: np.stack([rx*np.sign(np.cos(a))*np.abs(np.cos(a))**.7, 0*a, rz*np.sign(np.sin(a))*np.abs(np.sin(a))**.7], 1)
        def berth(c, s, tip, open_):                                                                 # a sleeping cell on end: a rounded case, a lining, a lid that stands open or not
            c = np.asarray(c, float); Ry = rot(tip); n = 72; put("berthcase", np.concatenate([c+(se(prof, .52*s*k, 1.06*s*k2)+V(0, y, 0))@Ry.T for k, k2, y in ((.80, .88, .52*s), (1, 1, .30*s), (1, 1, -.10*s), (.90, .95, -.16*s), (.82, .905, -.10*s), (.78, .88, .22*s))]), [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(5) for j in range(n)]+[tuple(range(n))[::-1], tuple(range(5*n, 6*n))], shell_ if not open_ else shell_)
            tube("berthlight", c+(se(prof, .80*.52*s*1.02, 1.06*s*.885)+V(0, -.09*s, 0))@Ry.T, .016*s, warm if open_ else cold, True)
            if open_: boxes("pad", [c+(V(0, .16*s, z))@Ry.T for z in np.linspace(-.72, .72, 6)*s], (.33*s, .05*s, .105*s), inner); boxes("lamp", [c+V(0, .02, .74*s)@Ry.T], (.16*s, .02, .02), warm); lamp(tuple(c+V(0, -.30, .1)@Ry.T), None, 26*s*s, .3, "#ffb27a", "POINT")
            else: put("lid", c+(se(prof, .80*.52*s, 1.06*s*.89)+V(0, -.13*s, 0))@Ry.T, [tuple(range(n))], Mat("glassice", "#7fa9b8", .30, coat=.8).m); q = R.uniform(0, 6.283, 40); balls("rime", c+(se(q, .395*s, .90*s)+V(0, -.13*s, 0))@Ry.T, R.uniform(.02, .06, 40)*s, frost, 8)
        for x, y, op in ((-1.75, 3.0, 1), (1.85, 3.2, 1), (-3.15, 3.7, 0), (3.25, 3.9, 1), (-4.6, 4.7, 1), (4.7, 4.9, 0)): berth((x, y, 1.16), 1.05, .10*np.sign(x), op)
        for row, (z, y) in enumerate(((1.4, 9.0), (3.9, 9.6), (6.4, 10.2))):
            for i in range(-5, 6): berth((i*1.45+.4*(row % 2), y, z), 1.05, 0, R.random() < .45)
            boxes("gallery", [(0, y-.6, z-1.25)], [(9, .55, .06)], w.m); boxes("gallerylight", [(0, y-1.16, z-1.25)], [(9, .012, .016)], glow("gl", "#ffb27a", 4)); [tube("rail", [(-9, y-1.1, z-1.25+h), (9, y-1.1, z-1.25+h)], .022, slate) for h in (.42, .85)]
        for x in (-2.6, 2.6, -6, 6): boxes("post", [(x, 7.4, 4)], [(.13, .16, 5)], w.m)
        for i in range(7): x = (i-3)*.95; tube("feed", spline([(x*1.2, 8.4, 7.6), (x, 5.8, 5.6-.2*abs(x)), (x*1.5, 4.2, 3.6), (x*1.9, 3.8, 2.3)], 12), .040, slate)
        P = np.stack([R.uniform(-4, 4, 160), R.uniform(1, 8, 160), R.uniform(.1, 4, 160)], 1); balls("cold", P, R.uniform(.004, .010, 160), glow("mote", "#d8f2fa", 5), 6); haze("#a9ccd6", (0, 5.6, .1), 18, 2.2, .75, .75); haze("#c88f68", (0, 8.2, 2.6), 16, 5, .4, .35)
        fl = Mat("deck", "#33474f", .30, .4, coat=.4); fl.shade(fl.noise(4, 8), .7, 1.2); boxes("ground", [(0, 8, -.36)], [(14, 12, .1)], fl.m); floor(fl.m, 1.8, .3, glow("ring", "#ffb27a", 3)); boxes("frostline", [(0, .1+k*.24, .0012) for k in range(-5, 6)], [(math.sqrt(max(.01, 1.5**2-(k*.24)**2)), .004, .0016) for k in range(-5, 6)], slate)
    lights = [((-1.7, -2.1, 2.3), 105, .9, "#ffe6d2"), ((1.7, 1.4, 2.2), 190, .7, "#ffab70"), ((2.1, -1.9, 1.3), 30, 1.5, "#9fd0e0"), ((-1.8, 1.3, 2.4), 130, .7, "#a8dcec")]
    return hall, lights, dict(amb=("#4a5f68", .5))


# ---------------------------------------------------------------- The Remade: change the body, not the world
def remade():
    """Liriope Sandh, First Patient: went out through the lock with no suit and came back. The neck is bare, on purpose; what they wear guards the work under it, not the breath."""
    S = "#a9705c"; B = Body({-1: ((-.300, -.030, 1.115), (-.080, -.262, 1.150)), 1: ((.300, .035, 1.115), (.345, -.150, .905))}, wide=.93, deep=.90, bust=.55, hips=.98, arm=.88, slope=.010, leg=.90, foot=.94, rise=.022, skirt=(.36, .235), legs={-1: ((-.092, -.060, .500), (-.095, -.045), (-.22, -1)), 1: ((.108, -.020, .503), (.130, .030), (.36, -1))})
    H = Head((0, -.036, 1.664), (-.09, .02, -.05), 1.10, wide=.91, long=1.13, jaw=.94, chin=.98, cheek=1.02, gaunt=.35, nose=1.00, nose_w=.98, bridge=1.10, hook=.2, lips=1.16, upper=.90, lower=1.0, bow=1.05, mouth=.98, eye=1.12, lid=.44, tilt=.10, smile=-.06, stern=.35, brow=.72, brow_a=.18, age=.80, bag=.35, ears=.92, lift=(.2, 1.6), grin=(-.2, .3), beam=(1.08, .92), brow_w=1.0, form=1).build(S, "#4fb893", "#94443f", flush=1.2, marks=[([(.0110, .0800), (.0150, .0560), (.0260, .0350)], .0010, (1.45, 1.10, 1.02), .85), ([(.0540, -.0080), (.0470, -.0260), (.0490, -.0480)], .0010, (1.45, 1.10, 1.02), .85)]); H.brows("#2a1a1c", 1.0); H.lashes(1.2)      # two fine seams on one side, closed well
    hm = hair_mat("#33202a", .30); cap(H, "hair", hm, lambda p: past_ears(H, p, .002), (-.72, .66, -.10), lambda p: .0080+.0230*np.clip((p[:, 2]-.010)/.070, 0, 1)*np.clip(.5-p[:, 0]/.07, .12, 1), grey=("#d8cfd0", lambda p: (p[:, 0] > .020) & (p[:, 0] < .040) & (p[:, 2] > .02)), wide=.0105, fade=.013, turn=.8, cols=420, rows=42, seed=23)      # close on the side they opened, swept over to the other
    plum, clay, bone = composite("plum", "#4a2f3d"), composite("clay", "#c98f86", .45, .3), composite("bone", "#e6d9cf", .36, .45); mint, soft = glow("mint", "#6ff0c0", 7), glow("soft", "#8ff5d0", 3.5)
    for s in (-1, 1):                                                                                # three small gills of light down each side of the neck
        for k in range(3): z = -.140-.013*k; o = np.array([[s*(.30), -.004+.004*k, z]]); q = H.out(drop(H.skin, o, (-s, .02, 0), -.0006)); balls("node", q, .0036, mint, 14)
    a_ = B.arm; bare = lambda p, g: along(p, *B.arms[g])-.030
    body = lambda p: join(join(B.trunk(p)-.011, np.maximum(sleeve(B, p, -1, .062*a_, .055*a_, .046*a_, .003), bare(p, -1)), .035), np.maximum(sleeve(B, p, 1, .062*a_, .055*a_, .046*a_, .003), bare(p, 1)), .035)
    wear("shirt", lambda p: np.maximum.reduce([body(p), .88-p[:, 2], clear(H, p, .009)]), weave("suit", None, .42, .3), lambda P: where(tint(P, "#4a2f3d"), "#6b4152", step(.10, .19, np.abs(P[:, 0]))*(P[:, 2] < 1.33)*.8), .0038); seal(H, body, .010, .0052)
    # A cage of plates grown to the ribs: a keel down the middle, five bows from it round to the back, gaps for breath between.
    rows_ = (1.318, 1.268, 1.218, 1.168, 1.118); keel_z = np.array([1.345, 1.295, 1.245, 1.195, 1.145, 1.095, 1.050])
    def bows(p): x = np.abs(p[:, 0]); a = np.minimum(np.arctan2(x, np.maximum(-(p[:, 1]-.02), -.2)), 2.0); d = np.minimum.reduce([np.abs(p[:, 2]-z+.030*np.sin(a*1.1)-.010*k)-.0125+.0045*a for k, z in enumerate(rows_)]); return np.maximum.reduce([d, .034-x, x-.40, p[:, 1]-.10])
    under_ = lambda p: B.trunk(p)-.011; wear("yoke", lambda p: fitted(under_(p), .013, .003, bows(p), .007), bone, None, .0032, (-.26, -.30, 1.05), (.26, .20, 1.40))
    def keel(p): x = np.abs(p[:, 0]); g = np.min([np.abs(p[:, 2]-z+.45*x) for z in keel_z], 0); w = .027-.10*np.maximum(0, 1.15-p[:, 2]); return fitted(under_(p), .020-.011*step(.0050, .0012, g), .003, np.maximum(x-w, np.maximum(p[:, 2]-1.372, 1.018-p[:, 2])), .007)
    wear("front", keel, clay, None, .0030, (-.08, -.36, 1.00), (.08, .02, 1.40)); [balls("spark", on(keel, 0, z, .0002)[0][None], .0052, mint, 16) for z in (1.320, 1.220, 1.120)]; c, M = on(keel, 0, 1.270, .002); port("port", c, M, .0190, bone, mint)
    def flange(p):                                                                                   # over each shoulder a thin guard that stands off, like a shell half open
        d = np.minimum(join(B.trunk(p), B.upper(p, -1), .05), join(B.trunk(p), B.upper(p, 1), .05))-.024; x = np.abs(p[:, 0]); return np.maximum(meet(np.maximum(d-.0065, -d), np.maximum.reduce([.098-x, x-.215, 1.372-.42*np.maximum(0, x-.12)-p[:, 2], np.abs(p[:, 1]-.012)-.082+.25*np.maximum(0, x-.16)]), .006), clear(H, p, .028))
    wear("pauldrons", flange, clay, None, .0034, (-.30, -.20, 1.25), (.30, .22, 1.56))
    # From the hips, two long panels front and back, open at the sides so a leg can run.
    tail = lambda p: B.hang(p, .40, .215)-.020-drape(p, .014, 7, .96, .50); side = lambda p: .030+.22*np.clip(.98-p[:, 2], 0, 1)-np.abs(p[:, 1]-.010)
    def panel(p): x = np.abs(p[:, 0]); front = np.maximum(p[:, 1], .012+.10*np.clip(.98-p[:, 2], 0, 1)-x); d = tail(p); hem = .52-.20*step(-.02, .10, p[:, 1])+.10*x; return meet(np.maximum(d, -d-.009), np.maximum.reduce([hem-p[:, 2], p[:, 2]-.985, side(p), np.where(p[:, 1] < 0, front, -9)]), .005)
    wear("layer", panel, weave("panel", None, .5, .2), lambda P: where(where(tint(P, "#4a2f3d"), "#c98f86", step(.66, .40, P[:, 2])*.75), "#6ff0c0", 0*P[:, 0]), .0040, (-.42, -.42, .28), (.42, .44, 1.0))
    belt = lambda p: fitted(np.minimum(body(p), tail(p)), .010, .030, np.abs(p[:, 2]-.985)-.020-.012*step(.10, .0, np.abs(p[:, 0])), .005); wear("belt", belt, bone, None, .0034, (-.36, -.42, .93), (.36, .38, 1.04)); c, M = on(belt, 0, .985); port("buckle", c, M, .0170, clay, mint)
    for g in (-1, 1):
        el, wr = B.arms[g]; ax = unit(wr-el); ring_band("roll", el+ax*.026, frame(ax), .0510, .018, .0065, clay, 56); ring_band("rolllight", el+ax*.0355, frame(ax), .0548, .0035, .0014, mint, 56)
        for t, r in ((.62, .0345), (.76, .0318)): ring_band("plate", el+(wr-el)*t, frame(ax), r, .0065, .0030, bone, 48)
    legs = lambda p: trousers(B, p, .084, .062, .046, .96, .96, .003); wear("suit", legs, weave("suitleg", "#4a2f3d", .42, .3), None, .0038, (-.34, -.34, .05), (.36, .32, .98)); calves(B, {"seam"}); shod(B, composite("boots", "#33212b", .45, .3), composite("tread", "#c98f86", .5), .008, .230, .005, .004)
    for g in (-1, 1):
        k_, a, _ = B.legs[g]; z0 = lambda p: np.abs(p[:, 0]-(k_[0]+(a[0]-k_[0])*np.clip((k_[2]-p[:, 2])/(k_[2]-a[2]), 0, 1)))
        wear("shinplate", lambda p, k_=k_, a=a, z0=z0: fitted(np.minimum(legs(p), B.shoe(p, g, .008, .230, .004)), .010-.006*step(.0045, .001, np.min([np.abs(p[:, 2]-z) for z in (.235, .310, .385)], 0)), .002, np.maximum.reduce([z0(p)-.030+.05*np.maximum(0, .30-p[:, 2]), .165-p[:, 2], p[:, 2]-.455, (p[:, 1]-(k_[1]+a[1])/2-.01)]), .005), bone, None, .0030, np.minimum(a, k_)-V(.12, .24, .0), np.maximum(a, k_)+V(.12, .10, .02))
        wear("kneeplate", lambda p, k_=k_: fitted(legs(p), .011, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.042, (p[:, 2]-k_[2]-.018)/.050)-1, (p[:, 1]-k_[1]+.01)*12)*.045, .006), clay, None, .0030, k_-V(.12, .22, .12), k_+V(.12, .10, .12))
    hands(B, S, {-1: (unit((.78, -.44, .38)), unit((.36, .92, .12)), dict(curl=(12, 18, 12), spread=.95, thumb=(0, .05))), 1: (unit((.10, -.34, -.93)), (-.95, .10, -.15), dict(curl=(16, 22, 14), spread=.75, thumb=(.05, .0)))}, .90, 1.03, lin("#c98f86"))

    def clinic():
        w = Mat("wall", "#1b2622", .6); w.shade(w.noise(1.3, 8), .5, 1.4); w.bump(w.noise(6, 6), .02); rib, pale = composite("rib", "#a86e66", .45, .35), composite("pale", "#d9cdc3", .4, .4); fluid = Mat("fluid", "#0f5a48", .12, coat=1, emit=.35).m; R = np.random.default_rng(37); g1, g2 = glow("g1", "#6ff0c0", 6), glow("g2", "#ffd2b0", 7)
        h, w_ = 300, 600; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); f = fbm(h, w_, 5, 41)[..., None]; card("far", blend([(0, "#1f6a56"), (.5, "#123a33"), (1, "#0a1a18")], y)*(.6+.9*f), (0, 26, 5), 44, 1.5)
        for i in range(8):                                                                           # a long room held up by bows, as their city is
            y_ = 2.9+i*1.55; t = np.linspace(-.30, math.pi+.30, 60); r = np.stack([2.85*np.cos(t)*(1+.05*np.sin(3*t)), 0*t+y_+.25*np.sin(t), .75+2.95*np.sin(t)], 1); tube("bow", r, .10-.035*np.sin(np.clip(t, 0, math.pi)), rib); tube("bowlight", r*V(.972, 1, .985)+V(0, -.09, .01), .010, g1 if i % 2 else g2)
        tube("spine", spline([(0, 2.4, 3.86), (0, 7, 3.98), (0, 15, 3.86)], 20), .15, rib); balls("vert", [(0, 2.6+k*.52, 3.84) for k in range(24)], .19, pale, 16)
        for s in (-1, 1):
            for i in range(5):                                                                       # growth tanks: a lens of green, something patient in each
                c = V(s*(2.05+.10*i), 3.55+i*1.62, 1.30); M = frame(unit((-s*.75, -1, .05))); lathe("tankrim", [(.62, -.16), (.78, -.16), (.80, 0), (.74, .08), (.62, .08), (.60, 0), (.62, -.16)], pale, c, 60, M); lathe("tank", [(0, .09), (.30, .075), (.62, .0), (.62, -.10), (0, -.12)], fluid, c, 60, M); ring_band("tanklight", c+M@V(0, 0, .082), M, .632, .008, .018, g1, 60)
                for k in range(3): b = R.uniform(-.25, .25, 3); tube("frond", spline([c+M@V(.3*b[0]+(k-1)*.18, -.50, .085), c+M@V(b[1]*.6+(k-1)*.12, -.10, .105), c+M@V(b[2]+(k-1)*.20, .32, .090)], 10), .018-.004*k, g1 if k == 1 else rib)
                tube("feed", spline([c+M@V(0, .78, 0), c+V(-s*.1, .1, 1.35), (s*1.2, c[1]+.3, 3.5), (0, c[1]+.5, 3.9)], 12), .034, rib); lamp(tuple(c+M@V(0, 0, .5)), None, 26, .4, "#58e0b0", "POINT")
        boxes("bench", [(0, 7.4, -.10)], [(.52, 1.15, .10)], pale); lathe("stem", [(.0, -.6), (.30, -.6), (.12, -.4), (.12, -.2), (0, -.2)], rib, (0, 7.4, 0), 32); lathe("ringlamp", [(.40, -.02), (.62, -.02), (.62, .05), (.40, .05), (.40, -.02)], g2, (0, 7.4, 2.35), 60); tube("ringarm", [(0, 7.4, 2.4), (0, 7.4, 3.8)], .035, rib)
        P = np.stack([R.uniform(-3, 3, 120), R.uniform(1.2, 9, 120), R.uniform(0, 3.4, 120)], 1); balls("spore", P, R.uniform(.004, .011, 120), glow("sp", "#a8ffe0", 10), 6); haze("#3f9a80", (0, 9, .7), 16, 5, .6, .45); haze("#b07a68", (0, 6, 3.4), 9, 2.4, .35, .3)
        fl = Mat("floor", "#2a2b2a", .22, coat=.7); fl.shade(fl.noise(3, 7), .7, 1.25); boxes("ground", [(0, 8, -.42)], [(12, 12, .1)], fl.m); floor(fl.m, 1.75, .3, glow("ring", "#6ff0c0", 2.6))
    lights = [((-1.6, -2.2, 2.4), 92, .8, "#fff0e4"), ((1.7, 1.4, 2.2), 170, .7, "#5fe8b4"), ((2.1, -2.0, 1.2), 18, 1.5, "#d8a090"), ((-1.8, 1.3, 2.3), 110, .7, "#ffb49c")]
    return clinic, lights, dict(amb=("#45524c", .5))


# ---------------------------------------------------------------- Free Carriers: a fair price ends a fight
def carriers():
    """Domenico Asante, Broker: ran the lifts and the lockers and kept honest books. A cargo jacket cut from container panel, three locks they hold the only keys to, and the price held up where everyone can read it."""
    S = "#5b3a28"; p0 = V(.300, -.300, 1.135); tip = unit((.10, -.10, 1.0)); held = grip(1, p0, tip, (-.45, -1, 0), .0145, 1.10, 1.18)
    B = Body({-1: ((-.405, .015, 1.150), (-.295, -.215, 1.040)), 1: ((.385, .040, 1.130), held[0])}, wide=1.10, deep=1.20, belly=1.10, hips=1.08, arm=1.18, slope=.0, leg=1.12, foot=1.08, rise=.030, skirt=(.66, .20), legs={-1: ((-.140, -.060, .505), (-.180, -.030), (-.45, -1)), 1: ((.125, -.030, .505), (.150, .020), (.34, -1))})
    H = Head((0, -.062, 1.622), (.13, .03, -.05), 1.15, wide=.99, long=1.06, jaw=.96, chin=1.03, cheek=1.05, full=.12, nose=1.00, nose_w=1.36, bridge=.90, lips=1.22, upper=.85, lower=1.05, bow=.6, mouth=1.12, eye=1.10, lid=.34, tilt=.02, smile=.46, brow=1.15, brow_a=.05, age=.80, bag=.55, ears=1.02, lift=(4.4, .8), grin=(1.6, 2.6), beam=(.92, 1.10), apple=1.15, brow_w=1.40, form=1).build(S, "#3f2414", "#8a4038", flush=1.4, marks=[([(-.0265, .0470), (-.0225, .0330)], .0011, (1.7, 1.4, 1.3), .8)]); H.brows("#3a3431", 1.5); H.lashes(.8)
    hm = hair_mat("#2e2926", .6); cap(H, "crop", hm, lambda p: H.line(p, .010), (0, .70, .70), .0050, grey=("#6d655f", salt(.34, 5)), wide=.0038, wool=.9, fade=.014, turn=.3, cols=400, rows=58, seed=25)
    def jawline(p): q = mirror(H.own(p)); x, y, z = q.T; return np.maximum.reduce([z-np.where(x > .034, -.066+(x-.034)*1.75, -.0745), -z-.118, y+.002, .012-z*0-np.hypot((x)/1.0, (z+.047)*1.9)+.026])
    cap(H, "beard", hm, jawline, (0, -.35, -.93), lambda p: .0030+.0052*np.clip((-.072-p[:, 2])/.030, 0, 1), grey=("#8d857d", salt(.42, 6)), wide=.0046, wool=.80, fade=.007, turn=.1, cols=300, rows=54, seed=26, mid=(0, -.030, -.050), even=True); K.mustache(H, hm, 7, .036, .018, .0032, .0018, 27)
    gold, coal, steel = composite("gold", "#c9a227", .48, .25), composite("coal", "#2c2f36", .5, .25), metal("steel", "#a9adb2", .3); cyan, dimc = glow("cyan", "#38c6e0", 7), glow("cyan2", "#7fe0f0", 3.5)
    # The jacket: stiff, square, ribbed like the side of a box, open down the front over a dark fitted suit.
    a_ = B.arm; undersuit(B, H, weave("suit", None, .5, .15), lambda P: where(tint(P, "#2c2f36"), "#1b1d22", step(.0045, .001, np.abs((P[:, 2] % .040)-.020))*(np.abs(P[:, 0]) < .16)*.9), (.060, .050, .040), .010, .88, .003)
    corr = lambda t: .0050*np.clip(1.6*np.sin(t*2*math.pi/.040), -1, 1)
    def shell_(p): x = np.abs(p[:, 0]); d = B.torso(p)-.036-corr(np.where(p[:, 1] < .05, x, x)+.012)*step(1.300, 1.285, p[:, 2])*step(.835, .850, p[:, 2]); return join(d, arms(B, p, (.092, .082, .070), .006, -.040), .035)
    gap = lambda p: np.maximum(np.abs(p[:, 0])-.045-.060*step(1.05, 1.42, p[:, 2])-.10*np.clip(1.0-p[:, 2], 0, 1), p[:, 1]-.02)
    def dye(P):
        x = np.abs(P[:, 0]); c = where(tint(P, "#c9a227"), "#2c2f36", step(1.288, 1.294, P[:, 2])*(x < .30)); c = where(c, "#2c2f36", (P[:, 2] < .842)*1.0); t = np.zeros(len(P))
        for g in (-1, 1): sh, (el, wr) = B.shoulder(g), B.arms[g]; u = along(P, el, wr); near = (np.linalg.norm(P-el-u[:, None]*unit(wr-el), axis=1) < .12)*(g*P[:, 0] > .18); t = np.maximum(t, near*(u > -.01)*1.0)
        c = where(c, "#2c2f36", t); return c*(.93+.10*np.sin(P[:, 0]*47+P[:, 2]*29)*np.sin(P[:, 2]*53))[:, None]
    wear("coat", lambda p: np.maximum(K.hollow(shell_(p), p, .800, .015, .16, gap(p)), clear(H, p, .020)), composite("panelcloth", None, .55, .2), dye, .0038)
    def collar(p): a = np.arctan2(p[:, 0], -(p[:, 1]-.022)); t = np.clip((p[:, 2]-1.41)/.12, 0, 1.3); d = np.hypot(p[:, 0]/1.10, p[:, 1]-.022)-(.126+.034*t); return np.maximum(meet(shell(d, .0090), np.maximum.reduce([1.395-p[:, 2], p[:, 2]-1.492-.040*step(.9, 1.9, np.abs(a)), (.72-np.abs(a))*.12]), .007), clear(H, p, .010))
    wear("collar", collar, gold, None, .0036, (-.24, -.20, 1.37), (.24, .24, 1.57))
    for s in (-1, 1):                                                                                # corner castings on the shoulders, as on every box they ever moved
        q = drop(shell_, np.array([[s*.205, .012, 1.8]]), (0, 0, -1), -.004)[0]; M = frame(normal(shell_, q[None], .03)[0]); box("yoke", q, (.040, .052, .013), coal, .006, M); [box("yoke", q+M@V(.0, k*.026, .0135), (.020, .010, .0012), steel, .0005, M) for k in (-1, 1)]
        for z in (1.262, .880): litline(shell_, [(s*x, -.8, z) for x in np.linspace(.115+.03*step(1.05, 1.3, z), .215, 26)], cyan, .0024, name="seamlight")
    # Three locks on one bright cable, slung from edge to edge: each opens a different door, and the book says whose.
    t = np.linspace(-1, 1, 41); both_ = lambda p: np.minimum(shell_(p), B.trunk(p)-.012); cab = drop(both_, np.stack([.128*t, 0*t-.8, 1.262-.115*(1-t*t)], 1), (0, 1, 0), .010); tube("tool", spline(cab[::4], 8), .0048, steel); [lathe("tool", [(0, -.008), (.014, -.008), (.014, .006), (.010, .010), (0, .010)], coal, cab[i], 28, frame((0, -1, 0))) for i in (0, -1)]
    for i, (k, m) in enumerate(((13, gold), (20, steel), (27, coal))): c = cab[k]+V(0, -.006, -.038); box("tool", c, (.0170, .0085, .0200), m, .0045); u = np.linspace(0, math.pi, 18); tube("tool", c+np.stack([.0110*np.cos(u), 0*u, .016+.022*np.sin(u)], 1), .0032, steel); box("tool", c+V(0, -.0088, -.002), (.0055, .0008, .0055), cyan, .0004)
    belt = lambda p: fitted(B.trunk(p)-.012, .014, .004, np.abs(p[:, 2]-.985)-.026, .005); wear("belt", belt, coal, None, .0034, (-.36, -.42, .93), (.36, .36, 1.04)); c, M = on(belt, 0, .985); box("buckle", c, (.032, .025, .006), steel, .004, M); box("buckle", c+M[:, 2]*.0062, (.018, .012, .0010), cyan, .0004, M)
    for g in (-1, 1): el, wr = B.arms[g]; ax = unit(wr-el); wear("cuff", lambda p, g=g: cuff(B, p, g, .0715, .020, .006, -.056), gold, None, .0030, wr-.15, wr+.15); ring_band("cufflight", wr-ax*.056, frame(ax), .0772, .0038, .0014, cyan, 48)
    legs = lambda p: trousers(B, p, .118, .090, .080, .74, .98, .008); pocket = lambda p: np.maximum(np.maximum(np.abs(p[:, 2]-.685)-.066, np.abs(p[:, 1]-.0)-.058), .15-np.abs(p[:, 0]))
    wear("trews", lambda p: np.minimum(legs(p), fitted(legs(p), .013, .002, pocket(p), .007)), weave("trews", None, .65, .05), lambda P: where(tint(P, "#3a3d45"), "#26282e", (np.abs(P[:, 2]-.738) < .003)*(np.abs(P[:, 0]) > .15)*1.0), .0042, (-.42, -.38, .10), (.42, .36, 1.0)); calves(B)
    booted(B, composite("boots", "#22242a", .5, .2), composite("tread", "#c9a227", .55), .013, .280, steel, .006)
    for g in (-1, 1): k_ = B.legs[g][0]; wear("kneeplate", lambda p, k_=k_: fitted(legs(p), .013, .002, np.maximum(np.maximum(np.abs(p[:, 0]-k_[0])-.052, np.abs(p[:, 2]-k_[2]+.004)-.066), (p[:, 1]-k_[1]+.01)), .010), gold, None, .0034, k_-V(.14, .24, .13), k_+V(.14, .10, .13))
    hands(B, S, {1: held[1:], -1: (unit((.42, -.66, -.62)), (.80, .40, .10), dict(curl=(22, 28, 18), spread=.8, thumb=(.05, .02)))}, 1.16, 1.10)
    M = frame(tip, (1, -.18, 0)); X, Y, Z = M.T; X = unit(np.cross(V(0, 1, 0), tip)); F_ = unit(np.cross(X, tip)); F_ = F_ if F_[1] < 0 else -F_; Mb = np.stack([X, -F_, tip], 1); tube("handle", [p0-tip*.062, p0+tip*.085], .0142, coal); c = p0+tip*.190                    # the price, held up
    box("slate", c, (.088, .0085, .108), coal, .008, Mb); box("slateedge", c, (.093, .0060, .113), gold, .006, Mb); box("slate", c+F_*.0088, (.076, .0008, .094), flat("pane", "#041014", .12, coat=1), 0, Mb)
    row = [(x, z, w, h) for x, z, w, h in ((-.034, .058, .034, .0050), (.052, .058, .014, .0050), (-.040, .030, .026, .0036), (.046, .030, .020, .0036), (-.036, .010, .030, .0036), (.050, .010, .016, .0036), (-.044, -.010, .022, .0036), (.044, -.010, .022, .0036), (0, -.034, .066, .0012), (.030, -.060, .034, .0105))]; [box("slatelight", c+F_*.0100+X*x+tip*z, (w, .0006, h), cyan if k in (0, 9) else dimc, 0, Mb) for k, (x, z, w, h) in enumerate(row)]

    def house():
        cols_ = [composite("box%d" % i, q, .6, .15) for i, q in enumerate(("#c9a227", "#2f7f8c", "#8a3b2a", "#b9b7ae", "#33404c"))]; st, lit_, warm = metal("st", "#4a4e55", .5), glow("lt", "#38c6e0", 8), glow("wm", "#ffd59a", 9); R = np.random.default_rng(43)
        def crate(c, L, m):                                                                          # a freight box end on: ribs down its doors, castings at its corners, two lock bars
            x, y, z = c; boxes("crate", [c], [(1.18, L, 1.22)], m); boxes("ribs", [(x+k*.17, y-L-.012, z) for k in range(-6, 7)], (.035, .025, 1.08), m); boxes("casting", [(x+a*1.12, y-L-.02, z+b*1.16) for a in (-1, 1) for b in (-1, 1)], (.085, .05, .085), st); [tube("lockbar", [(x+a, y-L-.075, z-1.05), (x+a, y-L-.075, z+1.05)], .020, st) for a in (-.30, .30)]; boxes("tag", [(x+.68, y-L-.045, z+.62)], (.20, .008, .09), lit_ if R.random() < .6 else warm)
        for side in (-1, 1):
            for i, (x, y) in enumerate(((2.75, 5.2), (3.9, 7.9), (5.1, 10.8))):
                for lv in range(3): crate((side*(x+.10*R.uniform(-1, 1)), y, .55+lv*2.52), 1.3, cols_[int(R.integers(5))])
        for i, x in enumerate((-2.5, 0, 2.5)):
            for lv in range(2 if x == 0 else 4): crate((x, 15.5, .55+lv*2.52), 1.4, cols_[(i*2+lv) % 5])
        for y in (4.4, 8.4, 12.4):                                                                   # the lifts overhead, one with a box in its jaws
            boxes("beam", [(0, y, 7.3), (0, y+.5, 7.3)], [(8, .10, .22)]*2, st); boxes("beamlight", [(0, y-.12, 7.10)], [(8, .012, .025)], lit_)
        boxes("trolley", [(.2, 8.6, 6.9)], [(.9, .5, .22)], cols_[0]); [tube("cable", [(.2+a*.8, 8.6, 6.8), (.2+a*1.0, 8.6, 5.35)], .022, st) for a in (-1, 1)]; crate((.2, 9.2, 4.1), 1.1, cols_[1]); boxes("spread", [(.2, 9.0, 5.38)], [(1.2, 1.0, .06)], st)
        boxes("counter", [(-1.9, 3.1, .20), (1.95, 3.3, .20)], [(.62, .34, .52), (.62, .34, .52)], cols_[4]); boxes("countertop", [(-1.9, 3.1, .75), (1.95, 3.3, .75)], [(.70, .42, .035)]*2, cols_[0]); boxes("board", [(-1.9, 3.05, 1.42), (1.95, 3.25, 1.42)], [(.50, .03, .32)]*2, st)
        for bx, by in ((-1.9, 3.015), (1.95, 3.215)): boxes("price", [(bx-.40+.13*k, by, 1.62-.13*j) for j in range(5) for k in range(7) if R.random() < .75], (.045, .006, .022), glow("pr", "#7fe0f0", 5)); tube("boardleg", [(bx, by+.03, .75), (bx, by+.03, 1.15)], .03, st)
        [lamp((x, y, 6.6), (x, y, 0), 300, .8, "#ffd9a0") for x, y in ((-1.5, 5.5), (1.6, 7.5))]; balls("worklight", [(x, y, 6.75) for x in (-2, 2) for y in (4.4, 8.4, 12.4)], .10, warm, 14); haze("#8a7a52", (0, 10, 1.2), 18, 6, .45, .4); haze("#3f8a98", (0, 14, 5.5), 18, 6, .4, .4); fl = Mat("deck", "#3a3b3e", .42, .3); fl.shade(fl.noise(3, 8), .6, 1.3); fl.bump(fl.noise(26, 6), .003); boxes("ground", [(0, 9, -.44)], [(14, 13, .1)], fl.m); boxes("lane", [(s*1.25, 9, -.335) for s in (-1, 1)], [(.05, 8, .006)]*2, glow("ln", "#c9a227", 1.5)); floor(fl.m, 1.8, .33, glow("ring", "#38c6e0", 2.4))
    lights = [((-1.7, -2.1, 2.3), 125, .8, "#ffe9c8"), ((1.7, 1.4, 2.2), 200, .7, "#4fd0e8"), ((2.1, -1.9, 1.2), 28, 1.5, "#d8b878"), ((-1.8, 1.3, 2.3), 130, .7, "#ffc870")]
    return house, lights, dict(amb=("#4c4a48", .55))


# ---------------------------------------------------------------- The Outbound: this is a stop, not a home
def outbound():
    """Halima Trevanion, Mission Lead: the engine crew's flight suit, a headset that is never off, the count on one wrist, and a hand already up for the next hold."""
    S = "#a5714f"; B = Body({-1: ((-.375, -.010, 1.190), (-.350, -.205, 1.395)), 1: ((.330, .055, 1.125), (.372, -.105, .915))}, wide=1.00, deep=.98, bust=.60, hips=1.02, arm=.98, slope=.004, leg=.98, foot=1.0, rise=.026, skirt=(.40, .20), legs={-1: ((-.110, -.070, .502), (-.130, -.050), (-.30, -1)), 1: ((.118, -.020, .505), (.150, .025), (.42, -1))})
    H = Head((0, -.046, 1.648), (.08, -.06, .04), 1.12, wide=.92, long=1.10, jaw=.89, chin=.98, chin_out=.002, cheek=1.02, nose=1.10, nose_w=1.06, bridge=1.18, hook=.30, lips=1.12, upper=.88, lower=1.0, bow=.8, mouth=1.00, eye=1.22, lid=.26, tilt=.07, smile=.40, brow=1.05, brow_a=.10, age=.42, bag=.30, ears=.95, lift=(2.6, 3.4), grin=(2.4, 1.6), beam=(1.10, .92), brow_w=1.10, apple=.9, form=1).build(S, "#54351c", "#9c4a42", flush=1.6, marks=[([(.0330, -.0290)], .0013, (.35, .22, .18), .95), ([(-.0470, .0060), (-.0540, .0020)], .0010, (1.4, 1.1, 1.0), .6)]); H.brows("#1b1412", 1.3); H.lashes(1.1)
    hm = hair_mat("#1c1518", .28); cap(H, "pulled", hm, lambda p: past_ears(H, p, .000), (0, .97, -.10), lambda p: .0095+.0065*np.clip((p[:, 2]-.03)/.05, 0, 1), wide=.0072, fade=.011, turn=.4, cols=420, rows=42, seed=28, reach=.985); a = np.linspace(0, 6.6, 64); kc = H.out(np.stack([.026*np.cos(a), .124+.010*np.sin(a*.5), .018+.026*np.sin(a)], 1)); K.wound("knot", kc, .0205, hm, _rope(kc, .0205, 1400, 29), 5)      # pulled back flat for a helmet, knotted where one leaves room
    white, navy, orange, dark = composite("white", "#e8e6e1", .42, .3), composite("navy", "#1f2a44", .45, .3), composite("orange", "#ff5a1f", .42, .3), composite("dark", "#14171f", .5, .2); go, blue = glow("go", "#ff8246", 7), glow("blue", "#9cc4ff", 6)
    a_ = B.arm; r_ = (.074*a_, .064*a_, .052*a_); body = lambda p: join(B.trunk(p)-.017-creases(p, (0, -.1, 1.02), (0, 0, 1), .004, reach=.2, f=.8), arms(B, p, r_, .0065, -.020), .035)
    def dye(P):
        x = np.abs(P[:, 0]); c = tint(P, "#dcd9d2"); s = x-.120-.04*step(1.05, 1.30, P[:, 2]); c = where(c, "#1f2a44", (s > 0)*(P[:, 2] < 1.33)*(x < .245)*1.0)
        for g in (-1, 1): sh, (el, wr) = B.shoulder(g), B.arms[g]; u = along(P, sh, el); near = (np.linalg.norm(P-sh-u[:, None]*unit(el-sh), axis=1) < .11)*(g*P[:, 0] > .19); c = where(c, "#ff5a1f", near*(np.abs(u-.120) < .011)*1.0); c = where(c, "#1f2a44", near*(np.abs(u-.150) < .006)*1.0)
        return c
    wear("shirt", lambda p: np.maximum.reduce([body(p), .88-p[:, 2], clear(H, p, .010)]), weave("suit", None, .6, .1), dye, .0040); wrap(H, knit("liner", "#1f2a44"), 1.385, 1.488, .0065)
    neck(H, orange, .118, 1.446, 1.494, .010, t=.0085, back=.028, lit=go); [box("collarlatch", V(.1335*1.05*math.sin(b), .022-.1335*math.cos(b), 1.466+.010*step(.5, 2.4, abs(b))), (.012, .0065, .013), dark, .003, rot(b)) for b in (-1.0, 1.0, -2.1, 2.1)]
    # Webbing that holds a body through a launch: two straps down, one across, a chest box with the line to the ship.
    strap = lambda p: fitted(body(p), .0075, .003, np.minimum(np.maximum(np.abs(np.abs(p[:, 0])-.088-.05*np.maximum(0, p[:, 2]-1.30))-.0175, 1.0-p[:, 2]), np.maximum(np.abs(p[:, 2]-1.120)-.0150, np.abs(p[:, 0])-.27)), .003); wear("harness", lambda p: np.maximum.reduce([strap(p), clear(H, p, .030), .152-np.hypot(p[:, 0]/1.05, p[:, 1]-.022)-.6*np.maximum(0, 1.42-p[:, 2])]), navy, None, .0032, (-.34, -.34, .96), (.34, .34, 1.56))
    pack_ = lambda p: fitted(body(p), .034, .004, np.maximum(np.abs(p[:, 0])-.060, np.abs(p[:, 2]-1.225)-.046), .010); wear("front", pack_, white, None, .0032, (-.10, -.40, 1.15), (.10, .0, 1.30)); screen(pack_, (.0, -.8, 1.210), (.036, .013), [(-.75+.25*i, -.4+.35*(i % 3), .055, .28, go if i < 5 else blue) for i in range(7)], case=dark)
    for i, m in enumerate((orange, navy, white)): c, M = on(pack_, -.034+.034*i, 1.250); lathe("bolt", [(0, -.004), (.0095, -.004), (.0095, .006), (.0070, .010), (0, .010)], m if m is not white else blue, c, 24, M)
    for s in (-1, 1):                                                                                # air in, air out: from the box, under the arm, to the back
        c, M = on(pack_, s*.050, 1.190, .002); way = drop(body, np.array([[s*x, y, z] for x, y, z in ((.092, -.8, 1.165), (.128, -.8, 1.172), (.160, -.8, 1.196))]), (0, 1, 0), .013); tube("hose", spline([c, c+V(s*.016, -.010, -.010), *way], 10), .0115, orange if s < 0 else dark); lathe("hosecap", [(0, -.012), (.0175, -.012), (.0175, .006), (.013, .011), (0, .011)], dark, way[-1], 28, frame(normal(body, way[-1][None], .02)[0]))
    belt = lambda p: fitted(body(p), .011, .004, np.abs(p[:, 2]-.985)-.022, .005); wear("belt", belt, navy, None, .0034, (-.36, -.40, .93), (.36, .36, 1.04)); c, M = on(belt, 0, .985); lathe("buckle", [(0, -.006), (.028, -.006), (.028, .006), (.023, .010), (0, .010)], orange, c, 8, M, False); ring_band("buckle", c+M[:, 2]*.0100, M, .012, .002, .004, go, 32)
    # The headset: a band over the hair, a cup on each ear, a boom to the corner of the mouth.
    b = np.linspace(-1.50, 1.50, 46); s0 = np.stack([.34*np.sin(b), .030+0*b, .015+.34*np.cos(b)], 1); top_ = lambda p: (H.scalp(H.loc(p))-.0215)*H.size; P = np.array([drop(top_, H.out(a[None]), H.R@unit(V(0, .030, .015)-a), 0)[0] for a in s0]); tube("headband", P, .0062, navy)
    for s in (-1, 1):
        ear = H.out(np.array([[s*.0905, .014, -.004]]))[0]; M = frame(H.R@V(s, .06, 0)); lathe("earcup", [(.020, -.012), (.034, -.012), (.039, -.004), (.039, .010), (.032, .018), (.012, .019), (0, .019)], white, ear, 44, M); ring_band("earlight", ear+M[:, 2]*.0186, M, .0190, .002, .0035, go, 40)
    boom = H.out(np.array([[-.100, -.004, -.018], [-.096, -.040, -.040], [-.076, -.084, -.058], [-.050, -.112, -.062]])); tube("boom", spline(boom, 12), .0026, dark); balls("mic", boom[-1:], .0072, dark, 18)
    for g in (-1, 1): el, wr = B.arms[g]; ax = unit(wr-el); wear("cuff", lambda p, g=g: cuff(B, p, g, .0520, .017, .0065, -.030), navy, None, .0030, wr-.12, wr+.12); ring_band("cufflight", wr-ax*.030, frame(ax), .0582, .0036, .0014, go, 48)
    q, d = outer_arm(B, 1, .52); fore = lambda p: sleeve(B, p, 1, *r_, .0065, -.020); c = drop(fore, np.array([q]), d, .006)[0]; el, wr = B.arms[1]; Z = unit(wr-el); N = -unit(d-Z*(d@Z)); M = np.stack([unit(np.cross(N, Z)), -N, Z], 1)*V(1, 1, 1); box("plate", c, (.034, .0075, .056), dark, .004, M); box("plate", c+N*.0078, (.028, .0008, .049), flat("pane", "#050b10", .12, coat=1), 0, M); [box("plate", c+N*.0090+Z*(-.036+.012*k)+M[:, 0]*(-.005+.004*(k % 3)), (.018-.003*(k % 3), .0006, .0026), go if k == 2 else blue, 0, M) for k in range(7)]      # the count, on the wrist
    legs = lambda p: trousers(B, p, .102, .080, .068, .86, .98, .008); pocket = lambda p: np.maximum.reduce([np.abs(p[:, 2]-.690)-.060, np.abs(p[:, 0]-(B.hip(1)[0]+.030))-.046, p[:, 1]])
    wear("suit", lambda p: np.minimum(legs(p), fitted(legs(p), .012, .002, pocket(p), .007)), weave("suitleg", None, .6, .1), lambda P: where(where(tint(P, "#dcd9d2"), "#1f2a44", np.maximum.reduce([(g*(P[:, 0]-B.legs[g][0][0]) < -.020)*(g*P[:, 0] > 0)*1.0 for g in (-1, 1)])), "#ff5a1f", (np.abs(P[:, 2]-.732) < .004)*(np.abs(P[:, 0]-B.hip(1)[0]-.03) < .046)*(P[:, 1] < 0)*1.0), .0040, (-.38, -.36, .06), (.40, .34, 1.0)); calves(B, {"seam"})
    booted(B, composite("boots", "#1f2a44", .45, .3), composite("tread", "#ff5a1f", .55), .012, .285, white, .006)
    for g in (-1, 1): k_ = B.legs[g][0]; wear("kneeplate", lambda p, k_=k_: fitted(legs(p), .012, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.050, (p[:, 2]-k_[2]+.004)/.068)-1, (p[:, 1]-k_[1]+.01)*12)*.05, .008), navy, None, .0032, k_-V(.12, .22, .12), k_+V(.12, .10, .12))
    hands(B, S, {-1: (unit((-.06, -.16, .98)), unit((.30, -.94, -.12)), dict(curl=(7, 9, 7), spread=1.35, thumb=(-.05, -.10))), 1: (unit((.05, -.30, -.95)), (-.95, .10, -.12), dict(curl=(17, 23, 15), spread=.75, thumb=(.05, .0)))}, .98, 1.05, None, None, .012)

    def gantry():
        h, w_ = 360, 720; y = np.linspace(0, 1, h)[:, None]*np.ones((1, w_)); x = np.linspace(-1, 1, w_)[None]*np.ones((h, 1)); sky = blend([(0, "#ff9a5a"), (.10, "#d8683f"), (.26, "#6a3f58"), (.52, "#1f2a4c"), (1, "#070b18")], y); R = np.random.default_rng(47); n = 900; i, j = (R.random(n)**.8*h*.72).astype(int), R.integers(0, w_, n); st_ = np.zeros((h, w_)); st_[h-1-i, j] = R.random(n)**4*2.6; sky = sky+st_[..., None]*V(1, .96, .9)*step(.25, .5, y)[..., None]; r = np.hypot((x+.52)*2, y-.66); sky = sky*(1-step(.152, .146, r)[..., None])+(lin("#c9b8a8")*(.25+.9*step(-.10, .12, (x+.52)*2*-.5+(y-.66)*.3))[..., None]*(.7+.6*fbm(h, w_, 9, 48))[..., None])*step(.152, .146, r)[..., None]; card("sky", sky, (0, 70, 16), 96, 1.0)
        steel, red, hull, lit_, warm = metal("tower", "#5a5f6a", .5), composite("red", "#d94a1c", .5, .2), composite("hull", "#e2dfd8", .35, .4), glow("lt", "#ff8a4a", 10), glow("wm", "#ffe0b0", 12)
        for i, (y_, hh, col) in enumerate(((34, 2.2, "#2a2230"), (52, 4.2, "#4a3340"))): ridge("hill%d" % i, y_, 90, -2.2, hh, 50+i, stone("hill%d" % i, col, 1), 7, 9, 220, 20, 1.2)
        sx, sy = 2.35, 13.0; lathe("ship", [(0, 13.4), (.10, 13.3), (.45, 12.2), (.78, 10.8), (.92, 9.2), (.95, 1.4), (1.12, .9), (1.12, .1), (.8, -.1), (0, -.1)], hull, (sx, sy, 0), 72); [ring_band("shipband", (sx, sy, z), np.eye(3), rr, hh, .012, m, 72) for z, rr, hh, m in ((3.0, .948, .55, composite("nv", "#1f2a44", .4, .3)), (6.2, .944, .16, red), (8.9, .930, .30, red))]; ring_band("shiplight", (sx, sy, 1.32), np.eye(3), .97, .04, .02, lit_, 72); boxes("port", [(sx-.40+.27*k, sy-.90+.12*abs(k-1.5), 9.9) for k in range(4)], (.07, .05, .10), warm)
        for a in np.arange(4)*math.pi/2+.5: tube("fin_", [(sx+1.0*math.cos(a), sy+1.0*math.sin(a), 1.6), (sx+1.75*math.cos(a), sy+1.75*math.sin(a), -.5)], .13, red); lathe("nozzle", [(.22, 0), (.42, -.6), (.36, -.6), (.18, 0)], steel, (sx+.55*math.cos(a), sy+.55*math.sin(a), .0), 32)
        def tower(x0, y0, w, top, m, red_=1):                                                        # a lattice: four posts, a ring and two braces a bay
            q = [(x0+a*w, y0+b*w) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; boxes("tpost", [(a, b, top/2-.4) for a, b in q], (.07, .07, top/2+.4), m); bay = 1.5
            for k in range(int(top/bay)):
                z = k*bay; [tube("tring", [(*q[i], z), (*q[(i+1) % 4], z)], .042, m) for i in range(4)]; [tube("tbrace", [(*q[i], z), (*q[(i+1) % 4], z+bay)], .030, m) for i in (0, 1, 3)]
            balls("tlamp", [(x0-w, y0-w-.05, z) for z in np.arange(1.2, top, 3)], .075, lit_, 14)
        tower(4.75, 13.0, .72, 14.5, red); [boxes("swing", [(3.75, 13.0, z)], [(.55, .22, .10)], red) for z in (4.2, 7.7, 10.6)]; tower(-5.6, 17, .8, 11, steel); tower(-9.5, 24, .9, 14, steel)
        boxes("bay", [(-3.6, 9.2, .55), (-6.2, 10.5, .85)], [(1.0, 1.2, .95), (1.2, 1.4, 1.25)], composite("shed", "#3a4256", .5, .2)); boxes("window", [(-4.3+.35*k, 7.98, .95) for k in range(5)]+[(-6.9+.4*k, 9.08, 1.35) for k in range(4)], (.12, .015, .14), warm); lathe("tank", [(0, 1.5), (.5, 1.35), (.78, .8), (.78, -.3), (0, -.3)], hull, (-1.7, 11.5, .1), 48); [tube("pipe", spline([(-1.7, 11.0, .05+.12*k), (.2, 10.8, -.15+.12*k), (1.5, 12.2, .1+.14*k)], 14), .05, steel) for k in range(3)]
        P = np.stack([sx+R.normal(0, 1.4, 60), sy-1.2+R.normal(0, .8, 60), -.6+np.abs(R.normal(0, .55, 60))], 1); [haze("#ffd0a8", (sx+dx, sy-1.6, .1), 5.0, 2.0, .7, .7) for dx in (-1.6, 1.2)]; haze("#c86a48", (0, 24, .6), 60, 5, .7, .7); lamp((sx-1.5, sy-3.5, .5), (sx, sy, 6), 900, 1.2, "#ffd0a0"); lamp((sx+2.5, sy-3.0, .5), (sx, sy, 9), 700, 1.2, "#ff9a60")
        pad = Mat("pad", "#3d3f47", .5, .2); pad.shade(pad.noise(2, 8), .6, 1.3); pad.bump(pad.noise(20, 6), .004); boxes("ground", [(0, 22, -.62)], [(50, 24, .1)], pad.m); boxes("lane", [(-1.0+.35*k, 4.2+1.4*k, -.51) for k in range(7)], (.10, .34, .008), glow("ln", "#ff5a1f", 4)); dk = Mat("deck", "#4a4d57", .4, .5); dk.shade(dk.noise(3, 8), .6, 1.3); floor(dk.m, 1.75, .45, glow("ring", "#ff7a3a", 3)); t = np.linspace(.15, math.pi-.15, 40)
        for h_ in (.50, .95): tube("rail", np.stack([1.72*np.cos(t), .10+1.72*np.sin(t), 0*t+h_], 1), .022, red)
        [tube("stanchion", [(1.72*math.cos(k), .10+1.72*math.sin(k), 0), (1.72*math.cos(k), .10+1.72*math.sin(k), .96)], .020, steel) for k in np.linspace(.15, math.pi-.15, 8)]
    lights = [((-1.7, -2.1, 2.3), 100, .8, "#fff0e0"), ((1.7, 1.4, 2.2), 210, .7, "#ff8a50"), ((2.1, -1.9, 1.2), 22, 1.5, "#8fa8e0"), ((-1.8, 1.3, 2.4), 110, .7, "#8fb0ff")]
    return gantry, lights, dict(amb=("#454a60", .5))


# ---------------------------------------------------------------- The Attendants: we kept you alive, we may stay
def attendants():
    """Eleven, First Steward: the eleventh of the ship's own machines, with a face its makers gave it so that whoever woke would see one. A made head, worn plates, hands that have turned forty thousand valves."""
    S = "#cfd8de"; B = Body({-1: ((-.310, -.020, 1.120), (-.115, -.262, 1.075)), 1: ((.310, .035, 1.120), (.325, -.130, .905))}, wide=1.02, deep=.90, hips=.94, arm=.92, slope=-.006, leg=.92, foot=1.0, rise=.028, skirt=(.50, .16), legs={-1: ((-.098, -.030, .502), (-.108, .010), (-.18, -1)), 1: ((.098, -.030, .502), (.108, .010), (.18, -1))})
    seam_ = (.42, .46, .52); H = Head((0, -.040, 1.664), (-.05, .06, -.09), 1.10, wide=.94, long=1.08, skull=1.02, jaw=.96, chin=.94, cheek=.96, nose=.97, nose_w=.94, bridge=1.05, lips=.88, upper=.85, lower=.92, bow=.7, mouth=.94, eye=1.20, lid=.34, tilt=-.03, smile=.20, brow=.70, brow_a=-.12, age=0, ears=.60, lift=(3.4, 1.4), grin=(.2, 1.8), beam=(.94, 1.08), brow_w=.95, form=1).build(S, "#4aa3ff", "#9fb0ba", flush=0, marks=[([(-.0330, -.0200), (-.0360, -.0480), (-.0300, -.0800), (-.0220, -.0990)], .0010, seam_, .95), ([(.0330, -.0200), (.0360, -.0480), (.0300, -.0800), (.0220, -.0990)], .0010, seam_, .95), ([(.0, .0420), (.0, .0780)], .0010, seam_, .95), ([(.0390, .0330), (.0520, .0280)], .0022, (.70, .72, .75), .7)]); H.brows("#59636d", .8); H.lashes(.5)
    white, gray, dark = composite("white", "#e9edf0", .34, .5), composite("gray", "#59636d", .45, .3), composite("dark", "#23282e", .5, .25); blue, soft = glow("blue", "#4aa3ff", 8), glow("soft", "#9fd0ff", 4)
    # The crown is a cast shell, worn at its edge, with one lit seam from brow to nape.
    over = lambda p: (H.scalp(H.loc(p))-.0105)*H.size; edge = lambda p: H.line(H.loc(p), .004)*H.size
    wear("crown", lambda p: np.maximum(meet(np.maximum(over(p), -over(p)-.0068), edge(p), .005), -np.maximum(np.abs(H.loc(p)[:, 0])-.0032, -.0032-over(p))), white, None, .0028, H.at-.17, H.at+.21)
    b = np.linspace(-1.05, 2.35, 60); s0 = np.stack([0*b, .012+.32*np.sin(b), .035+.32*np.cos(b)], 1).astype(np.float32); d0 = unitrows(V(0, .012, .035)-s0); q = H.out(s0); tube("crownlight", np.array([drop(over, np.array([a]), H.R@d, -.0024)[0] for a, d in zip(q, d0)]), .0026, blue)
    for s in (-1, 1): ear = H.out(np.array([[s*.0860, .014, -.002]]))[0]; M = frame(H.R@V(s, .05, 0)); lathe("earcup", [(.012, -.016), (.032, -.016), (.036, -.006), (.036, .006), (.030, .013), (.018, .014), (.016, .009), (0, .009)], gray, ear, 44, M); ring_band("earlight", ear+M[:, 2]*.0100, M, .0125, .002, .003, blue, 40)
    # A dark flexible body, ringed at the throat, under plates that have been taken off and put back many times.
    ringed = lambda p: .0028*np.sin(p[:, 2]*2*math.pi/.0135); body = undersuit(B, H, weave("sheath", None, .5, .25), lambda P: where(tint(P, "#2c3239"), "#59636d", step(.0030, .0, np.abs((P[:, 2] % .030)-.015))*(np.abs(P[:, 0]) < .15)*(P[:, 2] < 1.12)*.8), (.058, .049, .040), .008, .88, .0025)
    wear("neckwrap", lambda p: meet(np.maximum(-clear(H, p, .0115)-ringed(p)*.8, clear(H, p, .0005)), np.maximum.reduce([1.385-p[:, 2], p[:, 2]-1.498-.35*np.clip(p[:, 1]+.03, 0, .07), np.hypot(p[:, 0], p[:, 1]-.022)-.150]), .004), gray, None, .0028, (-.17, -.17, 1.36), (.17, .20, 1.56))
    trunk = lambda p: B.trunk(p)-.008; joint = lambda *d: np.min([np.abs(x) for x in d], 0)
    def chest(p): x, z = np.abs(p[:, 0]), p[:, 2]; g = joint(z-1.262+.12*x, np.where(z < 1.262, x-.062, 9), np.where(z > 1.262, x-.0, 9)); return np.maximum(fitted(trunk(p), .017-.012*step(.0045, .0012, g), .004, np.maximum.reduce([x-.158-.02*step(1.1, 1.3, z), 1.118-.30*np.maximum(0, x-.08)-z, z-1.372+.10*x]), .010), .034-np.hypot(x*1.0, (p[:, 1]+.0)*0+(z-1.420)*1.1)+.0)
    wear("front", chest, white, None, .0032, (-.26, -.36, 1.02), (.26, .30, 1.42)); neck(H, gray, .099, 1.424, 1.474, .012, t=.0075, back=.028, lit=blue)
    c, M = on(chest, 0, 1.195, .001); screen(chest, (0, -.8, 1.196), (.034, .012), [(-.72+.36*k, 0, .10, .62, blue) for k in (0, 4)]+[(-.36+.36*k, -.2, .10, .42, soft) for k in range(3)], case=gray); tag = [on(chest, x, 1.312, .0008)[0] for x in (.088, .104)]; [box("bolt", t_, (.0032, .0010, .0130), gray, .0004, frame(normal(chest, t_[None], .02)[0])@rot(0, math.pi/2)) for t_ in tag]      # two strokes: 11
    [lathe("bolt", [(0, -.003), (.0055, -.003), (.0055, .002), (.0038, .0036), (0, .0036)], gray, *(lambda cM: (cM[0], 6, cM[1]))(on(chest, s*x, z, 0)), False) for s in (-1, 1) for x, z in ((.140, 1.335), (.140, 1.180), (.030, 1.345))]
    cap_ = lambda p: np.maximum(np.minimum(fitted(B.upper(p, -1)-.010, .016, .003, np.linalg.norm((p-B.shoulder(-1)-V(-.012, 0, -.018))*V(1, 1.05, .92), axis=1)-.082, .010), fitted(B.upper(p, 1)-.010, .016, .003, np.linalg.norm((p-B.shoulder(1)-V(.012, 0, -.018))*V(1, 1.05, .92), axis=1)-.082, .010)), .166-np.abs(p[:, 0])); wear("pauldrons", cap_, white, None, .0032, (-.32, -.14, 1.24), (.32, .16, 1.48))
    pelvis = lambda p: fitted(trunk(p), .015, .004, np.maximum.reduce([p[:, 2]-1.018-.05*np.abs(p[:, 0]), .925+.10*np.maximum(0, .10-np.abs(p[:, 0]))*0-p[:, 2]]), .008); wear("belt", pelvis, white, None, .0034, (-.32, -.34, .90), (.32, .32, 1.06)); c, M = on(pelvis, 0, .975); port("buckle", c, M, .0200, gray, blue)
    for g in (-1, 1):
        el, wr = B.arms[g]; ax = unit(wr-el); L = np.linalg.norm(wr-el); fore = lambda p, g=g: sleeve(B, p, g, .058*B.arm, .049*B.arm, .040*B.arm, .0025, -.012); u = lambda p, el=el, ax=ax: (p-el)@ax
        wear("cuff", lambda p, g=g, u=u, fore=fore: fitted(fore(p), .011-.007*step(.0040, .001, np.abs(u(p)-.120)), .002, np.maximum(.052-u(p), u(p)-L+.034), .006), white, None, .0030, np.minimum(el, wr)-.09, np.maximum(el, wr)+.09); ring_band("cufflight", wr-ax*.028, frame(ax), .0410, .0040, .0016, blue, 48)
    legs = lambda p: trousers(B, p, .084, .062, .050, .96, .96, .0025); wear("suit", legs, weave("sheathleg", "#2c3239", .5, .25), None, .0038, (-.34, -.34, .05), (.34, .32, .98)); calves(B, {"seam"}); shod(B, composite("boots", "#dfe5e9", .36, .5), composite("tread", "#59636d", .6), .010, .190, .006, .002)
    for g in (-1, 1):
        k_, a, _ = B.legs[g]; hp = B.hip(g); mid = lambda p, k_=k_, a=a, hp=hp: np.where(p[:, 2] > k_[2], hp[0]+(k_[0]-hp[0])*(hp[2]-p[:, 2])/(hp[2]-k_[2]), k_[0]+(a[0]-k_[0])*(k_[2]-p[:, 2])/(k_[2]-a[2]))
        wear("thighplate", lambda p, g=g, mid=mid, hp=hp: fitted(legs(p), .012-.008*step(.0045, .0012, np.abs(p[:, 2]-.700)), .002, np.maximum.reduce([np.abs(p[:, 0]-mid(p)-g*.008)-.056, .575-p[:, 2], p[:, 2]-.800-.10*g*(p[:, 0]-hp[0]), p[:, 1]-.02]), .009), white, None, .0034, (min(hp[0], k_[0])-.12, -.26, .55), (max(hp[0], k_[0])+.12, .10, .84))
        wear("shinplate", lambda p, mid=mid, k_=k_, a=a: fitted(legs(p), .012-.008*step(.0045, .0012, np.abs(p[:, 2]-.300)), .002, np.maximum.reduce([np.abs(p[:, 0]-mid(p))-.044, .205-p[:, 2], p[:, 2]-.430, p[:, 1]-(k_[1]+a[1])/2-.02]), .008), white, None, .0032, np.minimum(a, k_)-V(.12, .22, -.06), np.maximum(a, k_)+V(.12, .12, .02))
        wear("kneeplate", lambda p, k_=k_: fitted(legs(p), .014, .002, np.maximum(np.hypot((p[:, 0]-k_[0])/.040, (p[:, 2]-k_[2])/.044)-1, (p[:, 1]-k_[1]+.01)*12)*.042, .007), gray, None, .0030, k_-V(.12, .22, .12), k_+V(.12, .10, .12))
    hands(B, S, {-1: (unit((.86, -.46, .12)), unit((.10, .34, .93))*V(1, 1, 1), dict(curl=(12, 16, 11), spread=.75, thumb=(0, -.05))), 1: (unit((.03, -.30, -.95)), (-.95, .10, -.12), dict(curl=(15, 20, 13), spread=.65, thumb=(.05, .0)))}, .92, 1.05, lin("#59636d"))

    def cabinets():
        w = Mat("case", "#b9c2c9", .38, coat=.3); w.shade(w.noise(1.6, 6), .8, 1.12); w.bump(w.noise(20, 5), .0015); wh, gr, dk = w.m, composite("grc", "#4a535c", .5, .2), metal("dk", "#262b31", .5); b1, b2, am = glow("b1", "#4aa3ff", 8), glow("b2", "#a8d8ff", 6), glow("am", "#ffc070", 8); R = np.random.default_rng(53)
        for s in (-1, 1):
            for i in range(8):                                                                       # two walls of doors, floor to roof, every one numbered and every one kept
                y = 2.7+i*1.28; x = s*2.35
                for z in (.45, 1.75, 3.05, 4.35): boxes("door", [(x+s*.35, y, z)], [(.36, .60, .61)], wh); boxes("inset", [(x-s*.015, y, z)], [(.012, .50, .51)], gr if R.random() < .16 else wh); boxes("grip", [(x-s*.045, y-.36, z)], [(.020, .018, .14)], dk); boxes("tell", [(x-s*.032, y+.30, z+.38)], [(.006, .075, .016)], b1 if R.random() < .82 else am)
                boxes("rib", [(x+s*.10, y+.64, 2.4)], [(.20, .035, 3.2)], gr); boxes("strip", [(x-s*.105, y+.64, 2.4)], [(.006, .012, 3.1)], b2 if i % 2 else gr)
        for i in range(6):                                                                           # the others, standing at charge down the middle of both sides, each in its own bay
            s = -1 if i % 2 else 1; y = 3.55+i*1.28; x = s*1.62; boxes("bay", [(x+s*.28, y, 1.0)], [(.10, .36, 1.20)], dk); lathe("stand", [(0, -.34), (.34, -.34), (.34, -.28), (.28, -.25), (0, -.25)], gr, (x, y, 0), 40); ring_band("standlight", (x, y, -.262), np.eye(3), .30, .012, .012, b1, 40)
            grow("steward", lambda p, x=x, y=y: join(np.minimum(join(ball(p, (x, y, 1.56), (.095, .110, .125)), bone(p, (x, y, 1.36), (x, y, 1.48), .045), .03), 9), join(join(ball(p, (x, y, 1.14), (.19, .125, .22)), ball(p, (x, y, .86), (.145, .115, .12)), .10), np.minimum.reduce([bone(p, (x+a*.075, y, .78), (x+a*.085, y, -.18), .078, .055) for a in (-1, 1)]+[bone(p, (x, y+a*.215, 1.27), (x, y+a*.245, .74), .050, .036) for a in (-1, 1)]), .05), .04), (x-.34, y-.36, -.30), (x+.34, y+.36, 1.75), .020, white); balls("eye_", [(x-s*.085, y-.035-.0, 1.575), (x-.03, y-.105, 1.575), (x+.03, y-.105, 1.575)], .016, b1, 12); balls("heart_", [(x, y-.128, 1.17)], .022, b1, 14)
        lathe("hub", [(1.25, -.14), (1.62, -.14), (1.70, 0), (1.62, .14), (1.25, .14), (1.20, 0), (1.25, -.14)], wh, (0, 14.2, 2.1), 90, frame((0, -1, 0))); ring_band("hubring", (0, 14.03, 2.1), frame((0, -1, 0)), 1.10, .05, .06, b1, 90); ring_band("hubring", (0, 14.03, 2.1), frame((0, -1, 0)), .55, .05, .05, b2, 70); lathe("hubcore", [(0, .1), (.50, .06), (.50, -.1), (0, -.1)], Mat("lens", "#0d2038", .08, coat=1, emit=.3).m, (0, 14.1, 2.1), 60, frame((0, -1, 0))); boxes("end", [(0, 14.6, 2.4)], [(3.2, .2, 3.6)], gr)
        for i in range(7): y = 3.0+i*1.7; boxes("roof", [(0, y, 5.25)], [(2.4, .12, .10)], gr); boxes("rooflight", [(0, y, 5.12)], [(.9, .05, .02)], glow("rl", "#dcecff", 9))
        [tube("conduit", [(s*(1.9-.13*k), 2.5, 5.02), (s*(1.9-.13*k), 14, 5.02)], .042, gr) for s in (-1, 1) for k in range(3)]; lamp((0, 6, 4.8), (0, 6, 0), 260, 2.0, "#d8e8ff"); lamp((0, 11, 3.0), (0, 0, 1), 160, 1.4, "#6ab4ff"); haze("#7fa8d0", (0, 11, 1.4), 12, 5, .55, .45)
        fl = Mat("floor", "#8d979f", .16, coat=.9); fl.shade(fl.noise(2, 6), .8, 1.1); boxes("ground", [(0, 9, -.44)], [(6, 9, .1)], fl.m); boxes("way", [(s*.95, 9, -.336) for s in (-1, 1)], [(.018, 8, .005)]*2, b1); floor(fl.m, 1.7, .33, glow("ring", "#4aa3ff", 3))
    lights = [((-1.6, -2.2, 2.4), 78, .8, "#fff4ea"), ((1.7, 1.4, 2.2), 180, .7, "#5aaeff"), ((2.1, -2.0, 1.2), 14, 1.5, "#b0c4d8"), ((-1.8, 1.3, 2.3), 100, .7, "#a8d4ff")]
    return cabinets, lights, dict(amb=("#4d5866", .45))


if __name__ == "__main__": ONE.main(globals())
