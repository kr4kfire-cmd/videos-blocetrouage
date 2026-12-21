/* global THREE, VEH, BUMPS, SIMS */
const Wd = 1080, Hd = 1920;
const cv = document.getElementById('c'); cv.width = Wd; cv.height = Hd;
const ctx = cv.getContext('2d');
const gl = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
gl.setSize(Wd, Hd, false); gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap;
gl.outputColorSpace = THREE.SRGBColorSpace; gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.05;
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(50, Wd / Hd, 0.1, 900);
let sd = 12345; const R = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
// ciel
{ const g = new THREE.SphereGeometry(800, 32, 16); const c = []; const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const y = p.getY(i) / 800; const a = new THREE.Color('#e9eef0'), b = new THREE.Color('#5d9be0'); const k = Math.min(1, Math.max(0, y * 2.2)); const col = a.lerp(b, k); c.push(col.r, col.g, col.b); }
  g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
  const sky = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false })); scene.add(sky); window.SKY = sky; }
scene.fog = new THREE.Fog('#dfe7ea', 120, 520);
scene.add(new THREE.HemisphereLight('#cfe3ff', '#b08d5e', 0.9));
const sun = new THREE.DirectionalLight('#fff3df', 2.6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -25, right: 25, top: 25, bottom: -25, near: 1, far: 120 }); sun.shadow.bias = -0.0004;
scene.add(sun); scene.add(sun.target);
const tex = (w, h, draw, rx, ry) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
const noise = (base, amp, n) => (x, w, h) => { x.fillStyle = base; x.fillRect(0, 0, w, h); for (let i = 0; i < n; i++) { const v = (R() - .5) * amp; x.fillStyle = `rgba(${v > 0 ? 255 : 0},${v > 0 ? 255 : 0},${v > 0 ? 255 : 0},${Math.abs(v)})`; x.fillRect(R() * w, R() * h, 2 + R() * 3, 2 + R() * 3); } };
// sol + route
const sand = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200), new THREE.MeshStandardMaterial({ map: tex(512, 512, noise('#cdb183', .25, 9000), 120, 120), roughness: 1 }));
sand.rotation.x = -Math.PI / 2; sand.position.set(0, -0.01, 150); sand.receiveShadow = true; scene.add(sand);
const roadT = tex(256, 512, (x, w, h) => { noise('#5d5f62', .22, 7000)(x, w, h); x.fillStyle = '#f2f2f2'; x.fillRect(6, 0, 10, h); x.fillRect(w - 16, 0, 10, h); }, 1, 60);
const road = new THREE.Mesh(new THREE.PlaneGeometry(8.4, 480), new THREE.MeshStandardMaterial({ map: roadT, roughness: .9 }));
road.rotation.x = -Math.PI / 2; road.position.set(0, 0.005, 180); road.receiveShadow = true; scene.add(road);
// dos-d'âne (jaune/noir)
const bumpT = tex(512, 64, (x, w, h) => { for (let i = 0; i < 16; i++) { x.fillStyle = i % 2 ? '#1c1c1c' : '#f5c518'; x.fillRect(i * w / 16, 0, w / 16, h); } }, 1, 1);
{ const g = new THREE.CylinderGeometry(BUMPS.r, BUMPS.r, BUMPS.w - 0.06, 24, 1, false); g.rotateZ(Math.PI / 2);
  // UV : rayures le long de la longueur
  const m = new THREE.MeshStandardMaterial({ map: bumpT, roughness: .7 });
  const im = new THREE.InstancedMesh(g, m, BUMPS.n * 2); const d = new THREE.Object3D(); let k = 0;
  for (let i = 0; i < BUMPS.n; i++) for (const s of [-1, 1]) { d.position.set(s * BUMPS.w / 2, BUMPS.y, BUMPS.z0 + i * BUMPS.dz + (s > 0 ? .8 : 0)); d.updateMatrix(); im.setMatrixAt(k++, d.matrix); }
  im.receiveShadow = true; im.castShadow = true; scene.add(im); }
