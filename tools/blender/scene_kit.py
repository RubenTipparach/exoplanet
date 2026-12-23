"""Rooms and landscapes for the leaders to stand in (openspec change factions).

It owns the parts a leader's scene is built from: skies painted from seeded noise, arcs and shelves, trees, leaves, and the
stage that lights and renders a scene as two plates, the place and the person. Metres, z up, the camera looks along +y.
"""
import math, os
import bpy
import numpy as np
from mathutils import Vector
from leader_kit import *


def fbm(h, w, scale, seed, octaves=5, stretch=1.0):
    """Smooth noise 0..1 from a seeded grid, `scale` cells across."""
    out = np.zeros((h, w), np.float32); amp = tot = 1.0; R = np.random.default_rng(seed); tot = 0
    for o in range(octaves):
        nx = max(2, int(scale*2**o)); ny = max(2, int(scale*2**o*h/w*stretch)); g = R.random((ny+2, nx+2)).astype(np.float32); y, x = np.linspace(0, ny, h, endpoint=False), np.linspace(0, nx, w, endpoint=False); iy, ix = y.astype(int), x.astype(int); fy, fx = y-iy, x-ix; fy, fx = (fy*fy*(3-2*fy))[:, None], (fx*fx*(3-2*fx))[None]
        out += amp*((g[iy][:, ix]*(1-fx)+g[iy][:, ix+1]*fx)*(1-fy)+(g[iy+1][:, ix]*(1-fx)+g[iy+1][:, ix+1]*fx)*fy); tot += amp; amp *= .5
    return out/tot


def blend(stops, t):
    """Colour ramp in linear light: [(t, hex), ...]."""
    t = np.asarray(t); T = [a for a, _ in stops]; C = np.array([lin(c) for _, c in stops]); return np.stack([np.interp(t, T, C[:, i]) for i in range(3)], -1)


def card(name, img, at, wide, strength=1.0, alpha=None):
    """A picture hung in the distance, giving its own light. img is (h, w, 3) linear, row 0 at the bottom."""
    h, w, _ = img.shape; im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(np.concatenate([img, (np.ones((h, w)) if alpha is None else alpha)[..., None]], -1).astype(np.float32).ravel()); im.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes["Principled BSDF"]); e = t.nodes.new("ShaderNodeEmission"); x = t.nodes.new("ShaderNodeTexImage"); x.image = im; e.inputs[1].default_value = strength; t.links.new(x.outputs[0], e.inputs[0]); out = t.nodes["Material Output"]
    if alpha is None: t.links.new(e.outputs[0], out.inputs[0])
    else: tr = t.nodes.new("ShaderNodeBsdfTransparent"); k = t.nodes.new("ShaderNodeMixShader"); t.links.new(x.outputs[1], k.inputs[0]); t.links.new(tr.outputs[0], k.inputs[1]); t.links.new(e.outputs[0], k.inputs[2]); t.links.new(k.outputs[0], out.inputs[0])
    H = wide*h/w; x, y, z = at; o = put(name, [(x-wide/2, y, z-H/2), (x+wide/2, y, z-H/2), (x+wide/2, y, z+H/2), (x-wide/2, y, z+H/2)], [(0, 1, 2, 3)], m, smooth=False); uv = o.data.uv_layers.new(); uv.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); o.visible_shadow = False; return o


def haze(col, at, wide, tall, strength, dense=.5, peak=.35):
    """A bank of lit air: thick at `peak` of its height, gone at its edges."""
    h, w = 64, 128; v = np.linspace(0, 1, h)[:, None]; u = np.linspace(-1, 1, w)[None]; a = np.exp(-((v-peak)/.28)**2)*(1-u**6)*dense*(.7+.6*fbm(h, w, 5, 9)); a = a*np.minimum(1, np.minimum(v, 1-v)*8); return card("haze", np.broadcast_to(lin(col), (h, w, 3)), at, wide, strength, np.clip(a*np.ones((h, w)), 0, 1)) if tall is None else _scaled(col, at, wide, tall, strength, a, h, w)


