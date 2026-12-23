// ARCA — player movement: run, jump, light-tether swing, wall-run/climb, point zip, air dash.
// Pure logic (THREE math only) so tests can run it headless.
import * as THREE from 'three';
import { raycast, collide, roofAt } from './world.js';

export const P = {
  G: 26, RUN: 11, SPRINT: 17, JUMP: 11.5, ACC: 60, AIR_ACC: 11, MAX: 58, R: 0.6,
  SWING_RANGE: 72, ASSIST: 11, ZIP_SPEED: 46, DASH: 22, WALL_UP: 14, WALL_RUN: 15,
};

const UP = new THREE.Vector3(0, 1, 0);
const v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), v3 = new THREE.Vector3();

export function createPlayer(city, spawn) {
  const pl = {
    p: spawn.clone(), v: new THREE.Vector3(), mode: 'air', modeT: 0, yaw: 0,
    anchor: new THREE.Vector3(), ropeL: 0, hasAnchor: false, wallN: new THREE.Vector3(), wallUp: false, wallT: 0,
    zipTarget: new THREE.Vector3(), dashes: 1, maxDashes: 1, dashT: 0, invuln: 0, groundT: 0, airT: 0,
    lastImpact: 0, landT: 9, events: [], reattachT: 0, swingHeldPrev: false, grounded: false, perfectT: 9,
    hp: 100, maxHp: 100, sprintT: 0, swingBoost: 1, combo: 0, lockMove: 0,
  };
  const contacts = [];
  const emit = (type, data = {}) => pl.events.push({ type, ...data });
  const setMode = (m) => { if (pl.mode !== m) { pl.mode = m; pl.modeT = 0; } };
  const feetY = () => pl.p.y - P.R;

  function findAnchor(inp) {
    // prefer travel direction, steer by input
    const hv = v1.set(pl.v.x, 0, pl.v.z); let fwd;
    if (hv.lengthSq() > 9) fwd = hv.normalize().clone(); else fwd = inp.camFwd.clone().setY(0).normalize();
    if (inp.mag > 0.2) fwd.lerp(v2.set(inp.mx, 0, inp.mz).normalize(), 0.8).normalize();
    const side = v3.crossVectors(UP, fwd).normalize().clone();
    let best = null, bestS = -1e9; const d = new THREE.Vector3();
    for (const yaw of [-0.7, -0.35, 0, 0.35, 0.7]) for (const pitch of [0.55, 0.8, 1.05, 1.25]) {
      d.copy(fwd).applyAxisAngle(UP, yaw); d.multiplyScalar(Math.cos(pitch)).addScaledVector(UP, Math.sin(pitch)).normalize();
      const o = v2.copy(pl.p).addScaledVector(UP, 0.8);
      const hit = raycast(city, o, d, P.SWING_RANGE);
      if (!hit || hit.t < 7) continue;
      const rise = hit.point.y - pl.p.y, ahead = v1.copy(hit.point).sub(pl.p).dot(fwd);
      const lat = Math.abs(v1.copy(hit.point).sub(pl.p).dot(side));
      let s = -Math.abs(rise - 22) * 0.6 - Math.abs(ahead - 22) * 0.5 - lat * 0.9;
      if (ahead < 4) s -= 30;
      if (rise < 4) s -= 40;
      if (hit.normal.y > 0.5) s -= 6;  // prefer walls/edges over flat roofs
      if (s > bestS) { bestS = s; best = hit; }
    }
    return best;
  }

  function startSwing(inp) {
    const hit = findAnchor(inp); if (!hit) return false;
    pl.anchor.copy(hit.point); pl.hasAnchor = true;
    const dist = pl.anchor.distanceTo(pl.p); pl.ropeL = Math.min(dist * 0.9, P.SWING_RANGE);
    setMode('swing'); pl.dashes = pl.maxDashes; emit('tether', { anchor: pl.anchor.clone() });
    // slight pull toward anchor gives a snappy start
    v1.copy(pl.anchor).sub(pl.p).normalize(); pl.v.addScaledVector(v1, 3);
    return true;
  }

  function release(inp, auto = false) {
    pl.hasAnchor = false; const sp = pl.v.length();
    const phase = sp > 0.1 ? pl.v.y / sp : 0; let perfect = false;
    if (pl.v.y > 0 && sp > 8) {
      if (!auto && phase > 0.2 && phase < 0.7) { perfect = true; pl.v.multiplyScalar(1.16 * pl.swingBoost); pl.v.y += 6; pl.perfectT = 0; }
      else { pl.v.multiplyScalar(1.04); pl.v.y += 3; }
    }
    clampSpeed(); setMode('air'); pl.reattachT = 0; emit('release', { perfect, auto });
  }

  function tryZip(inp) {
    const o = v2.copy(pl.p).addScaledVector(UP, 0.8);
    const hit = raycast(city, o, inp.camDir, 85); if (!hit || hit.t < 4) return false;
    const b = hit.box, t = hit.point.clone();
    if (hit.normal.y > 0.5) t.y += 1.2; else if (b.maxY - hit.point.y < 10) { t.y = b.maxY + 1.2; t.addScaledVector(hit.normal, -0.6); } else t.addScaledVector(hit.normal, 0.9);
    pl.zipTarget.copy(t); pl.zipOnTop = hit.normal.y > 0.5 || b.maxY - hit.point.y < 10; pl.zipWallN = hit.normal.clone();
    setMode('zip'); emit('tether', { anchor: t.clone(), zip: true }); return true;
  }

  function clampSpeed() { const s = pl.v.length(); if (s > P.MAX) pl.v.multiplyScalar(P.MAX / s); }

  function step(dt, inp) {
    pl.modeT += dt; pl.invuln = Math.max(0, pl.invuln - dt); pl.dashT = Math.max(0, pl.dashT - dt); pl.landT += dt; pl.perfectT += dt; pl.lockMove = Math.max(0, pl.lockMove - dt);
    const wish = v3.set(inp.mx, 0, inp.mz); const mag = Math.min(1, inp.mag || 0);
    if (wish.lengthSq() > 1e-6) wish.normalize();

    // ---------------- inputs that change mode
    if (inp.zip && pl.mode !== 'zip' && pl.mode !== 'kick') tryZip(inp);
    if (inp.dash && pl.dashes > 0 && pl.mode !== 'zip' && pl.mode !== 'kick') {
      const dir = mag > 0.1 ? wish.clone() : inp.camFwd.clone().setY(0).normalize();
      if (pl.mode === 'swing' || pl.mode === 'wall') { pl.hasAnchor = false; }
      const hs = Math.max(Math.hypot(pl.v.x, pl.v.z), P.DASH);
      pl.v.set(dir.x * hs, Math.max(pl.v.y, pl.grounded ? 0 : 3), dir.z * hs);
      if (!pl.grounded) pl.dashes--; pl.dashT = 0.28; pl.invuln = 0.35; setMode(pl.grounded ? 'ground' : 'dash'); emit('dash');
    }
    if (pl.mode === 'swing' && !inp.swing) release(inp);
    if (inp.swing && !pl.swingHeldPrev && (pl.mode === 'air' || pl.mode === 'dash' || pl.mode === 'ground' || pl.mode === 'wall')) {
      if (pl.mode === 'ground') { pl.v.y = P.JUMP; pl.p.y += 0.05; emit('jump'); setMode('air'); }
      if (pl.mode === 'wall') { pl.v.addScaledVector(pl.wallN, 9); pl.v.y = Math.max(pl.v.y, 6); setMode('air'); }
      if (!startSwing(inp)) emit('nofire');
    }
    // hold-to-chain: re-attach automatically after a short free flight
    if (inp.swing && pl.mode === 'air') {
      pl.reattachT += dt; pl.diving = false;
      if (pl.reattachT > 0.32 && feetY() - roofAt(city, pl.p.x, pl.p.z) > 3) { if (!(pl.reattachT % 0.1 < dt * 1.5 && startSwing(inp)) && pl.reattachT > 0.6) pl.diving = true; }
    } else pl.diving = false;
    pl.swingHeldPrev = inp.swing;

    // ---------------- per-mode physics
    if (pl.mode === 'ground') {
      pl.airT = 0; pl.groundT += dt; pl.dashes = pl.maxDashes;
      const moving = mag > 0.15; pl.sprintT = moving ? pl.sprintT + dt : 0;
      const top = pl.sprintT > 0.7 ? P.SPRINT : P.RUN;
      const tv = v1.copy(wish).multiplyScalar(top * mag);
      const hv = v2.set(pl.v.x, 0, pl.v.z), dv = tv.sub(hv); const ml = P.ACC * dt * (pl.dashT > 0 ? 0.15 : 1);
      if (dv.length() > ml) dv.setLength(ml); pl.v.x += dv.x; pl.v.z += dv.z;
      pl.v.y = -2;
      if (inp.jump) { pl.v.y = P.JUMP + Math.hypot(pl.v.x, pl.v.z) * 0.12; setMode('air'); emit('jump'); }
    } else if (pl.mode === 'air' || pl.mode === 'dash') {
      pl.airT += dt; pl.groundT = 0;
      if (pl.mode === 'dash' && pl.dashT <= 0) setMode('air');
      const g = pl.mode === 'dash' ? P.G * 0.25 : pl.diving ? P.G * 1.6 : P.G;
      pl.v.y -= g * dt;
      pl.v.x += wish.x * P.AIR_ACC * mag * dt; pl.v.z += wish.z * P.AIR_ACC * mag * dt;
      { const hs = Math.hypot(pl.v.x, pl.v.z); if (hs > 4 && mag > 0.1) { const cur = Math.atan2(pl.v.x, pl.v.z), want = Math.atan2(wish.x, wish.z); const ny = lerpAngle(cur, want, Math.min(1, 1.2 * mag * dt)); pl.v.x = Math.sin(ny) * hs; pl.v.z = Math.cos(ny) * hs; } }
      pl.v.y = Math.max(pl.v.y, -60);
    } else if (pl.mode === 'swing') {
      pl.airT += dt;
      pl.v.y -= P.G * dt;
      const d = v1.copy(pl.p).sub(pl.anchor); const len = d.length(); const n = d.divideScalar(len || 1);
      // assist: push along travel direction near the bottom of the arc (energy for flow)
      const below = Math.max(0, -n.y); const tang = v2.copy(pl.v).addScaledVector(n, -pl.v.dot(n));
      if (tang.lengthSq() > 0.01) pl.v.addScaledVector(tang.normalize(), P.ASSIST * below * pl.swingBoost * dt);
      // steer
      { const hs = Math.hypot(pl.v.x, pl.v.z); if (hs > 2 && mag > 0.1) { const cur = Math.atan2(pl.v.x, pl.v.z), want = Math.atan2(wish.x, wish.z); const ny = lerpAngle(cur, want, Math.min(1, 2.4 * mag * dt)); pl.v.x = Math.sin(ny) * hs; pl.v.z = Math.cos(ny) * hs; } }
      // shorten near ground so the arc clears the street
      const clear = feetY() - roofAt(city, pl.p.x, pl.p.z);
      if (clear < 6 && pl.v.y < 2) pl.ropeL = Math.max(6, pl.ropeL - (6 - clear) * 6 * dt);
      // auto release when swung up past the anchor
      if (n.y > 0.35 && pl.modeT > 0.4) release(inp, true);
    } else if (pl.mode === 'wall') {
      pl.airT = 0; pl.wallT += dt; pl.dashes = pl.maxDashes;
      const n = pl.wallN; const intoWall = mag > 0.1 ? -wish.dot(n) : 0;
      const faceUp = inp.camFwd.clone().setY(0).normalize().dot(n) < -0.5;
      pl.wallUp = intoWall > 0.35 || (mag < 0.1 && faceUp);
      if (pl.wallUp) { pl.v.set(0, P.WALL_UP, 0); pl.v.addScaledVector(n, -1.5); }
      else {
        const along = v1.copy(pl.v).addScaledVector(n, -pl.v.dot(n)); along.y = 0;
        if (mag > 0.1) { const wa = v2.copy(wish).addScaledVector(n, -wish.dot(n)); if (wa.lengthSq() > 0.01) along.lerp(wa.setLength(Math.max(P.WALL_RUN, along.length())), 0.1); }
        if (along.length() < P.WALL_RUN) along.setLength(P.WALL_RUN);
        pl.v.set(along.x, pl.wallT > 2.5 ? pl.v.y - P.G * 0.5 * dt : Math.max(pl.v.y - 6 * dt, -1), along.z); pl.v.addScaledVector(n, -1.5);
      }
      if (inp.jump) { pl.v.addScaledVector(n, 11); pl.v.y = 12; setMode('air'); emit('walljump'); }
    } else if (pl.mode === 'zip') {
      const d = v1.copy(pl.zipTarget).sub(pl.p); const dist = d.length();
      pl.v.copy(d.normalize().multiplyScalar(P.ZIP_SPEED));
      if (dist < 1.6 || pl.modeT > 2.2) {
        const fwd = v2.copy(pl.v).setY(0).normalize();
        if (pl.zipOnTop) { pl.v.set(fwd.x * 10, 13, fwd.z * 10); emit('zipArrive', { launch: true }); setMode('air'); pl.dashes = pl.maxDashes; }
        else { pl.wallN.copy(pl.zipWallN); pl.v.set(0, 0, 0); setMode('wall'); pl.wallT = 0; emit('zipArrive', { launch: false }); }
      }
    }
    // (mode 'kick' is driven by combat.js, which moves pl.v directly)
    if (pl.mode === 'kick') { pl.airT += dt; }

    // ---------------- integrate + rope constraint + collisions
    if (pl.mode !== 'ground' || true) clampSpeed();
    pl.p.addScaledVector(pl.v, dt);
    if (pl.mode === 'swing') {
      const d = v1.copy(pl.p).sub(pl.anchor); const len = d.length();
      if (len > pl.ropeL) { d.divideScalar(len); pl.p.copy(pl.anchor).addScaledVector(d, pl.ropeL); const rv = pl.v.dot(d); if (rv > 0) pl.v.addScaledVector(d, -rv); }
    }
    const prevV = pl.v.clone();
    collide(city, pl.p, P.R, contacts);
    let floor = false, wall = null;
    for (const c of contacts) {
      if (c.n.y > 0.7) floor = true;
      else if (Math.abs(c.n.y) < 0.3) wall = c;
      const vn = pl.v.dot(c.n); if (vn < 0) pl.v.addScaledVector(c.n, -vn);
      if (c.n.y < -0.7 && pl.v.y > 0) pl.v.y = 0;
    }
    pl.grounded = floor;
    if (floor && pl.mode !== 'ground' && pl.mode !== 'zip' && pl.v.y <= 0.5) {
      pl.lastImpact = Math.max(0, -prevV.y); pl.landT = 0; pl.hasAnchor = false; setMode('ground'); emit('land', { impact: pl.lastImpact });
    }
    if (pl.mode === 'ground' && !floor) {
      // walked off an edge
      const below = roofAt(city, pl.p.x, pl.p.z); if (feetY() - below > 0.35) { setMode('air'); pl.v.y = Math.max(pl.v.y, 0); }
      else pl.p.y = below + P.R;
    }
    // hitting a wall: Spider-Man style — never stop dead, turn it into a wall-run
    if (wall && (pl.mode === 'air' || pl.mode === 'swing' || pl.mode === 'dash' || (pl.mode === 'ground' && inp.mag > 0.5 && -wish.dot(wall.n) > 0.6 && pl.groundT > 0.15))) {
      const hs = Math.hypot(prevV.x, prevV.z);
      if ((hs > 4 && pl.mode !== 'ground') || (inp.mag > 0.3 && -wish.dot(wall.n) > 0.3)) {
        if (pl.mode === 'swing') pl.hasAnchor = false;
        pl.wallN.copy(wall.n); pl.wallT = 0; setMode('wall');
        // keep momentum along the wall
        const along = v1.copy(prevV).addScaledVector(wall.n, -prevV.dot(wall.n)); pl.v.copy(along); emit('wall');
      }
    }
    if (pl.mode === 'wall') {
      const box = wall ? wall.box : null;
      if (!wall && pl.modeT > 0.05) {
        // ran past the top edge: vault onto the roof
        if (pl.wallUp || pl.v.y > 2) { pl.v.y = 10; pl.v.addScaledVector(pl.wallN, -6); emit('vault'); }
        setMode('air');
      } else if (floor) setMode('ground');
      void box;
    }
    // world bounds (sea): bounce back softly
    const lim = 700; if (Math.abs(pl.p.x) > lim) pl.v.x -= Math.sign(pl.p.x) * 30 * dt; if (Math.abs(pl.p.z) > lim) pl.v.z -= Math.sign(pl.p.z) * 30 * dt;

    // facing
    const hv = Math.hypot(pl.v.x, pl.v.z);
    if (pl.mode === 'wall' && pl.wallUp) pl.yaw = Math.atan2(-pl.wallN.x, -pl.wallN.z);
    else if (hv > 1) pl.yaw = lerpAngle(pl.yaw, Math.atan2(pl.v.x, pl.v.z), Math.min(1, dt * 14));
  }

  function animState() {
    const hv = Math.hypot(pl.v.x, pl.v.z); let mode;
    switch (pl.mode) {
      case 'ground': mode = pl.landT < 0.22 && pl.lastImpact > 9 ? 'land' : hv < 0.6 ? 'idle' : hv > 13 ? 'sprint' : 'run'; break;
      case 'swing': mode = 'swing'; break;
      case 'wall': mode = 'wallrun'; break;
      case 'zip': mode = 'zip'; break;
      case 'dash': mode = 'dash'; break;
      case 'kick': mode = 'kick'; break;
      default: mode = pl.v.y > 0 ? 'jump' : 'fall';
    }
    let wallSide = 0;
    if (pl.mode === 'wall') { const right = v1.set(-Math.cos(pl.yaw), 0, Math.sin(pl.yaw)); wallSide = right.dot(pl.wallN) < 0 ? 1 : -1; if (pl.wallUp) wallSide = 0; }
    return { mode, speed: mode === 'land' ? pl.lastImpact : hv, vel: pl.v, wallSide, grounded: pl.grounded };
  }

  pl.step = step; pl.animState = animState; pl.release = release; pl.setMode = setMode;
  return pl;
}

export function lerpAngle(a, b, t) { let d = b - a; while (d > Math.PI) d -= Math.PI * 2; while (d < -Math.PI) d += Math.PI * 2; return a + d * t; }
