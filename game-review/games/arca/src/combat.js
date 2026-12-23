// ARCA — combat: enemies AI, projectiles, player attacks (zip-kick, combo, skill, ult),
// style rank, perfect dodge (flash time) and the Basilisk boss.
import * as THREE from 'three';
import { createDrone, createGunship, createSentry, createBoss } from './enemies_art.js';
import { raycast, SPIRE } from './world.js';

const UP = new THREE.Vector3(0, 1, 0);
const t1 = new THREE.Vector3(), t2 = new THREE.Vector3(), t3 = new THREE.Vector3();
export const RANKS = [
  { k: 'D', name: '둔함', need: 0 }, { k: 'C', name: '깔끔', need: 60 }, { k: 'B', name: '대담', need: 150 },
  { k: 'A', name: '화려', need: 280 }, { k: 'S', name: '섬광', need: 450 }, { k: 'SS', name: '질풍', need: 650 }, { k: 'SSS', name: '아르카!', need: 900 },
];
const STATS = {
  drone: { hp: 55, speed: 17, orbit: 13, hover: 5, fire: [2.6, 4.2], bolt: 24, dmg: 9 },
  gunship: { hp: 200, speed: 10, orbit: 24, hover: 14, fire: [3.2, 4.6], bolt: 30, dmg: 12 },
  sentry: { hp: 70, speed: 0, orbit: 0, hover: 0, fire: [2.2, 3.4], bolt: 42, dmg: 11 },
};

