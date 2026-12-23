// 잿빛 맹세 — 플레이어(카엘) 논리: 입력 버퍼, 캔슬 창, 연격, 회피·막기·스킬·시전. 렌더러 없음.
import { PLAYER, ATTACKS, BOLT, HEAVY_MAX_CHARGE } from './data.js';
import { HERO_META, heroRM } from './clipdata.js';
import { clamp, angDiff, turnTo, yawOf, inArc, inCircle, segDist } from './util.js';

export function createPlayer(S) {
  const maxHp = PLAYER.hp + S.maxHpAdd;
  return {
    kind: 'player', x: 0, z: 0, yaw: Math.PI, vx: 0, vz: 0, kx: 0, kz: 0, r: PLAYER.r,
    hp: maxHp, maxHp, act: null, actSerial: 0, loco: 0,
    dodgeN: PLAYER.dodgeCharges + S.dodgeCharges, dodgeT: 0,
    skillCd: 0, castCd: 0, parryCd: 0, invuln: 0, ward: S.ward,
    comboStep: 0, comboT: -9, buffer: null, heavyHeld: false, dead: false, frozen: false,
    animAcc: 0, hurtT: 0, aimYaw: Math.PI, lastMoveYaw: Math.PI,
  };
}
export const dodgeMax = S => PLAYER.dodgeCharges + S.dodgeCharges;

const PRIORITY = ['dodge', 'parry', 'skill', 'cast', 'heavy', 'attack'];
function meta(name) { return HERO_META[name]; }

// 조준 보정: 조준 방향 ±ang 안의 가장 가까운 적 쪽으로
function assist(W, yaw, range, ang) {
  let best = null, bd = 1e9;
  for (const e of W.enemies) {
    if (!e.alive || e.state === 'spawn') continue;
    const dx = e.x - W.player.x, dz = e.z - W.player.z, d = Math.hypot(dx, dz) - e.r;
    if (d > range) continue;
    const a = Math.abs(angDiff(yaw, Math.atan2(dx, dz)));
    if (a > ang) continue;
    const score = d + a * 2;
    if (score < bd) { bd = score; best = e; }
  }
  return best ? Math.atan2(best.x - W.player.x, best.z - W.player.z) : yaw;
}

function canStart(W, P, kind) {
  if (P.dead || P.frozen) return false;
  const a = P.act;
  if (kind === 'dodge') {
    if (P.dodgeN <= 0) return false;
    if (!a) return true;
    if (a.name === 'death' || a.name === 'victory') return false;
    if (a.name === 'hit') return a.t >= 0.06;
    if (a.name === 'dodge') return a.t >= meta('dodge').cancel;
    return true;
  }
  if (kind === 'skill' && P.skillCd > 0) return false;
  if (kind === 'cast' && P.castCd > 0) return false;
  if (kind === 'parry' && P.parryCd > 0) return false;
  if (!a) return true;
  return a.t >= meta(a.name).cancel;
}

export function startAction(W, P, name, extra = {}) {
  P.act = { name, t: 0, hitSet: new Set(), tick: -1, held: 0, released: false, sx: P.x, sz: P.z, hitStartX: null, hitStartZ: null, didRelease: false, didImpact: false, parried: false, ...extra };
  P.actSerial++;
  W.emit({ type: 'heroAct', name, charge: name === 'heavy' ? HEAVY_MAX_CHARGE : 0 });
}

function begin(W, P, kind, inp) {
  const S = W.mods;
  const aim = P.aimYaw;
  if (kind === 'dodge') {
    const mv = Math.hypot(inp.mx, inp.mz) > 0.2 ? yawOf(inp.mx, inp.mz) : P.yaw;
    P.yaw = mv; P.dodgeN--; P.vx = P.vz = 0;
    startAction(W, P, 'dodge');
    W.stats.dodges++;
    W.emit({ type: 'dodge', x: P.x, z: P.z, yaw: P.yaw });
    return;
  }
  if (kind === 'attack') {
    const step = (W.time - P.comboT <= PLAYER.comboGrace && P.comboStep < 3 && P.comboStep > 0) ? P.comboStep + 1 : 1;
    P.comboStep = step;
    P.yaw = assist(W, aim, 4.2, 0.9);
    startAction(W, P, 'attack' + step);
    W.emit({ type: 'swing', step, x: P.x, z: P.z });
    return;
  }
  if (kind === 'heavy') { P.yaw = assist(W, aim, 6, 0.6); startAction(W, P, 'heavy'); P.comboStep = 0; W.emit({ type: 'heavyStart' }); return; }
  if (kind === 'skill') { P.skillCd = PLAYER.skillCd; P.yaw = aim; startAction(W, P, 'skill'); P.comboStep = 0; W.emit({ type: 'skill', x: P.x, z: P.z, r: ATTACKS.skill.r * (1 + S.cyclone) }); return; }
  if (kind === 'cast') { P.castCd = PLAYER.castCd; P.yaw = assist(W, aim, 14, 0.5); startAction(W, P, 'cast'); P.comboStep = 0; return; }
  if (kind === 'parry') { P.yaw = assist(W, aim, 4, 1.2); startAction(W, P, 'parry'); W.emit({ type: 'parryStart' }); return; }
}