// panneaux tous les 10 dos-d'âne + arches départ/arrivée
const label = (txt, bg, fg, w, h) => tex(w, h, (x) => { x.fillStyle = bg; x.fillRect(0, 0, w, h); x.fillStyle = fg; x.font = `900 ${h * .72}px "Inter Display"`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(txt, w / 2, h / 2 + h * .04); x.lineWidth = h * .06; x.strokeStyle = fg; x.strokeRect(h * .05, h * .05, w - h * .1, h - h * .1); }, 1, 1);
const post = new THREE.MeshStandardMaterial({ color: '#888' });
for (let i = 10; i <= 90; i += 10) { const z = BUMPS.z0 + (i - 1) * BUMPS.dz + 1.2;
  const p = new THREE.Mesh(new THREE.CylinderGeometry(.06, .06, 2.2), post); p.position.set(-5.4, 1.1, z); p.castShadow = true; scene.add(p);
  const b = new THREE.Mesh(new THREE.BoxGeometry(1.4, .9, .06), [post, post, post, post, new THREE.MeshStandardMaterial({ map: label(String(i), '#ffffff', '#d4202a', 256, 160) }), post]); b.position.set(-5.4, 2.2, z - .04); b.rotation.y = Math.PI; b.castShadow = true; scene.add(b); }
const arch = (z, txt, chk) => { const g = new THREE.Group(); const pm = new THREE.MeshStandardMaterial({ color: '#e7e7e7' });
  for (const s of [-1, 1]) { const p = new THREE.Mesh(new THREE.BoxGeometry(.4, 6, .4), pm); p.position.set(s * 5.6, 3, 0); p.castShadow = true; g.add(p); }
  const t = chk ? tex(512, 96, (x, w, h) => { for (let i = 0; i < 16; i++) for (let j = 0; j < 3; j++) { x.fillStyle = (i + j) % 2 ? '#111' : '#fff'; x.fillRect(i * 32, j * 32, 32, 32); } }, 1, 1) : label(txt, '#d4202a', '#ffffff', 512, 96);
  const ban = new THREE.Mesh(new THREE.BoxGeometry(11.6, 1.2, .2), new THREE.MeshStandardMaterial({ map: t })); ban.position.y = 6; ban.castShadow = true; g.add(ban);
  if (chk) { const l2 = new THREE.Mesh(new THREE.BoxGeometry(5, .9, .22), new THREE.MeshStandardMaterial({ map: label('ARRIVÉE', '#ffffff', '#111', 512, 96) })); l2.position.y = 7.1; g.add(l2); }
  g.position.z = z; scene.add(g); };
