// 시험용 봇: 'skilled'(예고 보고 회피·가끔 막기) / 'masher'(공격만). test/game_sim.mjs에서 사용.
import { inArc, inCircle, inLine, angDiff, dist, rng } from './util.js';
import { EMPTY_INPUT } from './sim.js';

const PREF = ['rune_blade', 'vamp', 'iron', 'echo', 'crit', 'ward', 'gale', 'frost', 'ember', 'cyclone', 'riposte', 'starfall'];
function inside(t, x, z, pr) {
  if (t.type === 'arc') return inArc(x, z, pr, t.x, t.z, t.yaw, t.range, t.angle);
  if (t.type === 'circle') return inCircle(x, z, pr, t.x, t.z, t.r);
  if (t.type === 'line') return inLine(x, z, pr, t.x, t.z, t.yaw, t.len, t.width);
  if (t.type === 'ring') { const d = dist(x, z, t.x, t.z); return d > t.inner - pr && d < t.outer + pr; }
  return false;
}
function escapeDir(t, x, z) {
  if (t.type === 'line') { const px = Math.cos(t.yaw), pz = -Math.sin(t.yaw); const s = (x - t.x) * px + (z - t.z) * pz >= 0 ? 1 : -1; return [px * s, pz * s]; }
  if (t.type === 'ring') { const d = dist(x, z, t.x, t.z); const k = d < (t.inner + t.outer) / 2 ? -1 : 1; return [(x - t.x) / (d || 1) * k, (z - t.z) / (d || 1) * k]; }
  const dx = x - t.x, dz = z - t.z, L = Math.hypot(dx, dz) || 1; return [dx / L, dz / L];
}