export function playerParrying(P) {
  const a = P.act; if (!a || a.name !== 'parry') return false;
  const w = meta('parry').parry; return a.t >= w[0] - 0.02 && a.t <= w[1] + 0.04;
}
export function playerIframes(P) {
  const a = P.act; if (!a) return false;
  const m = meta(a.name); if (!m.iframes) return false;
  return a.t >= m.iframes[0] && a.t <= m.iframes[1] + 0.02;
}

export function stepPlayer(W, dt, inp, api) {
  const P = W.player, S = W.mods;
  P.invuln = Math.max(0, P.invuln - dt); P.hurtT = Math.max(0, P.hurtT - dt);
  P.skillCd = Math.max(0, P.skillCd - dt); P.castCd = Math.max(0, P.castCd - dt); P.parryCd = Math.max(0, P.parryCd - dt);
  const dmax = dodgeMax(S);
  if (P.dodgeN < dmax) { P.dodgeT += dt; const need = PLAYER.dodgeRecharge * S.dodgeRecharge; if (P.dodgeT >= need) { P.dodgeT -= need; P.dodgeN++; } } else P.dodgeT = 0;
  // 입력 버퍼
  if (!P.frozen) for (const k of PRIORITY) if (inp[k]) { P.buffer = { kind: k, t: W.time }; break; }
  P.heavyHeld = !!inp.heavyHeld;
  const mvLen = Math.hypot(inp.mx, inp.mz);
  if (Math.hypot(inp.ax || 0, inp.az || 0) > 0.1) P.aimYaw = yawOf(inp.ax, inp.az);
  else if (mvLen > 0.2) P.aimYaw = yawOf(inp.mx, inp.mz);
  if (mvLen > 0.2) P.lastMoveYaw = yawOf(inp.mx, inp.mz);
  if (P.buffer && W.time - P.buffer.t <= PLAYER.buffer && canStart(W, P, P.buffer.kind)) { const k = P.buffer.kind; P.buffer = null; begin(W, P, k, inp); }
  else if (P.buffer && W.time - P.buffer.t > PLAYER.buffer) P.buffer = null;

  // 동작 진행
  const a = P.act;
  if (a) {
    const m = meta(a.name);
    const t0 = a.t; let t1 = t0 + dt;
    if (a.name === 'heavy' && m.charge && !a.released) {
      if (t1 > m.charge[1]) {
        const over = t1 - m.charge[1];
        if (P.heavyHeld && a.held < HEAVY_MAX_CHARGE) { a.held = Math.min(HEAVY_MAX_CHARGE, a.held + over); t1 = m.charge[1]; if (a.held >= HEAVY_MAX_CHARGE) a.released = true; }
        else { a.released = true; }
        if (a.released) W.emit({ type: 'heavyRelease', held: a.held });
      }
      if (t1 < m.charge[1] && !P.heavyHeld && t1 > m.charge[0]) { /* 짧게 누름: 충전 없이 진행 */ }
    }
    if (t1 > m.dur) t1 = m.dur;
    if (a.name === 'attack3' && t1 < m.hit[0] - 0.05) P.yaw = turnTo(P.yaw, assist(W, P.aimYaw, 5, 0.7), dt * 8);
    if (a.name === 'heavy' && !a.released) P.yaw = turnTo(P.yaw, assist(W, P.aimYaw, 7, 0.5), dt * 7);
    // 루트 모션
    const dm = heroRM(a.name, t1) - heroRM(a.name, t0);
    if (dm) { P.x += Math.sin(P.yaw) * dm; P.z += Math.cos(P.yaw) * dm; }
    a.t = t1;
    // 타격 구간
    if (m.hit && ATTACKS[a.name] && t1 >= m.hit[0] && t0 <= m.hit[1]) {
      if (a.hitStartX === null) { a.hitStartX = P.x; a.hitStartZ = P.z; }
      api.playerHits(W, P, a, ATTACKS[a.name], t0, t1);
    }
    if (a.name === 'attack3' && !a.didImpact && t1 >= m.impact) {
      a.didImpact = true;
      const cx = P.x + Math.sin(P.yaw) * ATTACKS.attack3.offset, cz = P.z + Math.cos(P.yaw) * ATTACKS.attack3.offset;
      W.emit({ type: 'slamFx', x: cx, z: cz, r: ATTACKS.attack3.r });
      if (S.echo > 0) api.playerShockwave(W, cx, cz, 3.4, S.echo, 'echo');
    }
    if (a.name === 'cast' && !a.didRelease && t1 >= m.release) { a.didRelease = true; api.castBolts(W, P); }
    if (a.name === 'dodge' || a.name === 'attack1' || a.name === 'attack2' || a.name === 'attack3') { if (a.name.startsWith('attack')) P.comboT = W.time; }
    if (a.name === 'parry' && t1 >= m.dur && !a.parried) P.parryCd = PLAYER.parryWhiffCd;
    if (t1 >= m.dur) {
      if (m.end) { P.act.done = true; }
      else { P.act = null; }
    } else if (P.act && !m.end && a.name !== 'victory' && t1 >= m.cancel && mvLen > 0.3 && !P.frozen && !(a.name === 'heavy' && !a.released)) {
      // 캔슬 시점 이후 이동 입력 → 회복 동작을 끊고 바로 걷기
      P.act = null; P.actSerial++;
    }
  }
  // 이동
  const busy = !!P.act;
  const spd = PLAYER.speed;
  let tvx = 0, tvz = 0;
  if (!busy && !P.frozen && !P.dead && mvLen > 0.15) { const k = Math.min(1, mvLen); tvx = inp.mx / mvLen * spd * k; tvz = inp.mz / mvLen * spd * k; }
  const ac = 1 - Math.exp(-PLAYER.accel * dt);
  if (busy) { P.vx = 0; P.vz = 0; } else { P.vx += (tvx - P.vx) * ac; P.vz += (tvz - P.vz) * ac; }
  P.x += P.vx * dt; P.z += P.vz * dt;
  const sp = Math.hypot(P.vx, P.vz); P.loco = sp;
  if (!busy && !P.dead) {
    if (sp > 0.3) P.yaw = turnTo(P.yaw, Math.atan2(P.vx, P.vz), PLAYER.turn * dt);
  }
  // 넉백
  P.x += P.kx * dt; P.z += P.kz * dt; const kd = Math.exp(-9 * dt); P.kx *= kd; P.kz *= kd;
}