def _scaled(col, at, wide, tall, strength, a, h, w):
    o = card("haze", np.broadcast_to(lin(col), (h, w, 3)), (0, 0, 0), wide, strength, np.clip(a, 0, 1)); o.scale = (1, 1, tall/(wide*h/w)); o.location = at; return o


def boxes(name, C, H, mat, col=None, yaw=None):
    """Many boxes as one mesh: centres (n,3), half sizes (n,3), a colour each."""
    C, H = np.asarray(C, float), np.broadcast_to(np.asarray(H, float), (len(C), 3)); s = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float); v = s[None]*H[:, None]
    if yaw is not None: a = np.broadcast_to(np.asarray(yaw, float), len(C))[:, None]; v = np.stack([v[..., 0]*np.cos(a)-v[..., 1]*np.sin(a), v[..., 0]*np.sin(a)+v[..., 1]*np.cos(a), v[..., 2]], -1)
    v = (v+C[:, None]).reshape(-1, 3); q = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); f = (q[None]+8*np.arange(len(C))[:, None, None]).reshape(-1, 4); o = put(name, v, f, mat, np.repeat(np.asarray(col), 8, 0) if col is not None else None, smooth=False); return o


def arc(name, c, r0, r1, z0, z1, a0, a1, mat, n=48):
    """A curved step or beam between two radii and two heights; angles from +y, radians."""
    a = np.linspace(a0, a1, n); ring = lambda r, z: np.stack([c[0]+r*np.sin(a), c[1]+r*np.cos(a), np.full(n, z)], 1); v = np.concatenate([ring(r0, z0), ring(r1, z0), ring(r1, z1), ring(r0, z1)]); f = [(k*n+i, k*n+i+1, ((k+1) % 4)*n+i+1, ((k+1) % 4)*n+i) for k in range(4) for i in range(n-1)]+[(0, n, 2*n, 3*n), (n-1, 4*n-1, 3*n-1, 2*n-1)]; return put(name, v, f, mat, smooth=False)


def leaf(name, base, d, up, L, W, mat, curl=.35, lobes=0, n=14, thick=.004):
    """A leaf as a closed blade: a raised midrib, a drooping tip, optional lobes on its edge."""
    d = unit(d); s = unit(np.cross(d, up)); up = np.cross(s, d); t = np.linspace(0, 1, n); w = W*np.sin(np.pi*np.clip(t, 0, 1)**.75)**.8*(1+(.35*np.sin(t*lobes*2*math.pi) if lobes else 0))+.001; mid = np.asarray(base)+np.outer(t*L, d)+np.outer(-curl*L*t*t, up); top, bot = [], []
    for k in (-1, -.5, 0, .5, 1): top.append(mid+s*(w*k)[:, None]+np.outer(W*.22*abs(k)*np.ones(n)+thick*(1-abs(k)), up)); bot.append(mid+s*(w*k)[:, None]+np.outer(W*.22*abs(k)*np.ones(n)-thick*(1-abs(k))-.0004, up))
    v = np.concatenate(top+bot[::-1]); m = 10; f = [(k*n+i, k*n+i+1, ((k+1) % m)*n+i+1, ((k+1) % m)*n+i) for k in range(m) for i in range(n-1)]; f += [tuple(k*n for k in range(m)), tuple(k*n+n-1 for k in range(m))[::-1]]; return put(name, v, f, mat)