arch(BUMPS.z0 - 4, "100 DOS-D'ÂNE", false); arch(BUMPS.z0 + 100 * BUMPS.dz + 4, '', true);
// décor : montagnes, arbres, rochers
{ const mm = new THREE.MeshStandardMaterial({ color: '#a9845c', flatShading: true, roughness: 1 }); const snow = new THREE.MeshStandardMaterial({ color: '#f4f6f8', flatShading: true });
  for (let i = 0; i < 26; i++) { const h = 50 + R() * 90, r = 60 + R() * 70; const s = R() < .5 ? -1 : 1;
    const m = new THREE.Mesh(new THREE.ConeGeometry(r, h, 7, 1), mm); m.position.set(s * (170 + R() * 200), h / 2 - 2, -150 + i * 30 + R() * 30); m.rotation.y = R() * 6; scene.add(m);
    if (h > 95) { const c = new THREE.Mesh(new THREE.ConeGeometry(r * .3, h * .3, 7, 1), snow); c.position.copy(m.position); c.position.y = h - h * .15 - 2; c.rotation.y = m.rotation.y; scene.add(c); } }
  const tr = new THREE.InstancedMesh(new THREE.ConeGeometry(1.4, 4.5, 7), new THREE.MeshStandardMaterial({ color: '#4f8a3a', flatShading: true }), 420);
  const tk = new THREE.InstancedMesh(new THREE.CylinderGeometry(.18, .22, 1.4), new THREE.MeshStandardMaterial({ color: '#6b4a2b' }), 420);
  const yl = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1.6, 0), new THREE.MeshStandardMaterial({ color: '#e3b23c', flatShading: true }), 160);
  const rk = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(.7, 0), new THREE.MeshStandardMaterial({ color: '#9c968c', flatShading: true }), 220);
  const d = new THREE.Object3D(); let n = 0, ny = 0;
  for (let i = 0; i < 420; i++) { const s = R() < .5 ? -1 : 1; const x = s * (9 + Math.pow(R(), 1.6) * 80), z = -60 + R() * 420, sc = .7 + R() * .8;
    d.position.set(x, 2.2 * sc + 1.2 * sc, z); d.scale.set(sc, sc, sc); d.rotation.set(0, R() * 6, 0); d.updateMatrix(); tr.setMatrixAt(n, d.matrix);
    d.position.y = .7 * sc; d.updateMatrix(); tk.setMatrixAt(n, d.matrix); n++;
    if (ny < 160 && R() < .4) { d.position.set(x + 3 * s, 2.2, z + 4); d.scale.set(1, 1.4, 1); d.updateMatrix(); yl.setMatrixAt(ny++, d.matrix); } }
  for (let i = 0; i < 220; i++) { const s = R() < .5 ? -1 : 1; d.position.set(s * (5.8 + R() * 30), .1, -40 + R() * 400); const sc = .4 + R() * 1.1; d.scale.set(sc, sc * .7, sc); d.rotation.set(R(), R() * 6, R()); d.updateMatrix(); rk.setMatrixAt(i, d.matrix); }
  for (const m of [tr, tk, yl, rk]) { m.castShadow = true; m.receiveShadow = true; scene.add(m); } }
// véhicules
const mats = {}; const matFor = (c, V) => { const k = c === 'body' ? V.color : c; if (mats[k]) return mats[k];
  let m; if (c === 'glass') m = new THREE.MeshStandardMaterial({ color: '#1b2430', roughness: .15, metalness: .6 });
  else if (c === 'light') m = new THREE.MeshStandardMaterial({ color: '#fff7d6', emissive: '#fff1b0', emissiveIntensity: .8 });
  else m = new THREE.MeshStandardMaterial({ color: k, roughness: .45, metalness: .25 }); return (mats[k] = m); };
const tireM = new THREE.MeshStandardMaterial({ color: '#191919', roughness: .9 }), rimM = new THREE.MeshStandardMaterial({ color: '#c9ccd1', metalness: .7, roughness: .3 });
const mkWheel = V => { const g = new THREE.Group(); const t = new THREE.Mesh(new THREE.CylinderGeometry(V.wr, V.wr, V.ww, 28), tireM); t.castShadow = true; g.add(t);
  for (const s of [-1, 1]) { const r = new THREE.Mesh(new THREE.CylinderGeometry(V.wr * .55, V.wr * .55, .02, 20), rimM); r.position.y = s * (V.ww / 2 + .005); g.add(r);
    const sp = new THREE.Mesh(new THREE.BoxGeometry(V.wr * 1.05, .03, .12), rimM); sp.position.y = s * (V.ww / 2 + .015); g.add(sp);
    const sp2 = sp.clone(); sp2.rotation.y = Math.PI / 2; g.add(sp2); } return g; };