// 플레이어 공격 판정 도우미
export function attackTargets(W, P, a, A, t0, t1, S) {
  const out = [];
  const fx = Math.sin(P.yaw), fz = Math.cos(P.yaw);
  let tickReset = false;
  if (A.shape === 'radial') { const m = HERO_META.skill; const k = Math.floor((t1 - m.hit[0]) / A.tick); if (k !== a.tick) { a.tick = k; a.hitSet.clear(); tickReset = true; } }
  for (const e of W.enemies) {
    if (!e.alive || e.state === 'spawn' || a.hitSet.has(e.id)) continue;
    let hit = false;
    if (A.shape === 'arc') hit = inArc(e.x, e.z, e.r, P.x, P.z, P.yaw, A.range, A.angle);
    // 브라우저: 실제 칼날 선분(손잡이→칼끝)을 이전 프레임과 함께 훑어 보조 판정
    if (!hit && W.sword && (A.shape === 'arc' || A.shape === 'circle')) { const sw = W.sword; hit = segDist(e.x, e.z, sw.bx, sw.bz, sw.tx, sw.tz) <= e.r + 0.12 || segDist(e.x, e.z, sw.ptx, sw.ptz, sw.tx, sw.tz) <= e.r + 0.12; }
    else if (A.shape === 'circle') hit = inCircle(e.x, e.z, e.r, P.x + fx * A.offset, P.z + fz * A.offset, A.r);
    else if (A.shape === 'sweep') hit = segDist(e.x, e.z, a.hitStartX, a.hitStartZ, P.x + fx * A.reach, P.z + fz * A.reach) <= A.width / 2 + e.r;
    else if (A.shape === 'radial') hit = inCircle(e.x, e.z, e.r, P.x, P.z, A.r * (1 + S.cyclone));
    if (hit) out.push(e);
  }
  return { list: out, tickReset };
}
