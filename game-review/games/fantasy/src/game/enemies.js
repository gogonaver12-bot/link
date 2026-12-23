// 잿빛 맹세 — 적 AI 상태 기계 (해골·거한·망령·잿돌 수호자). 렌더러 없음.
import { ENEMIES, ELITE, MAX_ATTACKERS } from './data.js';
import { ENEMY_META, enemyMV } from './clipdata.js';
import { clamp, angDiff, turnTo, dist, inArc, inCircle, inLine, segDist } from './util.js';

let NEXT = 1;
export function createEnemy(W, type, x, z, opts = {}) {
  const B = ENEMIES[type]; const el = !!opts.elite;
  const e = {
    kind: 'enemy', id: NEXT++, type, x, z, yaw: Math.atan2(W.player.x - x, W.player.z - z), r: B.r, mass: B.mass,
    hp: Math.round(B.hp * (el ? ELITE.hp : 1)), maxHp: Math.round(B.hp * (el ? ELITE.hp : 1)), poise: 0, poiseMax: B.poise * (el ? ELITE.poise : 1), poiseT: 0,
    elite: el, boss: !!B.boss, phase: 1, alive: true, state: 'spawn', st: 0, clip: 'idle', t: 0, serial: 0,
    rest: 0.6 + W.rng.next() * 0.8, cd: {}, kx: 0, kz: 0, loco: 0, slowT: 0, slowK: 0, flash: 0, hitShake: 0,
    blockCd: 0, hits: 0, armorT: 0, flinchN: 0, flinchT: -9, strafe: W.rng.chance(0.5) ? 1 : -1, strafeT: 0, avoid: 0, stuckT: 0, lastX: x, lastZ: z,
    atk: null, animAcc: 0, deathT: 0, remove: false, glow: el ? 1.7 : 1, dmgMul: el ? ELITE.dmg : 1, spdMul: el ? ELITE.speed : 1, animMul: el ? ELITE.anim : 1,
    name: (el ? '정예 ' : '') + B.name, lastHitBy: null,
  };
  if (e.boss) { e.state = 'idle'; e.rest = 1.2; }
  return e;
}
export const timeScaleOf = e => (e.animMul * (e.boss ? (e.phase === 2 ? 1.3 : 1.08) : 1)) * (1 - e.slowK * (e.slowT > 0 ? 0.55 : 0));

export function play(e, clip) { e.clip = clip; e.t = 0; e.serial++; }

function attackersNow(W) { let n = 0; for (const e of W.enemies) if (e.alive && !e.boss && e.state === 'attack') n++; return n; }
function canAttack(W, e) { if (e.boss) return true; return attackersNow(W) < (W.roomDef && W.roomDef.attackers || MAX_ATTACKERS) && W.time - W.lastEnemyAttack > 0.3; }

export function startAttack(W, e, clip, opts = {}) {
  const m = ENEMY_META[e.type][clip];
  e.state = 'attack'; play(e, clip);
  const P = W.player;
  e.atk = { clip, m, hitDone: false, lock: false, lineX: null, lineZ: null, prevX: e.x, prevZ: e.z, released: false, impacts: 0, aimX: P.x, aimZ: P.z, tx: P.x, tz: P.z, ...opts };
  if (!e.boss) W.lastEnemyAttack = W.time;
  W.emit({ type: 'enemyAttack', id: e.id, enemyType: e.type, clip, x: e.x, z: e.z, boss: e.boss });
}