const CARS = VEH.map(V => { const g = new THREE.Group(); const parts = {};
  const W2 = V.half[0] * 2; const ext = (pts, w, mat) => { const sh = new THREE.Shape(pts.map(q => new THREE.Vector2(q[0], q[1]))); const g = new THREE.ExtrudeGeometry(sh, { depth: w - .08, bevelEnabled: true, bevelThickness: .04, bevelSize: .04, bevelSegments: 2 });
    g.translate(0, 0, -(w - .08) / 2); g.rotateY(-Math.PI / 2); const m = new THREE.Mesh(g, mat); m.castShadow = true; m.receiveShadow = true; g2.add(m); };
  const g2 = g; ext(V.low, W2, matFor('body', V)); if (V.cab) ext(V.cab, W2 * .9, matFor('glass', V));
  if (V.roof) { const m = new THREE.Mesh(new THREE.BoxGeometry(W2 * .9 + .04, .07, V.roof[1] - V.roof[0] + .12), matFor('body', V)); m.position.set(0, V.roof[2] + .01, (V.roof[0] + V.roof[1]) / 2 - .03); m.castShadow = true; g.add(m); }
  for (const b of V.boxes) { const m = new THREE.Mesh(new THREE.BoxGeometry(...b.s), matFor(b.c, V)); m.position.set(...b.p); m.castShadow = true; m.receiveShadow = true;
    if (b.part) { parts[b.part] = m; } g.add(m); }
  const wheels = [0, 1, 2, 3].map(() => mkWheel(V)); g.visible = false; scene.add(g); wheels.forEach(w => { w.visible = false; scene.add(w); });
  return { V, g, parts, wheels }; });
// poussière
const dustM = new THREE.MeshStandardMaterial({ color: '#d8c4a0', transparent: true, opacity: .35, roughness: 1, depthWrite: false });
const dust = Array.from({ length: 40 }, () => { const m = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 1), dustM.clone()); m.visible = false; scene.add(m); return m; });
// ---------- minutage ----------
const VID = { citadine: 8.2, sport: 9.2, campingcar: 10, bus: 10.8, pickup: 12, monster: 11.5 };
const CAMS = ['chase', 'side', 'front', 'wheel', 'high', 'side2'];
const SEG = []; let T = 0;
const push = (vi, s0, s1, rate, cam, extra) => { const d = (s1 - s0) / rate; SEG.push({ vi, s0, s1, rate, cam, t0: T, t1: T + d, ...extra }); T += d; };
const smooth = SIMS.map(S => { const n = S.frames.length; const a = S.frames.map(f => f.c.slice(0, 3)); const o = a.map(v => v.slice());
  for (let k = 0; k < 3; k++) { let m = a[0][k]; for (let i = 0; i < n; i++) { m += (a[i][k] - m) * (k === 2 ? .5 : .12); o[i][k] = m; } m = o[n - 1][k]; for (let i = n - 1; i >= 0; i--) { m += (o[i][k] - m) * (k === 2 ? .5 : .12); o[i][k] = m; } } return o; });
const tAtZ = (S, z) => { for (let i = 0; i < S.frames.length; i++) if (S.frames[i].c[2] >= z) return i / 60; return S.dur; };
// couverture : monster truck en l'air
const MI = VEH.findIndex(v => v.id === 'monster'); { const S = SIMS[MI]; let bi = 0, by = -1; for (let i = 0; i < S.frames.length; i++) { const f = S.frames[i]; if (f.c[2] > 60 && f.c[2] < 200 && f.c[1] > by) { by = f.c[1]; bi = i; } }
  push(MI, bi / 60 - 0.12, bi / 60 + 0.12, 0.2, 'hero', { cover: true }); }
