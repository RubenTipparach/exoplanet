// The alien world as the player sees it: one continuous ground grown from the hex map, its liquid, sky, haze, plant
// life and overlays. Every mockup that shows ground uses this file. Needs THREE (r147 global) and EXO (core.js).
(function () {
  'use strict';
  const C = EXO, T = THREE, SQ3 = Math.sqrt(3);
  const lerp = (a, b, t) => a + (b - a) * t;
  const col = (h) => new T.Color(h).convertSRGBToLinear();

  // Shared shader text. The hash is PCG on unsigned integers; the hex functions match core.js (tests/core.test.mjs).
  const GLSL = `
    uint pcg(uint v){ uint s=v*747796405u+2891336453u; uint w=((s>>((s>>28u)+4u))^s)*277803737u; return (w>>22u)^w; }
    float h2(ivec2 p){ return float(pcg(uint(p.x)+pcg(uint(p.y))))/4294967295.; }
    float h3(ivec3 p){ return float(pcg(uint(p.x)+pcg(uint(p.y)+pcg(uint(p.z)))))/4294967295.; }
    float vn(vec2 p){ vec2 i=floor(p),f=p-i; f=f*f*(3.-2.*f); ivec2 k=ivec2(i); return mix(mix(h2(k),h2(k+ivec2(1,0)),f.x),mix(h2(k+ivec2(0,1)),h2(k+ivec2(1,1)),f.x),f.y); }
    float fb(vec2 p){ float s=0.,a=.5; for(int i=0;i<4;i++){ s+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p; a*=.5; } return s/.9375; }
    vec4 hexCell(float x,float y){ float r=y/1.5; float q=x/1.7320508-r*.5; float s=-q-r; float a=floor(q+.5); float b=floor(r+.5); float c=floor(s+.5); float dq=abs(a-q); float dr=abs(b-r); float ds=abs(c-s); if(dq>dr&&dq>ds) a=-b-c; else if(dr>ds) b=-a-c; float gx=abs(x-1.7320508*(a+b*.5)); float gy=abs(y-1.5*b); return vec4(a+floor(b*.5),b,.8660254-max(gx,gx*.5+gy*.8660254),0.); }`;
  // hexCell is the one cell for the pick, the grid and the outline: column, row, distance to the cell's edge.
  const OVER = `
    uniform sampler2D uOver,uSee; uniform vec4 uGrid; uniform float uGridOn; uniform vec3 uGridCol;
    vec3 overlay(vec3 c, vec2 p, out float lit){
      vec4 hc=hexCell(p.x,p.y); ivec2 h=ivec2(hc.xy)+ivec2(uGrid.zw); ivec2 sz=ivec2(uGrid.xy); lit=1.; float e=hc.z;
      if(h.x<0||h.y<0||h.x>=sz.x||h.y>=sz.y) return c;
      vec4 o=texelFetch(uOver,h,0); vec4 s=texelFetch(uSee,h,0);
      float w=fwidth(e)*1.2; float line=1.-smoothstep(.012,.012+w+.012,e);
      c=mix(c,uGridCol,line*uGridOn*s.g);
      if(o.a>0.){ float rim=1.-smoothstep(.05,.10+w,e); vec3 oc=o.rgb*o.rgb; c=mix(c,oc,mix(o.a>.8?.05:.26*o.a,o.a*.95,rim)); }
      lit=s.r; return c; }`;
  const FOGV = `varying vec3 vW;`;

  /** A river's hex corners drawn as one flowing course: a curve through their midpoints, swinging as it goes. */
  function meander(rv, S) { if (rv.length < 2) return rv; const mid = [rv[0]]; for (let i = 0; i + 1 < rv.length; i++) mid.push({ x: (rv[i].x + rv[i + 1].x) / 2, z: (rv[i].z + rv[i + 1].z) / 2 }); mid.push(rv[rv.length - 1]); const cv = new T.CatmullRomCurve3(mid.map((c) => new T.Vector3(c.x, 0, c.z)), false, 'centripetal'), n = rv.length * 6, out = []; for (let i = 0; i <= n; i++) { const c = cv.getPoint(i / n), t = cv.getTangent(i / n), k = 0.34 * (C.noise(c.x * 0.8, c.z * 0.8, S + 61) - 0.5) * Math.sin(Math.PI * i / n); out.push({ x: c.x - t.z * k, z: c.z + t.x * k }); } return out; }

  /**
   * The coast: signed distance to the waterline in hexes, land positive, on the ground's own grid. The hexes' land and
   * water are blurred until their corners are gone, so a shore is one curve; every hex centre stays on its own side.
   */
  function coast(map, nx, nz, X, Z, step) {
    const S = C.fork(map.seed, 'coast'), N = (nx + 1) * (nz + 1), F = new Float32Array(N), D = new Float32Array(N).fill(1e9), QX = new Float32Array(N), QZ = new Float32Array(N), at = (i, j) => j * (nx + 1) + i;
    for (let j = 0, k = 0; j <= nz; j++) for (let i = 0; i <= nx; i++, k++) { const x = X(i), z = Z(j), jx = x + 0.62 * (C.noise(x * 0.62, z * 0.62, S) - 0.5) + 0.14 * (C.noise(x * 1.9, z * 1.9, S + 2) - 0.5), jz = z + 0.62 * (C.noise(x * 0.62, z * 0.62, S + 1) - 0.5) + 0.14 * (C.noise(x * 1.9, z * 1.9, S + 3) - 0.5), [q, r] = C.at(jx, jz); let sw = 0, f = 0; const add = (t) => { if (!t) return; const d2 = (jx - t.x) ** 2 + (jz - t.z) ** 2, w = Math.max(0, 1 - d2 / 3.2) ** 3; sw += w; f += t.liquid ? -w : w; }; add(map.get(q, r)); for (const [a, b] of C.DIRS) add(map.get(q + a, r + b)); F[k] = sw ? f / sw : -1; }
    const R = Math.max(1, Math.round(0.17 / step)), tmp = new Float32Array(N); for (let pass = 0; pass < 2; pass++) { for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { let a = 0; for (let d = -R; d <= R; d++) a += F[at(C.clamp(i + d, 0, nx), j)]; tmp[at(i, j)] = a / (2 * R + 1); } for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { let a = 0; for (let d = -R; d <= R; d++) a += tmp[at(i, C.clamp(j + d, 0, nz))]; F[at(i, j)] = a / (2 * R + 1); } }
    const seed = (k, i, j, x, z) => { const d = Math.hypot(X(i) - x, Z(j) - z); if (d < D[k]) { D[k] = d; QX[k] = x; QZ[k] = z; } };
    for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const a = at(i, j); for (const [di, dj] of [[1, 0], [0, 1], [1, 1], [-1, 1]]) { const ii = i + di, jj = j + dj; if (ii < 0 || ii > nx || jj > nz) continue; const b = at(ii, jj); if (F[a] > 0 === F[b] > 0) continue; const u = F[a] / (F[a] - F[b]), x = X(i + di * u), z = Z(j + dj * u); seed(a, i, j, x, z); seed(b, ii, jj, x, z); } }
    const pull = (i, j, ii, jj) => { if (ii < 0 || jj < 0 || ii > nx || jj > nz) return; const b = at(ii, jj); if (D[b] < 1e8) seed(at(i, j), i, j, QX[b], QZ[b]); };
    for (let n = 0; n < 2; n++) { for (let j = 0; j <= nz; j++) { for (let i = 0; i <= nx; i++) { pull(i, j, i - 1, j); pull(i, j, i, j - 1); pull(i, j, i - 1, j - 1); pull(i, j, i + 1, j - 1); } for (let i = nx; i >= 0; i--) pull(i, j, i + 1, j); } for (let j = nz; j >= 0; j--) { for (let i = nx; i >= 0; i--) { pull(i, j, i + 1, j); pull(i, j, i, j + 1); pull(i, j, i + 1, j + 1); pull(i, j, i - 1, j + 1); } for (let i = 0; i <= nx; i++) pull(i, j, i - 1, j); } }
    for (let k = 0; k < N; k++) D[k] = Math.min(D[k], 9) * (F[k] > 0 ? 1 : -1); return D;
  }

  /** The ground's height and colours at any point, blended from the hexes round it. `D` is the coast's distance there. */
  function sampler(map) {
    const cls = map.cls, seed = map.seed, g = {}; for (const k in cls.ground) g[k] = col(cls.ground[k]); const ice = col('#dfeaf0'), nat = col(cls.props[0][2]), S = C.fork(seed, 'surface');
    const base = (t) => { const c = new T.Color(); if (t.kind === 'peak') c.copy(g.high).lerp(g.peak, 0.35); else if (t.kind === 'hill') c.copy(g.mid).lerp(g.high, 0.7); else if (t.kind === 'ice') c.copy(ice); else if (t.liquid) c.copy(g.beach).lerp(g.wet, t.kind === 'deep' ? 0.9 : 0.35); else c.copy(g.low).lerp(g.mid, C.clamp(t.h * 4, 0, 1)); if (t.shore && !t.liquid && t.kind === 'flat') c.lerp(g.beach, 0.55); if (t.marsh) c.lerp(g.wet, 0.75); if (t.native) c.lerp(nat, 0.42); if (t.cold && t.kind !== 'ice') c.lerp(ice, 0.8); return c; };
    const tc = new Map(map.list.map((t) => [t.k, base(t)])), segs = [], courses = map.rivers.map((rv) => meander(rv, S)); courses.forEach((r) => { for (let i = 0; i + 1 < r.length; i++) segs.push([r[i], r[i + 1], (i + 1) / r.length]); });
    const cell = new Map(); for (const s of segs) { const k = Math.floor((s[0].x + s[1].x) / 4) + ',' + Math.floor((s[0].z + s[1].z) / 4); (cell.get(k) || cell.set(k, []).get(k)).push(s); }
    const river = (x, z) => { let best = 9; const a = Math.floor(x / 2), b = Math.floor(z / 2); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const [p, q] of cell.get(a + i + ',' + (b + j)) || []) { const dx = q.x - p.x, dz = q.z - p.z, t = C.clamp(((x - p.x) * dx + (z - p.z) * dz) / (dx * dx + dz * dz), 0, 1); best = Math.min(best, Math.hypot(x - p.x - dx * t, z - p.z - dz * t)); } return best; };
    const out = new T.Color(), rock = g.high.clone().lerp(g.wet, 0.35);
    return {
      river, courses,
      at(x, z, wantColor, D = 9) {
        const jx = x + 0.42 * (C.noise(x * 1.1, z * 1.1, S) - 0.5) + 0.2 * (C.noise(x * 3.1, z * 3.1, S + 5) - 0.5), jz = z + 0.42 * (C.noise(x * 1.1, z * 1.1, S + 1) - 0.5) + 0.2 * (C.noise(x * 3.1, z * 3.1, S + 6) - 0.5);
        const [q, r] = C.at(jx, jz), me = map.get(q, r); if (!me) return { h: -0.6, c: out.copy(g.wet) };
        let sw = 0, h = 0, pk = 0, hl = 0, lq = 0; if (wantColor) out.setRGB(0, 0, 0); let cw = 0;
        const add = (t) => { if (!t) return; const d = Math.hypot(jx - t.x, jz - t.z), w = Math.pow(Math.max(0, 1 - d / 1.75), 3); if (!w) return; sw += w; h += w * t.h; if (t.kind === 'peak') pk += w; if (t.kind === 'hill') hl += w; if (t.liquid) lq += w; if (wantColor) { const w2 = w * w; cw += w2; const c = tc.get(t.k); out.r += c.r * w2; out.g += c.g * w2; out.b += c.b * w2; } };
        add(me); for (const [a, b] of C.DIRS) add(map.get(q + a, r + b)); h /= sw; pk /= sw; hl /= sw; lq /= sw;
        const rel = cls.relief, rg = C.ridge(x * 0.62, z * 0.62, S + 9, 5), sm = C.fbm(x * 0.9, z * 0.9, S + 20, 4) - 0.5; h += pk * rel * (1.5 * Math.pow(rg, 2.2) - 0.42) + hl * rel * (0.55 * Math.pow(C.ridge(x * 0.5, z * 0.5, S + 31, 4), 2) - 0.14) + sm * 0.10 * (1 - lq);
        if (cls.sea > 0) { // the shore: sand easing up from the waterline, a shelf easing down from it, one slope through both
          const steep = C.clamp(pk * 1.6 + hl * 0.7, 0, 1), out0 = 0.95 - 0.55 * steep; if (D > 0) { const land = Math.max(h, 0.07); h = lerp(0.005 + 0.15 * D, land, C.smooth(0.04, out0, D)); } else { const bed = Math.min(h, -0.10); h = lerp(0.005 + 0.34 * D, bed, C.smooth(0.25, 1.5, -D)); } lq = D > 0 ? 0 : 1; }
        if (cls.dunes && D > 0.5) h += (1 - pk) * 0.20 * Math.pow(1 - Math.abs(C.noise(x * 0.55 + z * 0.24, z * 0.16, S + 40) * 2 - 1), 1.6) - 0.05;
        for (const [a, b, c] of map.pits || []) { const d = Math.hypot(x - a, z - b) / c; if (d < 1.5) h += c * (d < 1 ? -0.13 * (1 - d * d) : 0) * (1 - pk) + c * 0.07 * Math.exp(-Math.pow((d - 1) / 0.14, 2)); }
        if (cls.terraces) h = h < 0.02 ? h : C.clamp(Math.round(h * 11) / 11 * 0.75 + h * 0.25, 0.02, 9);
        const rv = segs.length ? river(x + 0.16 * (C.noise(x * 2, z * 2, S + 51) - 0.5), z) : 9; if (rv < 0.42 && h > -0.05) h -= (1 - C.smooth(0.05, 0.42, rv)) * 0.13;
        if (wantColor) { out.multiplyScalar(1 / cw); if (pk + hl > 0.25) out.lerp(rock, C.clamp((pk + hl * 0.5) * (1.15 - rg * 1.3), 0, 0.75)); if (cls.sea > 0) { if (D > 0) out.lerp(g.beach, (1 - C.smooth(0.16, 0.52, D + 0.22 * (C.noise(x * 1.7, z * 1.7, S + 70) - 0.5))) * (1 - 0.8 * C.clamp(pk * 2, 0, 1))); else { out.copy(g.beach).lerp(g.wet, C.smooth(0.2, 1.8, -D)); } } if (pk > 0.3) out.lerp(g.peak, C.smooth(1.15, 1.75, h / rel) * 0.95); if (rv < 0.5) out.lerp(g.wet, 0.6 * (1 - rv / 0.5)); }
        return { h, c: out, river: rv };
      },
    };
  }

  // Past the last hexes the world sinks into dark mist (`uEdge`, the map's own box), so it never ends in a cut: there every height is misted as the floor behind it is.
  const HAZE = `uniform vec3 uFogC,uHor,uSun,uStar; uniform vec4 uEdge; uniform float uFogD,uWet; float gone(vec3 w){ vec2 o=max(max(uEdge.xy-w.xz,w.xz-uEdge.zw),0.); float l=length(o); return smoothstep(.1,4.4,l+.5*sin(w.x*.9+1.3*sin(w.z*.7))*min(1.,l)); } vec3 haze(vec3 c, vec3 w){ if(uWet>.5) return c; float go=gone(w); c=mix(c,uFogC*.16,go); vec3 v=w-cameraPosition; float d=length(v); v/=d; d*=mix(1.,(cameraPosition.y+.7)/max(cameraPosition.y-w.y,.2),go); float f=1.-exp(-pow(d*uFogD,1.55)); float low=exp(-max(w.y,0.)*1.3*(1.-go)); f=clamp(max(f*(.72+.5*low),smoothstep(34.,120.,d)),0.,1.); vec3 fc=mix(uFogC,uHor,smoothstep(20.,90.,d)); fc+=uStar*.16*pow(max(dot(v,uSun),0.),6.); c=max(mix(vec3(dot(c,vec3(.26,.62,.12))),c,1.22),0.); return mix(c,fc,f*smoothstep(3.,16.,d)); }`;
  const SKY = `uniform float uR,uClear,uDark,uSis; vec3 skyAt(vec3 d){ float y=max(d.y,0.); vec3 c=mix(uHor,uTop,pow(smoothstep(0.,.62,y),.7)); vec3 s=normalize(vec3(-.42,.20,-1.)); float a=acos(clamp(dot(d,s),-1.,1.)); c+=uStar*(.55*exp(-a*7.)+.25*exp(-a*2.2))*(.4+.6*uClear); c=mix(c,uStar*2.6,(1.-smoothstep(uR*.94,uR,a))*(.35+.65*uClear));
        ivec3 cell=ivec3(floor(d*170.)); float st=h3(cell); c+=vec3(1.)*step(.9975,st)*(h3(cell+7)*.8)*uDark*smoothstep(.02,.3,y); float cl=fb(vec2(atan(d.x,d.z)*5.+uTime*.004,d.y*16.)); c=mix(c,mix(uHor,vec3(1.),.22),smoothstep(.50,.80,cl)*smoothstep(.02,.12,y)*(1.-uDark)*.5*(1.-smoothstep(.5,.9,y)));
        for(int i=0;i<3;i++){ if(float(i)>=uSis) break; vec3 pd=normalize(vec3(.35+.42*float(i),.30-.055*float(i),-1.+.18*float(i))); float r=.034-.009*float(i); vec3 q=(d-pd*dot(d,pd))/r; float m=1.-smoothstep(.94,1.,length(q)); float li=smoothstep(-.35,.65,dot(normalize(q+pd*-sqrt(max(0.,1.-dot(q,q)))),normalize(s-pd*.4))); c=mix(c,mix(uTop,uHor,.35+.5*li)+uStar*.30*li,m*(.35+.5*uClear)); }
        return c; }`;
  // Waves as slopes: seven scales of noise, each turned, stretched and drifting its own way, so no line or tile repeats.
  // Never straight wave trains: crossed sines read as stripes. Each scale fades out before it is finer than a pixel.
  const WAVES = `vec2 vg(vec2 p){ vec2 i=floor(p),f=p-i; ivec2 c=ivec2(i); vec2 u=f*f*f*(f*(f*6.-15.)+10.),d=30.*f*f*(f*(f-2.)+1.); float a=h2(c),b=h2(c+ivec2(1,0)),e=h2(c+ivec2(0,1)),k=a-b-e+h2(c+ivec2(1,1)); return d*vec2(b-a+k*u.y,e-a+k*u.x); }
    vec2 waves(vec2 p,float t,float px){ vec2 g=vec2(0.),w=(vec2(vn(p*.31+5.),vn(p*.27-3.))-.5)*1.8; float f=.62,a=.072; for(int i=0;i<7;i++){ float an=.75+float(i)*2.4; vec2 d=vec2(cos(an),sin(an)),n=vec2(-d.y,d.x); vec2 q=vec2(dot(p,d)*f-t*sqrt(f)*.42,dot(p,n)*f*.84)+float(i)*17.3; vec2 s=vg(q+w); g+=(d*s.x+n*s.y*.84)*a*(1.-smoothstep(.35,1.1,px*f)); f*=1.87; a*=i<2?1.22:.93; w=vec2(-w.y,w.x)*1.1; } return g; }`;
  /** The hex with the most to look at round it: some shore, some growth, some height. Where a mockup's view opens. */
  function scenic(map) { let best = null, bs = -1; for (const t of map.list) { if (t.out || t.col < 5 || t.row < 5 || t.col > map.cols - 6 || t.row > map.rows - 6) continue; const n = map.list.filter((o) => C.distance(o, t) <= 4), f = (g) => n.filter(g).length / n.length, l = f((o) => o.liquid), s = Math.min(l, 0.3) - Math.max(0, l - 0.45) * 1.5 + Math.min(0.3, f((o) => o.native)) + 0.8 * Math.min(0.2, f((o) => o.kind === 'peak' || o.kind === 'hill')) + (f((o) => o.river) > 0 ? 0.12 : 0) + (f((o) => o.site === 'ruin') ? 0.1 : 0) - (t.liquid ? 0.1 : 0); if (s > bs) { bs = s; best = t; } } return best; }

  // ---- Plant life and stones: closed, single-sided volumes, each kind one grown form, coloured root to tip.
  function lathe(b, pts, n, c0, c1, o = {}) { // revolve [radius, height] pairs, swollen and leaned by noise
    const base = b.p.length / 3, s = o.seed || 1, lean = o.lean || [0, 0], hmax = pts[pts.length - 1][1] || 1;
    pts.forEach(([r, y], i) => { for (let k = 0; k < n; k++) { const a = (k / n) * Math.PI * 2, w = 1 + (o.rough || 0) * (C.hash(k, i, 3, s) - 0.5), u = C.clamp(y / hmax, 0, 1), f = o.fade ? o.fade(i / (pts.length - 1)) : u; b.p.push((o.x || 0) + Math.cos(a) * r * w + lean[0] * u * u, (o.y || 0) + y, (o.z || 0) + Math.sin(a) * r * w + lean[1] * u * u); b.c.push(c0.r + (c1.r - c0.r) * f, c0.g + (c1.g - c0.g) * f, c0.b + (c1.b - c0.b) * f); } });
    for (let i = 0; i + 1 < pts.length; i++) for (let k = 0; k < n; k++) { const a = base + i * n + k, d = base + i * n + ((k + 1) % n); b.i.push(a, a + n, d, d, a + n, d + n); }
  }
  function blade(b, o, c0, c1) { // a thick, keeled leaf along a curve; diamond section, so it has an edge and two faces
    const base = b.p.length / 3, n = o.n || 5, ca = Math.cos(o.a), sa = Math.sin(o.a);
    for (let i = 0; i <= n; i++) { const t = i / n, w = o.w * Math.sin(Math.PI * Math.pow(0.08 + 0.92 * t, 0.7)) * (i === n ? 0 : 1) + 0.004, th = w * 0.28, d = (o.d0 || 0) + o.len * (o.out * t + (o.curl || 0) * t * t), y = (o.y || 0) + o.len * (o.up * t - (o.droop || 0) * t * t), tw = (o.twist || 0) * t;
      for (const [u, v] of [[w, 0], [0, th], [-w, 0], [0, -th]]) { const ux = u * Math.cos(tw) - v * Math.sin(tw), vy = u * Math.sin(tw) + v * Math.cos(tw); b.p.push((o.x || 0) + ca * d - sa * ux, y + vy, (o.z || 0) + sa * d + ca * ux); const f = t * 0.85 + (v > 0 ? 0.15 : 0); b.c.push(c0.r + (c1.r - c0.r) * f, c0.g + (c1.g - c0.g) * f, c0.b + (c1.b - c0.b) * f); } }
    for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) { const a = base + i * 4 + k, d = base + i * 4 + ((k + 1) % 4); b.i.push(a, d, a + 4, d, d + 4, a + 4); }
  }
  const FLORA = {
    frond(b, c0, c1, s) { const R = C.rng(s); lathe(b, [[0.035, -0.05], [0.026, 0.12], [0.016, 0.26]], 5, c0, c0, { seed: s }); for (let i = 0; i < 6; i++) blade(b, { a: i * 1.047 + R() * 0.5, y: 0.2, len: 0.30 + R() * 0.12, w: 0.055, out: 0.75, up: 0.75, droop: 0.72, n: 4 }, c0, c1); for (let i = 0; i < 3; i++) blade(b, { a: i * 2.1 + R(), y: 0.24, len: 0.26, w: 0.035, out: 0.25, up: 1, droop: 0.15, n: 3 }, c0, c1); },
    cap(b, c0, c1, s) { const R = C.rng(s); for (const [x, z, k] of [[0, 0, 1], [0.13, 0.07, 0.62], [-0.08, 0.13, 0.45]]) lathe(b, [[0.045, -0.05], [0.032, 0.10], [0.036, 0.23], [0.05, 0.255], [0.155, 0.235], [0.175, 0.265], [0.145, 0.325], [0.075, 0.37], [0.0, 0.38]].map(([r, y]) => [r * k, y * k]), 9, c0, c1, { x, z, seed: s + k * 10, rough: 0.12, lean: [0.06 * (R() - 0.5), 0.06 * (R() - 0.5)], fade: (u) => C.smooth(0.35, 0.8, u) }); },
    bladder(b, c0, c1, s) { const R = C.rng(s); for (let i = 0; i < 4; i++) { const a = i * 1.7 + R(), k = 0.6 + R() * 0.55, d = i ? 0.09 : 0; lathe(b, [[0.03, -0.05], [0.016, 0.10], [0.014, 0.20], [0.055, 0.245], [0.092, 0.31], [0.085, 0.385], [0.045, 0.43], [0, 0.44]].map(([r, y]) => [r * k, y * k]), 7, c0, c1, { x: Math.cos(a) * d * 0.5, z: Math.sin(a) * d * 0.5, lean: [Math.cos(a) * d, Math.sin(a) * d], seed: s + i, rough: 0.1, fade: (u) => C.smooth(0.3, 0.75, u) }); } },
    ribbon(b, c0, c1, s) { const R = C.rng(s); for (let i = 0; i < 7; i++) blade(b, { a: R() * 6.28, x: (R() - 0.5) * 0.12, z: (R() - 0.5) * 0.12, y: -0.03, len: 0.32 + R() * 0.24, w: 0.024, out: 0.12 + R() * 0.2, up: 1, droop: 0.12, twist: 1.6 * (R() - 0.5) * 2, n: 5 }, c0, c1); },
    spire(b, c0, c1, s) { const R = C.rng(s); for (let i = 0; i < 5; i++) { const a = i * 2.4 + R(), k = i ? 0.35 + R() * 0.45 : 1, d = i ? 0.06 + R() * 0.07 : 0; lathe(b, [[0.052 * k + 0.012, -0.06], [0.058 * k, 0.12 * k], [0.04 * k, 0.40 * k], [0, 0.50 * k]], 5, c0, c1, { x: Math.cos(a) * d, z: Math.sin(a) * d, lean: [Math.cos(a) * d * 1.6, Math.sin(a) * d * 1.6], seed: s + i, rough: 0.45 }); } b.flat = true; },
    shard(b, c0, c1, s) { const R = C.rng(s); for (let i = 0; i < 4; i++) { const a = R() * 6.28, k = 0.45 + R() * 0.55, d = i ? 0.09 : 0; lathe(b, [[0.085 * k, -0.06], [0.095 * k, 0.05 * k], [0.06 * k, 0.24 * k], [0.028 * k, 0.32 * k], [0, 0.33 * k]], 5, c0, c1, { x: Math.cos(a) * d, z: Math.sin(a) * d, lean: [0.13 * (R() - 0.3), 0.13 * (R() - 0.5)], seed: s + i * 3, rough: 0.7 }); } b.flat = true; },
    rock(b, c0, c1, s) { const R = C.rng(s); for (let i = 0; i < 3; i++) { const k = i ? 0.35 + R() * 0.3 : 0.9; lathe(b, [[0.085 * k, -0.05], [0.115 * k, 0.03 * k], [0.10 * k, 0.09 * k], [0.05 * k, 0.13 * k], [0, 0.135 * k]], 6, c0, c1, { x: i ? (R() - 0.5) * 0.3 : 0, z: i ? (R() - 0.5) * 0.3 : 0, seed: s + i, rough: 0.6 }); } b.flat = true; },
    vent(b, c0, c1, s) { lathe(b, [[0.30, -0.06], [0.20, 0.07], [0.12, 0.17], [0.085, 0.24], [0.06, 0.235], [0.05, 0.15], [0, 0.12]], 10, c0, c1, { seed: s, rough: 0.35, fade: (u) => C.smooth(0.3, 0.7, u) }); b.flat = true; },
    ruin(b, c0, c1, s) { const R = C.rng(s); for (let i = 0; i < 9; i++) { const a = (i / 9) * 6.283, k = [1, 0.9, 0.35, 1, 0.75, 0.12, 0.95, 0.5, 1][i], x = Math.cos(a) * 0.52, z = Math.sin(a) * 0.52; lathe(b, [[0.085, -0.1], [0.062, 0.05], [0.05, 0.42 * k], [0.066, 0.60 * k + 0.05], [0.03, 0.66 * k + 0.06], [0, 0.66 * k + 0.05]], 6, c0, c1, { x, z, lean: [-Math.cos(a) * 0.30 * k, -Math.sin(a) * 0.30 * k], seed: s + i, rough: 0.12 + R() * 0.1 }); } lathe(b, [[0.24, -0.05], [0.22, 0.035], [0.16, 0.05], [0.13, 0.03], [0, 0.03]], 18, c0, c1, { seed: s }); },
    lode(b, c0, c1, s) { FLORA.shard(b, c0, c1, s); },
  };
  function floraGeometry(kind, a, z, seed) { const b = { p: [], c: [], i: [] }; FLORA[kind](b, col(a), col(z), seed); let g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(b.p, 3)); g.setAttribute('color', new T.Float32BufferAttribute(b.c, 3)); g.setIndex(b.i); if (b.flat) g = g.toNonIndexed(); g.computeVertexNormals(); return g; }

  /**
   * Build a world into `scene`. `world` is a row of data/worlds.json. Returns { group, tick, overlay, height, ... }.
   * Quality: `step` is the ground's vertex spacing in hexes (0.14 desktop, 0.2 phone).
   */
  function build(scene, map, world, opt = {}) {
    const cls = map.cls, group = new T.Group(), smp = sampler(map), m = 6.2, step = Math.max(opt.step || 0.15, Math.sqrt((map.W + m * 2.8) * (map.H + 2 * m) / (opt.most || 420000))), x0 = -m * 1.4, z0 = -m, x1 = map.W + m * 1.4, z1 = map.H + m, nx = Math.round((x1 - x0) / step), nz = Math.round((z1 - z0) / step);
    const X = (i) => x0 + (i / nx) * (x1 - x0), Z = (j) => z0 + (j / nz) * (z1 - z0), CD = cls.sea > 0 ? coast(map, nx, nz, X, Z, step) : new Float32Array((nx + 1) * (nz + 1)).fill(9);
    const P = new Float32Array((nx + 1) * (nz + 1) * 3), K = new Float32Array(P.length), H = new Float32Array((nx + 1) * (nz + 1)), I = new Uint32Array(nx * nz * 6);
    for (let j = 0, k = 0; j <= nz; j++) for (let i = 0; i <= nx; i++, k++) { const x = x0 + (i / nx) * (x1 - x0), z = z0 + (j / nz) * (z1 - z0), s = smp.at(x, z, true, CD[k]); P[k * 3] = x; P[k * 3 + 1] = H[k] = s.h; P[k * 3 + 2] = z; K[k * 3] = s.c.r; K[k * 3 + 1] = s.c.g; K[k * 3 + 2] = s.c.b; }
    // Cut into square pieces, so that on a big map only what the camera sees is drawn
    const CUT = 72, cuts = []; let fill = 0; for (let v = 0; v < nz; v += CUT) for (let u = 0; u < nx; u += CUT) { const start = fill; for (let j = v; j < Math.min(nz, v + CUT); j++) for (let i = u; i < Math.min(nx, u + CUT); i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; if ((i + j) & 1) I.set([a, c, b, b, c, d], fill); else I.set([a, d, b, a, c, d], fill); fill += 6; } cuts.push([start, fill - start]); }
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(P, 3)); geo.setAttribute('color', new T.BufferAttribute(K, 3)); geo.setIndex(new T.BufferAttribute(I, 1)); geo.computeVertexNormals();
    const height = (x, z) => { const u = C.clamp(((x - x0) / (x1 - x0)) * nx, 0, nx - 1e-3), v = C.clamp(((z - z0) / (z1 - z0)) * nz, 0, nz - 1e-3), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * (nx + 1) + i; return (H[k] * (1 - a) + H[k + 1] * a) * (1 - b) + (H[k + nx + 1] * (1 - a) + H[k + nx + 2] * a) * b; };

    let fence = null; const ways = [];
    // Overlay textures: one texel a hex. `over` is a tint; `see` is (light, grid).
    const pc = map.pad, OW = map.cols + 2 * pc, OH = map.rows + 2 * pc, over = new T.DataTexture(new Uint8Array(OW * OH * 4), OW, OH), see = new T.DataTexture(new Uint8Array(OW * OH * 4).fill(255), OW, OH); for (const t of map.list) see.image.data[((t.row + pc) * OW + t.col + pc) * 4 + 1] = t.out ? 0 : 255; over.needsUpdate = see.needsUpdate = true;
    const hTex = new T.DataTexture(Uint16Array.from({ length: H.length * 2 }, (_, i) => T.DataUtils.toHalfFloat(i & 1 ? CD[i >> 1] : H[i >> 1])), nx + 1, nz + 1, T.RGFormat, T.HalfFloatType); hTex.minFilter = hTex.magFilter = T.LinearFilter; hTex.needsUpdate = true;
    const sc = C.starColor(world.measured.star_teff_k), star = new T.Color(sc[0], sc[1], sc[2]).lerp(new T.Color(1, 0.96, 0.9), cls.turf ? 0.86 : cls.barren ? 0.74 : 0.42).convertSRGBToLinear(), fogC = col(cls.sky.fog), hor = col(cls.sky.horizon), top = col(cls.sky.top);
    const sunDir = new T.Vector3(cls.eye ? 0.25 : -0.55, cls.eye ? 1 : 0.72, 0.42).normalize(), U = { uTime: { value: 0 }, uOver: { value: over }, uSee: { value: see }, uGrid: { value: new T.Vector4(OW, OH, pc, pc) }, uGridOn: { value: opt.grid ?? 0.32 }, uGridCol: { value: new T.Color(0.02, 0.025, 0.03) }, uWet: { value: 0 }, uRefr: { value: null }, uRefl: { value: null }, uRes: { value: new T.Vector2(1, 1) }, uGlint: { value: new T.Vector3(-0.42, 0.62, -0.72).normalize() }, uFogC: { value: fogC }, uEdge: { value: new T.Vector4(-0.87, -1, map.W, map.H - 0.5) }, uHor: { value: hor }, uTop: { value: top }, uFogD: { value: 0.0125 * cls.fog + 0.002 }, uSun: { value: sunDir }, uStar: { value: star }, uH: { value: hTex }, uBox: { value: new T.Vector4(x0, z0, x1 - x0, z1 - z0) }, uCloud: { value: cls.air_bar < 0.1 ? 0 : 0.38 }, uMist: { value: cls.mist || 0 } };
    const mm = world.measured; Object.assign(U, { uR: { value: C.clamp((mm.star_radius_sun || 0.4) / (mm.orbit_au || 0.15) * 0.00465 * 2.2, 0.012, 0.11) }, uClear: { value: C.clamp(1.25 - cls.fog, 0, 1) }, uDark: { value: cls.air_bar < 0.1 ? 1 : 0 }, uSis: { value: Math.min(3, (mm.planets_in_system || 1) - 1) } });
    const v3 = (h) => { const c = col(h); return `vec3(${c.r.toFixed(4)},${c.g.toFixed(4)},${c.b.toFixed(4)})`; };
    const mat = new T.MeshStandardMaterial({ vertexColors: true, roughness: cls.cracks ? 0.55 : 0.93, metalness: 0 }); const isIce = cls.cracks || cls.eye;
    mat.customProgramCacheKey = () => 'mat' + JSON.stringify(cls); // the shader is written for this class: two worlds in one page must not share it
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + FOGV).replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=position;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + FOGV + 'uniform float uTime,uCloud;' + GLSL + OVER + HAZE + 'float gLit=1.;')
        .replace('#include <color_fragment>', `#include <color_fragment>
          vec2 p=vW.xz; float n1=fb(p*2.3),n2=fb(p*9.+n1*3.),n3=vn(p*34.); float far=smoothstep(60.,14.,distance(cameraPosition,vW));
          diffuseColor.rgb*=mix(1.,.70+.62*n1,.8); diffuseColor.rgb*=mix(1.,.72+.56*n2,.75*far+.15); diffuseColor.rgb*=mix(1.,.86+.28*n3,far);
          ${cls.turf ? `{ vec3 t0=${v3(cls.turf[0])},t1=${v3(cls.turf[1])},t2=${v3(cls.turf[2])},t3=${v3(cls.turf[3])}; float f=smoothstep(.47,.57,fb(p*.50+11.)+.35*(n2-.5)+.10*(n3-.5)); float fl=smoothstep(.56,.70,vn(p*17.+n1*4.)); vec3 red=mix(t0,t1,fl*.8*far+.12),moss=mix(t2,t3,smoothstep(.35,.65,fb(p*3.7+5.))); moss=mix(moss,t0,.55*smoothstep(.62,.72,vn(p*13.+3.))*far); vec3 tf=mix(moss,red,f)*(.62+.75*n2); diffuseColor.rgb=mix(diffuseColor.rgb,tf,.86*smoothstep(.06,.15,vW.y)*(1.-smoothstep(.42,.85,vW.y))); }` : ''}
          ${cls.dunes ? 'float rp=sin(p.x*9.+p.y*4.+fb(p*.9)*14.); diffuseColor.rgb*=1.+.07*rp*far;' : ''}
          ${cls.cracks ? 'float a=abs(fb(p*.16+7.)-.5),b=abs(fb(p*.42+31.)-.5); float ln=(1.-smoothstep(.0,.018,a))*.8+(1.-smoothstep(.0,.012,b))*.5; diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.105,.05),clamp(ln,0.,.85));' : ''}
          ${cls.liquid === 'lava' ? 'float cr=1.-smoothstep(0.,.035,abs(fb(p*1.1+3.)-.5)); float low=smoothstep(.42,.0,vW.y); gLit=cr*low;' : ''}`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor-.35*smoothstep(.06,-.05,vW.y),.15,1.);`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          { vec3 nw=inverseTransformDirection(normal,viewMatrix); float e=.03; float k0=fb(p*5.),kx=fb((p+vec2(e,0.))*5.),kz=fb((p+vec2(0.,e))*5.); float q0=vn(p*26.),qx=vn((p+vec2(.012,0.))*26.),qz=vn((p+vec2(0.,.012))*26.);
            nw=normalize(nw+vec3(k0-kx,0.,k0-kz)*2.6*far+vec3(q0-qx,0.,q0-qz)*.5*far); float slope=1.-nw.y; diffuseColor.rgb*=1.-.42*smoothstep(.12,.5,slope); normal=normalize((viewMatrix*vec4(nw,0.)).xyz); }`)
        .replace('#include <emissivemap_fragment>', cls.liquid === 'lava' ? '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=vec3(1.,.16,.02)*gLit*1.5*(.7+.3*sin(uTime*.7+vW.x));' : '#include <emissivemap_fragment>')
        .replace('#include <output_fragment>', `float cs=smoothstep(.46,.68,fb(vW.xz*.085+vec2(uTime*.018,uTime*.007))); outgoingLight*=1.-uCloud*cs; float lit; outgoingLight=overlay(outgoingLight,vW.xz,lit); float g=dot(outgoingLight,vec3(.3,.6,.1)); outgoingLight=lit<.05?uFogC*.05+.006:mix(mix(vec3(g),uFogC,.35)*.30,outgoingLight,lit); outgoingLight=haze(outgoingLight,vW);\n#include <output_fragment>`);
    };
    const ground = new T.Group(); for (const [from, n] of cuts) { const part = new T.BufferGeometry(), box = new T.Box3(), v = new T.Vector3(); part.setAttribute('position', geo.attributes.position); part.setAttribute('normal', geo.attributes.normal); part.setAttribute('color', geo.attributes.color); part.setIndex(new T.BufferAttribute(I.subarray(from, from + n), 1)); for (let i = from; i < from + n; i += 6) box.expandByPoint(v.fromArray(P, I[i] * 3)).expandByPoint(v.fromArray(P, I[i + 5] * 3)); part.boundingBox = box.expandByScalar(step * 2); part.boundingSphere = box.getBoundingSphere(new T.Sphere()); const me = new T.Mesh(part, mat); me.receiveShadow = me.castShadow = true; ground.add(me); } group.add(ground);

    // Liquid: one sheet at level zero, and ribbons for the rivers, sharing a shader.
    const wsh = `${cls.water.shallow}`, lava = cls.liquid === 'lava', meth = cls.liquid === 'methane';
    const water = (river) => new T.ShaderMaterial({ transparent: true, depthWrite: !river, polygonOffset: river, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: { ...U, uSh: { value: col(wsh) }, uDp: { value: col(cls.water.deep) } }, extensions: { derivatives: true },
      vertexShader: `varying vec3 vW; ${river ? 'attribute float along; varying float vA; attribute float side; varying float vS;' : ''} void main(){ vW=position; ${river ? 'vA=along; vS=side;' : ''} gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }`,
      fragmentShader: `uniform float uTime,uCloud; uniform sampler2D uH; uniform vec4 uBox; uniform vec3 uSh,uDp,uTop,uGlint; uniform sampler2D uRefr,uRefl; uniform vec2 uRes; varying vec3 vW; ${river ? 'varying float vA,vS;' : ''} ${GLSL}${OVER}${HAZE}${SKY}${WAVES}
        void main(){ vec2 p=vW.xz; ${river ? 'float dep=.10,sd=.75;' : 'vec2 hd=texture2D(uH,(p-uBox.xy)/uBox.zw).rg; float dep=vW.y-hd.r,sd=-hd.g; ' + (cls.sea > 0.5 ? 'vec2 bx=abs((p-uBox.xy)/uBox.zw-.5); sd=mix(sd,4.,smoothstep(.46,.5,max(bx.x,bx.y)));' : '')} if(sd<-.10) discard;
          float t=uTime; vec2 fl=${river ? 'vec2(0.)' : 'vec2(t*.10,t*.06)'}; vec2 q=${river ? 'vec2(vS*1.2,vA*3.-t*1.1)' : 'p'}; float far=smoothstep(70.,12.,distance(cameraPosition,vW));
          ${lava ? `float a=fb(q*1.3+fl*.3),c=fb(q*3.1-fl*.4+a*2.); float crust=smoothstep(.40,.60,c+.28*a-.02); float glow=1.-crust; vec3 col=mix(vec3(.02,.012,.01),mix(uDp*1.2,uSh*2.2,smoothstep(.2,1.,glow*glow)),glow); col+=uDp*.5*(1.-smoothstep(.0,.12,sd)); float al=smoothstep(-.03,.02,sd);`
            : `float amp=${meth ? '.22' : river ? '.6' : 'mix(.35,1.,smoothstep(.0,.9,sd))'}; float px=length(fwidth(p)); vec2 wv=waves(${river ? 'q*.8' : 'p'},t,px)*amp; vec3 n=normalize(vec3(-wv.x,1.,-wv.y)); vec3 v=normalize(cameraPosition-vW); float nv=max(dot(n,v),0.),fr=${meth ? '.16+.84*pow(1.-nv,2.6)' : '.035+.965*pow(1.-nv,4.2)'};
          float w0=fb(p*.42+3.),w1=fb(p*1.5+9.); float sh=sd*${meth ? '2.4' : '1.'}+.55*(w0-.5)*smoothstep(.1,.8,sd)+.16*(w1-.5)*smoothstep(.1,.6,sd);
          float k=smoothstep(.05,2.1,sh); vec3 lagoon=uSh*1.12,shelf=mix(uSh,uDp,.42)*1.05; vec3 col=mix(mix(lagoon,shelf,smoothstep(.15,.85,sh)),uDp,smoothstep(.75,2.1,sh)); col*=.86+.30*fb(p*.16+vec2(t*.01,0.)); ${river ? 'float ca=0.;' : meth || cls.liquid === 'brine' ? '' : 'float reef=smoothstep(.54,.66,fb(p*2.1+21.))*smoothstep(.18,.4,sd)*(1.-smoothstep(.8,1.25,sd)); col*=1.-.30*reef; float ca=1.-abs(2.*fb(p*4.2+vec2(t*.09,-t*.07)+fb(p*3.)*1.2)-1.);'}
          col*=.62+.5*max(dot(normalize(vec3(-wv.x*2.2,1.,-wv.y*2.2)),uSun),0.);
          ${river ? '' : `vec2 suv=gl_FragCoord.xy/uRes; float bend=min(sd,.8)*.10/max(1.,.12*distance(cameraPosition,vW)); vec4 rf=texture2D(uRefr,suv+n.xz*bend); vec4 r0=texture2D(uRefr,suv); rf=rf.a>.99?rf:r0; float op=mix(.22,.97,smoothstep(.0,${meth ? '.5' : '1.25'},sh)); op=mix(1.,op,step(.5,rf.a)); vec3 bed=rf.rgb*mix(vec3(1.),uSh*1.55,smoothstep(.0,.55,sd)); ${meth || cls.liquid === 'brine' ? '' : 'bed+=bed*2.2*pow(ca,7.)*smoothstep(.02,.2,sd)*far;'} col=mix(bed,col,op);`}
          vec3 r=reflect(-v,normalize(vec3(n.x*.7,n.y,n.z*.7))); r.y=abs(r.y); vec3 sky=skyAt(r); ${river ? '' : 'vec4 mr=texture2D(uRefl,vec2(1.-suv.x,suv.y)+vec2(-n.x,n.z)*.05*smoothstep(0.,.3,sd)); vec3 dull=mix(mr.rgb,vec3(dot(mr.rgb,vec3(.3,.6,.1)))*(uDp*.6+.4),.6); sky=dull+sky*(1.-mr.a); fr=max(fr,.17*mr.a);'} col=mix(col,sky,fr);
          float gust=.35+.65*smoothstep(.35,.65,fb(p*.22+vec2(t*.05,t*.02))); vec3 hv=normalize(v+uGlint); vec2 g2=wv*1.25+.16*amp*(vg(mat2(.8,.6,-.6,.8)*p*13.+vec2(t*.9,-t*.7))*.5)*(1.-smoothstep(.03,.10,px)); vec3 n2=normalize(vec3(-g2.x,1.,-g2.y)); float nh=max(dot(n2,hv),0.); float lit0=1.-uCloud*smoothstep(.46,.68,fb(p*.085+vec2(t*.018,t*.007)));
          col+=uStar*lit0*gust*(${meth ? '.10' : '.16'}*pow(max(dot(n,hv),0.),${meth ? '60.' : '26.'})+${meth ? '1.6' : '2.6'}*pow(nh,${meth ? '1400.' : '520.'}));
          ${meth || cls.liquid === 'brine' ? 'float foam=0.;' : river ? 'float foam=smoothstep(.62,.8,fb(q*2.5))*.35;' : `float fz=fb(p*5.+fl*2.),wob=.10*(fb(p*1.3)-.5); float wash=(1.-smoothstep(.015,.075+.03*sin(t*.7+p.x+p.y*.7),sd))*smoothstep(.20,.5,fz); float ph=(sd+wob)*7.5+t*.42; float crest=smoothstep(.80,.97,1.-abs(fract(ph)*2.-1.))*smoothstep(.40,.62,fb(p*2.4+floor(ph)*7.+vec2(t*.03,0.)))*(1.-smoothstep(.16,.62,sd)); float foam=max(wash,crest*.62);`} col=mix(col,vec3(.86,.89,.87),foam*.85);
          ${cls.liquid === 'brine' && !cls.cracks ? 'float rim=1.-smoothstep(.0,.09,sd); col=mix(col,vec3(.86,.80,.74),rim*.8);' : ''}
          float al=smoothstep(-.012,.03,sd); ${river ? 'al=.92*(1.-smoothstep(.72,1.,abs(vS)));' : ''}`}
          float cs=smoothstep(.46,.68,fb(p*.085+vec2(t*.018,t*.007))); col*=1.-uCloud*.7*cs; float lit; col=overlay(col,p,lit); float g=dot(col,vec3(.3,.6,.1)); col=lit<.05?uFogC*.05+.006:mix(mix(vec3(g),uFogC,.35)*.30,col,lit); col=haze(col,vW); gl_FragColor=vec4(col,al);
          #include <tonemapping_fragment>
          #include <encodings_fragment>
        }` });
    const rivers = []; const R0 = 260, ring = new T.PlaneGeometry(1, 1); ring.rotateX(-Math.PI / 2); const far = cls.sea > 0.5 ? 300 : 0, sheetG = new T.PlaneGeometry(x1 - x0 + far, z1 - z0 + far); sheetG.rotateX(-Math.PI / 2); sheetG.translate((x0 + x1) / 2, 0, (z0 + z1) / 2); const sheet = new T.Mesh(sheetG, water(false)); sheet.renderOrder = 1; if (cls.sea > 0) group.add(sheet);
    if (map.rivers.length) { const p = [], al = [], sd = [], ix = []; for (const rv of smp.courses) { const cv = new T.CatmullRomCurve3(rv.map((c) => new T.Vector3(c.x, 0, c.z)), false, 'centripetal'), n = rv.length; let L = 0, last = null; for (let i = 0; i <= n; i++) { const c = cv.getPoint(i / n), t = cv.getTangent(i / n), w = 0.09 + 0.12 * (i / n); if (last) L += c.distanceTo(last); last = c; const y = Math.max(0.004, height(c.x, c.z) + 0.045); for (const s of [-1, 1]) { p.push(c.x - t.z * w * s, y, c.z + t.x * w * s); al.push(L); sd.push(s); } if (i) { const b = p.length / 3 - 4; ix.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); } } } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setAttribute('along', new T.Float32BufferAttribute(al, 1)); g.setAttribute('side', new T.Float32BufferAttribute(sd, 1)); g.setIndex(ix); const rm = water(true); rm.side = T.DoubleSide; const riv = new T.Mesh(g, rm); riv.renderOrder = 2; group.add(riv); rivers.push(riv); }

    // Beyond the map the ground runs on into haze, so the board never ends in an edge.
    const apron = new T.Mesh(new T.RingGeometry(1, R0, 64, 1), new T.ShaderMaterial({ uniforms: { uC: { value: col(cls.sea > 0.5 ? cls.water.deep : cls.ground.mid) }, ...U }, vertexShader: 'varying vec3 vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }', fragmentShader: `varying vec3 vW; uniform vec3 uC; ${GLSL}${HAZE} void main(){ vec3 c=uC*(.45+.5*fb(vW.xz*.3)); gl_FragColor=vec4(haze(c,vW),1.);
      #include <tonemapping_fragment>
      #include <encodings_fragment>
    }` })); apron.rotation.x = -Math.PI / 2; apron.position.set((x0 + x1) / 2, cls.sea > 0.5 ? -0.02 : -0.68, (z0 + z1) / 2); group.add(apron);
    if (cls.sea > 0.5) apron.position.y = -0.7;

    const veils = [...rivers]; // seen by the camera, never by the water
    // Low mist, thickest over low ground.
    if (cls.mist) { const mm = new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...U, uMC: { value: col(cls.mist_color || cls.sky.fog) } }, vertexShader: 'varying vec3 vW; void main(){ vW=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }', fragmentShader: `varying vec3 vW; uniform float uTime,uMist; uniform sampler2D uH; uniform vec4 uBox; uniform vec3 uMC; ${GLSL}${HAZE} void main(){ vec2 p=vW.xz; float bed=max(texture2D(uH,(p-uBox.xy)/uBox.zw).r,0.); float dep=vW.y-bed; vec2 q=p*.33+vec2(uTime*.02,-uTime*.013); float n=fb(q+1.4*fb(q*1.7)); float a=smoothstep(-.01,.24,dep)*smoothstep(.36,.72,n)*uMist*.52*smoothstep(1.8,5.5,distance(cameraPosition,vW)); vec3 c=uMC*(.62+.5*n); gl_FragColor=vec4(haze(c,vW),a*(1.-gone(vW)));
      #include <tonemapping_fragment>
      #include <encodings_fragment>
    }` }); for (const y of [0.13, 0.23, 0.33]) { const g = new T.PlaneGeometry(x1 - x0, z1 - z0); g.rotateX(-Math.PI / 2); g.translate((x0 + x1) / 2, y, (z0 + z1) / 2); const me = new T.Mesh(g, mm); me.renderOrder = 3 + y; group.add(me); veils.push(me); } }

    // Plants, stones, ruins and lodes, instanced.
    const Rn = C.rng(C.fork(map.seed, 'flora')), dummy = new T.Object3D(), props = [], pm = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.78 });
    pm.customProgramCacheKey = () => 'pm' + JSON.stringify(cls); // the shader is written for this class: two worlds in one page must not share it
    pm.onBeforeCompile = (s) => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform float uTime;').replace('#include <project_vertex>', `vec4 wp=instanceMatrix*vec4(transformed,1.); vec2 io=vec2(instanceMatrix[3][0],instanceMatrix[3][2]); wp.xz+=${cls.air_bar > 0.3 ? '.05' : '0.'}*transformed.y*vec2(sin(uTime*1.3+io.x*1.7),cos(uTime*1.1+io.y*1.3)); vW=(modelMatrix*wp).xyz; vec4 mvPosition=modelViewMatrix*wp; gl_Position=projectionMatrix*mvPosition;`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;' + GLSL + OVER + HAZE).replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb*=.80+.4*vn(vW.xz*30.+vW.y*41.);').replace('#include <output_fragment>', 'float lit; vec3 dum=overlay(outgoingLight,vW.xz,lit); float g=dot(outgoingLight,vec3(.3,.6,.1)); outgoingLight=lit<.05?uFogC*.05+.006:mix(mix(vec3(g),uFogC,.35)*.30,outgoingLight,lit); outgoingLight=haze(outgoingLight,vW);\n#include <output_fragment>'); };
    /** A plant is down while a unit stands on its hex or a district took the ground, and up again when neither does. */
    const NONE = new T.Matrix4().makeScale(0, 0, 0).elements, held = (me) => { const d = me.userData; if (!d.old) Object.assign(d, { old: me.instanceMatrix.array.slice(), low: new Set(), cut: new Set() }); return d; }, plant = (me, n) => { const d = held(me); me.instanceMatrix.array.set(d.low.has(n) || d.cut.has(n) ? NONE : d.old.subarray(n * 16, n * 16 + 16), n * 16); };
    let trod = new Set(); const density = opt.density ?? 1, cleared = new Set(), grown = new Map(), PATCH = 20, box_ = new T.Vector3();
    /** Stand plants or stones, one drawing for each shape and each square of the map, so that what is out of view costs nothing. */
    function put(kind, a, b, spots, size) {
      for (let v = 0; v < 3; v++) {
        const parts = new Map(); spots.forEach((s, i) => { if (i % 3 !== v) return; const id = `${Math.floor(s.x / PATCH)}|${Math.floor(s.z / PATCH)}`; if (!parts.has(id)) parts.set(id, []); parts.get(id).push(s); }); if (!parts.size) continue; const shape = floraGeometry(kind, a, b, C.fork(map.seed, kind) + v * 17);
        for (const mine of parts.values()) {
          const geo = new T.BufferGeometry(); for (const n in shape.attributes) geo.setAttribute(n, shape.attributes[n]); if (shape.index) geo.setIndex(shape.index); const box = new T.Box3(), me = new T.InstancedMesh(geo, pm, mine.length); mine.forEach((s, i) => { dummy.position.set(s.x, s.y ?? height(s.x, s.z), s.z); box.expandByPoint(box_.copy(dummy.position)); dummy.rotation.set(0, s.a, 0); dummy.scale.setScalar(s.s * size); dummy.updateMatrix(); me.setMatrixAt(i, dummy.matrix); me.setColorAt(i, new T.Color().setScalar(s.tone ?? 1)); if (!grown.has(s.k)) grown.set(s.k, []); grown.get(s.k).push([me, i]); });
          geo.boundingSphere = box.expandByScalar(2.5).getBoundingSphere(new T.Sphere()); me.frustumCulled = true; me.castShadow = true; me.receiveShadow = true; me.userData.spots = mine; group.add(me); props.push(me);
        }
      }
    }
    for (const [kind, share, a, b] of cls.props) { const spots = []; const plant = !['rock', 'spire', 'shard', 'vent'].includes(kind);
      for (const t of map.list) { if (t.kind === 'peak' || (t.liquid && !(kind === 'bladder' && cls.sea > 0.9) && !(kind === 'ribbon' && t.kind === 'shallow' && cls.liquid === 'water')) || (plant && t.cold) || (kind === 'spire' && cls.eye && !t.cold)) continue; const mat = t.liquid ? C.smooth(0.53, 0.68, C.fbm(t.x * 0.13, t.z * 0.13, C.fork(map.seed, 'mats'), 3)) * 30 * share : 0; const n = (t.liquid ? mat : plant ? (t.native ? 24 * share : 1.5 * share) : 3.2 * share) * density * (t.out ? 0.5 : 1);
        for (let i = 0, k = Math.floor(n + Rn()); i < k; i++) { const an = Rn() * 6.283, d = 0.16 + 0.72 * Math.sqrt(Rn()); const x = t.x + Math.cos(an) * d, z = t.z + Math.sin(an) * d; if (smp.river(x, z) < 0.26) continue; const h = height(x, z); if (h < 0.015 && !t.liquid) continue; spots.push({ x, z, y: t.liquid ? (kind === 'bladder' ? 0 : -0.05) : h - 0.01, a: Rn() * 6.283, s: plant && Rn() < 0.55 ? 0.34 + Rn() * 0.3 : 0.7 + Rn() * 0.75, tone: 0.72 + Rn() * 0.5, k: t.k }); } }
      put(kind, a, b, spots, kind === 'vent' ? 1 : 1.12); }
    const site = (name) => map.list.filter((t) => t.site === name).map((t) => ({ x: t.x, z: t.z, a: 0, s: 1, k: t.k, y: height(t.x, t.z) - 0.02 })), stone = cls.ground;
    put('ruin', stone.wet, '#9fb3ae', site('ruin'), 1.1); put('vent', stone.wet, lava ? '#ff8a3a' : '#c9b878', site('vent'), 1.15); { const l = []; for (const s of site('lode')) for (let i = 0; i < 4; i++) { const a = i * 1.57 + 0.4, x = s.x + Math.cos(a) * 0.4, z = s.z + Math.sin(a) * 0.4; l.push({ ...s, x, z, y: height(x, z), a, s: 0.8 + 0.2 * i }); } put('lode', '#4a3f52', '#c98f5a', l, 0.85); }

    // The sky: a gradient, the star at its true relative size, and sister planets where the system has them.
    const sky = new T.Mesh(new T.SphereGeometry(300, 32, 20), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, uniforms: U, vertexShader: 'varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec3 vD; uniform vec3 uHor,uTop,uStar; uniform float uTime; ${GLSL}${SKY}
      void main(){ gl_FragColor=vec4(skyAt(normalize(vD)),1.);
        #include <tonemapping_fragment>
        #include <encodings_fragment>
      }` })); sky.position.set(map.W / 2, -4, map.H / 2); sky.renderOrder = -5; group.add(sky);

    const sun = new T.DirectionalLight(star, 2.9 * cls.sun); sun.castShadow = true; sun.shadow.mapSize.set(opt.shadow || 2048, opt.shadow || 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03; group.add(sun, sun.target); const hemi = new T.HemisphereLight(top.clone().lerp(hor, 0.45), col(cls.ground.mid), 1.15 * cls.ambient); group.add(hemi);

    // Rain, where it never stops.
    let rain = null; if (cls.rain) { const n = 1400, p = new Float32Array(n * 6), r = C.rng(5); for (let i = 0; i < n; i++) { const x = r() * 26 - 13, y = r() * 12, z = r() * 26 - 13; p.set([x, y, z, x + 0.03, y + 0.42, z + 0.02], i * 6); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); rain = new T.LineSegments(g, new T.LineBasicMaterial({ color: '#c8d6d4', transparent: true, opacity: 0.22, depthWrite: false })); rain.frustumCulled = false; group.add(rain); veils.push(rain); }
    scene.add(group);

    // The two views the water is made of: the bed below it (refraction) and everything above it upside down (reflection).
    const wet = cls.sea > 0 && !lava, small = innerWidth < 800, rt = (w) => new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, minFilter: T.LinearFilter, magFilter: T.LinearFilter, generateMipmaps: false }), refr = wet && rt(), refl = wet && rt(), eye = new T.PerspectiveCamera(), size = new T.Vector2(), none = new T.DataTexture(new Uint8Array(OW * OH * 4), OW, OH), full = new T.DataTexture(new Uint8Array(OW * OH * 4).fill(255), OW, OH); none.needsUpdate = full.needsUpdate = true; eye.matrixAutoUpdate = false;
    if (wet) { U.uRefr.value = refr.texture; U.uRefl.value = refl.texture; }
    const FLIP = new T.Matrix4().makeScale(1, -1, 1), TURN = new T.Matrix4().makeScale(-1, 1, 1), pl = new T.Plane(), pv = new T.Vector4(), qv = new T.Vector4();
    // Cut the view at the waterline by laying the near plane on it (Lengyel's oblique near plane).
    const cut = (up, y) => { pl.set(new T.Vector3(0, up ? 1 : -1, 0), up ? -y : y).applyMatrix4(eye.matrixWorldInverse); pv.set(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant); const e = eye.projectionMatrix.elements; qv.set((Math.sign(pv.x) + e[8]) / e[0], (Math.sign(pv.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); pv.multiplyScalar(2 / pv.dot(qv)); e[2] = pv.x; e[6] = pv.y; e[10] = pv.z + 1; e[14] = pv.w; eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert(); };
    const api = {
      /** Draw the frame. The page calls this in place of renderer.render, so the water has its two views first. */
      render(r, sc, cam) {
        if (wet) {
          r.getDrawingBufferSize(size); U.uRes.value.copy(size); const a = small ? 0.5 : 0.75, b = small ? 0.35 : 0.5; for (const [t, k] of [[refr, a], [refl, b]]) { const w = Math.max(2, Math.round(size.x * k)), h = Math.max(2, Math.round(size.y * k)); if (t.width !== w || t.height !== h) t.setSize(w, h); }
          const keep = [U.uOver.value, U.uSee.value, U.uGridOn.value, r.toneMapping, r.getClearAlpha(), sc.background, r.shadowMap.autoUpdate], hid = [sheet, sky, fence, ...veils].filter((o) => o && o.visible); hid.forEach((o) => { o.visible = false; });
          U.uOver.value = none; U.uSee.value = full; U.uGridOn.value = 0; U.uWet.value = 1; r.toneMapping = T.NoToneMapping; r.setClearAlpha(0); sc.background = null; cam.updateMatrixWorld();
          eye.matrix.copy(cam.matrixWorld); eye.matrixWorldNeedsUpdate = true; eye.updateMatrixWorld(); eye.projectionMatrix.copy(cam.projectionMatrix); cut(false, 0.03); r.setRenderTarget(refr); r.clear(); r.render(sc, eye); r.shadowMap.autoUpdate = false;
          eye.matrix.copy(FLIP).multiply(cam.matrixWorld).multiply(TURN); eye.matrixWorldNeedsUpdate = true; eye.updateMatrixWorld(); eye.projectionMatrix.copy(cam.projectionMatrix); eye.projectionMatrix.elements[8] *= -1; cut(true, 0.01); r.setRenderTarget(refl); r.clear(); r.render(sc, eye);
          r.setRenderTarget(null); hid.forEach((o) => { o.visible = true; }); U.uWet.value = 0; [U.uOver.value, U.uSee.value, U.uGridOn.value, r.toneMapping] = keep; r.setClearAlpha(keep[4]); sc.background = keep[5]; r.render(sc, cam); r.shadowMap.autoUpdate = keep[6];
        } else r.render(sc, cam);
      },
      /** Put this world into the scene or take it out, kept whole for the next time. */
      show(on) { if (on) scene.add(group); else scene.remove(group); },
      group, ground, sheet, height, sampler: smp, uniforms: U, sun, hemi, props, triangles: I.length / 3,
      /** Paint hexes: `entries` is [[tile, '#rrggbb', alpha], ...]; clears what was there. */
      /** Draw borders (`EXO.borders`) on the ground: a bright line with its people's color fading inward. `color` turns an owner into a color. */
      borders(list, color) {
        if (fence) { group.remove(fence); fence.geometry.dispose(); fence.material.dispose(); fence = null; } const P = [], K = [], I = [], ROWS = [[-0.05, 0, 0], [-0.03, 1, 0.9], [0.03, 1, 0.9], [0.06, 2, 0.72], [0.17, 2, 0.55], [0.30, 2, 0.38], [0.45, 2, 0.20], [0.62, 2, 0]];
        for (const { owner, closed, pts } of list) {
          const base = new T.Color(color(owner)).convertSRGBToLinear(), tone = [new T.Color(0, 0, 0), base.clone().lerp(new T.Color(1, 1, 1), 0.28), base], from = P.length / 3, m = ROWS.length;
          for (const [x, z, nx, nz] of pts) for (const [d, k, a] of ROWS) { const px = x + nx * d, pz = z + nz * d; P.push(px, Math.max(0, height(px, pz)) + 0.035, pz); K.push(tone[k].r, tone[k].g, tone[k].b, a); }
          for (let i = 0; i < (closed ? pts.length : pts.length - 1); i++) for (let j = 0; j < m - 1; j++) { const a = from + i * m + j, b = from + ((i + 1) % pts.length) * m + j; I.push(a, b, a + 1, b, b + 1, a + 1); }
        }
        if (!I.length) return; const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(P, 3)); geo.setAttribute('color', new T.Float32BufferAttribute(K, 4)); geo.setIndex(I);
        fence = new T.Mesh(geo, new T.MeshBasicMaterial({ vertexColors: true, transparent: true, toneMapped: false, depthWrite: false, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 })); fence.renderOrder = 4; fence.frustumCulled = false; group.add(fence);
      },
      /** Draw planned ways on the ground: `list` is [{ pts: EXO.arrow(...), alpha }]. What stands in front of an arrow leaves it faintly in sight. */
      arrows(list) {
        ways.splice(0).forEach((m) => { group.remove(m); m.geometry.dispose(); m.material.dispose(); }); const P = [], K = [], I = [];
        for (const { pts, alpha } of list) for (const [pad, lift] of [[0.035, 0.05], [0, 0.056]]) { const from = P.length / 3; pts.forEach((p, i) => { const c = new T.Color(pad ? '#1a1206' : p.turn === 1 ? '#ffe08a' : '#e0a23c').convertSRGBToLinear(), w = p.w + pad, tip = i === pts.length - 1 ? pad * 1.6 : 0; for (const s of [-1, 0, 1]) { const x = p.x + p.nx * w * s + p.nz * tip, z = p.z + p.nz * w * s - p.nx * tip; P.push(x, Math.max(0, height(x, z), height(p.x, p.z)) + lift, z); K.push(c.r, c.g, c.b, alpha * (pad ? 0.7 : 1)); } if (i) for (const k of [0, 1]) { const a = from + (i - 1) * 3 + k; I.push(a, a + 3, a + 1, a + 3, a + 4, a + 1); } }); }
        if (!I.length) return; const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(P, 3)); geo.setAttribute('color', new T.Float32BufferAttribute(K, 4)); geo.setIndex(I);
        for (const [depthTest, opacity] of [[false, 0.38], [true, 1]]) { const m = new T.Mesh(depthTest ? geo : geo.clone(), new T.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity, toneMapped: false, depthWrite: false, depthTest, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6 })); m.renderOrder = depthTest ? 7 : 6; m.frustumCulled = false; group.add(m); ways.push(m); }
      },
      overlay(entries) { const d = over.image.data; d.fill(0); for (const [t, c, a] of entries) { const o = ((t.row + pc) * OW + t.col + pc) * 4, k = new T.Color(c); d[o] = k.r * 255; d[o + 1] = k.g * 255; d[o + 2] = k.b * 255; d[o + 3] = a * 255; } over.needsUpdate = true; },
      /** Fog of war: `seen` and `known` are sets of tile keys, or null for everything. On another body the unknown is flat and dark, so nothing of it can be read before a scan. */
      visible(seen, known) { const d = see.image.data; for (const t of map.list) { d[((t.row + pc) * OW + t.col + pc) * 4] = !seen || seen.has(t.k) ? 255 : known && known.has(t.k) ? 120 : cls.barren ? 0 : 26; } see.needsUpdate = true; },
      /** Let what was cleared from a hex stand again: a district taken back. */
      regrow(k) { if (!cleared.delete(k)) return; for (const [me, n] of grown.get(k) || []) if (held(me).cut.delete(n)) { plant(me, n); me.instanceMatrix.needsUpdate = true; } },
      /** Take plants off a hex (a district stands there now). `keep` leaves that share standing. */
      clear(k, keep = 0) { if (cleared.has(k)) return; cleared.add(k); for (const [me, n] of grown.get(k) || []) if (C.hash(n, 1, 1, 9) >= keep) { held(me).cut.add(n); plant(me, n); me.instanceMatrix.needsUpdate = true; } },
      /** Hide the plants on these hexes while a unit stands there; the rest come back. */
      stand(keys) { const set = (k, on) => { for (const [me, n] of grown.get(k) || []) { const { low } = held(me); if (on) low.add(n); else low.delete(n); plant(me, n); me.instanceMatrix.needsUpdate = true; } }; for (const k of trod) if (!keys.has(k)) set(k, false); for (const k of keys) if (!trod.has(k)) set(k, true); trod = new Set(keys); },
      tick(time, target, dist) { U.uTime.value = time; const r = C.clamp(dist * 0.85, 9, 46), s = sun.shadow.camera; if (Math.abs(s.right - r) > 1) { s.left = -r; s.right = r; s.top = r; s.bottom = -r; s.near = 1; s.far = 160; s.updateProjectionMatrix(); } const q = (v) => Math.round(v * 2) / 2; sun.target.position.set(q(target.x), 0, q(target.z)); sun.position.copy(sun.target.position).addScaledVector(sunDir, 70); if (rain) { rain.position.set(target.x, -((time * 9) % 1) * 1.2, target.z); } },
      dispose() { scene.remove(group); [refr, refl, none, full].forEach((x) => x && x.dispose()); group.traverse((o) => { o.geometry && o.geometry.dispose(); }); [over, see, hTex, mat, pm].forEach((x) => x.dispose()); },
    }; return api;
  }

  /** How far down the view looks, in radians, for a distance: over the map from far away, a little lower close in. */
  const tilt = (dist) => 0.60 + 0.58 * C.smooth(Math.log(4), Math.log(45), Math.log(dist));
  /** A strategy camera: drag to pan, wheel or pinch to zoom, arrows and WASD. It never turns, and its tilt comes from the zoom
   *  alone (owner, 2026-12-23: "no rotating camera, zoom pitchs camera up if out, down slight if zoom in"). `orbit` is only for
   *  a page that shows one model on its own, where a drag turns round it. */
  function camera(el, map, onTap) {
    const cam = new T.PerspectiveCamera(38, 1, 0.1, 700), st = { x: map.W / 2, z: map.H / 2, dist: 22, yaw: 0, pitch: 0.92, cam, goal: null }; const pts = new Map(); let moved = 0, two = null;
    const ray = new T.Raycaster(), hit = (e, y = 0.12) => { const b = el.getBoundingClientRect(); ray.setFromCamera(new T.Vector2(((e.clientX - b.left) / b.width) * 2 - 1, 1 - ((e.clientY - b.top) / b.height) * 2), cam); const o = ray.ray.origin, d = ray.ray.direction; if (d.y > -0.02) return null; const t = (y - o.y) / d.y; return { x: o.x + d.x * t, z: o.z + d.z * t }; };
    st.pick = (e) => { if (st.flat) return st.flat.pick(e); let p = hit(e); if (!p) return null; const [q, r] = C.at(p.x, p.z), t = st.map.get(q, r); if (t && t.h > 0.5) { p = hit(e, t.h * 0.8); const [a, b] = C.at(p.x, p.z); return st.map.get(a, b) || t; } return t; }; st.map = map;
    el.addEventListener('contextmenu', (e) => e.preventDefault()); el.addEventListener('pointerdown', (e) => { el.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY, b: e.ctrlKey && !e.button ? 2 : e.button }); moved = 0; two = null; st.goal = null; });
    el.addEventListener('pointermove', (e) => { const p = pts.get(e.pointerId); if (!p) { st.onHover && st.onHover(st.pick(e)); return; } const dx = e.clientX - p.x, dy = e.clientY - p.y; moved += Math.abs(dx) + Math.abs(dy); p.x = e.clientX; p.y = e.clientY;
      if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a.x - b.x, a.y - b.y); if (two) st.dist *= two.d / d; two = { d }; } else if (st.orbit) { st.yaw -= dx * 0.006; st.pitch += dy * 0.004; } else { const k = (st.dist * 0.72) / el.clientHeight, c = Math.cos(st.yaw), s = Math.sin(st.yaw), v = st.flat ? dy : dy / Math.sin(st.pitch); st.x -= (dx * c + v * s) * k; st.z -= (-dx * s + v * c) * k; } });
    const up = (e) => { const p = pts.get(e.pointerId); pts.delete(e.pointerId); if (p && moved < 8 && p.b === 0 && e.type === 'pointerup') onTap && onTap(st.pick(e), e); else if (p && moved < 30 && p.b === 2 && e.type === 'pointerup' && st.onOrder) st.onOrder(st.pick(e), e); }; el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('wheel', (e) => { e.preventDefault(); st.dist *= Math.exp(e.deltaY * 0.0011); }, { passive: false });
    const keys = new Set(); addEventListener('keydown', (e) => { if (!/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) keys.add(e.key.toLowerCase()); }); addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase())); addEventListener('blur', () => keys.clear());
    st.update = (dt, w, h, minY = 0) => { const v = st.dist * 0.9 * dt, f = (keys.has('w') || keys.has('arrowup') ? 1 : 0) - (keys.has('s') || keys.has('arrowdown') ? 1 : 0), g = (keys.has('d') || keys.has('arrowright') ? 1 : 0) - (keys.has('a') || keys.has('arrowleft') ? 1 : 0); st.x += (g * Math.cos(st.yaw) - f * Math.sin(st.yaw)) * v; st.z += (-g * Math.sin(st.yaw) - f * Math.cos(st.yaw)) * v;
      if (st.goal) { const k = 1 - Math.exp(-dt * 4); st.x += (st.goal.x - st.x) * k; st.z += (st.goal.z - st.z) * k; if (st.goal.dist) st.dist += (st.goal.dist - st.dist) * k; if (f || g) st.goal = null; }
      st.dist = C.clamp(st.dist, st.min || 3, st.max || 60); if (st.orbit) st.pitch = C.clamp(st.pitch, 0.16, 1.45); else { st.yaw = 0; st.pitch = tilt(st.dist); } [st.x, st.z] = C.standAt(st.map, st.x, st.z, st.dist); if (st.goal) { const [x, z] = C.standAt(st.map, st.goal.x, st.goal.z, st.dist); if (Math.hypot(x - st.x, z - st.z) < 0.02) st.goal = null; } cam.aspect = w / h; cam.fov = w < h ? 50 : 38; minY += st.y || 0; cam.setViewOffset(w, h, (st.shift || 0) * w, (st.shiftY || 0) * h, w, h); cam.position.set(st.x + Math.sin(st.yaw) * Math.cos(st.pitch) * st.dist, minY + Math.sin(st.pitch) * st.dist, st.z + Math.cos(st.yaw) * Math.cos(st.pitch) * st.dist); cam.lookAt(st.x, minY, st.z); cam.updateProjectionMatrix(); }; return st;
  }

  /** Text pinned to places in the view. `set` takes [{ key, x, y, z, node }]; nodes are kept while their key stays. */
  function labels(el, st) { const box = document.createElement('div'); box.style.cssText = 'position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:2'; el.append(box); let list = []; const v = new T.Vector3(); return { set(next) { const old = new Map(list.map((l) => [l.key, l])); for (const n of next) { const o = old.get(n.key); if (o) { old.delete(n.key); o.node !== n.node && o.node.replaceWith(n.node); } else box.append(n.node); n.node.style.position = 'absolute'; n.node.style.left = n.node.style.top = '0'; } old.forEach((o) => o.node.remove()); list = next; }, tick(w, h) { for (const l of list) { if (st.flat) { const [x, y] = st.flat.place(l), off = x < -60 || y < -20 || x > w + 60 || y > h + 60; l.node.style.display = off ? 'none' : ''; if (!off) l.node.style.transform = `translate(${Math.round(x)}px,${Math.round(y)}px) translate(-50%,-100%)`; continue; } v.set(l.x, l.y, l.z).project(st.cam); const off = v.z > 1 || Math.abs(v.x) > 1.1 || Math.abs(v.y) > 1.1; l.node.style.display = off ? 'none' : ''; if (!off) l.node.style.transform = `translate(${Math.round((v.x * 0.5 + 0.5) * w)}px,${Math.round((0.5 - v.y * 0.5) * h)}px) translate(-50%,-100%)`; } } }; }

  /** Renderer, resize and frame loop for a page's one 3D view. `frame(time, dt)` runs only while the tab is visible. A phone
   *  draws one pixel a point, at most 30 pictures a second (60 on anything else), and rests 5 s after the last touch: the last picture stays up.
   *  `o`: alpha (see through to what lies behind), ratio and rest, a phone's pixels a point and seconds awake. It never rests while the page's `alive()` says something is moving. */
  function stage(el, frame, o = {}) {
    const phone = innerWidth < 800 || matchMedia('(pointer: coarse)').matches, lite = phone && !/[?&]awake/.test(location.search); let touched = performance.now(); const r = new T.WebGLRenderer({ alpha: !!o.alpha, antialias: !lite || !!o.alpha, powerPreference: lite ? 'low-power' : 'high-performance' }); r.outputEncoding = T.sRGBEncoding; r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = 1.0; r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; el.appendChild(r.domElement); r.domElement.style.touchAction = 'none';
    let sharp = 1; const s = { renderer: r, scene: new T.Scene(), w: 1, h: 1, time: 0, paused: false }, fit = () => { s.w = Math.max(1, el.clientWidth); s.h = Math.max(1, el.clientHeight); r.setPixelRatio(Math.min((devicePixelRatio || 1) * Math.max(1, sharp), (lite ? o.ratio || 1 : innerWidth < 800 ? 1.5 : 1.75) * sharp)); r.setSize(s.w, s.h, false); r.domElement.style.width = '100%'; r.domElement.style.height = '100%'; r.domElement.style.display = 'block'; }; new ResizeObserver(fit).observe(el); fit(); let last = performance.now();
    for (const e of ['pointerdown', 'pointermove', 'wheel', 'keydown', 'input', 'resize']) addEventListener(e, () => { touched = performance.now(); }, { passive: true, capture: true });
    s.wake = () => { touched = performance.now(); }; s.step = (dt) => { s.time += dt; frame(s.time, dt, s); };
    let due = C.pace(lite ? 30 : 60); /** The player's options: pictures a second, and how fine they are. */ s.tune = (t) => { due = C.pace(t.fps); if (sharp !== t.sharp) { sharp = t.sharp; fit(); } }; const loop = (now) => { requestAnimationFrame(loop); if (!due(now)) return; const dt = Math.min(0.1, (now - last) / 1000); last = now; const moving = !!s.alive && s.alive(); if (moving) touched = now; if (s.paused || document.hidden || (lite && C.rests((now - touched) / 1000, o.rest || 5, moving))) return; s.step(dt); }; requestAnimationFrame(loop); return s;
  }
  window.World3D = { coast, OVER, HAZE, scenic, FLORA, labels, build, camera, stage, floraGeometry, sampler, GLSL, col, lathe, blade };
})();