function setMove(W, e, dirX, dirZ, speed, dt, face = true) {
  const L = Math.hypot(dirX, dirZ);
  if (L < 1e-4 || speed <= 0) { e.loco = 0; return; }
  let dx = dirX / L, dz = dirZ / L;
  // 장애물 앞에서 옆으로 돌기
  const probe = 1.2 + e.r;
  if (W.blocked(e.x + dx * probe, e.z + dz * probe, e.r * 0.8)) {
    if (!e.avoid) e.avoid = W.rng.chance(0.5) ? 1 : -1;
    const a = e.avoid * 1.1; const c = Math.cos(a), s = Math.sin(a); const nx = dx * c + dz * s, nz = -dx * s + dz * c; dx = nx; dz = nz;
  } else if (e.stuckT <= 0) e.avoid = 0;
  const sp = speed * e.spdMul * (1 - e.slowK * (e.slowT > 0 ? 1 : 0) * 0.6);
  e.x += dx * sp * dt; e.z += dz * sp * dt; e.loco = sp;
  if (face) e.yaw = turnTo(e.yaw, Math.atan2(dx, dz), dt * (e.boss ? 2.2 : 6));
}

function facePlayer(W, e, dt, rate) { e.yaw = turnTo(e.yaw, Math.atan2(W.player.x - e.x, W.player.z - e.z), dt * rate); }

// ───────── 종류별 판단 ─────────
function decide(W, e, dt) {
  const P = W.player, B = ENEMIES[e.type];
  const dx = P.x - e.x, dz = P.z - e.z, d = Math.hypot(dx, dz);
  const ang = Math.abs(angDiff(e.yaw, Math.atan2(dx, dz)));
  for (const k in e.cd) e.cd[k] -= dt;
  const ready = k => !(e.cd[k] > 0);
  e.rest -= dt;
  if (P.dead) { e.loco = 0; return; }
  if (e.type === 'skeleton') {
    if (e.rest > 0) {
      // 거리 유지하며 옆걸음
      const want = 2.8; const radial = (d - want) * 0.8; const tx = -dz / (d || 1) * e.strafe, tz = dx / (d || 1) * e.strafe;
      setMove(W, e, dx / (d || 1) * radial + tx * 0.9, dz / (d || 1) * radial + tz * 0.9, B.speed * 0.55, dt, false); facePlayer(W, e, dt, 6);
      if ((e.strafeT -= dt) <= 0) { e.strafeT = 1 + W.rng.next() * 1.5; if (W.rng.chance(0.4)) e.strafe *= -1; }
      return;
    }
    if (d > B.engage) { setMove(W, e, dx, dz, B.speed, dt); return; }
    e.loco = 0; facePlayer(W, e, dt, 8);
    if (ang < 0.5 && canAttack(W, e)) startAttack(W, e, ready('shieldBash') && W.rng.chance(0.3) ? (e.cd.shieldBash = 3.5, 'shieldBash') : 'attack');
    return;
  }
  if (e.type === 'brute') {
    if (e.rest > 0) { if (d > 3) setMove(W, e, dx, dz, B.speed * 0.7, dt); else { e.loco = 0; facePlayer(W, e, dt, 2.5); } return; }
    if (d > 5.5 && d < 10 && ready('charge') && canAttack(W, e)) { facePlayer(W, e, dt, 3); if (ang < 0.25) { e.cd.charge = 6; startAttack(W, e, 'charge'); } return; }
    if (d < 3.4) { e.loco = 0; facePlayer(W, e, dt, 3); if (ang < 0.45 && canAttack(W, e)) startAttack(W, e, ready('sweep') && W.rng.chance(0.55) ? (e.cd.sweep = 3, 'sweep') : 'slam'); return; }
    if (d < 4.6) { e.loco = 0; facePlayer(W, e, dt, 3); if (ang < 0.3 && canAttack(W, e)) startAttack(W, e, 'slam'); return; }
    setMove(W, e, dx, dz, B.speed, dt); return;
  }
  if (e.type === 'wraith') {
    if (d < 3.3 && ready('nova') && canAttack(W, e)) { e.cd.nova = 6.5; startAttack(W, e, 'castNova'); return; }
    if (d < 3.8 && ready('blink')) { e.cd.blink = 7; e.state = 'blink'; play(e, 'blink'); e.atk = { done: false }; W.emit({ type: 'blinkStart', id: e.id, x: e.x, z: e.z }); return; }
    const want = 7; const radial = (d - want) * 0.6; const tx = -dz / (d || 1) * e.strafe, tz = dx / (d || 1) * e.strafe;
    setMove(W, e, dx / (d || 1) * radial + tx * 0.7, dz / (d || 1) * radial + tz * 0.7, B.speed, dt, false); facePlayer(W, e, dt, 5);
    if ((e.strafeT -= dt) <= 0) { e.strafeT = 1.5 + W.rng.next() * 2; if (W.rng.chance(0.5)) e.strafe *= -1; }
    if (e.rest <= 0 && d < 13 && ready('bolt') && canAttack(W, e)) { e.cd.bolt = 2.4; startAttack(W, e, 'castBolt'); }
    return;
  }
  if (e.type === 'golem') {
    if (e.rest > 0) { if (d > 6) setMove(W, e, dx, dz, B.speed * (e.phase === 2 ? 1.25 : 1), dt); else { e.loco = 0; facePlayer(W, e, dt, 1.6); } return; }
    const p2 = e.phase === 2;
    facePlayer(W, e, dt, 1.8);
    if (ang > 0.5 && d < 8) { e.loco = 0; return; }
    let pick = null;
    if (d < 5.5) pick = (ready('sweep') && W.rng.chance(0.5)) ? 'sweep' : (p2 && ready('stomp') && W.rng.chance(0.5) ? 'stomp' : 'slam');
    else if (d < 8.5) pick = p2 && ready('stomp') && W.rng.chance(0.45) ? 'stomp' : (ready('charge') && W.rng.chance(0.25) ? 'charge' : 'slam');
    else pick = ready('charge') && W.rng.chance(0.45) ? 'charge' : (ready('rock') ? 'rockThrow' : null);
    if (!pick) { setMove(W, e, dx, dz, B.speed, dt); return; }
    if (pick === 'charge' && ang > 0.2) return;
    const cdk = { sweep: ['sweep', 4], stomp: ['stomp', 6], charge: ['charge', 7], rockThrow: ['rock', 3.5] }[pick];
    if (cdk) e.cd[cdk[0]] = cdk[1];
    startAttack(W, e, pick);
  }
}