export function createBot(kind = 'skilled', seed = 1, persona = {}) {
  const R = rng(seed * 7 + 3);
  const skilled = kind === 'skilled';
  const P0 = { react: 0.22, notice: 0.85, parry: 0.25, walkOut: 0.7, ...persona };
  const seen = new Map(); // telegraph key → {t, decision}
  let lastAtk = 0, stuck = 0, sideT = 0, side = 1, lastX = 0, lastZ = 0, heavyT = 0;
  return {
    kind,
    input(run) {
      const W = run.W, P = W.player;
      const inp = { ...EMPTY_INPUT };
      if (W.state === 'boon') { let best = 0, bs = 1e9; W.choices.forEach((c, i) => { const s = skilled ? PREF.indexOf(c.id) - (c.rarity === 'epic' ? 3 : c.rarity === 'rare' ? 1 : 0) : i; if (s < bs) { bs = s; best = i; } }); run.chooseBoon(best); return inp; }
      if (W.state !== 'play' || P.dead) return inp;
      const now = W.time;
      let goal = null;
      const alive = W.enemies.filter(e => e.alive && e.state !== 'spawn');
      // 진행: 보상 → 문
      if (!alive.length) {
        const pk = W.pickups.find(p => !p.used);
        if (pk) goal = [pk.x, pk.z];
        else if (W.room.doorsOpen) { const d = W.layout.doors.find(d => d !== W.room.entry && d.isOpen); if (d) goal = [d.x, d.z]; }
      }
      // 위협 처리 (숙련 봇)
      if (skilled) {
        for (const t of W.telegraphs) {
          if (t.spawn) continue;
          let s = seen.get(t.key);
          if (!s) { s = { t: now, dec: R.next() < P0.notice ? (R.next() < P0.parry && t.src && !t.boss && t.type !== 'ring' ? 'parry' : 'dodge') : 'miss', delay: P0.react * (0.7 + R.next() * 0.7), done: false }; seen.set(t.key, s); }
          if (s.dec === 'miss' || s.done || now - s.t < s.delay) continue;
          const inNow = inside(t, P.x, P.z, P.r + 0.25);
          if (!inNow) continue;
          if (t.tHit > 0.45 && R.next() < P0.walkOut * 0.1) { const [ex, ez] = escapeDir(t, P.x, P.z); inp.mx = ex; inp.mz = ez; return inp; }
          if (s.dec === 'parry' && t.tHit < 0.12 && t.tHit > -0.02) { inp.parry = true; s.done = true; const sx = t.src; if (sx) { inp.ax = sx.x - P.x; inp.az = sx.z - P.z; } return inp; }
          if (s.dec === 'dodge' && t.tHit < 0.2 && t.tHit > -0.05) {
            if (P.dodgeN > 0) { const [ex, ez] = escapeDir(t, P.x, P.z); inp.mx = ex; inp.mz = ez; inp.dodge = true; s.done = true; return inp; }
            const [ex, ez] = escapeDir(t, P.x, P.z); inp.mx = ex; inp.mz = ez; return inp;
          }
          if (s.dec === 'dodge' && t.tHit < 0.6 && P.act && P.act.name === 'heavy') { /* 충전 중이면 놓기 */ heavyT = 0; }
        }
        // 날아오는 탄
        for (const p of W.projectiles) {
          if (p.owner !== 'enemy' || p.kind === 'rock') continue;
          const rx = P.x - p.x, rz = P.z - p.z; const sp = Math.hypot(p.vx, p.vz) || 1; const along = (rx * p.vx + rz * p.vz) / sp; const perp = Math.abs(rx * p.vz - rz * p.vx) / sp;
          if (along > 0 && perp < P.r + p.r + 0.2 && along / sp < 0.28) {
            let s = seen.get('p' + p.id); if (!s) { s = { dec: R.next() < P0.notice ? (R.next() < P0.parry ? 'parry' : 'dodge') : 'miss' }; seen.set('p' + p.id, s); }
            if (s.dec === 'parry' && along / sp < 0.1) { inp.parry = true; s.dec = 'miss'; inp.ax = -p.vx; inp.az = -p.vz; return inp; }
            if (s.dec === 'dodge' && P.dodgeN > 0) { inp.mx = -p.vz / sp; inp.mz = p.vx / sp; inp.dodge = true; s.dec = 'miss'; return inp; }
          }
        }
        if (seen.size > 300) { for (const [k, v] of seen) if (now - (v.t ?? now) > 5) seen.delete(k); }
      }
      // 공격
      if (!goal && alive.length) {
        let tgt = null, bd = 1e9;
        for (const e of alive) { const d = dist(P.x, P.z, e.x, e.z) - e.r + (e.type === 'wraith' && skilled ? -1.5 : 0); if (d < bd) { bd = d; tgt = e; } }
        const d = dist(P.x, P.z, tgt.x, tgt.z) - tgt.r;
        inp.ax = tgt.x - P.x; inp.az = tgt.z - P.z;
        const near = alive.filter(e => dist(P.x, P.z, e.x, e.z) - e.r < 2.6).length;
        if (skilled && near >= 2 && P.skillCd <= 0) { inp.skill = true; }
        else if (skilled && d > 4 && d < 13 && P.castCd <= 0) { inp.cast = true; }
        else if (skilled && tgt.boss && tgt.state === 'stagger' && d < 3 && !(P.act && P.act.name === 'heavy')) { inp.heavy = true; inp.heavyHeld = true; heavyT = 0.55; }
        else if (d < 1.9) { if (now - lastAtk > 0.05) { inp.attack = true; lastAtk = now; } }
        else goal = [tgt.x, tgt.z];
        if (heavyT > 0) { heavyT -= 1 / 60; inp.heavyHeld = true; }
        // 숙련 봇: 큰 적 공격 회복 끝나갈 때 붙지 않고 기다리진 않음(단순)
      }
      if (goal) {
        let mx = goal[0] - P.x, mz = goal[1] - P.z; const L = Math.hypot(mx, mz) || 1; mx /= L; mz /= L;
        const moved = Math.hypot(P.x - lastX, P.z - lastZ);
        if (moved < 0.02 && !P.act) stuck += 1 / 60; else stuck = Math.max(0, stuck - 1 / 60);
        if (stuck > 0.6) { sideT = 0.8; side = R.next() < 0.5 ? 1 : -1; stuck = 0; }
        if (sideT > 0) { sideT -= 1 / 60; const sx = -mz * side, sz = mx * side; mx = mx * 0.3 + sx; mz = mz * 0.3 + sz; }
        inp.mx = mx; inp.mz = mz;
        if (!inp.ax && !inp.az) { inp.ax = mx; inp.az = mz; }
      }
      lastX = P.x; lastZ = P.z;
      return inp;
    },
  };
}
