// 잿빛 맹세 — 런 시뮬레이션 (방 흐름·웨이브·전투 판정·투사체·예고·보상). 렌더러 없음: Node 봇 검사와 브라우저가 같은 코드.
import { PLAYER, ATTACKS, BOLT, RIPOSTE, ENEMIES, RUN, TYPE_CODE, STYLE_WORDS } from './data.js';
import { statsFrom, rollChoices, BOON_BY_ID, RARITY } from './boons.js';
import { createPlayer, stepPlayer, startAction, attackTargets, playerParrying, playerIframes, dodgeMax } from './player.js';
import { createEnemy, stepEnemy, enemyReact, wantsBlock, startAttack, play, timeScaleOf } from './enemies.js';
import { ENEMY_META, enemyMV, HERO_META } from './clipdata.js';
import { rng, clamp, dist, angDiff, inCircle } from './util.js';

export const EMPTY_INPUT = { mx: 0, mz: 0, ax: 0, az: 0, attack: false, heavy: false, heavyHeld: false, dodge: false, skill: false, cast: false, parry: false };

export function createRun(opts = {}) {
  const seed = opts.seed ?? (Date.now() & 0xffffff);
  const W = {
    seed, rng: rng(seed), time: 0, real: 0, hitstop: 0, slowT: 0, state: 'play', stateT: 0,
    roomIndex: -1, roomDef: null, layout: null, room: null,
    player: null, enemies: [], projectiles: [], hazards: [], pickups: [], telegraphs: [], events: [],
    owned: [], mods: statsFrom([]), choices: null, lastEnemyAttack: -9, nextProj: 1,
    combo: 0, comboT: 0, boss: null,
    stats: { time: 0, kills: 0, dmgTaken: 0, dmgDealt: 0, maxCombo: 0, perfectParries: 0, dodges: 0, roomTimes: [], deathBy: null, bossTime: 0, hitsTaken: 0, hitsTakenBy: {}, rooms: 0, crits: 0 },
    getLayout: opts.getLayout,
  };
  W.emit = ev => { W.events.push(ev); if (W.events.length > 400) W.events.splice(0, 200); };
  W.player = createPlayer(W.mods);

  // ───────── 충돌 ─────────
  W.blocked = (x, z, r) => {
    const L = W.layout; if (!L) return false;
    const b = L.bounds; if (x < b.minX + r || x > b.maxX - r || z < b.minZ + r || z > b.maxZ - r) return true;
    for (const c of L.colliders) {
      if (c.type === 'circle') { if (Math.hypot(x - c.x, z - c.z) < c.r + r) return true; }
      else if (x > c.min.x - r && x < c.max.x + r && z > c.min.z - r && z < c.max.z + r) return true;
    }
    return false;
  };
  function pushOut(o, r) {
    const L = W.layout; if (!L) return;
    for (const c of L.colliders) {
      if (c.type === 'circle') {
        const dx = o.x - c.x, dz = o.z - c.z, d = Math.hypot(dx, dz), m = c.r + r;
        if (d < m) { if (d < 1e-4) { o.x += m; continue; } o.x = c.x + dx / d * m; o.z = c.z + dz / d * m; }
      } else {
        const cx = clamp(o.x, c.min.x, c.max.x), cz = clamp(o.z, c.min.z, c.max.z);
        const dx = o.x - cx, dz = o.z - cz, d = Math.hypot(dx, dz);
        if (d < r) {
          if (d > 1e-4) { o.x = cx + dx / d * r; o.z = cz + dz / d * r; }
          else { // 안쪽: 가장 가까운 면으로
            const l = o.x - c.min.x, rr = c.max.x - o.x, t = o.z - c.min.z, bb = c.max.z - o.z, mn = Math.min(l, rr, t, bb);
            if (mn === l) o.x = c.min.x - r; else if (mn === rr) o.x = c.max.x + r; else if (mn === t) o.z = c.min.z - r; else o.z = c.max.z + r;
          }
        }
      }
    }
    const b = L.bounds; o.x = clamp(o.x, b.minX + r, b.maxX - r); o.z = clamp(o.z, b.minZ + r, b.maxZ - r);
  }
  function freeSpotNear(x, z, r) {
    if (!W.blocked(x, z, r)) return { x, z };
    for (let k = 1; k < 40; k++) { const a = k * 2.4, rad = 0.5 * k; const px = x + Math.cos(a) * rad, pz = z + Math.sin(a) * rad; if (!W.blocked(px, pz, r)) return { x: px, z: pz }; }
    return { x, z };
  }

  // ───────── 전투 API (player.js / enemies.js가 부름) ─────────
  const api = {};
  function addCombo() {
    W.combo++; W.comboT = 2.6; if (W.combo > W.stats.maxCombo) W.stats.maxCombo = W.combo;
    for (const [n, w] of STYLE_WORDS) if (W.combo === n) W.emit({ type: 'style', word: w, n });
  }
  function rollCrit() { const c = PLAYER.critChance + W.mods.crit; return W.rng.next() < c; }
  function damageEnemy(e, base, o = {}) {
    if (!e.alive || e.state === 'spawn') return 0;
    const S = W.mods; let dmg = base; let crit = false, weak = false, blocked = false;
    if (o.canCrit !== false && rollCrit()) { crit = true; dmg *= PLAYER.critMul; W.stats.crits++; }
    if (e.boss && e.state === 'stagger') { weak = true; dmg *= 2; }
    if (e.state === 'roar') dmg *= 0.25;
    if (o.front !== false && o.kind !== 'bolt' && o.kind !== 'shock' && wantsBlock(W, e)) { blocked = true; dmg *= 0.15; e.state = 'block'; play(e, 'block'); e.atk = null; W.emit({ type: 'block', id: e.id, x: e.x, z: e.z }); }
    dmg = Math.max(1, Math.round(dmg));
    e.hp -= dmg; e.flash = 0.09; e.hitShake = 0.12; W.stats.dmgDealt += dmg;
    const kx = o.kx || 0, kz = o.kz || 0, kn = (o.knock || 0) / e.mass;
    if (!blocked && kn > 0) { e.kx += kx * kn * 3; e.kz += kz * kn * 3; }
    if (S.frost > 0) { e.slowT = 2; e.slowK = S.frost; }
    if (!blocked) e.poise += (o.poise || 0) * (crit ? 1.3 : 1);
    W.emit({ type: 'hit', id: e.id, x: e.x, z: e.z, y: (e.boss ? 3.2 : 1.3), dmg, crit, weak, blocked, kind: o.kind || 'light', dirX: kx, dirZ: kz, enemyType: e.type, boss: e.boss });
    addCombo();
    if (e.hp <= 0) { killEnemy(e, o); return dmg; }
    if (e.boss && e.phase === 2 && !e.summon2 && e.hp <= e.maxHp * 0.25) {
      e.summon2 = true; const P = W.player; let n = 0;
      for (const s of [...W.layout.spawns].sort((a, b) => dist(b.x, b.z, P.x, P.z) - dist(a.x, a.z, P.x, P.z))) { if (s.boss || n >= 2) continue; spawnEnemy(n ? 'skeleton' : 'wraith', s.x, s.z); n++; }
      W.emit({ type: 'bossSummon', id: e.id });
    }
    if (e.boss && e.phase === 1 && e.hp <= e.maxHp * 0.5 && e.state !== 'roar') {
      e.state = 'roar'; play(e, 'roar'); e.atk = null; W.emit({ type: 'bossRoarStart', id: e.id, x: e.x, z: e.z }); return dmg;
    }
    if (!blocked) enemyReact(W, e, o);
    return dmg;
  }
  function killEnemy(e, o) {
    e.alive = false; e.hp = 0; e.state = 'dead'; play(e, 'death'); e.atk = null; e.deathT = 0;
    W.stats.kills++; W.hitstop = Math.max(W.hitstop, 0.085);
    W.emit({ type: 'enemyDie', id: e.id, x: e.x, z: e.z, enemyType: e.type, boss: e.boss, elite: e.elite });
    const P = W.player;
    if (W.mods.healOnKill > 0 && !P.dead) { const h = Math.min(P.maxHp - P.hp, Math.round(W.mods.healOnKill)); if (h > 0) { P.hp += h; W.emit({ type: 'heal', amount: h, x: P.x, z: P.z }); } }
    if (W.mods.ember > 0 && !e.boss) W.hazards.push({ x: e.x, z: e.z, r: 2.9, dmg: W.mods.ember, delay: 0.18, kind: 'ember' });
    if (e.boss) {
      W.emit({ type: 'bossDead', id: e.id, x: e.x, z: e.z }); W.bossDeadT = 0; W.hitstop = Math.max(W.hitstop, 0.25); W.slowT = 1.2;
      for (const o of W.enemies) if (o !== e && o.alive) killEnemy(o, {});
    }
  }
  api.playerHits = (W_, P, a, A, t0, t1) => {
    const S = W.mods;
    const res = attackTargets(W, P, a, A, t0, t1, S);
    let stop = 0;
    for (const e of res.list) {
      a.hitSet.add(e.id);
      let base = A.dmg;
      if (A.shape === 'sweep') base = A.dmg + A.chargeDmg * clamp(a.held / 1.0, 0, 1);
      base *= S.atkMul;
      let kx = e.x - P.x, kz = e.z - P.z; const L = Math.hypot(kx, kz) || 1; kx /= L; kz /= L;
      if (A.shape === 'arc' || A.shape === 'sweep') { kx = kx * 0.4 + Math.sin(P.yaw) * 0.6; kz = kz * 0.4 + Math.cos(P.yaw) * 0.6; }
      let knock = A.knock;
      if (A.shape === 'radial' && S.cyclone > 0) { kx = -kx; kz = -kz; knock = 0.9 + S.cyclone; }
      damageEnemy(e, base, { poise: A.poise, knock, kx, kz, kind: A.kind });
      stop = Math.max(stop, A.stop + (A.shape === 'sweep' ? a.held * 0.03 : 0));
    }
    if (stop > 0) { W.hitstop = Math.max(W.hitstop, stop); }
  };
  api.playerShockwave = (W_, x, z, r, dmg, kind) => { W.hazards.push({ x, z, r, dmg, delay: 0.0, kind }); };
  api.castBolts = (W_, P) => {
    const n = 1 + W.mods.castBolts; const spread = 0.2;
    for (let i = 0; i < n; i++) {
      const yaw = P.yaw + (i - (n - 1) / 2) * spread;
      W.projectiles.push({ id: W.nextProj++, owner: 'player', kind: 'rune', x: P.x + Math.sin(yaw) * 0.6, z: P.z + Math.cos(yaw) * 0.6, y: 1.2, vx: Math.sin(yaw) * BOLT.speed, vz: Math.cos(yaw) * BOLT.speed, r: BOLT.r, dmg: BOLT.dmg * W.mods.atkMul, travel: 0, range: BOLT.range, hit: new Set() });
    }
    W.emit({ type: 'cast', n, x: P.x, z: P.z });
  };
  api.enemyProjectile = (W_, e, A) => {
    const sh = A.m.shape;
    if (sh.arc) {
      const P = W.player; const targets = [[A.tx, A.tz]];
      if (e.phase === 2) { const lx = Math.cos(e.yaw) * 3.2, lz = -Math.sin(e.yaw) * 3.2; targets.push([A.tx + lx + P.vx * 0.4, A.tz + lz + P.vz * 0.4], [A.tx - lx + P.vx * 0.4, A.tz - lz + P.vz * 0.4]); }
      for (const [tx, tz] of targets) {
      const d = dist(e.x, e.z, tx, tz); const T = Math.max(0.55, d / sh.speed);
      W.projectiles.push({ id: W.nextProj++, owner: 'enemy', kind: 'rock', src: e, x: e.x, z: e.z, y: 5, sx: e.x + Math.sin(e.yaw) * 1.5, sz: e.z + Math.cos(e.yaw) * 1.5, tx, tz, T, ft: 0, r: 2.3, dmg: ENEMIES[e.type].dmg.rockThrow * e.dmgMul, clip: A.clip });
      }
    } else if (false) {
      const tx = A.tx, tz = A.tz; const d = dist(e.x, e.z, tx, tz); const T = Math.max(0.55, d / sh.speed);
      W.projectiles.push({ id: W.nextProj++, owner: 'enemy', kind: 'rock', src: e, x: e.x, z: e.z, y: 5, sx: e.x + Math.sin(e.yaw) * 1.5, sz: e.z + Math.cos(e.yaw) * 1.5, tx, tz, T, ft: 0, r: 2.3, dmg: ENEMIES[e.type].dmg.rockThrow * e.dmgMul, clip: A.clip });
    } else {
      const yaw = e.yaw; const ox = e.x + Math.sin(yaw) * 0.7, oz = e.z + Math.cos(yaw) * 0.7;
      W.projectiles.push({ id: W.nextProj++, owner: 'enemy', kind: 'bolt', src: e, x: ox, z: oz, y: 1.55, vx: Math.sin(yaw) * sh.speed, vz: Math.cos(yaw) * sh.speed, r: sh.width / 2, dmg: ENEMIES[e.type].dmg[A.clip] * e.dmgMul, travel: 0, range: sh.len + 2, clip: A.clip, hit: new Set() });
    }
    W.emit({ type: 'enemyShoot', id: e.id, kind: sh.arc ? 'rock' : 'bolt', x: e.x, z: e.z });
  };
  api.blinkAway = (W_, e) => {
    const P = W.player; let best = null, bs = -1e9;
    for (let i = 0; i < 16; i++) {
      const a = W.rng.next() * Math.PI * 2, rr = 6 + W.rng.next() * 3;
      const x = P.x + Math.cos(a) * rr, z = P.z + Math.sin(a) * rr;
      if (W.blocked(x, z, e.r + 0.2)) continue;
      const s = -Math.abs(rr - 7) - W.enemies.reduce((acc, o) => acc + (o !== e && o.alive && dist(o.x, o.z, x, z) < 2 ? 3 : 0), 0);
      if (s > bs) { bs = s; best = { x, z }; }
    }
    W.emit({ type: 'blink', id: e.id, x: e.x, z: e.z, tx: best ? best.x : e.x, tz: best ? best.z : e.z });
    if (best) { e.x = best.x; e.z = best.z; e.lastX = e.x; e.lastZ = e.z; }
  };
  api.bossRoar = (W_, e) => {
    const P = W.player; const d = dist(P.x, P.z, e.x, e.z);
    W.emit({ type: 'roar', id: e.id, x: e.x, z: e.z, r: 7 });
    if (d < 7 + P.r) hurtPlayer(e, 'roar', Math.atan2(P.x - e.x, P.z - e.z), false);
    const L = W.layout; let n = 0;
    for (const s of [...L.spawns].sort((a, b) => dist(b.x, b.z, P.x, P.z) - dist(a.x, a.z, P.x, P.z))) { if (s.boss || n >= 2) continue; if (dist(s.x, s.z, P.x, P.z) < 6) continue; spawnEnemy('skeleton', s.x, s.z); n++; }
  };
  function hurtPlayer(e, clip, yaw, parryable = true, proj = null) {
    const P = W.player; if (P.dead) return 'none';
    if (playerIframes(P)) { W.emit({ type: 'dodged', x: P.x, z: P.z }); return 'dodged'; }
    if (parryable && playerParrying(P)) {
      P.act.parried = true; W.stats.perfectParries++;
      W.slowT = 0.25; W.hitstop = Math.max(W.hitstop, 0.08);
      W.emit({ type: 'parry', x: P.x, z: P.z, id: e ? e.id : 0, boss: !!(e && e.boss) });
      P.dodgeN = Math.min(dodgeMax(W.mods), P.dodgeN + 1);
      if (e && e.alive && !proj && dist(e.x, e.z, P.x, P.z) < e.r + 4.5) {
        const kx = e.x - P.x, kz = e.z - P.z, L = Math.hypot(kx, kz) || 1;
        e.poise = e.boss ? e.poise + 70 : e.poiseMax;
        damageEnemy(e, RIPOSTE.dmg * W.mods.riposteMul * W.mods.atkMul, { poise: e.boss ? 0 : 1, knock: 2, kx: kx / L, kz: kz / L, kind: 'riposte', canCrit: false, front: false });
      }
      return 'parried';
    }
    if (P.invuln > 0) return 'none';
    if (P.ward > 0) { P.ward--; P.invuln = 0.5; W.emit({ type: 'ward', x: P.x, z: P.z }); return 'blocked'; }
    const B = ENEMIES[e ? e.type : 'skeleton'];
    const dmg = Math.round((B.dmg[clip] || 10) * (e ? e.dmgMul : 1));
    P.hp -= dmg; P.invuln = PLAYER.hurtInvuln; P.hurtT = 0.35;
    W.stats.dmgTaken += dmg; W.stats.hitsTaken++; const key = e ? e.type : '?'; W.stats.hitsTakenBy[key] = (W.stats.hitsTakenBy[key] || 0) + 1;
    const kn = (B.knock[clip] || 2); P.kx += Math.sin(yaw) * kn * 2.2; P.kz += Math.cos(yaw) * kn * 2.2;
    W.combo = 0; W.comboT = 0; W.hitstop = Math.max(W.hitstop, 0.06);
    W.emit({ type: 'playerHurt', dmg, x: P.x, z: P.z, enemyType: key, big: dmg >= 18 });
    if (P.hp <= 0) {
      P.hp = 0; P.dead = true; W.stats.deathBy = (e && e.elite ? '정예 ' : '') + (e ? ENEMIES[e.type].name : '?'); W.stats.deathByType = key;
      startAction(W, P, 'death'); W.deadT = 0; W.emit({ type: 'playerDead' });
    } else if (!(P.act && P.act.name === 'death')) startAction(W, P, 'hit');
    return 'hit';
  }
  api.enemyHitsPlayer = (W_, e, clip, yaw) => hurtPlayer(e, clip, yaw, true);

  function spawnEnemy(type, x, z, o = {}) {
    const p = freeSpotNear(x, z, ENEMIES[type].r + 0.1);
    const e = createEnemy(W, type, p.x, p.z, o); W.enemies.push(e);
    W.emit({ type: 'spawn', id: e.id, x: e.x, z: e.z, enemyType: type, elite: e.elite, boss: e.boss });
    return e;
  }

  // ───────── 방 흐름 ─────────
  function loadRoom(i) {
    W.roomIndex = i; W.roomDef = RUN[i];
    W.layout = W.getLayout(W.roomDef.key, i);
    W.enemies.length = 0; W.projectiles.length = 0; W.hazards.length = 0; W.pickups.length = 0; W.telegraphs.length = 0;
    const P = W.player; const ps = W.layout.playerStart;
    P.x = ps.x; P.z = ps.z; P.yaw = Math.atan2(-ps.x, -ps.z); P.vx = P.vz = P.kx = P.kz = 0; P.act = null; P.buffer = null; P.ward = W.mods.ward; P.invuln = 1.0;
    for (const d of W.layout.doors) d.close();
    W.room = { waveIdx: -1, waveDelay: W.roomDef.boss ? 0.5 : 1.4, cleared: false, rewardTaken: false, doorsOpen: false, t: 0, entry: W.layout.doors[0] };
    W.state = 'play'; W.stateT = 0; W.combo = 0;
    W.emit({ type: 'roomLoaded', index: i, key: W.roomDef.key, name: W.roomDef.name, boss: !!W.roomDef.boss, fountain: !!W.roomDef.fountain, tutorial: !!W.roomDef.tutorial });
    if (W.roomDef.fountain) {
      const p = freeSpotNear(0, 0, 1.2); W.pickups.push({ kind: 'fountain', x: p.x, z: p.z, r: 1.4, used: false });
      W.room.cleared = true;
    }
    if (W.roomDef.boss) { W.state = 'intro'; W.stateT = 0; }
  }
  function spawnWave() {
    const R = W.room; R.waveIdx++;
    const list = W.roomDef.waves[R.waveIdx]; const P = W.player;
    const sp = W.layout.spawns.filter(s => !s.boss).map(s => ({ ...s, d: dist(s.x, s.z, P.x, P.z) + W.rng.next() * 4 })).filter(s => s.d > 5.5).sort((a, b) => b.d - a.d);
    let k = 0;
    for (const code of list) {
      if (code === 'golem') { const b = W.layout.spawns.find(s => s.boss) || { x: 0, z: 0 }; W.boss = spawnEnemy('golem', b.x, b.z); continue; }
      const elite = code[0] === 'E'; const type = TYPE_CODE[elite ? code.slice(1) : code];
      const s = sp[k % Math.max(1, sp.length)] || { x: 0, z: 0 }; k++;
      spawnEnemy(type, s.x + (k > sp.length ? 1.5 : 0), s.z, { elite });
    }
    W.emit({ type: 'waveStart', n: R.waveIdx + 1, total: W.roomDef.waves.length });
  }
  function openExits() {
    W.room.doorsOpen = true;
    for (const d of W.layout.doors) if (d !== W.room.entry) d.open();
    W.emit({ type: 'doorsOpen' });
  }
  function flow(dt) {
    const R = W.room, P = W.player;
    R.t += dt;
    const alive = W.enemies.filter(e => e.alive).length;
    if (!R.cleared && !W.roomDef.fountain) {
      if (alive === 0) {
        if (R.waveIdx + 1 < W.roomDef.waves.length) { R.waveDelay -= dt; if (R.waveDelay <= 0) { spawnWave(); R.waveDelay = 1.1; } }
        else if (!W.roomDef.boss || (W.bossDeadT !== undefined)) {
          R.cleared = true; W.stats.roomTimes.push({ i: W.roomIndex, t: +R.t.toFixed(2) }); W.stats.rooms++;
          W.emit({ type: 'roomClear', index: W.roomIndex });
          if (!W.roomDef.boss) { const p = freeSpotNear(P.x * 0.3, P.z * 0.3, 1.0); W.pickups.push({ kind: 'boon', x: p.x, z: p.z, r: 1.3, used: false }); W.emit({ type: 'reward', x: p.x, z: p.z }); }
        }
      }
    }
    // 줍기
    for (const pk of W.pickups) {
      if (pk.used || P.dead) continue;
      if (dist(P.x, P.z, pk.x, pk.z) < pk.r + P.r) {
        pk.used = true;
        if (pk.kind === 'boon') { W.choices = rollChoices(W.rng, W.owned); W.state = 'boon'; W.emit({ type: 'boonChoice', choices: W.choices }); }
        else if (pk.kind === 'fountain') { const h = P.maxHp - P.hp; P.hp = P.maxHp; W.emit({ type: 'fountain', amount: h, x: pk.x, z: pk.z }); openExits(); }
      }
    }
    // 출구
    if (R.doorsOpen && !P.dead) {
      for (const d of W.layout.doors) {
        if (d === R.entry || !d.isOpen) continue;
        if (dist(P.x, P.z, d.x, d.z) < 2.4) { W.state = 'exit'; W.stateT = 0; W.emit({ type: 'exit', dir: d.dir }); W.stats.time += 0; return; }
      }
    }
  }

  // ───────── 투사체·광역 ─────────
  function stepProjectiles(dt) {
    const P = W.player;
    for (const p of W.projectiles) {
      if (p.dead) continue;
      if (p.kind === 'rock') {
        p.ft += dt; const u = Math.min(1, p.ft / p.T);
        p.x = p.sx + (p.tx - p.sx) * u; p.z = p.sz + (p.tz - p.sz) * u; p.y = 5 * (1 - u) + Math.sin(u * Math.PI) * 4;
        if (u >= 1) {
          p.dead = true; W.emit({ type: 'enemyImpact', clip: 'rock', x: p.tx, z: p.tz, r: p.r, boss: true, rock: true });
          if (inCircle(P.x, P.z, P.r, p.tx, p.tz, p.r)) hurtPlayer(p.src, 'rockThrow', Math.atan2(P.x - p.tx, P.z - p.tz), true, p);
        }
        continue;
      }
      const sx = p.vx * dt, sz = p.vz * dt; p.x += sx; p.z += sz; p.travel += Math.hypot(sx, sz);
      if (p.travel > p.range || W.blocked(p.x, p.z, 0.05)) { p.dead = true; W.emit({ type: 'projHit', x: p.x, z: p.z, owner: p.owner }); continue; }
      if (p.owner === 'enemy') {
        if (dist(P.x, P.z, p.x, p.z) < P.r + p.r) {
          const res = hurtPlayer(p.src, p.clip, Math.atan2(p.vx, p.vz), true, p);
          if (res === 'parried') { // 되받아치기
            const t = p.src && p.src.alive ? p.src : null; let yaw = Math.atan2(-p.vx, -p.vz); if (t) yaw = Math.atan2(t.x - p.x, t.z - p.z);
            const sp = Math.hypot(p.vx, p.vz) * 1.7; p.vx = Math.sin(yaw) * sp; p.vz = Math.cos(yaw) * sp; p.owner = 'player'; p.dmg = BOLT.dmg * 2 * W.mods.atkMul; p.travel = 0; p.range = 16; p.kind = 'reflect';
            W.emit({ type: 'reflect', x: p.x, z: p.z });
          } else if (res !== 'dodged') { p.dead = true; W.emit({ type: 'projHit', x: p.x, z: p.z, owner: 'enemy' }); }
        }
      } else {
        for (const e of W.enemies) {
          if (!e.alive || e.state === 'spawn' || p.hit.has(e.id)) continue;
          if (dist(e.x, e.z, p.x, p.z) < e.r + p.r) {
            p.hit.add(e.id); const L = Math.hypot(p.vx, p.vz) || 1;
            damageEnemy(e, p.dmg, { poise: BOLT.poise, knock: 1.2, kx: p.vx / L, kz: p.vz / L, kind: 'bolt' });
            W.hitstop = Math.max(W.hitstop, 0.03);
            p.dead = true; W.emit({ type: 'projHit', x: p.x, z: p.z, owner: 'player' }); break;
          }
        }
      }
    }
    W.projectiles = W.projectiles.filter(p => !p.dead);
  }
  function stepHazards(dt) {
    for (const h of W.hazards) {
      h.delay -= dt; if (h.delay > 0 || h.done) continue;
      h.done = true; W.emit({ type: 'shockwave', x: h.x, z: h.z, r: h.r, kind: h.kind });
      for (const e of W.enemies) {
        if (!e.alive || e.state === 'spawn') continue;
        if (dist(e.x, e.z, h.x, h.z) <= h.r + e.r) { const kx = e.x - h.x, kz = e.z - h.z, L = Math.hypot(kx, kz) || 1; damageEnemy(e, h.dmg, { poise: 12, knock: 2.5, kx: kx / L, kz: kz / L, kind: 'shock', front: false }); }
      }
    }
    W.hazards = W.hazards.filter(h => !h.done);
  }
  function separate() {
    const P = W.player; const E = W.enemies;
    for (let i = 0; i < E.length; i++) {
      const a = E[i]; if (!a.alive) continue;
      for (let j = i + 1; j < E.length; j++) {
        const b = E[j]; if (!b.alive) continue;
        const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz), m = a.r + b.r;
        if (d < m && d > 1e-4) { const o = (m - d), wa = b.mass / (a.mass + b.mass), wb = 1 - wa; a.x -= dx / d * o * wa; a.z -= dz / d * o * wa; b.x += dx / d * o * wb; b.z += dz / d * o * wb; }
      }
      const ghost = P.act && P.act.name === 'dodge';
      if (!ghost && !P.dead) {
        const dx = a.x - P.x, dz = a.z - P.z, d = Math.hypot(dx, dz), m = a.r + P.r;
        if (d < m && d > 1e-4) { const o = m - d; const wa = a.state === 'attack' || a.boss ? 0.05 : 1.2 / (a.mass + 1.2); a.x += dx / d * o * wa; a.z += dz / d * o * wa; P.x -= dx / d * o * (1 - wa); P.z -= dz / d * o * (1 - wa); }
      }
      pushOut(a, a.r);
    }
    pushOut(P, P.r);
  }

  // ───────── 예고(바닥 경고) 목록 ─────────
  function buildTelegraphs() {
    const T = W.telegraphs; T.length = 0;
    for (const e of W.enemies) {
      if (!e.alive) continue;
      const ts = timeScaleOf(e);
      if (e.state === 'spawn') { T.push({ key: 's' + e.id, type: 'circle', x: e.x, z: e.z, r: e.r + 0.6, p: e.st, spawn: true, tHit: 9 }); continue; }
      if (e.state === 'roar') { const m = ENEMY_META.golem.roar; if (e.t < m.impact) T.push({ key: 'r' + e.id, type: 'circle', x: e.x, z: e.z, r: 7, p: e.t / m.impact, tHit: (m.impact - e.t) / ts, boss: true, src: e }); continue; }
      if (e.state !== 'attack' || !e.atk) continue;
      const A = e.atk, m = A.m, sh = m.shape; if (!sh) continue;
      const key = e.id + ':' + e.serial;
      if (sh.type === 'projectile') {
        if (A.released) continue;
        const p = clamp(e.t / m.release, 0, 1);
        if (sh.arc) T.push({ key, type: 'circle', x: A.tx, z: A.tz, r: 2.3, p: p * 0.6, tHit: (m.release - e.t) / ts + 0.5, boss: e.boss, src: e });
        else T.push({ key, type: 'line', x: e.x, z: e.z, yaw: e.yaw, len: sh.len, width: sh.width + 0.3, p, tHit: (m.release - e.t) / ts, thin: true, src: e });
        continue;
      }
      if (sh.type === 'rings') {
        const imps = [].concat(m.impact);
        sh.radii.forEach((R, i) => { if (e.t <= imps[i] + 0.05) T.push({ key: key + 'r' + i, type: 'ring', x: e.x, z: e.z, inner: Math.max(0, R - 0.6), outer: R + 0.6, p: clamp(e.t / imps[i], 0, 1), tHit: (imps[i] - e.t) / ts, active: e.t >= imps[i], boss: true, src: e }); });
        continue;
      }
      const h0 = m.hit[0], h1 = m.hit[1];
      if (e.t > h1 + 0.06) continue;
      const fx = Math.sin(e.yaw), fz = Math.cos(e.yaw);
      let ox = e.x, oz = e.z;
      if (e.t < h0) { const ahead = enemyMV(e.type, A.clip, h0) - enemyMV(e.type, A.clip, e.t); ox += fx * ahead; oz += fz * ahead; }
      const base = { key, p: clamp(e.t / h0, 0, 1), tHit: (h0 - e.t) / ts, active: e.t >= h0, boss: e.boss, src: e, yaw: e.yaw };
      if (sh.type === 'arc') T.push({ ...base, type: 'arc', x: ox, z: oz, range: sh.range, angle: sh.angle });
      else if (sh.type === 'circle') { const off = sh.offset || 0; T.push({ ...base, type: 'circle', x: ox + fx * off, z: oz + fz * off, r: sh.r }); }
      else if (sh.type === 'line') {
        const lx = A.lineX ?? e.x, lz = A.lineZ ?? e.z;
        if ((m.move || 0) > 3) T.push({ ...base, type: 'line', x: e.t < h0 ? e.x : lx - fx * (enemyMV(e.type, A.clip, e.t) - enemyMV(e.type, A.clip, h0)), z: e.t < h0 ? e.z : lz - fz * (enemyMV(e.type, A.clip, e.t) - enemyMV(e.type, A.clip, h0)), len: sh.len, width: sh.width });
        else T.push({ ...base, type: 'line', x: ox, z: oz, len: sh.len, width: sh.width });
      }
    }
    for (const p of W.projectiles) if (p.kind === 'rock') T.push({ key: 'k' + p.id, type: 'circle', x: p.tx, z: p.tz, r: p.r, p: 0.6 + 0.4 * (p.ft / p.T), tHit: p.T - p.ft, boss: true });
  }

  // ───────── 공개 API ─────────
  const run = {
    W, get state() { return W.state; },
    start(i = 0) { loadRoom(i); return run; },
    chooseBoon(idx) {
      if (W.state !== 'boon' || !W.choices) return;
      const c = W.choices[clamp(idx, 0, W.choices.length - 1)];
      W.owned.push({ id: c.id, rarity: c.rarity });
      const mul = RARITY.find(r => r.id === c.rarity).mul;
      const before = W.mods; W.mods = statsFrom(W.owned);
      if (c.id === 'iron') { const add = W.mods.maxHpAdd - before.maxHpAdd; W.player.maxHp += add; W.player.hp += add; }
      if (c.id === 'gale') W.player.dodgeN = dodgeMax(W.mods);
      if (c.id === 'ward') W.player.ward = W.mods.ward;
      W.choices = null; W.state = 'play';
      W.emit({ type: 'boonTaken', id: c.id, rarity: c.rarity, name: c.name, mul });
      openExits();
    },
    drain() { const e = W.events; W.events = []; return e; },
    step(rawDt, inp = EMPTY_INPUT) {
      const dt0 = Math.min(rawDt, 0.05);
      W.real += dt0;
      if (W.state === 'boon') return;
      if (W.state === 'exit') { W.stateT += dt0; if (W.stateT >= 0.7) { if (W.roomIndex + 1 < RUN.length) loadRoom(W.roomIndex + 1); } return; }
      let g = dt0;
      if (W.hitstop > 0) { W.hitstop -= dt0; g = 0; }
      if (W.slowT > 0) { W.slowT -= dt0; g *= 0.3; }
      W.time += g;
      if (W.state === 'play') W.stats.time += g;
      const P = W.player;
      if (W.state === 'intro') { W.stateT += dt0; P.frozen = true; if (W.stateT > 0.4 && W.room.waveIdx < 0) spawnWave(); if (W.stateT >= 3.6) { W.state = 'play'; P.frozen = false; W.emit({ type: 'bossFight' }); } }
      if (W.comboT > 0) { W.comboT -= g; if (W.comboT <= 0) W.combo = 0; }
      if (g > 0) {
        P.animAcc += g;
        stepPlayer(W, g, (W.state === 'play' && !P.dead) ? inp : EMPTY_INPUT, api);
        if (W.state !== 'intro') for (const e of W.enemies) stepEnemy(W, e, g, api);
        else for (const e of W.enemies) { e.animAcc += g; e.loco = 0; if (e.state === 'spawn') { e.st += g; if (e.st >= 1) e.state = 'idle'; } }
        stepProjectiles(g); stepHazards(g); separate();
        W.enemies = W.enemies.filter(e => !e.remove);
        if (W.boss && W.boss.alive) W.stats.bossTime += g;
      }
      if (W.state === 'play') flow(g);
      if (P.dead && W.state === 'play') { W.deadT += dt0; if (W.deadT > 2.2) { W.state = 'dead'; W.emit({ type: 'runOver', win: false }); } }
      if (W.bossDeadT !== undefined && W.state === 'play' && !P.dead) {
        W.bossDeadT += dt0;
        if (W.bossDeadT > 0.8 && !P.act) startAction(W, P, 'victory');
        if (W.bossDeadT > 4.0) { W.state = 'victory'; W.emit({ type: 'runOver', win: true }); }
      }
      buildTelegraphs();
    },
  };
  return run;
}
export { RUN };