// 공격 판정 모양 (현재 자세 기준)
function hitTest(W, e, A, m, t0, t1) {
  const P = W.player; const sh = m.shape; if (!sh) return false;
  const fx = Math.sin(e.yaw), fz = Math.cos(e.yaw);
  if (sh.type === 'arc') return inArc(P.x, P.z, P.r, e.x, e.z, e.yaw, sh.range, sh.angle);
  if (sh.type === 'circle') { const off = sh.offset || 0; return inCircle(P.x, P.z, P.r, e.x + fx * off, e.z + fz * off, sh.r); }
  if (sh.type === 'line') {
    if ((m.move || 0) > 3) return segDist(P.x, P.z, A.prevX, A.prevZ, e.x + fx * e.r * 0.6, e.z + fz * e.r * 0.6) <= sh.width / 2 + P.r;
    return inLine(P.x, P.z, P.r, e.x, e.z, e.yaw, sh.len, sh.width);
  }
  return false;
}

export function stepEnemy(W, e, dt, api) {
  const P = W.player;
  e.flash = Math.max(0, e.flash - dt); e.hitShake = Math.max(0, e.hitShake - dt);
  if (e.slowT > 0) e.slowT -= dt;
  e.blockCd -= dt; e.poiseT += dt; if (e.armorT > 0) e.armorT -= dt;
  if (e.poiseT > 1.6) e.poise = Math.max(0, e.poise - e.poiseMax * 0.35 * dt);
  const ts = timeScaleOf(e); const edt = dt * ts;
  e.animAcc += edt;
  // 넉백
  e.x += e.kx * dt; e.z += e.kz * dt; const kd = Math.exp(-8 * dt); e.kx *= kd; e.kz *= kd;
  if (!e.alive) { e.deathT += dt; e.t += edt; e.loco = 0; const dm = ENEMY_META[e.type].death.dur; if (e.deathT > dm + (e.boss ? 3 : 1.2)) e.remove = true; return; }
  if (e.state === 'spawn') { e.st += dt; e.loco = 0; e.yaw = turnTo(e.yaw, Math.atan2(P.x - e.x, P.z - e.z), dt * 4); if (e.st >= 1.0) { e.state = 'idle'; } return; }
  // 끼임 감지
  e.stuckT = (Math.hypot(e.x - e.lastX, e.z - e.lastZ) < e.loco * dt * 0.3 && e.loco > 0.2) ? e.stuckT + dt : Math.max(0, e.stuckT - dt);
  e.lastX = e.x; e.lastZ = e.z;
  const M = ENEMY_META[e.type];
  if (e.state === 'idle' || e.state === 'move') { e.state = 'move'; if (e.clip !== 'idle' && e.clip !== 'walk') play(e, 'idle'); decide(W, e, dt); return; }
  e.loco = 0;
  if (e.state === 'hit' || e.state === 'stagger') {
    const t0 = e.t; e.t += edt; const dm = enemyMV(e.type, e.clip, e.t) - enemyMV(e.type, e.clip, t0);
    e.x += Math.sin(e.yaw) * dm; e.z += Math.cos(e.yaw) * dm;
    if (e.t >= M[e.clip].dur) { const was = e.state; e.state = 'move'; play(e, 'idle'); e.rest = Math.max(e.rest, was === 'stagger' ? 0.3 : 0.15); }
    return;
  }
  if (e.state === 'block') { e.t += edt; facePlayer(W, e, dt, 8); if (e.t >= 0.55) { startAttack(W, e, 'shieldBash'); e.cd.shieldBash = 3.5; } return; }
  if (e.state === 'blink') {
    const t0 = e.t; e.t += edt; const m = M.blink;
    if (t0 < m.teleport && e.t >= m.teleport) api.blinkAway(W, e);
    if (e.t >= m.dur) { e.state = 'move'; play(e, 'idle'); e.rest = 0.4; }
    return;
  }
  if (e.state === 'roar') {
    const t0 = e.t; e.t += edt; const m = M.roar;
    if (t0 < m.impact && e.t >= m.impact) api.bossRoar(W, e);
    if (e.t >= m.dur) { e.state = 'move'; play(e, 'idle'); e.rest = 0.5; e.phase = 2; e.glow = 1.8; W.emit({ type: 'bossPhase2', id: e.id }); }
    return;
  }
  if (e.state === 'attack') {
    const A = e.atk, m = A.m; const t0 = e.t; e.t += edt; const t1 = e.t;
    const h0 = m.hit ? m.hit[0] : (m.release ?? m.dur);
    // 예고 중 추적 → 65%에서 고정
    const lockAt = h0 * (e.boss ? 0.55 : 0.65);
    if (t1 < lockAt) {
      const rate = e.boss ? 1.6 : e.type === 'brute' ? 2.4 : 4;
      if (m.shape && m.shape.type !== 'rings') facePlayer(W, e, edt, rate);
      A.tx = P.x; A.tz = P.z;
    } else A.lock = true;
    // 루트 모션
    A.prevX = e.x; A.prevZ = e.z;
    const dm = enemyMV(e.type, A.clip, t1) - enemyMV(e.type, A.clip, t0);
    if (dm) { e.x += Math.sin(e.yaw) * dm; e.z += Math.cos(e.yaw) * dm; }
    if (m.hit && A.lineX === null && t1 >= m.hit[0]) { A.lineX = e.x; A.lineZ = e.z; }
    // 판정
    const sh = m.shape;
    if (sh && sh.type === 'projectile') {
      if (!A.released && t1 >= m.release) { A.released = true; api.enemyProjectile(W, e, A); }
    } else if (sh && sh.type === 'rings') {
      const imps = [].concat(m.impact);
      for (let i = 0; i < imps.length; i++) if (t0 < imps[i] && t1 >= imps[i]) {
        const R = sh.radii[i]; const d = dist(P.x, P.z, e.x, e.z);
        W.emit({ type: 'enemyImpact', id: e.id, clip: A.clip, x: e.x, z: e.z, r: R, ring: true, boss: e.boss });
        if (Math.abs(d - R) < 0.6 + P.r) api.enemyHitsPlayer(W, e, A.clip, Math.atan2(P.x - e.x, P.z - e.z));
      }
    } else if (m.hit && t1 >= m.hit[0] && t0 <= m.hit[1] && !A.hitDone) {
      if (hitTest(W, e, A, m, t0, t1)) { A.hitDone = true; api.enemyHitsPlayer(W, e, A.clip, sh.type === 'arc' || sh.type === 'line' ? e.yaw : Math.atan2(P.x - e.x, P.z - e.z)); }
    }
    if (m.impact !== undefined && !Array.isArray(m.impact) && t0 < m.impact && t1 >= m.impact) {
      const off = sh && sh.offset || 0;
      W.emit({ type: 'enemyImpact', id: e.id, clip: A.clip, x: e.x + Math.sin(e.yaw) * off, z: e.z + Math.cos(e.yaw) * off, r: sh && sh.r || 1.5, boss: e.boss, enemyType: e.type });
    }
    if (e.boss && !A.chained && t1 >= m.dur - (A.clip === 'charge' ? 0.5 : 0.35)) {
      const P2 = e.phase === 2; const d = dist(P.x, P.z, e.x, e.z); let next = null;
      if (A.clip === 'sweep' && d < 7.5 && W.rng.chance(P2 ? 0.7 : 0.45)) next = 'slam';
      else if (A.clip === 'slam' && P2 && W.rng.chance(0.55)) next = 'stomp';
      else if (A.clip === 'charge' && P2 && !A.second) next = 'charge';
      if (next) { const second = A.clip === 'charge'; startAttack(W, e, next, { chained: true, second }); if (next === 'charge') facePlayer(W, e, 1, 3); return; }
    }
    if (t1 >= m.dur) {
      e.state = 'move'; play(e, 'idle'); e.atk = null;
      const B = ENEMIES[e.type]; e.rest = W.rng.range(B.rest[0], B.rest[1]) * (e.elite ? 0.7 : 1) * (e.phase === 2 ? 0.6 : 1);
    }
  }
}