export function createCombat(scene, city, pl, hooks = {}) {
  const C = {
    enemies: [], bolts: [], pieces: [], boss: null, style: 0, styleRank: 0, lastAtk: '', combo: 0, comboT: 0,
    ultG: 0, skillCd: 0, flashTime: 0, hitstop: 0, kickTarget: null, meleeStep: 0, meleeT: 9, kills: 0, events: [],
    hurtT: 9, tokens: 0, lastDamageT: 99, slow: 1,
  };
  const emit = (type, d = {}) => C.events.push({ type, ...d });

  // ---- projectile pool (glowing bolts)
  const boltGeo = new THREE.SphereGeometry(0.38, 10, 8), boltMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 0.6, 1.6) });
  const boltCore = new THREE.SphereGeometry(0.2, 8, 6), boltCoreMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(6, 5, 5.5) });
  function fireBolt(from, dir, speed, dmg, big = false) {
    let b = C.bolts.find(x => !x.alive);
    if (!b) { const m = new THREE.Mesh(boltGeo, boltMat); m.add(new THREE.Mesh(boltCore, boltCoreMat)); scene.add(m); b = { m }; C.bolts.push(b); }
    b.alive = true; b.p = from.clone(); b.v = dir.clone().multiplyScalar(speed); b.life = 4.5; b.dmg = dmg; b.nearMiss = false;
    b.m.visible = true; b.m.scale.setScalar(big ? 1.8 : 1); b.m.position.copy(b.p); emit('shot', { p: from.clone() });
  }

  function spawn(kind, p) {
    const art = kind === 'drone' ? createDrone() : kind === 'gunship' ? createGunship() : createSentry();
    scene.add(art.root); art.root.position.copy(p);
    const st = STATS[kind];
    const e = { kind, art, p: p.clone(), v: new THREE.Vector3(), hp: st.hp, maxHp: st.hp, st, state: 'idle', stateT: 0, fireT: 0.8 + Math.random() * 1.8, alive: true, phase: Math.random() * 6.28, stun: 0, aim: new THREE.Vector3(0, 0, 1), id: Math.random() };
    C.enemies.push(e); return e;
  }
  function spawnWave(center, n, gunships = 0, radius = 30) {
    for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; spawn('drone', new THREE.Vector3(center.x + Math.cos(a) * radius, center.y + 8 + Math.random() * 10, center.z + Math.sin(a) * radius)); }
    for (let i = 0; i < gunships; i++) spawn('gunship', new THREE.Vector3(center.x + (i ? -1 : 1) * radius * 1.3, center.y + 22, center.z));
  }

  // ---- boss
  function spawnBoss() {
    const art = createBoss(); scene.add(art.root);
    const p = new THREE.Vector3(0, SPIRE.h, 6); art.root.position.copy(p);
    C.boss = { art, p, hp: 3, vent: -1, ventHp: 0, state: 'intro', stateT: 0, phase: 0, yaw: Math.PI, alive: true, beamYaw: 0, beamOn: false, volleyT: 0, aim: new THREE.Vector3(0, 0, 1), walkT: 0, target: new THREE.Vector3() };
    art.weakPoints.forEach(w => { w.open = false; });
    emit('boss', { stage: 'intro' });
    return C.boss;
  }

  function addStyle(pts, type) {
    const variety = type && type !== C.lastAtk ? 1.35 : 0.8; C.lastAtk = type || C.lastAtk;
    C.style = Math.min(1100, C.style + pts * variety * (pl.mode !== 'ground' ? 1.25 : 1));
    C.ultG = Math.min(100, C.ultG + pts * 0.12);
  }
  function rankOf(s) { let r = 0; RANKS.forEach((x, i) => { if (s >= x.need) r = i; }); return r; }

  function damageEnemy(e, dmg, dir, type) {
    if (!e.alive) return;
    const crit = C.flashTime > 0; if (crit) dmg *= 1.6;
    e.hp -= dmg; e.art.hitFlash(); e.stun = Math.max(e.stun, type === 'kick' ? 0.6 : 0.3);
    e.v.addScaledVector(dir, type === 'kick' ? 14 : 7); e.v.y += 4;
    C.combo++; C.comboT = 0; addStyle(dmg * 1.2, type);
    C.hitstop = Math.max(C.hitstop, crit ? 0.11 : type === 'kick' ? 0.075 : 0.05);
    emit('hit', { p: e.p.clone(), crit, dmg: Math.round(dmg), type });
    if (e.hp <= 0) kill(e, dir);
  }
  function kill(e, dir) {
    e.alive = false; C.kills++; addStyle(40, 'kill');
    const br = e.art.breakApart(scene, dir.clone().normalize()); C.pieces.push(br);
    emit('kill', { p: e.p.clone(), kind: e.kind });
  }

  // ---- player attacks
  function pickTarget(camDir, range = 34) {
    let best = null, bs = 1e9;
    const consider = (pos, obj, rad) => {
      const d = t1.copy(pos).sub(pl.p); const dist = d.length(); if (dist > range) return;
      const ang = d.normalize().dot(camDir); if (ang < 0.35 && dist > 7) return;
      // line of sight
      const hit = raycast(city, t2.copy(pl.p), d, Math.max(0, dist - rad - 0.5)); if (hit && dist > 4) return;
      const s = dist * (1.6 - ang); if (s < bs) { bs = s; best = { obj, pos: pos.clone(), rad }; }
    };
    for (const e of C.enemies) if (e.alive) consider(e.kind === 'sentry' ? t3.copy(e.p).add(e.art.centerOffset) : e.p, e, e.art.radius);
    if (C.boss && C.boss.alive && C.boss.vent >= 0) { const wp = C.boss.art.weakPoints[C.boss.vent]; const wpos = wp.mesh.getWorldPosition(new THREE.Vector3()); const r0 = range; range = Math.max(range, 48); consider(wpos, { vent: C.boss.vent }, 1.6); range = r0; }
    return best;
  }

  function attack(camDir) {
    if (pl.mode === 'kick' || pl.mode === 'zip') return;
    const tgt = pickTarget(camDir);
    if (tgt && tgt.pos.distanceTo(pl.p) > 4) {
      C.kickTarget = tgt; pl.hasAnchor = false; pl.setMode('kick'); emit('kickStart', { target: tgt.pos.clone() }); return;
    }
    // close-range combo
    C.meleeStep = C.meleeT < 0.55 ? (C.meleeStep % 3) + 1 : 1; C.meleeT = 0;
    emit('melee', { step: C.meleeStep });
    const reach = 3.6; const dmg = [0, 11, 13, 20][C.meleeStep];
    for (const e of C.enemies) if (e.alive && e.p.distanceTo(pl.p) < reach + e.art.radius) damageEnemy(e, dmg, t1.copy(e.p).sub(pl.p).normalize(), 'melee' + C.meleeStep);
    if (tgt && tgt.obj.vent !== undefined && tgt.pos.distanceTo(pl.p) < reach + 2) hitVent(dmg * 1.5);
    if (C.meleeStep === 3 && !pl.grounded) pl.v.y = Math.max(pl.v.y, 6);
  }
  function skill() {
    if (C.skillCd > 0) return false; C.skillCd = 7;
    emit('skill', { p: pl.p.clone() });
    for (const e of C.enemies) if (e.alive) { const d = t1.copy(e.p).sub(pl.p); const dist = d.length(); if (dist < 13) { damageEnemy(e, 32 * (1 - dist / 20), d.normalize(), 'skill'); e.stun = 1.6; } }
    for (const b of C.bolts) if (b.alive && b.p.distanceTo(pl.p) < 13) { b.alive = false; b.m.visible = false; }
    pl.v.y = Math.max(pl.v.y, pl.grounded ? 0 : 4); return true;
  }
  function ult() {
    if (C.ultG < 100) return false; C.ultG = 0; C.ultT = 0; emit('ult', { p: pl.p.clone() });
    C.ultTargets = C.enemies.filter(e => e.alive && e.p.distanceTo(pl.p) < 50);
    pl.invuln = 2.2; return true;
  }
  function hitVent(dmg) {
    const B = C.boss; if (!B || B.vent < 0) return;
    B.ventHp -= dmg * (C.flashTime > 0 ? 1.6 : 1); B.art.hitFlash(); C.hitstop = 0.09; addStyle(dmg, 'vent');
    const wpos = B.art.weakPoints[B.vent].mesh.getWorldPosition(new THREE.Vector3()); emit('hit', { p: wpos, crit: true, dmg: Math.round(dmg), type: 'vent' });
    if (B.ventHp <= 0) {
      B.art.weakPoints[B.vent].open = false; B.vent = -1; B.hp--; B.phase++; B.state = B.hp <= 0 ? 'dying' : 'roar'; B.stateT = 0;
      emit('boss', { stage: B.hp <= 0 ? 'dying' : 'phase', phase: B.phase });
      if (B.hp > 0) spawnWave(new THREE.Vector3(0, SPIRE.h, 0), 2 + B.phase * 2, B.phase >= 2 ? 1 : 0, 26);
    }
  }

  function hurtPlayer(dmg, from) {
    if (pl.invuln > 0 || C.ultT < 1.2) return false;
    pl.hp -= dmg; pl.invuln = 0.6; C.hurtT = 0; C.lastDamageT = 0; C.style *= 0.45; C.combo = 0;
    if (from) { const d = t1.copy(pl.p).sub(from).setY(0).normalize(); pl.v.addScaledVector(d, 6); }
    emit('hurt', { dmg }); if (pl.hp <= 0) emit('dead');
    return true;
  }

  // ---- update
  function update(dt, inp) {
    // dt here is world time (already scaled for hitstop/slowmo by caller)
    C.skillCd = Math.max(0, C.skillCd - dt); C.meleeT += dt; C.comboT += dt; C.hurtT += dt; C.lastDamageT += dt;
    if (C.comboT > 3) C.combo = 0;
    C.style = Math.max(0, C.style - dt * (20 + C.style * 0.04)); C.styleRank = rankOf(C.style);
    if (C.lastDamageT > 4 && pl.hp > 0) pl.hp = Math.min(pl.maxHp, pl.hp + 5 * dt);
    if (C.flashTime > 0) C.flashTime -= dt / Math.max(0.25, C.slow);
    if (C.ultT !== undefined && C.ultT < 5) C.ultT += dt; else C.ultT = 99;
    // traversal fuels the ult (our hook: style on the move)
    const sp = pl.v.length(); if (pl.mode === 'swing' && sp > 25) C.ultG = Math.min(100, C.ultG + dt * 0.8);

    // kick: fly to target
    if (pl.mode === 'kick' && C.kickTarget) {
      const tg = C.kickTarget; const live = tg.obj.vent !== undefined ? (C.boss && C.boss.vent === tg.obj.vent) : tg.obj.alive;
      if (tg.obj.p) tg.pos.copy(tg.obj.kind === 'sentry' ? t3.copy(tg.obj.p).add(tg.obj.art.centerOffset) : tg.obj.p);
      const d = t1.copy(tg.pos).sub(pl.p); const dist = d.length();
      if (!live || pl.modeT > 1.4) { pl.setMode('air'); C.kickTarget = null; }
      else if (dist < tg.rad + 1.3) {
        const dir = d.normalize();
        if (tg.obj.vent !== undefined) hitVent(42); else damageEnemy(tg.obj, 24, dir, 'kick');
        pl.v.copy(dir).multiplyScalar(tg.obj.vent !== undefined ? -3 : -7); pl.v.y = 11; pl.dashes = pl.maxDashes; pl.setMode('air'); pl.invuln = Math.max(pl.invuln, 0.25); C.kickTarget = null;
        emit('kickHit', { p: tg.pos.clone() });
      } else pl.v.copy(d.normalize()).multiplyScalar(48);
    }

    // perfect dodge: dash while a bolt is about to hit -> flash time
    if (inp && inp.dashEdge) {
      for (const b of C.bolts) if (b.alive) {
        const rel = t1.copy(pl.p).sub(b.p); const closing = rel.dot(b.v) > 0; if (closing && rel.length() < 7) { C.flashTime = 1.6; addStyle(60, 'dodge'); emit('flash'); break; }
      }
      if (C.boss && C.boss.beamOn && C.boss.beamNear) { C.flashTime = 1.6; addStyle(60, 'dodge'); emit('flash'); }
    }
    const eDt = dt * (C.flashTime > 0 ? 0.22 : 1);
    C.slow = C.flashTime > 0 ? 0.22 : 1;

    // enemies
    let firing = 0; for (const e of C.enemies) if (e.alive && e.state === 'charge') firing++;
    for (const e of C.enemies) {
      if (!e.alive) continue;
      e.stateT += eDt; e.stun = Math.max(0, e.stun - eDt); e.phase += eDt;
      const toP = t1.copy(pl.p).sub(e.p); const dist = toP.length();
      const aware = dist < 110;
      if (e.kind !== 'sentry') {
        // orbit target point around player
        const ang = e.phase * 0.35 + e.id * 6.28;
        const tgt = t2.set(pl.p.x + Math.cos(ang) * e.st.orbit, pl.p.y + e.st.hover + Math.sin(e.phase * 0.8) * 2, pl.p.z + Math.sin(ang) * e.st.orbit);
        if (!aware) tgt.copy(e.p);
        const want = tgt.sub(e.p); const wl = want.length();
        if (e.stun <= 0 && wl > 0.5) e.v.addScaledVector(want.normalize(), Math.min(wl, 6) * 6 * eDt);
        e.v.multiplyScalar(Math.pow(e.stun > 0 ? 0.6 : 0.35, eDt));
        const vl = e.v.length(); if (vl > e.st.speed) e.v.multiplyScalar(e.st.speed / vl);
        e.p.addScaledVector(e.v, eDt);
        // avoid buildings
        const hit = raycast(city, e.p, t3.set(0, -1, 0), 2); if (hit) e.p.y = hit.point.y + 2.2;
      }
      e.aim.copy(toP).normalize();
      // firing with attack tokens (max 3 charging at once)
      if (aware && e.stun <= 0) {
        e.fireT -= eDt;
        if (e.state !== 'charge' && e.fireT <= 0 && firing < 3 && dist < (e.kind === 'sentry' ? 70 : 60)) { e.state = 'charge'; e.stateT = 0; firing++; if (e.kind !== 'drone') emit('charge', { p: e.p.clone() }); }
        if (e.state === 'charge' && e.stateT > (e.kind === 'drone' ? 0.75 : 1.1)) {
          const n = e.kind === 'gunship' ? 2 : 1;
          for (let i = 0; i < n; i++) {
            const mz = e.art.muzzleWorld(new THREE.Vector3(), i);
            const lead = t3.copy(pl.p).addScaledVector(pl.v, Math.min(0.5, dist / e.st.bolt) * 0.6).sub(mz).normalize();
            fireBolt(mz, lead, e.st.bolt, e.st.dmg, e.kind !== 'drone');
          }
          e.state = 'attack'; e.stateT = 0; e.fireT = e.st.fire[0] + Math.random() * (e.st.fire[1] - e.st.fire[0]);
        }
        if (e.state === 'attack' && e.stateT > 0.4) e.state = 'alert';
        if (e.state === 'idle') e.state = 'alert';
      }
      e.art.root.position.copy(e.p);
      e.art.root.rotation.y = Math.atan2(e.aim.x, e.aim.z); e.art.root.updateMatrixWorld(true);
      e.art.update(eDt, { t: e.stateT, aimDir: e.aim, state: e.stun > 0 ? 'stagger' : e.state, speed: e.v.length() });
    }
    C.enemies = C.enemies.filter(e => e.alive || e.art.root.parent === null ? e.alive : false);

    // ult: tether storm
    if (C.ultTargets && C.ultT < 1.5) {
      for (const e of C.ultTargets) if (e.alive) { e.stun = 1; e.p.lerp(pl.p, Math.min(1, eDt * 2.5)); }
      if (C.ultT > 0.9) { for (const e of C.ultTargets) if (e.alive) damageEnemy(e, 95, t1.copy(e.p).sub(pl.p).normalize(), 'ult'); C.ultTargets = null; emit('ultBlast', { p: pl.p.clone() }); C.hitstop = 0.15; }
    }

    // bolts
    for (const b of C.bolts) {
      if (!b.alive) continue;
      b.life -= eDt; b.p.addScaledVector(b.v, eDt); b.m.position.copy(b.p);
      const d = b.p.distanceTo(pl.p);
      if (d < 1.05) { if (hurtPlayer(b.dmg, b.p)) { b.alive = false; b.m.visible = false; emit('boltHit', { p: b.p.clone() }); continue; } }
      if (d < 3 && !b.nearMiss) { b.nearMiss = true; emit('whiz', { p: b.p.clone() }); }
      if (b.life <= 0 || raycast(city, b.p, t1.copy(b.v).normalize(), b.v.length() * eDt + 0.3)) { b.alive = false; b.m.visible = false; emit('boltPop', { p: b.p.clone() }); }
    }
    // debris
    for (const br of C.pieces) br.update(dt); C.pieces = C.pieces.filter(b => !b.done);

    if (C.boss && C.boss.alive) updateBoss(eDt, dt);
  }

  function updateBoss(dt, realDt) {
    const B = C.boss; B.stateT += dt;
    const toP = t1.copy(pl.p).sub(B.p); toP.y = 0; const distH = toP.length();
    const onDeck = pl.p.y > SPIRE.h - 4 && Math.abs(pl.p.x) < 32 && Math.abs(pl.p.z) < 32;
    let artState = 'alert', speed = 0;
    // walk: drift around the deck, keep facing player
    const wantYaw = Math.atan2(toP.x, toP.z);
    let dy = wantYaw - B.yaw; while (dy > Math.PI) dy -= Math.PI * 2; while (dy < -Math.PI) dy += Math.PI * 2;
    B.yaw += dy * Math.min(1, dt * (B.state === 'beam' ? 0.5 : 1.4));
    if (B.state === 'intro') { artState = 'idle'; if (B.stateT > 3) { B.state = 'volley'; B.stateT = 0; emit('roar'); } }
    else if (B.state === 'volley') {
      B.walkT += dt; speed = 2.5; B.p.x = Math.sin(B.walkT * 0.3) * 9; B.p.z = Math.cos(B.walkT * 0.23) * 9;
      B.volleyT -= dt; artState = 'attack';
      if (B.volleyT <= 0 && distH < 120) {
        B.volleyT = 0.55 - B.phase * 0.08;
        for (const i of [1, 2]) { const mz = B.art.muzzleWorld(new THREE.Vector3(), i); const d = t2.copy(pl.p).sub(mz).normalize(); d.x += (Math.random() - 0.5) * 0.18; d.z += (Math.random() - 0.5) * 0.18; fireBolt(mz, d.normalize(), 28, 8); }
      }
      if (B.stateT > 5) { B.state = 'charge'; B.stateT = 0; emit('bossCharge'); }
    } else if (B.state === 'charge') { artState = 'charge'; if (B.stateT > 1.7) { B.state = 'beam'; B.stateT = 0; B.beamYaw = B.yaw - 1.1; B.beamOn = true; { const mz0 = B.art.muzzleWorld(new THREE.Vector3(), 0); B.beamPitch = Math.max(-0.5, Math.min(0.2, (pl.p.y + 0.2 - mz0.y) / Math.max(6, Math.hypot(pl.p.x - mz0.x, pl.p.z - mz0.z)))); } emit('beam'); } }
    else if (B.state === 'beam') {
      artState = 'attack'; B.beamYaw += dt * (0.9 + B.phase * 0.25);
      const mz = B.art.muzzleWorld(new THREE.Vector3(), 0); B.beamOrigin = mz;
      B.beamDir = new THREE.Vector3(Math.sin(B.beamYaw), B.beamPitch ?? -0.1, Math.cos(B.beamYaw)).normalize();
      // distance from player to beam line
      const rel = t2.copy(pl.p).sub(mz); const along = rel.dot(B.beamDir); const perp = rel.addScaledVector(B.beamDir, -along).length();
      B.beamNear = along > 0 && perp < 4;
      if (along > 0 && along < 140 && perp < 1.8) hurtPlayer(30, mz);
      if (B.stateT > 2.6) { B.beamOn = false; B.state = 'open'; B.stateT = 0; B.vent = B.phase % 3; B.ventHp = 110; B.art.weakPoints[B.vent].open = true; emit('vent', { i: B.vent }); }
    } else if (B.state === 'open') { artState = 'stagger'; if (B.stateT > 6.5) { B.art.weakPoints[B.vent].open = false; B.vent = -1; B.state = 'volley'; B.stateT = 0; emit('ventClose'); } }
    else if (B.state === 'roar') { artState = 'stagger'; if (B.stateT > 2.2) { B.state = 'volley'; B.stateT = 0; emit('roar'); } }
    else if (B.state === 'dying') {
      artState = 'dead'; if (B.stateT > 2.4 && B.alive) { B.alive = false; const br = B.art.breakApart(scene, new THREE.Vector3(0, 1, 0)); C.pieces.push(br); emit('bossDead', { p: B.p.clone().setY(SPIRE.h + 6) }); }
    }
    // stomp if player is under the legs
    if (onDeck && distH < 8 && B.state !== 'open' && B.state !== 'dying' && B.stateT % 1.8 < dt) { emit('stomp', { p: B.p.clone() }); const d = t2.copy(pl.p).sub(B.p).setY(0).normalize(); if (hurtPlayer(14, B.p)) { pl.v.addScaledVector(d, 18); pl.v.y = 10; pl.setMode('air'); } }
    B.p.y = SPIRE.h; B.art.root.position.copy(B.p); B.art.root.rotation.y = B.yaw; B.art.root.updateMatrixWorld(true);
    B.aim.copy(pl.p).sub(B.p).normalize();
    B.art.update(dt, { t: B.stateT, aimDir: B.aim, state: artState, speed });
    void realDt;
  }

  Object.assign(C, { spawn, spawnWave, spawnBoss, update, attack, skill, ult, hurtPlayer, pickTarget, aliveCount: () => C.enemies.filter(e => e.alive).length });
  return C;
}