def ridge(name, y, wide, base, high, seed, mat, scale=4, deep=6, cols=220, rows=26, sharp=1.0):
    """A line of hills across the view, `deep` metres front to back."""
    N = fbm(rows, cols, scale, seed, 6); t = np.linspace(0, 1, rows)[:, None]; z = base+high*(N**sharp)*np.sin(np.pi*np.clip(t, 0, 1)*.5)**.8-high*.2*(1-t); x = np.broadcast_to(np.linspace(-wide/2, wide/2, cols)[None], N.shape); v = np.stack([x, np.broadcast_to(y+deep*t, N.shape), z], -1).reshape(-1, 3); f = [(i*cols+j, i*cols+j+1, (i+1)*cols+j+1, (i+1)*cols+j) for i in range(rows-1) for j in range(cols-1)]; return put(name, v, f, mat)


def balls(name, C, R, mat, n=10):
    """Many small spheres as one mesh."""
    u, a = np.linspace(0, math.pi, n//2+1), np.arange(n)*2*math.pi/n; s = np.stack([np.outer(np.sin(u), np.cos(a)), np.outer(np.sin(u), np.sin(a)), np.repeat(np.cos(u)[:, None], n, 1)], -1).reshape(-1, 3); C = np.asarray(C, float); R = np.broadcast_to(np.asarray(R, float), len(C)); v = (s[None]*R[:, None, None]+C[:, None]).reshape(-1, 3); q = np.array([(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(n//2) for j in range(n)]); return put(name, v, (q[None]+len(s)*np.arange(len(C))[:, None, None]).reshape(-1, 4), mat)


def floor(mat, r=1.7, drop=1.4, trim=None, y=.10):
    """The ground a figure stands on: a round of `mat` with its top at zero, eased at the edge, with an inlaid ring."""
    o = lathe("floor", [(0, -drop), (r*.97, -drop), (r*.97, -.05), (r, -.035), (r, -.012), (r-.012, 0), (0, 0)], mat, (0, y, 0), 96, None, False)
    if trim: [arc("inlay", (0, y), a, a+w, .0004, .0024, 0, 2*math.pi, trim, 160) for a, w in ((r*.60, .014), (r*.64, .045), (r*.90, .02))]
    return o


def lamp(at, aim, watts, size, col, kind="AREA"):
    l = bpy.data.lights.new("l", kind); l.energy = watts; l.color = lin(col)
    if kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new("l", l); o.location = at
    if aim is not None: o.rotation_euler = (Vector(aim)-Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o); return o


def shoot(person, place, out, amb=("#334", .3), size=(1920, 1080), samples=64, look=(0, 0, .955), eye=(0, -5.2, 1.32), high=2.26, blur=4.0, exposure=0.0, plates=True):
    """Render the place without the person (their shadow stays) and the person without the place, to be layered on the page. The whole figure is in the frame, crown to
    sole; the person's plate has 1.6 times the place's pixels, because their face is a small part of it."""
    sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 24; sc.cycles.sample_clamp_indirect = 4; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False; r.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = exposure; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*lin(amb[0]), 1); b.inputs[1].default_value = amb[1]
    c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); sc.camera = o; o.location = eye; o.rotation_euler = (Vector(look)-Vector(eye)).to_track_quat("-Z", "Y").to_euler(); dist = (Vector(look)-Vector(eye)).length; c.sensor_width = 36; c.lens = 36*dist/(high*size[0]/size[1]); c.dof.use_dof = True; c.dof.focus_distance = dist-.10; c.dof.aperture_fstop = blur; c.clip_end = 900
    r.resolution_x, r.resolution_y = size; r.image_settings.color_mode = "RGBA"
    def take(show, hide, path, clear):
        for x in show: x.visible_camera = True
        for x in hide: x.visible_camera = False
        r.film_transparent = clear; r.image_settings.file_format = "PNG"; r.filepath = path; bpy.ops.render.render(write_still=True)
    if plates: take(place, person, out+"-place.png", False)
    if plates is True:
        r.resolution_x, r.resolution_y = (round(x*1.6) for x in size); r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .24, .76, 0, 1; take(person, place, out+"-person.png", True)
    if not plates: take(person+place, [], out+".png", False)
