// Hard-surface geometry for the units and the cities: lofted, chamfered hulls, tubes and turned parts gathered into
// one mesh, with one painted material (plates, seams, wear, windows, lamps). Needs THREE, EXO and World3D.
(function () {
  'use strict';
  const T = THREE, C = EXO, col = World3D.col, V = (x, y, z) => new T.Vector3(x, y, z);
  // Material ids carried per vertex: what the shader paints.
  const M = { hull: 0, metal: 1, dark: 2, glass: 3, glow: 4, window: 5, solar: 6, plant: 7, tile: 8, hide: 9, mirror: 10, slab: 11, hazard: 12, foil: 13, cloth: 14, shell: 15, skin: 16 };
  class Builder {
    constructor() { this.p = []; this.c = []; this.m = []; this.s = [new T.Matrix4()]; }
    /** Run `fn` inside a moved, turned (yaw, pitch, roll) and scaled frame. */
    at(x, y, z, fn, ry = 0, rx = 0, rz = 0, k = 1) { const q = new T.Quaternion().setFromEuler(new T.Euler(rx, ry, rz, 'YXZ')), kk = Array.isArray(k) ? V(...k) : V(k, k, k); this.s.push(this.s[this.s.length - 1].clone().multiply(new T.Matrix4().compose(V(x, y, z), q, kk))); fn(this); this.s.pop(); return this; }
    tri(a, b, c, k, m) { const t = this.s[this.s.length - 1]; for (const v of [a, b, c]) { const w = v.clone().applyMatrix4(t); this.p.push(w.x, w.y, w.z); this.c.push(k.r, k.g, k.b); this.m.push(m); } }
    rings(R, k, m, o = {}) { const n = R[0].length; for (let i = 0; i + 1 < R.length; i++) { const kk = o.color ? o.color(i) || k : k, mm = o.mat ? o.mat(i) ?? m : m; for (let j = 0; j < n; j++) { const a = R[i][j], b = R[i][(j + 1) % n], c = R[i + 1][(j + 1) % n], d = R[i + 1][j]; this.tri(a, b, c, kk, mm); this.tri(a, c, d, kk, mm); } } for (const [r, f] of [[R[0], 1], [R[R.length - 1], 0]]) { const c = r.reduce((s, v) => s.add(v), V(0, 0, 0)).multiplyScalar(1 / n); for (let j = 0; j < n; j++) { const a = r[j], b = r[(j + 1) % n]; f ? this.tri(c, b, a, k, m) : this.tri(c, a, b, k, m); } } return this; }
    /** A chamfered body along +x. Each section: [x, bottom, top, half width at the bottom, half width at the top, chamfer]. */
    loft(S, k, m = 0, o) { return this.rings(S.map(([x, y0, y1, w0, w1, c = 0.02]) => { const u = Math.min(c, (y1 - y0) * 0.45, w0 * 0.9, w1 * 0.9); return [[w0 - u, y0], [w0, y0 + u], [w1, y1 - u], [w1 - u, y1], [-w1 + u, y1], [-w1, y1 - u], [-w0, y0 + u], [-w0 + u, y0]].map(([z, y]) => V(x, y, -z)); }), k, m, o); }
    /** A chamfered block standing on y, with an optional taper: the loft turned upright. */
    block(x, y, z, w, h, d, k, m = 0, c = 0.015, taper = 1, ry = 0) { return this.at(x, y, z, () => { const r = (s, cc) => [[1, 1 - 2 * cc / d], [1 - 2 * cc / w, 1], [-1 + 2 * cc / w, 1], [-1, 1 - 2 * cc / d], [-1, -1 + 2 * cc / d], [-1 + 2 * cc / w, -1], [1 - 2 * cc / w, -1], [1, -1 + 2 * cc / d]].map(([a, b]) => [a * w / 2 * s, -b * d / 2 * s]), L = (y0, s, cc) => r(s, cc).map(([a, b]) => V(a, y0, b)), i = 1 - 2 * c / Math.max(w, d); this.rings([L(0, 1, c), L(h - c, taper, c), L(h, taper * i, c)], k, m, { mat: (n) => (n === 1 && (m === M.window) ? M.hull : null) }); }, ry); }
    /** Turned on the y axis from [radius, y] pairs, bottom to top. `wob(k, i)` scales a point's radius. */
    turn(P, n, k, m = 0, wob, o) { return this.rings(P.map(([r, y], i) => Array.from({ length: n }, (_, j) => { const a = (-j / n) * Math.PI * 2, f = wob ? wob(j, i) : 1; return V(Math.cos(a) * r * f, y, Math.sin(a) * r * f); })), k, m, o); }
    /** A pipe through points, tapering from r0 to r1. */
    tube(P, r0, k, m = 1, r1 = r0, n = 7) { const pts = P.map((p) => V(...p)), R = pts.map((p, i) => { const t = (pts[i + 1] || p).clone().sub(pts[i - 1] || p).normalize(), u = Math.abs(t.y) > 0.9 ? V(1, 0, 0) : V(0, 1, 0), a = t.clone().cross(u).normalize(), b = t.clone().cross(a), r = r0 + ((r1 - r0) * i) / (pts.length - 1); return Array.from({ length: n }, (_, j) => { const g = (j / n) * Math.PI * 2; return p.clone().addScaledVector(a, Math.cos(g) * r).addScaledVector(b, Math.sin(g) * r); }); }); return this.rings(R, k, m); }
    /**
     * Finish: normals are smooth across a curve and hard at a crease over 38 degrees. `detail` adds what the unit
     * material paints with: `edge`, the distance to a triangle's outward hard edges, and `ao`, how open a corner is.
     */
    geometry(detail) {
      const P = this.p, n = P.length / 9, U = new Float32Array(n * 3), A = new Float32Array(n * 3), N = new Float32Array(P.length), ids = new Map(), id = new Int32Array(n * 3), faces = [];
      for (let i = 0; i < n * 3; i++) { const k = ((Math.round(P[i * 3] * 4e3) + 65536) * 131072 + Math.round(P[i * 3 + 1] * 4e3) + 65536) * 131072 + Math.round(P[i * 3 + 2] * 4e3) + 65536; let v = ids.get(k); if (v === undefined) { v = ids.size; ids.set(k, v); faces.push([]); } id[i] = v; faces[v].push((i / 3) | 0); }
      for (let i = 0; i < n; i++) { const o = i * 9, ax = P[o + 3] - P[o], ay = P[o + 4] - P[o + 1], az = P[o + 5] - P[o + 2], bx = P[o + 6] - P[o], by = P[o + 7] - P[o + 1], bz = P[o + 8] - P[o + 2], x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx, l = Math.hypot(x, y, z) || 1; A.set([x, y, z], i * 3); U.set([x / l, y / l, z / l], i * 3); }
      const dot = (i, j) => U[i * 3] * U[j * 3] + U[i * 3 + 1] * U[j * 3 + 1] + U[i * 3 + 2] * U[j * 3 + 2];
      for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) { let x = 0, y = 0, z = 0; for (const o of faces[id[i * 3 + j]]) if (dot(o, i) > 0.79) { x += A[o * 3]; y += A[o * 3 + 1]; z += A[o * 3 + 2]; } const l = Math.hypot(x, y, z) || 1; N.set([x / l, y / l, z / l], i * 9 + j * 3); }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.BufferAttribute(N, 3)); g.setAttribute('color', new T.Float32BufferAttribute(this.c, 3)); g.setAttribute('mid', new T.Float32BufferAttribute(this.m, 1));
      if (detail) { g.setAttribute('edge', new T.BufferAttribute(this.edges(id, faces, U, dot), 3)); g.setAttribute('ao', new T.BufferAttribute(this.open(N, id), 1)); } return g;
    }
    edges(id, faces, U, dot) {
      const P = this.p, n = P.length / 9, E = new Float32Array(n * 9).fill(1);
      for (let i = 0; i < n; i++) for (let e = 0; e < 3; e++) { const a = i * 3 + (e + 1) % 3, b = i * 3 + (e + 2) % 3, v = i * 3 + e; let hard = false; for (const o of faces[id[a]]) { if (o === i) continue; const q = [0, 1, 2].findIndex((k) => id[o * 3 + k] !== id[a] && id[o * 3 + k] !== id[b]); if (q < 0 || ![0, 1, 2].some((k) => id[o * 3 + k] === id[b])) continue; const w = o * 3 + q, out = (P[w * 3] - P[a * 3]) * U[i * 3] + (P[w * 3 + 1] - P[a * 3 + 1]) * U[i * 3 + 1] + (P[w * 3 + 2] - P[a * 3 + 2]) * U[i * 3 + 2]; if (dot(o, i) < 0.86 && out < 0) hard = true; }
        if (hard) { const L = Math.hypot(P[b * 3] - P[a * 3], P[b * 3 + 1] - P[a * 3 + 1], P[b * 3 + 2] - P[a * 3 + 2]) || 1, ax = P[b * 3] - P[a * 3], ay = P[b * 3 + 1] - P[a * 3 + 1], az = P[b * 3 + 2] - P[a * 3 + 2], bx = P[v * 3] - P[a * 3], by = P[v * 3 + 1] - P[a * 3 + 1], bz = P[v * 3 + 2] - P[a * 3 + 2], h = Math.hypot(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx) / L; E[a * 3 + e] = 0; E[b * 3 + e] = 0; E[v * 3 + e] = h; } }
      return E;
    }
    /** How open each corner is, 0 to 1: rays through a coarse grid of what the model fills, and the ground at y = 0. */
    open(N, id) {
      const P = this.p, n = P.length / 3, G = 46, lo = [9, 9, 9], hi = [-9, -9, -9]; for (let i = 0; i < P.length; i++) { lo[i % 3] = Math.min(lo[i % 3], P[i]); hi[i % 3] = Math.max(hi[i % 3], P[i]); }
      const s = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], 0.05) / (G - 4), at = (x, y, z) => { const i = Math.floor((x - lo[0]) / s) + 2, j = Math.floor((y - lo[1]) / s) + 2, k = Math.floor((z - lo[2]) / s) + 2; return i < 0 || j < 0 || k < 0 || i >= G || j >= G || k >= G ? -1 : (i * G + j) * G + k; }, F = new Uint8Array(G * G * G), O = new Float32Array(n), seen = new Map();
      for (let t = 0; t < P.length; t += 9) { const l = Math.max(Math.hypot(P[t + 3] - P[t], P[t + 4] - P[t + 1], P[t + 5] - P[t + 2]), Math.hypot(P[t + 6] - P[t], P[t + 7] - P[t + 1], P[t + 8] - P[t + 2])), m = Math.max(1, Math.ceil(l / s * 1.4)); for (let a = 0; a <= m; a++) for (let b = 0; a + b <= m; b++) { const u = a / m, v = b / m, w = 1 - u - v, k = at(P[t] * w + P[t + 3] * u + P[t + 6] * v, P[t + 1] * w + P[t + 4] * u + P[t + 7] * v, P[t + 2] * w + P[t + 5] * u + P[t + 8] * v); if (k >= 0) F[k] = 1; } }
      for (let i = 0; i < n; i++) { const nx = N[i * 3], ny = N[i * 3 + 1], nz = N[i * 3 + 2], key = id[i] * 1000 + Math.round(nx * 4 + 4) * 100 + Math.round(ny * 4 + 4) * 10 + Math.round(nz * 4 + 4); let o = seen.get(key); if (o === undefined) { let hit = 0, sum = 0; for (const d of RAYS) { let c = d[0] * nx + d[1] * ny + d[2] * nz, f = c < 0 ? -1 : 1; c = Math.abs(c) + 0.15; sum += c; for (const r of [2.2, 3.4, 5, 7.5, 11]) { const x = P[i * 3] + nx * s * 1.3 + d[0] * f * r * s, y = P[i * 3 + 1] + ny * s * 1.3 + d[1] * f * r * s, z = P[i * 3 + 2] + nz * s * 1.3 + d[2] * f * r * s, k = at(x, y, z); if (y < 0 || (k >= 0 && F[k])) { hit += c * (1 - r / 15) * (y < 0 ? 0.7 : 1); break; } } } o = Math.max(0, 1 - 1.15 * hit / sum); seen.set(key, o); } O[i] = o; }
      return O;
    }
  }
  const RAYS = Array.from({ length: 16 }, (_, i) => { const y = 1 - (i + 0.5) / 16, r = Math.sqrt(1 - y * y), a = i * 2.39996; return [Math.cos(a) * r, y, Math.sin(a) * r]; });
  /** The painted material. `U` is a world's uniforms (haze, sun, fog of war); `o.lit` is the share of windows lit. */
  function material(U, o = {}) {
    const m = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, metalness: 0.05 }), own = { uLit: { value: o.lit ?? 0.45 }, uScale: { value: o.scale || 1 }, uFade: { value: 1 } }; m.userData.uniforms = own; m.customProgramCacheKey = () => 'exo-build';
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, U, own); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float mid; varying float vI; varying vec3 vW,vP,vK;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvI=mid; vP=position; vK=normal; vW=(modelMatrix*vec4(position,1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying float vI; varying vec3 vW,vP,vK; uniform float uTime,uLit,uScale,uFade; float gR=.6,gM=.05; vec3 gE=vec3(0.);` + World3D.GLSL + World3D.OVER + World3D.HAZE + `
        vec4 plates(vec2 p, vec2 sz){ float row=floor(p.y/sz.y); float o=h2(ivec2(int(row),17)); float x=p.x/sz.x+o*3.; float w=.62+.7*h2(ivec2(int(row),5)); float cl=floor(x/w); vec2 f=vec2(fract(x/w)*w*sz.x,fract(p.y/sz.y)*sz.y); vec2 d=min(f,vec2(w*sz.x,sz.y)-f); return vec4(min(d.x,d.y),h2(ivec2(int(cl),int(row))),d); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
        { int I=int(vI+.5); vec3 an=abs(vK); vec2 uv=an.y>.7?vP.xz:(an.x>an.z?vP.zy:vP.xy); uv*=uScale; float aa=fwidth(uv.x)+fwidth(uv.y); float near=1.-smoothstep(.006,.03,aa); float w1=fb(uv*7.),w2=vn(uv*60.); vec3 c=diffuseColor.rgb;
          if(I==0||I==8||I==11){ vec2 sz=I==8?vec2(.075,.055):I==11?vec2(.26,.17):vec2(.17,.105); vec4 q=plates(uv,sz); float seam=1.-smoothstep(.0015,.0045+aa*.6,q.x); c*=.88+.22*q.y; c*=mix(1.,.38,seam*near); float edge=(1.-smoothstep(.003,.013,q.x))*(1.-seam); c=mix(c,c*1.45+.03,edge*near*step(.52,w1)*.6); if(q.y>.93&&I==0) c*=.62; c*=.80+.34*w1; c*=mix(1.,.9+.2*w2,near); c=mix(c,uFogC*.45,.25*smoothstep(.13,.0,vP.y)*w1); gR=.52+.25*w1; if(I==8){gR=.28+.2*q.y;} if(I==11){ gR=.9; c*=.75+.4*vn(uv*26.);} }
          else if(I==1){ c*=.75+.45*w1; gR=.34+.2*w2; gM=.85; } else if(I==2){ c*=.7+.5*w1; gR=.85; }
          else if(I==3){ gR=.07; gM=.1; c*=.5+.4*w1; gE=c*.35*uLit; } else if(I==4){ gE=c*2.1*uFade; gR=.4; }
          else if(I==5){ vec2 g=vec2(uv.x/.027,uv.y/.036); ivec2 k=ivec2(floor(g)); vec2 f=fract(g); float in1=step(.2,f.x)*step(f.x,.8)*step(.26,f.y)*step(f.y,.78)*step(an.y,.6); float r=h2(k+ivec2(vW.xz*0.+31.)); float band=step(.12,h2(ivec2(k.y,9))); in1*=band; c*=.84+.3*w1; float on=step(1.-uLit,r); vec3 lamp=mix(vec3(1.,.62,.28),vec3(1.,.86,.62),h2(k+7)); float far=clamp(aa*14.,0.,1.); c=mix(c,vec3(.02,.028,.035),in1*mix(1.,.7,far)); gE=lamp*in1*on*(.75+.6*r); gR=mix(.72,.15,in1); }
          else if(I==6){ vec2 g=fract(uv/vec2(.032,.05)); float ln=max(step(.93,g.x),step(.95,g.y)); c=mix(vec3(.018,.022,.055)*(1.+h2(ivec2(floor(uv/vec2(.032,.05))))),vec3(.42,.42,.40),ln*near*.8); gR=.16; gM=.4; }
          else if(I==7){ c*=.65+.7*w1; gR=.85; } else if(I==9){ float n=fb(uv*13.+w1*3.); float r2=1.-abs(n*2.-1.); c=mix(c*.55,c*1.35,n); c=mix(c,vec3(.42,.30,.12),smoothstep(.88,1.,r2)*.6); gR=.55+.3*n; }
          else if(I==10){ vec2 g=fract(uv/.028)-.5; c=mix(vec3(.82,.84,.86),c,.25)*(.86+.28*step(0.,g.x*g.y)); gR=.12; gM=1.; }
          diffuseColor.rgb=c; }`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=gR;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=gM;').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=gE;')
        .replace('#include <output_fragment>', 'if(int(vI+.5)==10||int(vI+.5)==3||int(vI+.5)==1){ vec3 rv=reflect(normalize(vW-cameraPosition),inverseTransformDirection(normal,viewMatrix)); outgoingLight+=mix(uHor*.5,uTop,smoothstep(-.1,.5,rv.y))*smoothstep(-.25,.05,rv.y)*(int(vI+.5)==10?.65:int(vI+.5)==3?.28:.16); }\nfloat lit; vec3 dum=overlay(outgoingLight,vW.xz,lit); float g=dot(outgoingLight,vec3(.3,.6,.1)); outgoingLight=mix(mix(vec3(g),uFogC,.35)*.30,outgoingLight,lit); outgoingLight=haze(outgoingLight,vW);\n#include <output_fragment>').replace('uniform vec3 uFogC,uHor,uSun,uStar;', 'uniform vec3 uFogC,uHor,uSun,uStar,uTop;'); };
    return m;
  }
  /**
   * What the units wear. A hull is painted for its age (ids 20 to 22): patched and bolted ship plate, then clean fitted
   * panels, then one smooth shell. Hard edges are worn bright and corners are dark, from the geometry's own `edge` and `ao`.
   */
  function unitMaterial(U, o = {}) {
    const m = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, metalness: 0.05 }), own = { uLit: { value: o.lit ?? 0.7 }, uFade: { value: 1 }, uBurn: { value: 0 }, uEmber: { value: 0 } }; m.userData = { uniforms: own, detail: true }; m.customProgramCacheKey = () => 'exo-unit';
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, U, own); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float mid,ao; attribute vec3 edge; varying float vI,vA; varying vec3 vW,vP,vK,vE;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvI=mid; vA=ao; vE=edge; vP=position; vK=normal; vW=(modelMatrix*vec4(position,1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying float vI,vA; varying vec3 vW,vP,vK,vE; uniform float uTime,uLit,uFade,uBurn,uEmber; float gR=.6,gM=.05,gH=0.,gS=1.; vec3 gE=vec3(0.),gC;` + World3D.GLSL + World3D.OVER + World3D.HAZE + `
        // Plating: a cell split a few times at uneven places. Distance to the seam, the panel's own number, place along the seam.
        vec3 panel(vec2 p,float S,int n){ vec2 g=p/S; ivec2 b=ivec2(floor(g)); vec2 lo=vec2(0.),hi=vec2(S),q=fract(g)*S; int id=1; for(int i=0;i<n;i++){ float h=h2(b*37+ivec2(id,id*7)); if(h>.84&&i>0) break; vec2 s=hi-lo; float c=mix(.34,.66,h); if(s.x*(.7+.6*fract(h*7.))>s.y){ float x=lo.x+s.x*c; if(q.x<x){hi.x=x;id=id*2;}else{lo.x=x;id=id*2+1;} } else { float y=lo.y+s.y*c; if(q.y<y){hi.y=y;id=id*2;}else{lo.y=y;id=id*2+1;} } } vec2 d=min(q-lo,hi-q); return vec3(min(d.x,d.y),h2(b*91+ivec2(id*13,id)),d.x<d.y?q.y:q.x); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
        { int I=int(vI+.5); vec3 an=abs(vK); vec2 uv=an.y>.7?vP.xz:(an.x>an.z?vP.zy:vP.xy); float aa=(fwidth(vP.x)+fwidth(vP.y)+fwidth(vP.z))*.6; float near=1.-smoothstep(.004,.016,aa); float w1=fb(uv*7.+vP.y*3.),w2=vn(uv*70.),w3=fb(uv*vec2(38.,7.)); vec3 c=diffuseColor.rgb; float age=float(I-20);
          float ed=min(vE.x,min(vE.y,vE.z)); float ew=max(.0028,aa*1.2); float hot=(1.-smoothstep(ew*.35,ew,ed))*(1.-smoothstep(.02,.05,aa)); float grime=smoothstep(.75,.15,vA);
          if(I>=20){ vec3 q=I==20?panel(uv,.27,4):I==21?panel(uv,.30,3):panel(uv+.13,.62,2); float seam=1.-smoothstep(.0009,.0021+aa*.6,q.x);
            if(I==20){ float l=dot(c,vec3(.3,.6,.1)); c=mix(c,vec3(l),.18); if(q.y>.90) c=mix(c,vec3(.25,.26,.265),.7); else if(q.y<.05) c=mix(c,vec3(.30,.19,.12),.45); c*=.86+.24*q.y; float b=1.-smoothstep(.0016,.0028,length(vec2(q.x-.0085,(fract(q.z/.021)-.5)*.021))); c*=1.-.45*b*near; gH+=.0016*b*near; float chip=smoothstep(.60,.68,w3*.55+w1*.5); c=mix(c,vec3(.23,.23,.225),chip*.75); c*=.74+.42*w1; c=mix(c,vec3(.13,.095,.065),.55*grime*w1); gR=.62+.2*w1; }
            else if(I==21){ c*=.90+.16*q.y; if(q.y>.90) c*=.70; c*=.86+.22*w1; c=mix(c,vec3(.10,.09,.08),.4*grime*w1); gR=.40+.18*w1; }
            else { c*=.94+.10*w1; gR=.20+.08*w1; gM=.12; }
            c*=mix(1.,I==22?.60:I==21?.42:.34,seam*near); gH-=.0022*seam*near;
            c=mix(c,I==20?mix(c*1.5,vec3(.52,.51,.49),step(.42,w1)):I==21?c*1.55+.045:c*1.25+.06,hot*(I==20?.75:.6)); }
          else if(I==1){ c*=.72+.4*w1; c*=.92+.16*vn(uv*vec2(20.,190.)); gR=.30+.18*w2; gM=.9; c+=hot*.12; }
          else if(I==2){ c*=.75+.4*w1; c=mix(c,vec3(.17,.14,.11),.35*w3*smoothstep(.22,.0,vP.y)); gR=.78; c+=hot*.05; }
          else if(I==3){ gR=.05; c*=.22+.10*w1; }
          else if(I==4){ gE=c*1.35*uFade; c*=.1; gR=.4; }
          else if(I==5){ vec2 g=vec2(uv.x/.030,uv.y/.034); ivec2 k=ivec2(floor(g)); vec2 f=fract(g); float in1=smoothstep(.10,.16,f.x)*smoothstep(.90,.84,f.x)*smoothstep(.24,.30,f.y)*smoothstep(.80,.74,f.y)*step(an.y,.6); float r=h2(k+31); float on=step(1.-uLit,r); c*=.86+.25*w1; c=mix(c,vec3(.02,.028,.035),in1); gE=mix(vec3(1.,.70,.40),vec3(.75,.9,1.),step(.8,h2(k+7)))*in1*on*(.5+.5*r); gR=mix(.6,.1,in1); }
          else if(I==6){ vec2 t=uv/vec2(.034,.034); vec2 g=fract(t); float ln=max(smoothstep(.90,.95,g.x),smoothstep(.92,.96,g.y)); c=mix(vec3(.016,.022,.060)*(1.+.8*h2(ivec2(floor(t)))),vec3(.36,.37,.38),ln*near*.7); gR=.14; gM=.3; c+=hot*.3; }
          else if(I==7){ float n=fb(uv*30.); c*=.45+1.05*n*(.5+w1); gR=.95; gH+=.006*n*near; }
          else if(I==9||I==15){ float n=fb(uv*13.+w1*2.); float sp=smoothstep(.62,.80,vn(uv*46.)); c*=mix(.62,1.20,n)*(.90+.14*w3); c=mix(c,c*.55,sp*.55*near); gH+=(.0016*n+.0010*vn(uv*90.))*near; c=mix(c,c*.35,.6*grime); c=mix(c,c*1.5+.03,hot*.5); gR=I==15?.30+.25*n:.62; }
          else if(I==10){ c=mix(vec3(.82,.84,.86),c,.3); gR=.08; gM=1.; }
          else if(I==12){ float d=fract((uv.x+uv.y)/.052); float st=smoothstep(.0,.04,d)*smoothstep(.54,.50,d); c=mix(vec3(.030,.030,.032),c,st); c*=.8+.3*w1; float chip=smoothstep(.60,.70,w3*.5+w1*.5); c=mix(c,vec3(.22),chip*.6); gR=.6; }
          else if(I==13){ vec2 k=uv*34.; float n=vn(k)+.5*vn(k*2.3+7.); c*=.55+.5*n; gH+=.0030*n; gR=.26; gM=.85; }
          else if(I==14){ float wv=.5+.5*sin(uv.x*900.)*sin(uv.y*900.); c*=.80+.30*w1; c*=mix(1.,.86+.2*wv,near); gH+=.0018*fb(uv*26.)*near; gR=.88; }
          else if(I==16){ float vein=1.-smoothstep(.0,.10,abs(fb(uv*9.)-.5)); c*=.75+.4*w1; gE=c*(.22+.30*vein)*uFade; gR=.32; }
          else { c*=.8+.3*w1; }
          if(I!=4){ c*=mix(.30,1.,smoothstep(.0,.85,vA)); c=mix(c,uFogC*.32,.38*smoothstep(.11,.0,vP.y)*w1); } gS=mix(.25,1.,vA); if(uBurn>0.){ float n=fb(uv*9.+vP.y*4.)*.6+.4*vn(uv*41.),b=smoothstep(1.05-1.1*uBurn,1.35-1.1*uBurn,n+.25*uBurn); c=mix(c,vec3(.018,.015,.013)*(.6+w1),b*.94); gE*=1.-uBurn; gE+=vec3(1.,.26,.03)*uEmber*b*smoothstep(.022,.0,abs(fb(uv*11.+3.)-.5))*smoothstep(.42,.72,fb(uv*3.+uTime*.12+8.))*1.6; gR=mix(gR,.95,b); gM*=1.-b; gS*=1.-.8*b; } gC=c; diffuseColor.rgb=c; }`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=gR;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=gM;').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=gE;')
        .replace('#include <normal_fragment_maps>', `{ vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition),r1=cross(sy,normal),r2=cross(normal,sx); float det=dot(sx,r1); vec2 dh=clamp(vec2(dFdx(gH),dFdy(gH)),-.003,.003); normal=normalize(abs(det)*normal-sign(det)*(dh.x*r1+dh.y*r2)); }`)
        .replace('#include <output_fragment>', `{ vec3 n=inverseTransformDirection(normal,viewMatrix),e=normalize(vW-cameraPosition),rv=reflect(e,n); float f=pow(1.-clamp(dot(-e,n),0.,1.),5.),gl=(1.-gR)*(1.-gR); vec3 sky=mix(uHor*.16,uTop*.9+uHor*.35,smoothstep(-.08,.45,rv.y))+uHor*.55*exp(-pow(rv.y*6.-.6,2.)); sky+=vec3(1.1,1.05,.95)*smoothstep(.86,.97,dot(rv,normalize(vec3(.35,.80,.45)))); outgoingLight+=sky*gS*step(.001,1.-step(3.5,vI)*step(vI,4.5))*((mix(vec3(.05),gC*1.5,gM)+(vI>2.5&&vI<3.5?.16:0.))*(gl+.12)+f*gl*.55); }
        float lit; vec3 dum=overlay(outgoingLight,vW.xz,lit); float g=dot(outgoingLight,vec3(.3,.6,.1)); outgoingLight=mix(mix(vec3(g),uFogC,.35)*.30,outgoingLight,lit); outgoingLight=haze(outgoingLight,vW);\n#include <output_fragment>`).replace('uniform vec3 uFogC,uHor,uSun,uStar;', 'uniform vec3 uFogC,uHor,uSun,uStar,uTop;'); };
    return m;
  }
  const mesh = (b, mat) => { const m = new T.Mesh(b.geometry(mat.userData.detail), mat); m.castShadow = m.receiveShadow = true; return m; };
  window.Build3D = { Builder, material, unitMaterial, mesh, M, V, col };
})();
