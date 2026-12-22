"""Exoplanet's low-poly colonists: one leader per faction, sculpted from a table (openspec change factions).

It owns docs/mockups/people/<faction>.png (a rendered portrait) and docs/mockups/lib/people.js (each figure as quantised
geometry for the pages). Every body, face, garment and head of hair is ours, sculpted as distance fields by sculpt.py:
no MakeHuman, no scan, no bought body (owner, 2026-12-22). Mining Mike's pipeline rules still hold: the table is the
source, the same table gives the same bytes, and a figure over its triangle budget fails the build. Clothes and gear are
offsets of the body they sit on, so nothing floats and nothing pokes through.

Run: /opt/blender/blender -b --factory-startup -P tools/blender/build_colonists.py -- [--samples N] [faction ...]
"""
import base64, json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sculpt import V, ball, bone, path, slab, join, cut, meet, step, mirror, mesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F = json.load(open(os.path.join(ROOT, "data/factions.json")))["factions"]
BUDGET = 19000

# One row a person. Lengths are multiples of an average adult's unless marked; no field stands for a people or a place.
FACE = dict(wide=1, long=1, jaw=1, chin=1, nose=1, nose_w=1, bridge=1, lips=1, eye=1, eye_gap=1, tilt=0.0, brow=1, cheek=1, age=0.0, beard=0.0)
BODY = dict(tall=1.72, shoulders=1, hips=1, bust=0.0, bulk=1, coat=0.0, hood=0, sash=0, pads=0, high_collar=0, pose="rest", hair="crop")
PEOPLE = {
    "charter": dict(brow=.62, wide=.97, jaw=0.86, chin=.84, nose=0.84, nose_w=1.12, lips=1.44, cheek=1.15, eye=1.16, age=.35, tall=1.74, shoulders=.93, hips=1.05, bust=.8, coat=.55, sash=1, pose="hip", hair="bun"),
    "understory": dict(brow=.62, wide=.95, long=1.02, jaw=0.84, chin=.84, nose=0.81, bridge=.95, lips=1.15, eye=1.16, tilt=.05, tall=1.66, shoulders=.90, hips=1.02, bust=.6, hood=1, pose="hold", hair="curls"),
    "halden": dict(wide=1.07, long=.98, jaw=1.16, chin=1.15, nose=1.08, nose_w=1.1, brow=1.25, lips=.9, eye=.95, tall=1.80, shoulders=1.10, bulk=1.12, pads=1, beard=1.0, age=.3, pose="hip", hair="crop"),
    "watch": dict(wide=.98, long=1.05, jaw=1.05, chin=1.05, nose=1.06, nose_w=1.18, lips=1.18, brow=1.15, cheek=1.2, eye=.94, age=1.0, tall=1.84, shoulders=1.02, bulk=.95, coat=1.0, high_collar=1, pose="behind", hair="shaved"),
    "archive": dict(brow=.62, wide=.96, long=1.03, jaw=0.85, chin=.84, nose=0.97, bridge=1.15, lips=1.24, eye=1.16, tilt=.04, age=.5, tall=1.64, shoulders=.89, hips=1.03, bust=.7, coat=1.15, hood=1, pose="hold", hair="long"),
    "tidewright": dict(wide=1.05, jaw=1.06, chin=1.0, nose=.93, nose_w=1.05, bridge=.82, lips=1.05, eye=.95, tilt=.10, cheek=1.1, tall=1.75, shoulders=1.06, bulk=1.04, pose="rest", hair="topknot"),
    "quorum": dict(brow=.62, wide=.93, long=1.05, jaw=0.84, chin=.84, nose=0.86, nose_w=.88, bridge=1.05, lips=1.06, eye=1.16, cheek=1.25, tall=1.78, shoulders=.92, hips=.95, bust=.4, coat=.35, high_collar=1, pose="behind", hair="shaved"),
}