VEH.forEach((V, vi) => { const S = SIMS[vi]; const L = VID[V.id]; const ci = vi * 2;
  const tb = tAtZ(S, BUMPS.z0 - V.axF) - 0.7; const fail = S.failT;
  const runEnd = fail ? fail - 0.9 : tAtZ(S, BUMPS.z0 + 100 * BUMPS.dz - V.axF + 2) + 1.4;
  const tail = fail ? 1.5 + 1.6 + 1.5 : 0; const budget = L - tail; const span = runEnd - tb;
  const k = Math.max(1, Math.round(budget / 2.1)); const len = budget / k;
  for (let i = 0; i < k; i++) { const st = k === 1 ? tb : tb + i * (span - len) / (k - 1); push(vi, st, st + Math.min(len, span), 1, CAMS[(ci + i) % CAMS.length], { first: i === 0, last: !fail && i === k - 1 }); }
  if (fail) { push(vi, fail - 0.9, fail + 0.6, 1, CAMS[(ci + k) % CAMS.length]); push(vi, fail - 0.3, fail + 0.5, 0.5, 'orbit', { slow: true }); push(vi, fail + 0.6, fail + 2.1, 1, 'high2', { result: true }); }
});
{ const S = SIMS[MI]; const e = S.dur - 0.02; push(MI, e - 0.001, e, 0.0004, 'orbitEnd', { endcard: true }); }
window.getTotal = () => T;
window.getTimeline = () => SEG.map(s => ({ vi: s.vi, id: VEH[s.vi].id, s0: s.s0, s1: s.s1, rate: s.rate, t0: s.t0, t1: s.t1, cam: s.cam }));
// ---------- rendu ----------
const qa = new THREE.Quaternion(), qb2 = new THREE.Quaternion();
const lerpF = (A, B, u) => [A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u, A[2] + (B[2] - A[2]) * u];
const setT = (o, A, B, u) => { o.position.set(...lerpF(A, B, u)); qa.set(A[3], A[4], A[5], A[6]); qb2.set(B[3], B[4], B[5], B[6]); o.quaternion.slerpQuaternions(qa, qb2, u); };
const V3 = (a) => new THREE.Vector3(...a);
function placeCar(vi, st) { const S = SIMS[vi], C = CARS[vi]; const fi = Math.max(0, Math.min(S.frames.length - 1.001, st * 60)); const i = Math.floor(fi), u = fi - i;
  const A = S.frames[i], B = S.frames[Math.min(i + 1, S.frames.length - 1)];
  C.g.visible = true; setT(C.g, A.c, B.c, u);
  for (let w = 0; w < 4; w++) { C.wheels[w].visible = true; setT(C.wheels[w], A.w[w], B.w[w], u); }
  for (const id in C.parts) { const m = C.parts[id]; if (A.p[id]) { if (m.parent !== scene) { scene.add(m); } m.scale.set(1, 1, 1); setT(m, A.p[id], (B.p[id] || A.p[id]), u); } else if (m.parent !== C.g) { C.g.add(m); const b = C.V.boxes.find(x => x.part === id); m.position.set(...b.p); m.quaternion.identity(); } }
  const sm = smooth[vi]; const sA = sm[i], sB = sm[Math.min(i + 1, sm.length - 1)];
  return { pos: V3(lerpF(A.c, B.c, u)), sp: V3(lerpF(sA, sB, u)), n: A.n, S };
}
function camFor(seg, st, info, V) { const sp = info.sp; const L = V.half[2] * 2, H = V.half[1] * 2; const u = (st - seg.s0) / Math.max(1e-6, seg.s1 - seg.s0);
  const S = SIMS[seg.vi]; const endP = smooth[seg.vi][Math.min(S.frames.length - 1, Math.floor(seg.s1 * 60))];
  let p, l; cam.fov = 50;
  switch (seg.cam) {
    case 'chase': p = sp.clone().add(new THREE.Vector3(1.8, 1.6 + H, -5.5 - L * .9)); l = sp.clone().add(new THREE.Vector3(0, .4, 6)); break;
    case 'side': p = new THREE.Vector3(-6.5 - L * .6, 1.2 + H * .3, sp.z + 1 + u * 1.5); l = sp.clone().add(new THREE.Vector3(0, .2, .5)); break;
    case 'side2': p = new THREE.Vector3(7 + L * .6, 2.4 + H * .3, sp.z - 2); l = sp.clone().add(new THREE.Vector3(0, .2, 1)); break;
    case 'front': { const mid = smooth[seg.vi][Math.min(S.frames.length - 1, Math.floor((seg.s0 + seg.s1) * 30))]; p = new THREE.Vector3(3.6 + V.half[0] + V.wr * 2, .9 + H * .3, mid[2] + 7 + L + V.wr * 6); } l = sp.clone().add(new THREE.Vector3(0, .3, 0)); cam.fov = 42; break;
    case 'wheel': p = sp.clone().add(new THREE.Vector3(V.track + V.ww + 1.6, -sp.y + .55, L * .55 + 1.2)); l = sp.clone().add(new THREE.Vector3(0, -.1, -L * .2)); cam.fov = 58; break;
    case 'high': p = sp.clone().add(new THREE.Vector3(6, 8 + H, -7 - L * .5)); l = sp.clone().add(new THREE.Vector3(0, 0, 3)); break;
    case 'high2': { const a = smooth[seg.vi][Math.floor(seg.s0 * 60)]; p = new THREE.Vector3(a[0] + 3.5 + L * .3, 9.5 + H, a[2] + 7 + L * .5); l = sp.clone(); break; }
    case 'orbit': { const a = smooth[seg.vi][Math.floor(seg.s0 * 60)]; const ang = -0.6 + u * 0.9; const r = 6 + L * .7; p = new THREE.Vector3(a[0] + Math.cos(ang) * r, 1.6 + H * .5, a[2] + 4 + Math.sin(ang) * r); l = info.pos.clone(); cam.fov = 46; break; }
    case 'hero': p = sp.clone().add(new THREE.Vector3(4.2, -sp.y + .5, 6.5)); l = sp.clone().add(new THREE.Vector3(-.3, .3, 0)); cam.fov = 55; break;
    case 'orbitEnd': p = sp.clone().add(new THREE.Vector3(5.5, 2.5, 7)); l = sp.clone().add(new THREE.Vector3(0, .8, 0)); break;
  }
  cam.position.copy(p); cam.lookAt(l); cam.setViewOffset(Wd, Hd, 0, seg.cover ? -120 : 170, Wd, Hd); cam.updateProjectionMatrix(); window.SKY.position.copy(p);
  sun.position.copy(sp).add(new THREE.Vector3(18, 30, -10)); sun.target.position.copy(sp); }