// 피격 반응
export function enemyReact(W, e, info) {
  const B = ENEMIES[e.type];
  e.poiseT = 0; e.hits++;
  if (e.state === 'roar') return;
  if (e.poise >= e.poiseMax && e.state !== 'stagger') {
    e.poise = 0; e.state = 'stagger'; play(e, 'stagger'); e.atk = null;
    W.emit({ type: 'stagger', id: e.id, x: e.x, z: e.z, boss: e.boss });
    return;
  }
  if (e.armorT > 0) return;
  if (B.flinch && (e.state === 'move' || e.state === 'idle' || e.state === 'hit' || (e.state === 'attack' && e.atk && e.atk.m.hit && e.t > e.atk.m.hit[1]))) {
    e.state = 'hit'; play(e, 'hit'); e.atk = null;
    if (W.time - e.flinchT > 2.2) e.flinchN = 0;
    e.flinchT = W.time; e.flinchN = (e.flinchN || 0) + 1;
    if (e.flinchN >= (e.elite ? 2 : 3)) { e.flinchN = 0; e.armorT = 1.8; e.rest = 0; W.emit({ type: 'armor', id: e.id, x: e.x, z: e.z }); }
    if (e.type === 'wraith' && e.hits % 3 === 0 && !(e.cd.blink > 0)) { e.cd.blink = 5; e.state = 'blink'; play(e, 'blink'); }
  }
}
export function wantsBlock(W, e) {
  if (e.type !== 'skeleton' || e.blockCd > 0) return false;
  if (!(e.state === 'move' || e.state === 'idle')) return false;
  const P = W.player; const a = Math.abs(angDiff(e.yaw, Math.atan2(P.x - e.x, P.z - e.z)));
  if (a > 1.0) return false;
  e.blockCd = 4;
  return W.rng.chance(e.elite ? 0.5 : 0.3);
}