def lin(hexc, k=1.0):
    c = [int(hexc[i:i+2], 16)/255*k for i in (1, 3, 5)]
    return np.array([min(1, x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c], np.float32)


class Head:
    """A head in its own metres: origin between the ears, face toward -y, up +z, about 0.235 from chin to crown."""
    def __init__(s, **k): s.k = {**FACE, **k}

    def local(s, p):  # undo the face's own proportions, so one sculpt serves them all
        k = s.k; q = p.copy(); low = step(.03, -.07, p[:, 2]); q[:, 0] = p[:, 0]/(k["wide"]*(1+(k["jaw"]-1)*low)); q[:, 2] = np.where(p[:, 2] < 0, p[:, 2]/k["long"], p[:, 2]); return q

    def eye(s): return (.0315*s.k["eye_gap"], -.0705, .000)

    def skin(s, p):
        k = s.k; q = mirror(s.local(p)); ex, ey, ez = s.eye(); a = k["age"]
        d = ball(q, (0, .016, .040), (.0745, .092, .083)); d = join(d, ball(q, (0, -.026, .018), (.063, .064, .062)), .03)
        d = join(d, ball(q, (0, -.032, -.045), (.054, .056, .062)), .035)
        d = join(d, bone(q, (.047, .004, -.052), (.010, -.066, -.096*(.5+.5*k["chin"])), .019, .0165*k["chin"]), .032)
        d = join(d, ball(q, (0, -.077, -.097), (.017*k["chin"], .013, .013)), .020)
        d = join(d, ball(q, (.043, -.055, -.022), (.021, .017*k["cheek"], .015)), .032)
        d = join(d, bone(q, (.012, -.084, .0195), (.047, -.066, .021), .0078*k["brow"], .0075), .020)                    # brow
        d = cut(d, ball(q, (ex, -.0925, ez), (.0185, .0150, .0118)), .013)                                               # sockets
        d = cut(d, ball(q, (.060, -.066, -.060), (.014, .013, .022)), .034)                                     # under the cheekbone
        n = k["nose"]; w = k["nose_w"]; tip = -.0905-.0165*n
        d = join(d, bone(q, (0, -.0835-.004*(k["bridge"]-1)*4, .010), (0, tip+.003, -.0275), .0066*k["bridge"], .0074*(.5+.5*w)), .012)
        d = join(d, ball(q, (0, tip, -.0300), (.0088*w, .0085, .0078)), .009)
        d = join(d, ball(q, (.0112*w, tip+.0125, -.0325), (.0062*w, .0088, .0062)), .0065)
        d = cut(d, ball(q, (.0068*w, tip+.0095, -.0392), (.0032*w, .0050, .0036)), .0025)
        d = join(d, ball(q, (0, -.074, -.058), (.030, .0215, .021)), .020)                                                 # the mouth's mound
        L = k["lips"]; d = join(d, path(q, [(0, -.0962, -.0545), (.007, -.0957, -.0530), (.0215, -.0858, -.0585)], [.0040*L, .0042*L, .0016]), .0050)
        d = join(d, path(q, [(0, -.0948, -.0640), (.010, -.0932, -.0634), (.0205, -.0860, -.0594)], [.0050*L, .0046*L, .0016]), .0050)
        d = cut(d, path(q, [(0, -.0998, -.0586), (.010, -.0975, -.0586), (.0238, -.0870, -.0596)], [.0014, .0013, .0010]), .0032)
        d = cut(d, ball(q, (0, -.0985, -.0445), (.0030, .0040, .0070)), .005)                                              # philtrum
        d = cut(d, ball(q, (0, -.0925, -.0755), (.014, .0050, .0045)), .010)                                               # over the chin
        if a: d = cut(d, bone(q, (.0165*w, -.088, -.034), (.0275, -.078, -.062), .0007*a+.0001), .007); d = cut(d, bone(q, (.018, -.0855, -.0115), (.040, -.0745, -.0145), .0006*a), .005)
        er = q-V(.0755, .012, -.010); er = np.stack([er[:, 0]*.92-er[:, 1]*.38, er[:, 0]*.38+er[:, 1]*.92, er[:, 2]], 1)
        ear = ball(er, (.004, .004, .0), (.0060, .0170, .0300)); ear = cut(ear, ball(er, (.0100, .001, .003), (.0060, .0105, .0200)), .005)
        d = join(d, ear, .008)
        eb = np.linalg.norm(q-V(ex, ey, ez), axis=1); t = s.k["tilt"]; gap = .0046*k["eye"]*np.sqrt(np.clip(1-((q[:, 0]-ex)/.0150)**2, 0, 1)); zc = ez-.0008+t*(q[:, 0]-ex)
        lid = np.maximum(eb-.0142, np.where(q[:, 1] < ey+.004, gap-np.abs(q[:, 2]-zc-.0004), 0)); d = join(d, lid, .0035)
        neck = join(bone(q, (0, .026, -.070), (0, .050, -.185), .0500*(.15+.85*k["jaw"]), .0560*(.4+.6*k["jaw"])), bone(q, (.052, .022, -.050), (.012, -.012, -.178), .0120, .0100), .024)
        return join(d, neck, .024)

    def eyes(s, p): q = mirror(s.local(p)); return np.linalg.norm(q-V(*s.eye()), axis=1)-.0125

    def scalp(s, p): q = mirror(s.local(p)); return join(ball(q, (0, .016, .040), (.0745, .092, .083)), ball(q, (0, -.022, .024), (.063, .064, .064)), .03)

    def hair(s, p, style):
        """Hair is one mass laid on the scalp, combed into locks by ridges that follow how it falls."""
        q = mirror(s.local(p)); base = s.scalp(p); x, y, z = q.T; line = .062+.35*(np.abs(x)/.07)**2*-.10; side = step(.030, .062, np.abs(x))
        front = np.where(y < -.02, line+.0015*np.sin(p[:, 0]*90)-z, -1)                                                    # above the brow only
        temple = np.maximum(-z+.004, -(y+.030))*0+np.where((y >= -.02) & (y < .012), .018-z+(-y)*1.3, -1); nape = np.where(y >= .012, -.062-z-.35*(y-.012), -1)
        out = np.maximum.reduce([front, temple, nape]); ang = np.arctan2(p[:, 0], -(p[:, 1]-.016)); rise = np.arctan2(p[:, 2]-.04, np.hypot(p[:, 0], p[:, 1]-.016))
        over = np.arctan2(p[:, 0], p[:, 2]-.005); comb = lambda n, a: a*(np.abs(np.sin(over*n+1.7*np.sin(p[:, 1]*28+p[:, 0]*20)))+.5*np.sin(over*n*2.7+p[:, 1]*60))        # combed from the brow back
        if style == "shaved": return meet(base-.0022, out, .003)
        if style == "crop": return meet(base-.0100-comb(7, .0040)-.017*step(.03, .10, z)*step(.05, -.07, y)-.004*np.sin(p[:, 0]*50+1), out, .012)
        if style == "topknot":
            d = meet(base-.0090-comb(11, .0026), out, .010); return join(d, ball(p, (0, .058, .118), (.026, .028, .022))-.002*np.sin(p[:, 0]*260+p[:, 2]*200), .014)
        if style == "bun":
            d = meet(base-.0150-comb(9, .0030)-.008*step(.02, .10, z), out, .010); return join(d, ball(p, (0, .112, .085), (.046, .040, .044))-.0024*np.sin(rise*22+ang*3), .016)
        if style == "curls":
            c = .0075*np.sin(p[:, 0]*125+1)*np.sin(p[:, 1]*118)*np.sin(p[:, 2]*122+2); low = np.where(y >= .000, -.090-z, out); return meet(base-.024-.008*step(0, .09, z)-c, np.maximum(low, front+.006), .012)
        fall = path(q, [(.060, .012, .040), (.074, .024, -.050), (.076, .010, -.150)], [.028, .028, .017]); back = ball(q, (0, .055, -.055), (.078, .046, .125))       # long
        d = join(join(meet(base-.0135-comb(8, .0026), out, .010), fall, .03), back, .03); return d-.0024*np.sin(ang*17+p[:, 2]*22)

    def paint(s, p, col, hair_col, shaved):
        """The skin's colour at each point: lips, brows, warm cheeks and nose, a shadowed socket, stubble or a beard."""
        k = s.k; q = mirror(s.local(p)); ex, ey, ez = s.eye(); c = np.repeat(col[None], len(p), 0); mixin = lambda c, t, w: c*(1-w[:, None])+np.asarray(t, np.float32)*w[:, None]
        warm = np.clip(1-np.linalg.norm((q-V(.043, -.066, -.030))/V(.024, .03, .018), axis=1), 0, 1)+np.clip(1-np.linalg.norm((q-V(0, -.105, -.030))/V(.014, .02, .012), axis=1), 0, 1); c = mixin(c, col*V(1.22, .84, .78), np.clip(warm, 0, 1)*.5)
        c = mixin(c, col*V(.62, .50, .50), step(.0205, .0150, np.linalg.norm(q-V(ex, ey-.004, ez), axis=1))*.22)
        u = path(q, [(0, -.0985, -.0545), (.007, -.0980, -.0530), (.0215, -.0880, -.0585)], [.0030, .0034, .0006]); l = path(q, [(0, -.0975, -.0645), (.010, -.0955, -.0636), (.0205, -.0880, -.0594)], [.0044, .0040, .0006]); c = mixin(c, col*V(.86, .46, .46), step(.0022, -.0006, np.minimum(u, l)-.0012*(k["lips"]-1)*4)*.85)
        bt = np.clip((q[:, 0]-.0125)/.036, 0, 1); bz = .0205+.0065*np.sin(bt*2.3)-.004*bt; br = np.abs(q[:, 2]-bz)-(.0036-.0022*bt)*k["brow"]; on = (q[:, 0] > .0115) & (q[:, 0] < .0500) & (q[:, 1] < -.045); c = mixin(c, hair_col*.85, np.where(on, step(.0016, -.0010, br), 0)*.92)
        eb = np.linalg.norm(q-V(ex, ey, ez), axis=1); gap = .0046*k["eye"]*np.sqrt(np.clip(1-((q[:, 0]-ex)/.0150)**2, 0, 1)); up = q[:, 2]-(ez-.0008+k["tilt"]*(q[:, 0]-ex)); lash = step(.0165, .0150, eb)*step(.0026, .0006, np.abs(up-gap-.0004)); c = mixin(c, hair_col*.35, lash*.9)
        fuzz = np.zeros(len(p)); jawz = step(-.026, -.050, q[:, 2])*step(.030, .004, q[:, 1])*step(-.118, -.100, q[:, 2]); lips = step(.0050, .0015, np.minimum(u, l)); fuzz = jawz*(1-lips)*k["beard"]*.75
        if shaved:                                                                                                          # a close crop is colour on the scalp, with a soft edge
            y, zz = q[:, 1], q[:, 2]; edge = np.where(y < -.02, zz-.064+.45*np.maximum(np.abs(q[:, 0])-.025, 0), np.where(y < .012, zz-.018+y*1.3, zz+.058)); fuzz = np.maximum(fuzz, step(-.004, .006, edge)*.82*(np.abs(q[:, 0]) < .0755))
        return mixin(c, hair_col*.8, fuzz)

    def eye_paint(s, p):
        q = mirror(s.local(p))-V(*s.eye()); r = np.hypot(q[:, 0]-.0004, q[:, 2]); c = np.repeat(V(.72, .70, .66)[None], len(p), 0); c[r < .0062] = (.10, .055, .03); c[(r < .0050)] = (.17, .10, .05); c[r < .0028] = (.004, .004, .004); return c


class Figure:
    """A standing body in metres, feet on z = 0, facing -y. Joints first; flesh, cloth and gear are fields round them."""
    def __init__(s, k):
        s.k = k = {**BODY, **k}; S = s.S = k["tall"]/1.75; sh, hp, b = k["shoulders"], k["hips"], k["bulk"]; s.lean = .012
        s.neck = V(0, .016, 1.475)*S; s.head = V(0, -.018, 1.640)*S
        sx, hx = .176*sh, .088*hp; s.sh = {-1: V(-sx, .014, 1.402)*S, 1: V(sx, .014, 1.402)*S}; s.hip = {-1: V(-hx, .01, .925)*S, 1: V(hx, .01, .925)*S}
        arm = {"rest": ((.250, .045, 1.125), (.262, -.055, .895), (0, -.25, -1)), "hip": ((.355, .085, 1.190), (.205, -.045, 1.045), (-.75, -.35, -.55)), "behind": ((.262, .120, 1.150), (.120, .185, .985), (-.9, .10, -.25)), "hold": ((.240, .010, 1.130), (.075, -.185, 1.150), (-.95, -.25, .10))}
        side = {"rest": ("rest", "rest"), "hip": ("rest", "hip"), "behind": ("behind", "behind"), "hold": ("rest", "hold")}[k["pose"]]
        s.elb, s.wri, s.dir = {}, {}, {}
        for i, sg in enumerate((-1, 1)):
            e, w, d = arm[side[i]]; off = (sh-1)*.17; s.elb[sg] = V(sg*(e[0]+off), e[1], e[2])*S; s.wri[sg] = V(sg*(w[0]+off*(.4 if side[i] != "rest" else 1)), w[1]+(.012 if sg > 0 and side[i] == "behind" else 0), w[2]+(.03 if sg > 0 and side[i] == "behind" else 0))*S; d = V(sg*d[0], d[1], d[2]); s.dir[sg] = d/np.linalg.norm(d)
        s.knee = {-1: V(-.100, -.012, .505)*S, 1: V(.118, -.030, .505)*S}; s.ank = {-1: V(-.108, .026, .085)*S, 1: V(.150, .000, .085)*S}; s.toe = {-1: V(-.18, -1, 0), 1: V(.34, -1, 0)}

    def torso(s, p):
        k, S = s.k, s.S; q = mirror(p/S); sh, hp, b = k["shoulders"], k["hips"], k["bulk"]; w = 1-.10*(k["bust"] > 0)
        d = ball(q, (0, .012, 1.290), (.158*sh*w*(.6+.4*b), .108*b*w, .165)); d = join(d, ball(q, (0, .006, 1.160), (.140*w*b, .100*b, .130)), .06); d = join(d, ball(q, (0, .000, 1.050), (.134*w*b, .098*b, .100)), .06)
        d = join(d, ball(q, (0, .010, .950), (.158*hp, .112, .100)), .06); d = join(d, ball(q, (.070*hp, .052, .925), (.080, .080, .082)), .05)
        d = join(d, bone(q, (.050, .022, 1.425), (.172*sh, .014, 1.398), .052, .058*b), .06); d = join(d, bone(q, (0, .030, 1.500), (.085*sh, .030, 1.415), .054, .040), .05)
        d = join(d, ball(q, (.082*sh, -.052, 1.305), (.078, .048, .055)), .05)
        if k["bust"]: d = join(d, ball(q, (.068, -.078, 1.270), (.058, .042*k["bust"]+.020, .056)), .040)
        return d*S

    def limbs(s, p):
        S, b, sl = s.S, s.k["bulk"], .86 if s.k["bust"] else .97; out = []
        for g in (-1, 1):
            a = bone(p, s.sh[g], s.elb[g], .058*b*sl*S, .043*b*sl*S); m = (s.sh[g]*.55+s.elb[g]*.45); a = join(a, ball(p, m+V(0, -.012, 0), (.046*b, .050*b, .080)), .03)
            f = bone(p, s.elb[g], s.wri[g], .043*b*S, .030*S); f = join(f, ball(p, s.elb[g]*.7+s.wri[g]*.3, .046*b*S), .03); out.append(join(a, f, .012))
        return out

    def legs(s, p):
        S, b, h = s.S, .5+.5*s.k["bulk"], s.k["hips"]; out = []
        for g in (-1, 1):
            t = bone(p, s.hip[g], s.knee[g], .090*h*S, .057*b*S); c = bone(p, s.knee[g], s.ank[g], .054*b*S, .038*S); c = join(c, ball(p, s.knee[g]*.68+s.ank[g]*.32+V(0, .022, 0), (.052*b, .054*b, .115)), .04); out.append(join(t, c, .02))
        return out

    def folds(s, p, z0, amp, f=1.0):
        """Creases where cloth bunches: rings that wander, strongest at z0's joint."""
        a = np.arctan2(p[:, 1], p[:, 0]); return amp*np.exp(-((p[:, 2]-z0)/.055)**2)*np.sin(p[:, 2]*150*f+2.2*np.sin(a*3+p[:, 0]*25)+p[:, 1]*30)

    def suit(s, p):
        """Jacket and trousers as worn: the body let out, bunched at the joints, blended where sleeve meets shoulder."""
        S = s.S; t = s.torso(p)-.010; arms = [a-.0115 for a in s.limbs(p)]; legs = [l-.0125 for l in s.legs(p)]
        for i, g in enumerate((-1, 1)):
            arms[i] = arms[i]-s.folds(p, s.elb[g][2], .0032)-.006*np.exp(-(np.linalg.norm(p-s.wri[g]*.88-s.elb[g]*.12, axis=1)/.035)**2)
            legs[i] = legs[i]-s.folds(p, s.knee[g][2], .0036, .8)-s.folds(p, .30*S, .0040, .9)
        up = t-s.folds(p, 1.075*S, .0028, .8); lo = join(legs[0], legs[1], .012); lo = join(t, lo, .045); d = np.minimum(up, lo); d = join(d, arms[0], .035); d = join(d, arms[1], .035); return d

    def coat(s, p):
        """The jacket's skirt: a bell of cloth from the belt, open at the front, as long as the table says (1 = to the knee)."""
        S = s.S; z = p[:, 2]/S; end = .985-.46*s.k["coat"]; t = np.clip((1.06-z)/.56, 0, 1); rx, ry = (.150*s.k["hips"]+.135*t)*S, (.118+.120*t)*S; a = np.arctan2(p[:, 1]-.012, p[:, 0]); r = 1+.050*t*np.sin(a*9+.6*np.sin(a*2))
        k = np.hypot(p[:, 0]/rx, (p[:, 1]-.012)/ry); d = np.abs((k/r-1)*np.minimum(rx, ry))-.0075; slit = (.010+.16*t)*S-np.abs(p[:, 0]); d = np.where(p[:, 1] < 0, np.maximum(d, slit), d); return np.maximum(np.maximum(d, (end-z)*S), (z-1.075)*S)

    def boots(s, p):
        S = s.S; out = None
        for g in (-1, 1):
            a, t = s.ank[g], s.toe[g]/np.linalg.norm(s.toe[g]); heel = V(a[0], a[1], .046)-t*.052; ball_ = V(a[0], a[1], .040)+t*.105; toe = V(a[0], a[1], .036)+t*.158
            d = bone(p, a+V(0, .002, .165), a, .0585*S, .0480*S); d = join(d, bone(p, heel, ball_, .040, .046), .045); d = join(d, bone(p, ball_, toe, .045, .036), .03); d = join(d, np.abs(np.linalg.norm((p-a-V(0, .002, .165))/V(1, 1, 1.6), axis=1)-.052)-.010, .012)
            sole = np.minimum(bone(p, heel, ball_, .045, .053), bone(p, ball_, toe, .052, .042)); sole = np.maximum(np.maximum(sole, p[:, 2]-.024), -p[:, 2]); d = np.minimum(np.maximum(d, .012-p[:, 2]), sole); out = d if out is None else np.minimum(out, d)
        return out

    def gloves(s, p):
        """Hands with a curled, relaxed grip: a palm, four fingers of two bones each, and a thumb, under one glove."""
        S = s.S*1.02; out = None
        for g in (-1, 1):
            w, d = s.wri[g], s.dir[g]; near = np.linalg.norm(p-w-d*.07, axis=1) < .20; r = np.full(len(p), 9., np.float32); q = p[near]
            if len(q):
                inn = np.cross(d, V(0, -1, 0) if abs(d[1]) < .6 else V(0, 0, 1)); fw = V(0, -1, 0)-d*(V(0, -1, 0)@d); fw = fw if np.linalg.norm(fw) > .3 else V(0, 0, 1)-d*d[2]; fw = fw/np.linalg.norm(fw); pn = np.cross(d, fw)*-g; pn = pn/np.linalg.norm(pn)
                pt = lambda u, f, n: w+(d*u+fw*f+pn*n)*S
                h = join(bone(q, pt(-.045, 0, 0), pt(.010, 0, 0), .040*S, .031*S), bone(q, pt(.030, .016, 0), pt(.078, .024, 0), .0185*S, .0150*S), .02); h = join(h, bone(q, pt(.026, -.012, 0), pt(.074, -.022, 0), .0190*S, .0140*S), .024); h = join(h, bone(q, pt(.030, .0, .0), pt(.076, .0, 0), .0180*S, .0150*S), .022)
                for i, (f, L) in enumerate(((.029, .92), (.010, 1.0), (-.009, .95), (-.027, .78))):
                    c = .10+.10*i; h = join(h, path(q, [pt(.080, f, 0), pt(.080+.032*L, f*1.04, .012+.010*c), pt(.080+.050*L, f*1.02, .034+.010*c), pt(.080+.046*L, f, .052)], np.array([.0100, .0095, .0088, .0078])*S), .006)
                h = join(h, path(q, [pt(.022, .024, .004), pt(.052, .046, .016), pt(.078, .046, .030)], np.array([.0135, .0110, .0090])*S), .012); cuff = np.abs(bone(q, pt(-.040, 0, 0), pt(-.010, 0, 0), .043*S, .041*S))-.0045; h = np.minimum(h, np.maximum(cuff, np.abs((q-w)@d+.026)-.017)); r[near] = h
            out = r if out is None else np.minimum(out, r)
        return out

    # Gear: each piece is a band of space just off the suit, cut to its outline, so its back is the chest's own shape.
    def gear(s, p, base):
        S, k = s.S, s.k; z = p[:, 2]/S; x = np.abs(p[:, 0])/S; y = p[:, 1]/S; T = base; out = {}
        rough = lambda box, lo, hi, r=.008: meet(np.maximum(lo-T, T-hi), box, r)
        out["dark"] = rough(np.abs(z-1.045)-.019, -.004, .0085, .004); out["acc"] = rough(np.maximum(np.maximum(x-.030, np.abs(z-1.045)-.023), y), .002, .0140, .005)
        box = lambda cx, cz, hx, hz: np.maximum(np.abs(p[:, 0]/S-cx)-hx, np.abs(z-cz)-hz); front = lambda b: np.maximum(b, y+.0)
        out["dark"] = np.minimum(out["dark"], rough(front(box(0, 1.225, .066, .046)), -.004, .030, .012)); out["acc"] = np.minimum(out["acc"], rough(front(box(.026, 1.236, .024, .016)), .022, .0335, .004)); out["sec2"] = np.minimum(rough(front(box(-.030, 1.244, .016, .008)), .022, .0325, .003), rough(front(box(-.030, 1.217, .016, .008)), .022, .0325, .003))
        strap = np.abs(x-(.088+.02*step(1.25, 1.42, z)))-.0125; out["dark"] = np.minimum(out["dark"], rough(np.maximum(strap, 1.055-z), -.004, .0075, .004))
        for g in (-1, 1): out["dark"] = np.minimum(out["dark"], rough(np.maximum(np.abs(p[:, 0]/S-g*.178*k["hips"])-.09, np.abs(np.abs(z-.955)-0)-.040)*0+np.maximum(np.maximum(np.abs(z-.965)-.042, np.abs(p[:, 1]/S+.005)-.036), .10-g*p[:, 0]/S), -.002, .036, .014)) if not k["coat"] else out["dark"]
        pk = slab(p/S, (0, .175, 1.270), (.122, .068, .165), .034, -.04)*S; pk = np.minimum(pk, np.maximum(slab(p/S, (0, .175, 1.270), (.132, .055, .022), .018, -.04)*S, -1)); bot = bone(p, V(-.085, .185, 1.065)*S, V(.085, .185, 1.065)*S, .036*S); out["sec"] = join(cut(pk, T-.002, .006), bot, .010); out["pri"] = np.minimum.reduce([bone(p, V(g*.068, .225, 1.16)*S, V(g*.068, .225, 1.38)*S, .0255*S) for g in (-1, 1)])
        ring = p-(s.neck+V(0, .004, -.012)*S); ring = np.stack([ring[:, 0], ring[:, 1]*.98-ring[:, 2]*.20, ring[:, 2]*.98+ring[:, 1]*.20], 1); rr = np.hypot(ring[:, 0], ring[:, 1]*1.02); hc = .050*k["high_collar"]
        if not k["hood"]: out["acc"] = np.minimum(out["acc"], np.hypot(np.maximum(np.abs(rr-.094*S)-.004, 0), np.maximum(np.abs(ring[:, 2]-.012)-.007, 0))-.006)
        gasket = np.abs(rr-(.090+.30*np.clip(-ring[:, 2]-.006, 0, .1))*S+.0018*np.sin(ring[:, 2]*420))-.0060; out["sec"] = out["sec"] if k["hood"] else np.minimum(out["sec"], np.maximum(np.maximum(gasket, ring[:, 2]-.008), -.058-ring[:, 2]))
        if hc: col = np.abs(rr-(.080+.10*np.clip(ring[:, 2], 0, 1))*S)-.0055; notch = .030-np.abs(p[:, 0])+.30*(ring[:, 2]-.02); out["pri"] = np.minimum(out["pri"], np.maximum.reduce([col, ring[:, 2]-hc-.012*np.sin(np.arctan2(ring[:, 1], ring[:, 0])), -.02-ring[:, 2], np.where(ring[:, 1] < 0, notch, -1)]))
        if k["pads"]: 
            for g in (-1, 1): out["sec"] = np.minimum(out["sec"], meet(np.maximum(-.002-T, T-.022), np.linalg.norm((p-s.sh[g]-V(g*.030, 0, .012))/V(1, 1.05, .95), axis=1)-.088, .012))
        if k["sash"]:
            n = V(.62, 0, .78); u = (p/S-V(0, 0, 1.225))@n; sa = rough(np.abs(u)-.034-.003*np.sin(p[:, 2]*70), -.004, .0125, .006); out["acc"] = np.minimum(out["acc"], sa)
        if k["hood"]:
            h = p-(s.neck+V(0, .012, -.018)*S); a = np.arctan2(h[:, 1], h[:, 0]); R = np.hypot(h[:, 0]/1.10, h[:, 1]); drop = -.030*step(.02, -.10, h[:, 1])+.018*step(0, .1, h[:, 1])
            hd = np.hypot(R-(.086+.018*step(0, .1, h[:, 1]))*S, (h[:, 2]-drop)*.72)-(.032+.010*step(-.02, .10, h[:, 1]))*S-.0040*np.sin(a*5+h[:, 2]*85+2*np.sin(a*2))
            out["pri"] = np.minimum(out["pri"], hd)
        return out


def seam(o, seams, paint):
    """Cut a low-poly garment along the planes where its colours meet, then give each face one colour and its own corners."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for co, no, x0, x1 in seams:
        faces = [x for x in bm.faces if any(x0 < v.co.x < x1 for v in x.verts)]; geom = faces+list({e for x in faces for e in x.edges})+list({v for x in faces for v in x.verts}); bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=.0008)
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.faces.ensure_lookup_table(); mid = np.array([x.calc_center_median()[:] for x in bm.faces], np.float32); col = paint(mid); seen, V2, C2, F2 = {}, [], [], []
    for x, c in zip(bm.faces, col):
        t = []
        for v in x.verts:
            key = (v.index if v.index >= 0 else id(v), v.co.x, v.co.y, v.co.z, *np.round(c, 3))
            if key not in seen: seen[key] = len(V2); V2.append(v.co[:]); C2.append(c)
            t.append(seen[key])
        F2.append(t)
    bm.free(); me = bpy.data.meshes.new(o.name); me.from_pydata(V2, [], F2); o.data = me; o["region"] = np.array(C2, float).ravel().tolist()


def build(f, fine=False):
    """One leader as a mesh. `fine` is the portrait's sculpt; without it, the low-poly figure the pages load."""
    L, C, k = f["leader"], f["colors"], PEOPLE[f["id"]]; pri, sec, acc = lin(C["primary"]), lin(C["secondary"]), lin(C["accent"]); dark, rubber, skin, hairc = lin("#22262a"), lin("#2e3236"), lin(L["skin"]), lin(L["hair_color"])
    H = Head(**{a: b for a, b in k.items() if a in FACE}); G = Figure({a: b*(.93 if a == 'shoulders' else 1) for a, b in k.items() if a in BODY}); S = G.S; style = G.k["hair"]; hs = S*1.07; loc = lambda p: (p-G.head)/hs
    whole = lambda p: np.minimum.reduce([G.suit(p), H.skin(loc(p))*hs]+([H.hair(loc(p), style)*hs] if style != 'shaved' else []))
    bpy.ops.wm.read_factory_settings(use_empty=True); parts = []
    def add(name, field, lo, hi, h, budget, paint, rough=.7, seams=()):
        v, fc = mesh(field, lo, hi, h); me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], fc); me.validate(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        if not fine:
            n = sum(len(x.vertices)-2 for x in me.polygons)
            if n > budget: m = o.modifiers.new("d", "DECIMATE"); m.ratio = budget/n; me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me2
        if seams and not fine: seam(o, seams, paint)                                                                      # colours end on real edges
        me = o.data; P = np.array([x.co[:] for x in me.vertices], np.float32)
        if not len(P): bpy.data.objects.remove(o); return
        N = np.array([x.normal[:] for x in me.vertices], np.float32); c = np.array(o['region']).reshape(-1, 3) if 'region' in o else paint(P)
        ao = np.clip(np.minimum(whole(P+N*.030)/.030, 1), 0, 1)*.5+np.clip(whole(P+N*.010)/.010, 0, 1)*.5; c = np.clip(c*(.45+.55*ao)[:, None], 0, 1)
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.concatenate([c, np.full((len(c), 1), rough)], 1).astype(np.float32).ravel()); parts.append(o)
    flat = lambda c: (lambda P: np.repeat(np.asarray(c, np.float32)[None], len(P), 0))
    hd = G.head; q = 1 if fine else 1.6; hl, hh = hd+V(-.11, -.135, -.235)*S, hd+V(.11, .135, .145)*S
    add("head", lambda p: H.skin(loc(p))*hs, hl, hh, .0016 if fine else .0026, 4200, lambda P: H.paint(loc(P), skin, hairc, style == "shaved"), .55)
    add("eyes", lambda p: H.eyes(loc(p))*hs, hd+V(-.06, -.09, -.02)*S, hd+V(.06, -.045, .02)*S, .0012 if fine else .0022, 500, lambda P: H.eye_paint(loc(P)), .15)
    grain = lambda P: hairc[None]*(.92+.22*np.sin(np.arctan2(P[:, 0], P[:, 2]-G.head[2])*46+P[:, 1]*40))[:, None]
    if style != "shaved": add("hair", lambda p: H.hair(loc(p), style)*hs, hl, hd+V(.12, .17, .165)*S, .0020 if fine else .0034, 1500, grain, .6)
    def cloth(P):
        z = P[:, 2]/S; c = np.repeat(pri[None], len(P), 0); T = G.torso(P); arm = np.minimum(*G.limbs(P)); e = .004 if fine else .0005; mix = lambda c, t, d: c+(np.asarray(t, np.float32)-c)*step(e, -e, d)[:, None]
        c = mix(c, pri*.52, np.maximum(z-1.04, np.minimum(*G.legs(P))-arm)); c = mix(c, sec*.85, 1.375+.10*np.abs(P[:, 0])-z)
        for g in (-1, 1):
            c = mix(c, dark*1.6, np.linalg.norm(P-G.knee[g]-V(0, -.05, 0), axis=1)-.070); m = G.elb[g]*.55+G.sh[g]*.45; ax = (G.elb[g]-G.sh[g])/np.linalg.norm(G.elb[g]-G.sh[g]); c = mix(c, acc, np.maximum(np.maximum(np.abs((P-m)@ax)-.012, arm-T), .10-np.abs(P[:, 0])))
        return c if not fine else c*(.93+.10*np.sin(P[:, 0]*37+P[:, 2]*21)*np.sin(P[:, 1]*31))[:, None]
    cuts = [((0, 0, 1.375*S), (.10*g*S, 0, -1), min(0, g), max(0, g)) for g in (-1, 1)]+[((0, 0, 1.04*S), (0, 0, 1), -.16, .16)]
    for g in (-1, 1):
        ax = (G.elb[g]-G.sh[g])/np.linalg.norm(G.elb[g]-G.sh[g]); m = G.elb[g]*.55+G.sh[g]*.45
        for u in (-.012, .012): cuts.append((tuple(map(float, m+ax*u)), tuple(map(float, ax)), .10 if g > 0 else -1, 1 if g > 0 else -.10))
    bl, bh = V(-.46, -.27, .0), V(.46, .30, 1.50*S)
    add("suit", lambda p: np.maximum(G.suit(p), np.maximum(p[:, 2]-1.482*S, .17-p[:, 2])), V(-.44, -.25, .12), V(.44, .25, 1.50*S), .0052 if fine else .0085, 4200, cloth, .85, cuts)
    if G.k["coat"]: add("coat", G.coat, V(-.33, -.27, .40), V(.33, .29, 1.10*S), .0045 if fine else .0072, 1100, lambda P: np.where(((P[:, 2]/S < 1.005-.46*G.k["coat"]))[:, None], acc[None]*.9, pri[None]), .85, [((0, 0, (1.005-.46*G.k["coat"])*S), (0, 0, 1), -1, 1)])
    add("boots", G.boots, V(-.32, -.24, 0), V(.32, .14, .34), .0045 if fine else .0072, 900, lambda P: np.where((P[:, 2] < .025)[:, None], rubber[None]*.6, dark[None]*1.25), .5)
    add("gloves", G.gloves, V(-.46, -.30, .68), V(.46, .33, 1.34), .0036 if fine else .0050, 1200, flat(rubber*1.3), .6)
    memo = {}
    def gear(p, name):
        key = (len(p), *p[0], *p[-1])
        if key not in memo: memo[key] = G.gear(p, G.suit(p))
        return memo[key].get(name, np.full(len(p), 9., np.float32))
    for name, c, n in (("dark", dark*1.4, 700), ("acc", acc, 500), ("sec", sec, 1000), ("pri", pri*1.15, 700), ("sec2", sec, 150)): add(name, lambda p: gear(p, name), V(-.27, -.24, .86), V(.27, .31, 1.62*S), .0036 if fine else .0056, n, flat(c), .5)
    for o in bpy.data.objects: o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); ob = parts[0]; ob.name = f["id"]; me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for x in me.polygons: x.use_smooth = True
    return ob, {"head": (tuple(G.head+V(0, 0, -.045)), None)}