// textes
const FONT = '"Inter Display"';
function txt(s, x, y, size, fill, stroke, align = 'center', lw = 0.16) { ctx.font = `900 ${size}px ${FONT}`; ctx.textAlign = align; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  ctx.lineWidth = size * lw; ctx.strokeStyle = stroke; ctx.strokeText(s, x, y); ctx.fillStyle = fill; ctx.fillText(s, x, y); }
function fitTxt(s, x, y, size, maxW, fill, stroke) { ctx.font = `900 ${size}px ${FONT}`; const w = ctx.measureText(s).width; txt(s, x, y, w > maxW ? size * maxW / w : size, fill, stroke); }
const ease = x => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
function overlay(seg, t, info) {
  const V = VEH[seg.vi]; const lt = t - seg.t0;
  if (seg.cover) { // miniature
    ctx.fillStyle = 'rgba(0,0,0,0.18)'; ctx.fillRect(0, 0, Wd, Hd);
    fitTxt("100 DOS-D'ÂNE", Wd / 2, 470, 150, 980, '#ffffff', '#000'); fitTxt('QUI VA TENIR ?!', Wd / 2, 640, 140, 980, '#ffd21f', '#000'); return; }
  if (seg.endcard) { const k = ease(lt / .4);
    ctx.fillStyle = `rgba(0,0,0,${0.45 * k})`; ctx.fillRect(0, 0, Wd, Hd);
    fitTxt('QUEL VÉHICULE', Wd / 2, 560, 120, 960, '#ffffff', '#000'); fitTxt('JE TESTE ENSUITE ?', Wd / 2, 700, 110, 960, '#ffd21f', '#000');
    fitTxt('DIS-LE EN COMMENTAIRE', Wd / 2, 900, 70, 900, '#ffffff', '#000');
    ctx.fillStyle = '#e8343a'; const bw = 560, bh = 120, by = 1120; ctx.beginPath(); ctx.roundRect(Wd / 2 - bw / 2, by, bw, bh, 60); ctx.fill(); txt('ABONNE-TOI', Wd / 2, by + bh / 2 + 4, 64, '#fff', '#a01d22', 'center', 0.05);
    ctx.globalAlpha = 1; return; }
  // nom du véhicule (sous la zone sûre du haut)
  const first = SEG.find(s => s.vi === seg.vi && !s.cover);
  const since = t - first.t0; const pop = 0.85 + 0.15 * ease(since / .25);
  txt(`VÉHICULE ${seg.vi + 1}/6`, Wd / 2, 300, 46, '#ffd21f', '#000');
  ctx.save(); ctx.translate(Wd / 2, 390); ctx.scale(pop, pop); fitTxt(V.name, 0, 0, 92, 1000, '#ffffff', '#000'); ctx.restore();
  // compteur
  const S = SIMS[seg.vi]; const n = info.n; const failed = S.failT && (seg.s0 * 1 + (t - seg.t0) * seg.rate) >= S.failT;
  const won = S.score === 100 && n >= 100;
  const y = 1350; const col = failed ? '#ff3b3b' : won ? '#3ee66a' : '#ffffff';
  txt(String(n), Wd / 2, y, 170, col, '#000', 'center', .1);
  txt("/ 100 DOS-D'ÂNE", Wd / 2, y + 112, 46, '#ffffff', '#000');
  if (seg.slow) { txt('RALENTI', 130, 520, 60, '#ffffff', '#000', 'left'); ctx.fillStyle = '#ff3b3b'; ctx.beginPath(); ctx.arc(92, 520, 20, 0, 7); ctx.fill(); }
  if (seg.result || (won && seg.last)) { const k = ease((t - seg.t0) / .3); ctx.save(); ctx.translate(Wd / 2, 1080); ctx.scale(k, k); ctx.rotate(-0.05);
    const msg = won ? 'IL A TOUT PASSÉ !' : 'ÉLIMINÉ !'; ctx.font = `900 96px ${FONT}`; const w = ctx.measureText(msg).width + 90;
    ctx.fillStyle = won ? '#22b24c' : '#d4202a'; ctx.beginPath(); ctx.roundRect(-w / 2, -75, w, 150, 26); ctx.fill(); txt(msg, 0, 6, 96, '#fff', 'rgba(0,0,0,.35)', 'center', .06); ctx.restore(); }
}
function dustAt(vi, st) { const S = SIMS[vi]; let k = 0; for (const e of S.ev) { if (k >= dust.length) break; if (e.k === 'thump') continue; const a = st - e.t; if (a < 0 || a > 1.2) continue;
    const fi = Math.min(S.frames.length - 1, Math.floor(e.t * 60)); const c = S.frames[fi].c; for (let j = 0; j < 3 && k < dust.length; j++) { const m = dust[k++]; m.visible = true; const s = .3 + a * 1.4 + j * .15; m.scale.set(s, s * .7, s);
      m.position.set(c[0] + (j - 1) * 1.2, .3 + a * .8, c[2] - j * .8 + a * 2); m.material.opacity = .4 * (1 - a / 1.2); } }
  for (; k < dust.length; k++) dust[k].visible = false; }
window.renderFrame = (t) => {
  let seg = SEG.find(s => t >= s.t0 && t < s.t1) || SEG[SEG.length - 1];
  const st = Math.min(seg.s1, seg.s0 + (t - seg.t0) * seg.rate);
  CARS.forEach((C, i) => { if (i !== seg.vi) { C.g.visible = false; C.wheels.forEach(w => w.visible = false); for (const id in C.parts) if (C.parts[id].parent === scene) C.parts[id].visible = false; } else for (const id in C.parts) C.parts[id].visible = true; });
  const info = placeCar(seg.vi, st); dustAt(seg.vi, st);
  camFor(seg, st, info, VEH[seg.vi]); gl.render(scene, cam);
  ctx.drawImage(gl.domElement, 0, 0); overlay(seg, t, info);
};
window.READY = document.fonts.load('900 40px "Inter Display"').then(() => true);
