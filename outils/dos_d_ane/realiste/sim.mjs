// node sim.mjs -> sim_<id>.json pour chaque véhicule (transformations à 60 Hz + événements sonores)
import * as C from '/root/rend/node_modules/cannon-es/dist/cannon-es.js';
import fs from 'fs'; import { createRequire } from 'module';
const { VEH, BUMPS } = createRequire(import.meta.url)(process.env.VEHF || './veh.js');
const only = process.argv[2];
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
for (const V of VEH) {
  if (only && V.id !== only) continue;
  seed = 11 + V.id.length * 97;
  const W = new C.World({ gravity: new C.Vec3(0, -9.82, 0) });
W.defaultContactMaterial.friction = 0.25; W.defaultContactMaterial.restitution = 0.15;
  const ground = new C.Body({ mass: 0, shape: new C.Box(new C.Vec3(150, 1, 300)) }); ground.position.set(0, -1, 200); ground.updateAABB(); W.addBody(ground);
  const qb = new C.Quaternion(); qb.setFromEuler(0, 0, Math.PI / 2);
  const bumpZ = [];
  for (let i = 0; i < BUMPS.n; i++) for (const side of [-1, 1]) {
    const z = BUMPS.z0 + i * BUMPS.dz + (side > 0 ? 0.8 : 0);
    const b = new C.Body({ mass: 0, shape: new C.Cylinder(BUMPS.r, BUMPS.r, BUMPS.w, 16) });
    b.position.set(side * BUMPS.w / 2, BUMPS.y, z); b.quaternion.copy(qb); b.updateAABB(); W.addBody(b); bumpZ.push(z);
  }
  if (process.env.DBG) for (let z = 19; z < 23; z += 0.25) { const r = new C.RaycastResult(); W.raycastClosest(new C.Vec3(0.78, 3, z), new C.Vec3(0.78, -1, z), {}, r); console.log("z", z, r.hasHit && r.hitPointWorld.y.toFixed(2), r.body && r.body.id); }
  const ch = new C.Body({ mass: V.mass, shape: new C.Box(new C.Vec3(...V.half)), angularDamping: 0.1, linearDamping: 0.01 });
  const y0 = -V.conY + V.rest + V.wr - 0.05;
  ch.position.set(0, y0, -25); W.addBody(ch);
  const veh = new C.RaycastVehicle({ chassisBody: ch, indexRightAxis: 0, indexUpAxis: 1, indexForwardAxis: 2 });
  const pos = [[-V.track, V.axF], [V.track, V.axF], [-V.track, V.axR], [V.track, V.axR]];
  for (const [x, z] of pos) veh.addWheel({ radius: V.wr, directionLocal: new C.Vec3(0, -1, 0), axleLocal: new C.Vec3(-1, 0, 0),
    chassisConnectionPointLocal: new C.Vec3(x, V.conY, z), suspensionStiffness: V.stiff, suspensionRestLength: V.rest,
    dampingRelaxation: V.damp, dampingCompression: V.damp * 0.9, frictionSlip: 2.2, rollInfluence: 0.04, maxSuspensionForce: 1e6,
    maxSuspensionTravel: V.rest * 0.9, customSlidingRotationalSpeed: -30, useCustomSlidingRotationalSpeed: true });
  veh.addToWorld(W);
  ch.velocity.set(0, 0, V.speed);
  const gone = [false, false, false, false]; const free = {}; const parts = {};
  const ev = []; let failed = false, failT = null, score = null, t = 0; const fr = [];
  const lastSusp = [0, 0, 0, 0];
  ch.addEventListener('collide', e => { const iv = Math.abs(e.contact.getImpactVelocityAlongNormal()); if (iv > 1.5) ev.push({ t, k: 'hit', v: iv }); });
  const pending = V.events.map(e => ({ ...e }));
  const local2world = (v) => ch.quaternion.vmult(new C.Vec3(...v));
  const spawn = (shape, lp, q, kick) => {
    const b = new C.Body({ mass: 30, shape }); const wp = ch.pointToWorldFrame(new C.Vec3(...lp)); b.position.copy(wp); b.quaternion.copy(q);
    const rv = ch.getVelocityAtWorldPoint(wp, new C.Vec3()); b.velocity.copy(rv); b.velocity.x += kick[0]; b.velocity.y += kick[1]; b.velocity.z += kick[2];
    b.angularVelocity.set((rnd() - .5) * 20, (rnd() - .5) * 20, (rnd() - .5) * 20); b.linearDamping = 0.05; W.addBody(b); return b; };
  const bumpIdx = () => { const fz = ch.position.z + V.axF; return Math.max(0, Math.min(100, Math.floor((fz - BUMPS.z0) / BUMPS.dz) + 1)); };
  let endT = null; let reached = 0;
  for (let step = 0; step < 240 * 30; step++) {
    const nb = bumpIdx(); if (!failed) reached = Math.max(reached, nb);
    for (const e of pending) if (!e.done && nb >= e.bump) {
      e.done = true;
      if (e.wheel !== undefined) { const i = e.wheel; gone[i] = true; const wi = veh.wheelInfos[i];
        veh.updateWheelTransform(i); const tr = wi.worldTransform; const q = tr.quaternion.mult(new C.Quaternion().setFromEuler(0, 0, Math.PI / 2));
        const b = new C.Body({ mass: 40, shape: new C.Cylinder(V.wr, V.wr, V.ww, 16) }); b.position.copy(tr.position); b.quaternion.copy(q);
        b.velocity.copy(ch.velocity); b.velocity.y += 3 + rnd() * 2; b.velocity.x += (pos[i][0] > 0 ? 1 : -1) * (2 + rnd() * 2);
        b.angularVelocity.copy(local2world([-ch.velocity.z / V.wr, 0, 0])); W.addBody(b); free[i] = b;
        wi.radius = 0.01; wi.suspensionRestLength = 0.01; wi.maxSuspensionTravel = 0.005; wi.frictionSlip = 0.0;
        ev.push({ t, k: 'wheel' }); if (!failed) { failed = true; failT = t; score = nb; } }
      if (e.part) { const bx = V.boxes.find(b => b.part === e.part); parts[e.part] = spawn(new C.Box(new C.Vec3(bx.s[0] / 2, bx.s[1] / 2, bx.s[2] / 2)), bx.p, ch.quaternion, [(rnd() - .5) * 4, 2 + rnd() * 3, -2 - rnd() * 3]); ev.push({ t, k: 'part' }); }
      if (e.roll || e.pitch || e.yaw) { const w = local2world([e.pitch || 0, e.yaw || 0, e.roll || 0]); ch.angularVelocity.vadd(w, ch.angularVelocity); ch.velocity.y += 1.5; ev.push({ t, k: 'crash' }); }
    }
    // conduite : vitesse + maintien de cap tant que tout va bien
    const fwd = local2world([0, 0, 1]); const v = ch.velocity.dot(fwd);
    for (let i = 0; i < 4; i++) {
      if (failed) { veh.applyEngineForce(0, i); veh.setBrake(V.mass * 0.6, i); continue; }
      veh.applyEngineForce(i >= 2 ? Math.max(-1, Math.min(1, (V.speed - v) * 0.5)) * V.mass * -4 : 0, i); veh.setBrake(0, i);
      if (i < 2) veh.setSteeringValue(Math.max(-0.2, Math.min(0.2, -(ch.position.x * 0.05 + fwd.x * 1.2))), i);
    }
    if (!failed) { const dv = V.speed - ch.velocity.z; ch.applyForce(new C.Vec3(-ch.position.x * V.mass * 0.6, 0, V.mass * Math.max(-3, Math.min(12, dv * 3)))); }
    W.step(1 / 240); t += 1 / 240; if (process.env.DBG && step % 120 === 0) console.log(t.toFixed(2), ch.position.y.toFixed(2), ch.position.z.toFixed(1), ch.velocity.z.toFixed(1), veh.wheelInfos.map(w => w.isInContact + ":" + w.suspensionLength.toFixed(2)).join(" "));
    // chocs des roues sur les dos-d'âne
    for (let i = 0; i < 4; i++) { if (gone[i]) continue; const wi = veh.wheelInfos[i]; const dv = wi.suspensionRelativeVelocity;
      if (wi.isInContact && dv - lastSusp[i] < -2.2) ev.push({ t, k: 'thump', w: i, v: -(dv - lastSusp[i]) }); lastSusp[i] = dv; }
    if (step % 4 === 0) {
      const P = b => [+b.position.x.toFixed(3), +b.position.y.toFixed(3), +b.position.z.toFixed(3), +b.quaternion.x.toFixed(4), +b.quaternion.y.toFixed(4), +b.quaternion.z.toFixed(4), +b.quaternion.w.toFixed(4)];
      const wl = [];
      for (let i = 0; i < 4; i++) { if (gone[i]) { wl.push(P(free[i])); continue; } veh.updateWheelTransform(i); const tr = veh.wheelInfos[i].worldTransform;
        const q = tr.quaternion.mult(new C.Quaternion().setFromEuler(0, 0, Math.PI / 2)); wl.push(P({ position: tr.position, quaternion: q })); }
      const pp = {}; for (const k in parts) pp[k] = P(parts[k]);
      fr.push({ c: P(ch), w: wl, p: pp, n: failed ? score : reached });
    }
    if (!failed && reached >= 100 && endT === null) { endT = t + 1.2; score = 100; ev.push({ t, k: 'win' }); }
    if (failed && t > failT + 2.6) break;
    if (endT !== null && t > endT) break;
  }
  const out = { id: V.id, score: score ?? reached, failT, dur: t, frames: fr, ev };
  fs.writeFileSync(`sim_${V.id}.json`, JSON.stringify(out));
  const last = fr[fr.length - 1];
  console.log(V.id, 'score', out.score, 'failT', failT && failT.toFixed(2), 'dur', t.toFixed(2), 'end', last.c.slice(0, 3), 'thumps', ev.filter(e => e.k === 'thump').length, 'hits', ev.filter(e => e.k === 'hit').length);
}