def portrait(f, ob, bones, samples):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.film_transparent = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    m = bpy.data.materials.new("m"); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]; bs.inputs["Subsurface Weight"].default_value = .06; bs.inputs["Subsurface Scale"].default_value = .02
    a = m.node_tree.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"; m.node_tree.links.new(a.outputs[0], bs.inputs["Base Color"]); m.node_tree.links.new(a.outputs[1], bs.inputs["Roughness"]); ob.data.materials.append(m)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .42, .5, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
    head = Vector(bones["head"][0]); aim = head+Vector((0, 0, -.055))
    for loc, e, size, c in [((-1.4, -1.8, 1.2), 95, .8, (1, .86, .72)), ((1.6, 1.0, .9), 130, .5, lin(f["colors"]["accent"])), ((1.8, -1.6, .1), 16, 1.6, (.6, .75, 1))]:
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; l.color = c; o = bpy.data.objects.new("l", l); o.location = head+Vector(loc)
        o.rotation_euler = (head-o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    cam = bpy.data.cameras.new("c"); cam.lens = 84; co = bpy.data.objects.new("c", cam); co.location = aim+Vector((-.55, -1.42, .06))
    co.rotation_euler = (aim-co.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(co); sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = 560, 700
    sc.render.filepath = os.path.join(ROOT, "docs/mockups/people", f["id"]+".png"); bpy.ops.render.render(write_still=True)


def pack(ob):
    """Positions in millimetres (int16, y up), linear colours (8 bits), triangle indices (uint16), each base64."""
    me = ob.data; V = np.array([v.co[:] for v in me.vertices]); mm = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)*1000
    col = np.array([c.color[:3] for c in me.color_attributes["Col"].data]); idx = np.array([p.vertices[:] for p in me.polygons], np.uint16)
    e = lambda a: base64.b64encode(a.tobytes()).decode()
    return {"tris": len(idx), "pos": e(mm.round().astype("<i2")), "col": e((np.clip(col, 0, 1)**(1/2.2)*255).round().astype(np.uint8)), "idx": e(idx.astype("<u2"))}


def main():
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; samples = 64
    if "--samples" in args: i = args.index("--samples"); samples = int(args[i+1]); del args[i:i+2]
    js = os.path.join(ROOT, "docs/mockups/lib/people.js"); head = "// Written by tools/blender/build_colonists.py. Never edited by hand.\nwindow.EXO_PEOPLE = "
    out = json.loads(open(js).read()[len(head):].rstrip(";\n")) if os.path.exists(js) else {}
    for f in F:
        if (args and f["id"] not in args) or os.path.exists(os.path.join(ROOT, "docs/mockups/people", f["id"]+".json")): continue
        ob, bones = build(f); n = len(ob.data.polygons); assert len(ob.data.vertices) < 65536 and n <= BUDGET, f"{f['id']}: {n} triangles is over {BUDGET}"; row = pack(ob); print("BUILT", f["id"], n, "triangles")
        ob, bones = build(f, True); portrait(f, ob, bones, samples)
        parts = os.path.join(ROOT, "docs/mockups/people", f["id"]+".json"); json.dump(row, open(parts, "w"))                   # joined below, so leaders can be built side by side
    for f in F:
        part = os.path.join(ROOT, "docs/mockups/people", f["id"]+".json")
        if not args and os.path.exists(part): out[f["id"]] = json.load(open(part)); os.remove(part)
    if args: return
    open(js, "w").write(head+json.dumps(out, sort_keys=True)+";\n")


main()
