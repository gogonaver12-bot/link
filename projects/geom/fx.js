// 검의 문장 — 이펙트 엔진 (저해상도 도트 캔버스용)
// 모든 기술은 같은 시간표: 모으기 → 번쩍(1~2프레임) → 정점(앞 1/3) → 부서지며 사라짐 → 여운
(function (root) {
'use strict';
const RAMPS = {
  fire:   ['#ffffff', '#fff4c0', '#ffd166', '#ff9a3a', '#e8452a', '#9a1e1e', '#3a0e10'],
  water:  ['#ffffff', '#e8faff', '#a8e6ff', '#5ab8ff', '#2a6fd8', '#1a3a8a', '#0e1838'],
  bolt:   ['#ffffff', '#fffbd0', '#ffe066', '#8ad8ff', '#4a7aff', '#2a2a8a', '#0e0e2a'],
  wind:   ['#ffffff', '#f0ffe0', '#c0f08a', '#7ad04a', '#3a9a3a', '#1e5a28', '#0e2a14'],
  light:  ['#ffffff', '#fffbe8', '#fff0a0', '#ffd040', '#e0a020', '#8a5a10', '#2a1a08'],
  shadow: ['#ffffff', '#f0dcff', '#c89aff', '#9a5af0', '#6a2ad0', '#3a1480', '#12062a'],
  blood:  ['#ffffff', '#ffd0d0', '#ff6a6a', '#e02a3a', '#a0142a', '#5a0a1a', '#1a0408'],
  heal:   ['#ffffff', '#eaffea', '#a8ffb8', '#5ae08a', '#2aa05a', '#14603a', '#06201a'],
  steel:  ['#ffffff', '#f0f4ff', '#c8d4e8', '#8a9ab8', '#5a6a88', '#2a3448', '#10141c'],
  ember:  ['#fff4c0', '#ffd166', '#ff8a2a', '#c83a1a', '#6a1a10'],
  smoke:  ['#8a8494', '#6a6474', '#4a4654', '#2e2a36', '#1a1820'],
  stone:  ['#c8c0b4', '#8a8478', '#5a564e', '#34322e'],
};
const COLOR_RAMP = { fire: 'fire', water: 'water', wind: 'wind', light: 'light', shadow: 'shadow', sword: 'steel', heart: 'heal', shield: 'steel' };
function rampAt(r, t) { const a = RAMPS[r] || r; return a[Math.max(0, Math.min(a.length - 1, Math.floor(t * a.length)))]; }
const rnd = (a, b) => a + Math.random() * (b - a);
const ease = { out: t => 1 - (1 - t) ** 3, in: t => t * t * t, outBack: t => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2, inOut: t => t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2 };

function createFX() {
  const S = { list: [], under: [], parts: [], trauma: 0, stop: 0, flash: 0, flashCol: '#fff', invert: 0, dim: 0, dimT: 0, box: 0, boxT: 0, chroma: 0, zoom: 0, zoomX: 120, zoomY: 110, tint: null, tintA: 0, time: 0 };
  // ---- 입자 ----
  function spark(x, y, o = {}) {
    const n = o.n || 12;
    for (let i = 0; i < n; i++) {
      const a = (o.dir == null ? Math.random() * Math.PI * 2 : o.dir + (Math.random() - 0.5) * (o.spread || 1.2));
      const sp = rnd(o.spd ? o.spd * 0.35 : 30, o.spd || 120);
      S.parts.push({ x: x + rnd(-(o.jx || 0), o.jx || 0), y: y + rnd(-(o.jy || 0), o.jy || 0), vx: Math.cos(a) * sp, vy: Math.sin(a) * sp + (o.vy || 0), age: 0, life: rnd(o.life || 0.5, (o.life || 0.5) * 1.6), ramp: o.ramp || 'fire', g: o.grav == null ? 60 : o.grav, drag: o.drag == null ? 2.2 : o.drag, sz: o.size || 1, streak: o.streak || 0, add: o.add !== false, shape: o.shape, rot: Math.random() * 6, delay: o.delay ? rnd(0, o.delay) : 0, front: o.front });
    }
  }
  function rise(x, y, o = {}) { spark(x, y, Object.assign({ dir: -Math.PI / 2, spread: 0.6, grav: -20, drag: 1, spd: 40, jx: 8 }, o)); }
  // ---- 화면 효과 ----
  const shake = t => { S.trauma = Math.min(1, S.trauma + t); };
  const hitstop = ms => { S.stop = Math.max(S.stop, ms / 1000); };
  const flash = (frames = 2, col = '#fff') => { S.flash = frames / 60; S.flashCol = col; };
  const invert = (frames = 2) => { S.invert = frames / 60; };
  const dim = (a, dur = 0.25) => { S.dimTo = a; S.dimSpd = 1 / dur; };
  const letterbox = (on) => { S.boxTo = on ? 1 : 0; };
  const chroma = ms => { S.chroma = ms / 1000; };
  const zoom = (z, x, y) => { S.zoom = z; if (x != null) { S.zoomX = x; S.zoomY = y; } };
  const tint = (col, a) => { S.tint = col; S.tintA = a; };
  // ---- 모양 이펙트 ----
  function add(e, under) { e.age = 0; (under ? S.under : S.list).push(e); return e; }
  // 충격파 고리: 2px 도트 고리가 커지며 끝에서 끊어져 사라짐
  function ring(x, y, o = {}) { return add({ t: 'ring', x, y, r0: o.r0 || 2, r1: o.r1 || 40, life: o.life || 0.35, ramp: o.ramp || 'fire', th: o.th || 3, sq: o.sq || 1, add: o.add !== false }); }
  function pillar(x, o = {}) { return add({ t: 'pillar', x, y0: o.y0 || -10, y1: o.y1 || 180, w: o.w || 14, life: o.life || 0.7, ramp: o.ramp || 'light' }); }
  function bolt(x0, y0, x1, y1, o = {}) { return add({ t: 'bolt', x0, y0, x1, y1, life: o.life || 0.25, ramp: o.ramp || 'bolt', seg: o.seg || 9, jit: o.jit || 10, branch: o.branch == null ? 2 : o.branch, w: o.w || 1, pts: null, re: 0 }); }
  function slash(x, y, o = {}) { return add({ t: 'slash', x, y, r: o.r || 22, a0: o.a0 == null ? -2.2 : o.a0, a1: o.a1 == null ? 0.8 : o.a1, life: o.life || 0.22, ramp: o.ramp || 'steel', th: o.th || 4, flip: o.flip || 1 }); }
  function circle(x, y, o = {}) { return add({ t: 'circle', x, y, r: o.r || 24, life: o.life || 1, ramp: o.ramp || 'light', sq: o.sq || 0.4, spin: o.spin || 1.5, sides: o.sides || 5 }, o.under !== false); }
  function glow(x, y, o = {}) { return add({ t: 'glow', x, y, r: o.r || 20, life: o.life || 0.4, col: o.col || '#fff4c0', a: o.a || 0.8 }); }
  function streaks(x, y, o = {}) { return add({ t: 'streaks', x, y, n: o.n || 24, life: o.life || 0.5, col: o.col || '#ffffff', r0: o.r0 || 30, r1: o.r1 || 160 }); }
  function proj(x0, y0, x1, y1, o = {}) {
    return new Promise(res => add({ t: 'proj', x0, y0, x1, y1, life: o.time || 0.35, arc: o.arc || 0, draw: o.draw, ramp: o.ramp || 'fire', trail: o.trail == null ? 1 : o.trail, size: o.size || 3, done: res, spin: o.spin || 0 }));
  }
  function star(x, y, o = {}) { return add({ t: 'star', x, y, len: o.len || 40, life: o.life || 0.28, ramp: o.ramp || 'light', th: o.th || 3, rot: o.rot || 0 }); }
  function disc(x, y, o = {}) { return add({ t: 'disc', x, y, r: o.r || 18, life: o.life || 0.22, ramp: o.ramp || 'light', sq: o.sq || 1 }); }
  function custom(fn, life) { return add({ t: 'custom', fn, life }); }
  function cutin(o) { return add({ t: 'cutin', life: o.life || 1.05, spr: o.spr, ramp: o.ramp || 'light', side: o.side || 1, col: o.col }); }
  function banner(text, o = {}) { return add(Object.assign({}, o, { t: 'banner', text, life: o.life || 1.1, col: o.col || '#fff', y: o.y || 96 })); }
  // 피해 숫자 (도트 숫자 글꼴)
  function num(x, y, v, o = {}) { return add({ t: 'num', x, y, v: String(v), life: o.life || 0.9, col: o.col || '#fff', big: o.big || 0, crit: o.crit }); }

  function update(dtReal) {
    let dt = dtReal;
    if (S.stop > 0) { const u = Math.min(S.stop, dt); S.stop -= u; dt -= u; }
    S.time += dt;
    S.trauma = Math.max(0, S.trauma - 1.8 * dtReal);
    S.flash = Math.max(0, S.flash - dtReal); S.invert = Math.max(0, S.invert - dtReal); S.chroma = Math.max(0, S.chroma - dtReal);
    if (S.dimTo != null) { S.dim += Math.sign(S.dimTo - S.dim) * Math.min(Math.abs(S.dimTo - S.dim), S.dimSpd * dtReal); }
    if (S.boxTo != null) { S.box += Math.sign(S.boxTo - S.box) * Math.min(Math.abs(S.boxTo - S.box), 8 * dtReal); }
    S.zoom *= Math.pow(0.0005, dtReal); if (S.zoom < 0.002) S.zoom = 0;
    S.tintA = Math.max(0, S.tintA - dtReal * 1.6);
    for (const L of [S.list, S.under]) { for (const e of L) e.age += dt; }
    for (const e of S.list) if (e.t === 'proj' && e.age >= e.life && !e.fired) { e.fired = 1; e.done(); }
    S.list = S.list.filter(e => e.age < e.life); S.under = S.under.filter(e => e.age < e.life);
    for (const p of S.parts) { if (p.delay > 0) { p.delay -= dt; continue; } p.age += dt; p.vy += p.g * dt; const d = Math.exp(-p.drag * dt); p.vx *= d; p.vy *= d; p.x += p.vx * dt; p.y += p.vy * dt; }
    S.parts = S.parts.filter(p => p.age < p.life);
    if (S.parts.length > 1400) S.parts.splice(0, S.parts.length - 1400);
    return dt; // 히트스톱이 빠진 세상 시간
  }
  function shakeOff() { const k = S.trauma * S.trauma * 9; return [Math.round((Math.random() * 2 - 1) * k), Math.round((Math.random() * 2 - 1) * k)]; }

  // ---- 그리기 ----
  const P = (c, x, y, w = 1, h = 1) => { c.fillRect(Math.round(x), Math.round(y), w, h); };
  function drawParts(c, front) {
    for (const p of S.parts) {
      if (p.delay > 0 || !!p.front !== !!front) continue;
      const t = p.age / p.life; c.globalCompositeOperation = p.add ? 'lighter' : 'source-over';
      c.fillStyle = rampAt(p.ramp, t);
      // 부서지며 사라짐: 크기가 계단식으로 줄어듦
      const sz = Math.max(1, Math.round(p.sz * (t < 0.5 ? 1 : t < 0.8 ? 0.66 : 0.4)));
      if (p.streak) { const L = Math.min(6, Math.hypot(p.vx, p.vy) * 0.03 * p.streak); const nx = p.vx / (Math.hypot(p.vx, p.vy) || 1), ny = p.vy / (Math.hypot(p.vx, p.vy) || 1); for (let i = 0; i < L; i++) P(c, p.x - nx * i, p.y - ny * i, sz, sz); }
      else if (p.shape === 'diamond') { P(c, p.x, p.y - sz, 1, 1); P(c, p.x - sz, p.y, sz * 2 + 1, 1); P(c, p.x, p.y + sz, 1, 1); P(c, p.x, p.y, 1, 1); }
      else if (p.shape === 'leaf') { P(c, p.x, p.y, 2, 1); P(c, p.x + 1, p.y + 1, 2, 1); }
      else P(c, p.x - (sz >> 1), p.y - (sz >> 1), sz, sz);
    }
    c.globalCompositeOperation = 'source-over';
  }
  function drawRingPix(c, x, y, r, th, sq, col, broken) {
    c.fillStyle = col; const n = Math.max(12, Math.round(r * 6.3));
    for (let i = 0; i < n; i++) { if (broken && ((i * 7) % 11) / 11 < broken) continue; const a = (i / n) * Math.PI * 2; for (let k = 0; k < th; k++) P(c, x + Math.cos(a) * (r - k), y + Math.sin(a) * (r - k) * sq); }
  }
  function drawE(c, e) {
    const t = Math.min(1, e.age / e.life);
    switch (e.t) {
      case 'ring': { c.globalCompositeOperation = e.add ? 'lighter' : 'source-over'; const r = e.r0 + (e.r1 - e.r0) * ease.out(t); drawRingPix(c, e.x, e.y, r, Math.max(1, Math.round(e.th * (1 - t * 0.6))), e.sq, rampAt(e.ramp, t * 0.9 + 0.05), t > 0.45 ? (t - 0.45) * 1.6 : 0); break; }
      case 'pillar': {
        c.globalCompositeOperation = 'lighter';
        const grow = t < 0.15 ? t / 0.15 : 1; const fade = t < 0.6 ? 1 : 1 - (t - 0.6) / 0.4;
        const w = Math.max(1, e.w * (t < 0.12 ? 0.25 + t / 0.16 : 1) * (0.6 + 0.4 * fade)) * (1 + Math.sin(S.time * 60) * 0.06);
        const y1 = e.y0 + (e.y1 - e.y0) * grow;
        const ramp = RAMPS[e.ramp];
        for (let k = 0; k < 4; k++) { const ww = w * (1 - k * 0.24); c.fillStyle = ramp[Math.min(ramp.length - 1, 4 - k + Math.floor((1 - fade) * 2))]; c.globalAlpha = 0.55 + 0.15 * k; P(c, e.x - ww / 2, e.y0, ww, y1 - e.y0); }
        c.globalAlpha = 1; c.fillStyle = '#ffffff'; P(c, e.x - Math.max(1, w * 0.12), e.y0, Math.max(2, w * 0.24), y1 - e.y0);
        break; }
      case 'bolt': {
        if (!e.pts || (e.re += 1) % 3 === 0) { // 번개는 다시 꺾이며 깜빡임
          const mk = (x0, y0, x1, y1, seg, jit) => { const pts = [[x0, y0]]; for (let i = 1; i < seg; i++) { const f = i / seg; pts.push([x0 + (x1 - x0) * f + rnd(-jit, jit), y0 + (y1 - y0) * f + rnd(-jit, jit) * 0.5]); } pts.push([x1, y1]); return pts; };
          e.pts = [mk(e.x0, e.y0, e.x1, e.y1, e.seg, e.jit)];
          for (let b = 0; b < e.branch; b++) { const p = e.pts[0][1 + Math.floor(Math.random() * (e.seg - 2))]; e.pts.push(mk(p[0], p[1], p[0] + rnd(-25, 25), p[1] + rnd(5, 30), 4, 5)); }
        }
        if (t > 0.5 && Math.random() < 0.35) break;
        c.globalCompositeOperation = 'lighter';
        for (const [li, pts] of e.pts.entries()) for (let i = 0; i < pts.length - 1; i++) line(c, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], li ? RAMPS[e.ramp][3] : rampAt(e.ramp, t * 0.5), li ? 1 : e.w + (t < 0.3 ? 1 : 0));
        break; }
      case 'slash': {
        c.globalCompositeOperation = 'lighter';
        const grow = ease.out(Math.min(1, t / 0.35)); const a1 = e.a0 + (e.a1 - e.a0) * grow; const tail = e.a0 + (e.a1 - e.a0) * Math.max(0, (t - 0.25) / 0.75);
        const n = 40; for (let i = 0; i <= n; i++) { const a = tail + (a1 - tail) * (i / n); const thick = e.th * Math.sin(Math.PI * i / n) * (1 - t * 0.7);
          for (let k = 0; k < thick; k++) { c.fillStyle = k < 1 ? '#ffffff' : rampAt(e.ramp, 0.15 + k / e.th * 0.5 + t * 0.3); P(c, e.x + Math.cos(a) * (e.r - k) * e.flip, e.y + Math.sin(a) * (e.r - k)); } }
        if (t < 0.3) { c.fillStyle = '#fff'; const gx = e.x + Math.cos(a1) * e.r * e.flip, gy = e.y + Math.sin(a1) * e.r; for (let k = -4; k <= 4; k++) { P(c, gx + k, gy); P(c, gx, gy + k); } }
        break; }
      case 'circle': { // 마법진: 두 겹 고리 + 별 모양 + 도는 룬 점
        c.globalCompositeOperation = 'lighter'; const a = t < 0.2 ? t / 0.2 : t > 0.8 ? (1 - t) / 0.2 : 1; c.globalAlpha = a;
        const r = e.r * (t < 0.2 ? ease.outBack(t / 0.2) : 1); const col = RAMPS[e.ramp][3], col2 = RAMPS[e.ramp][2];
        drawRingPix(c, e.x, e.y, r, 1, e.sq, col); drawRingPix(c, e.x, e.y, r * 0.78, 1, e.sq, col2);
        const rot = S.time * e.spin; const pts = []; for (let i = 0; i < e.sides; i++) { const an = rot + i * Math.PI * 2 / e.sides; pts.push([e.x + Math.cos(an) * r * 0.78, e.y + Math.sin(an) * r * 0.78 * e.sq]); }
        for (let i = 0; i < e.sides; i++) { const p = pts[i], q = pts[(i + 2) % e.sides]; line(c, p[0], p[1], q[0], q[1], col, 1); }
        for (let i = 0; i < 12; i++) { const an = -rot * 0.7 + i * Math.PI / 6; c.fillStyle = '#fff'; P(c, e.x + Math.cos(an) * r * 0.9, e.y + Math.sin(an) * r * 0.9 * e.sq); }
        c.globalAlpha = 1; break; }
      case 'glow': { c.globalCompositeOperation = 'lighter'; const a = e.a * (1 - t); for (let k = 3; k >= 1; k--) { c.globalAlpha = a * 0.25 * (4 - k); c.fillStyle = e.col; const r = e.r * k / 3 * (1 + t * 0.3); c.beginPath(); c.ellipse(Math.round(e.x), Math.round(e.y), r, r * 0.8, 0, 0, Math.PI * 2); c.fill(); } c.globalAlpha = 1; break; }
      case 'streaks': { c.globalCompositeOperation = 'lighter'; c.fillStyle = e.col; for (let i = 0; i < e.n; i++) { const a = i * 2.399 + e.x; const r0 = e.r0 + ((S.time * 220 + i * 37) % (e.r1 - e.r0)); const L = 10 + (i % 4) * 6; for (let k = 0; k < L; k += 1) P(c, e.x + Math.cos(a) * (r0 + k), e.y + Math.sin(a) * (r0 + k) * 0.7); } break; }
      case 'proj': {
        const f = ease.inOut(Math.min(1, t)); const x = e.x0 + (e.x1 - e.x0) * f, y = e.y0 + (e.y1 - e.y0) * f - Math.sin(Math.PI * f) * e.arc;
        if (e.trail && Math.random() < 0.9) spark(x, y, { n: 2, spd: 12, life: 0.35, ramp: e.ramp, grav: -10, size: 2 });
        if (e.draw) e.draw(c, x, y, e, f); else { c.globalCompositeOperation = 'lighter'; c.fillStyle = RAMPS[e.ramp][3]; P(c, x - e.size, y - e.size, e.size * 2 + 1, e.size * 2 + 1); c.fillStyle = RAMPS[e.ramp][1]; P(c, x - 1, y - 1, 3, 3); }
        break; }
      case 'star': { c.globalCompositeOperation = 'lighter'; const L = e.len * (t < 0.2 ? ease.out(t / 0.2) : 1 - (t - 0.2) / 0.8 * 0.4); const th = Math.max(1, Math.round(e.th * (1 - t)));
        for (let k = 0; k < 4; k++) { const a = e.rot + k * Math.PI / 2; const LL = k % 2 ? L * 0.6 : L; for (let i = 0; i < LL; i++) { const w = Math.max(1, Math.round(th * (1 - i / LL))); c.fillStyle = i < LL * 0.3 ? '#ffffff' : rampAt(e.ramp, 0.2 + i / LL * 0.5); P(c, e.x + Math.cos(a) * i - (w >> 1), e.y + Math.sin(a) * i - (w >> 1), w, w); } } break; }
      case 'disc': { c.globalCompositeOperation = 'lighter'; const r = e.r * ease.out(Math.min(1, t * 1.6)); const steps = 4; for (let k = 0; k < steps; k++) { const rr = r * (1 - k / steps); c.fillStyle = rampAt(e.ramp, 0.05 + k * 0.12 + t * 0.5); c.globalAlpha = (1 - t) * 0.5; c.beginPath(); c.ellipse(Math.round(e.x), Math.round(e.y), Math.max(1, rr), Math.max(1, rr * e.sq), 0, 0, Math.PI * 2); c.fill(); } c.globalAlpha = 1; break; }
      case 'custom': e.fn(c, t, e); break;
    }
    c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1;
  }
  function line(c, x0, y0, x1, y1, col, w = 1) {
    c.fillStyle = col; const n = Math.max(1, Math.round(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
    for (let i = 0; i <= n; i++) P(c, x0 + (x1 - x0) * i / n - (w >> 1), y0 + (y1 - y0) * i / n - (w >> 1), w, w);
  }
  function drawUnder(c) { for (const e of S.under) drawE(c, e); drawParts(c, false); }
  function drawOver(c) { for (const e of S.list) if (e.t !== 'cutin' && e.t !== 'banner' && e.t !== 'num') drawE(c, e); drawParts(c, true); }

  return { S, star, disc, spark, rise, shake, hitstop, flash, invert, dim, letterbox, chroma, zoom, tint, ring, pillar, bolt, slash, circle, glow, streaks, proj, custom, cutin, banner, num, update, shakeOff, drawUnder, drawOver, drawE, line, P, drawRingPix };
}

// ---- 도트 숫자 글꼴 (3x5, 큰 것은 2배) ----
const DIGITS = {
  0: ['111', '101', '101', '101', '111'], 1: ['010', '110', '010', '010', '111'], 2: ['111', '001', '111', '100', '111'], 3: ['111', '001', '011', '001', '111'], 4: ['101', '101', '111', '001', '001'],
  5: ['111', '100', '111', '001', '111'], 6: ['111', '100', '111', '101', '111'], 7: ['111', '001', '010', '010', '010'], 8: ['111', '101', '111', '101', '111'], 9: ['111', '101', '111', '001', '111'], '+': ['000', '010', '111', '010', '000'], '!': ['010', '010', '010', '000', '010'],
};
function drawNum(c, str, x, y, col, s = 1, outline = '#140c1c') {
  const w = str.length * 4 * s - s; let ox = Math.round(x - w / 2);
  for (const pass of [0, 1]) { let cx = ox; for (const ch of str) { const g = DIGITS[ch]; if (g) for (let r = 0; r < 5; r++) for (let q = 0; q < 3; q++) if (g[r][q] === '1') { if (pass === 0) { c.fillStyle = outline; c.fillRect(cx + q * s - 1, Math.round(y) + r * s - 1, s + 2, s + 2); } else { c.fillStyle = r < 2 ? '#ffffff' : col; c.fillRect(cx + q * s, Math.round(y) + r * s, s, s); } } cx += 4 * s; } }
}

// ---- 효과음 합성 (몸통 + 질감 + 꼬리) ----
function createAudio() {
  let ac = null, master = null, muted = false;
  function ensure() { if (ac) return ac; try { ac = new (window.AudioContext || window.webkitAudioContext)(); master = ac.createGain(); master.gain.value = 0.5; const comp = ac.createDynamicsCompressor(); master.connect(comp); comp.connect(ac.destination); } catch (e) { ac = null; } return ac; }
  function noiseBuf() { const b = ac.createBuffer(1, ac.sampleRate * 0.6, ac.sampleRate); const d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return b; }
  let NB = null;
  function tone(f0, f1, dur, type = 'sine', vol = 0.3, delay = 0) { if (!ensure() || muted) return; const t = ac.currentTime + delay; const o = ac.createOscillator(); const g = ac.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur); o.connect(g); g.connect(master); o.start(t); o.stop(t + dur + 0.02); }
  function noise(dur, f0, f1, vol = 0.3, q = 1, delay = 0, type = 'bandpass') { if (!ensure() || muted) return; NB = NB || noiseBuf(); const t = ac.currentTime + delay; const s = ac.createBufferSource(); s.buffer = NB; const bp = ac.createBiquadFilter(); bp.type = type; bp.Q.value = q; bp.frequency.setValueAtTime(f0, t); bp.frequency.exponentialRampToValueAtTime(Math.max(40, f1), t + dur); const g = ac.createGain(); g.gain.setValueAtTime(0.001, t); g.gain.linearRampToValueAtTime(vol, t + Math.min(0.02, dur / 4)); g.gain.exponentialRampToValueAtTime(0.001, t + dur); s.connect(bp); bp.connect(g); g.connect(master); s.start(t); s.stop(t + dur + 0.02); }
  const v = () => 1 + (Math.random() - 0.5) * 0.1; // 같은 소리 반복은 피치를 ±5%
  const SFX = {
    link: (n) => tone(300 * Math.pow(1.122, n), 300 * Math.pow(1.122, n) * 1.02, 0.08, 'square', 0.08),
    whoosh: () => noise(0.22, 600 * v(), 2400, 0.18, 0.8),
    hit: (p = 0.5) => { tone(160 * v(), 50, 0.12 + p * 0.2, 'sine', 0.35 + p * 0.3); noise(0.04, 3000, 1500, 0.25, 0.7); noise(0.08 + p * 0.25, 900, 200, 0.12 + p * 0.2, 0.6, 0.01); },
    crit: () => { tone(1400, 900, 0.12, 'square', 0.08); tone(2100, 1400, 0.15, 'triangle', 0.08, 0.03); },
    boom: (p = 1) => { tone(110, 30, 0.5 + p * 0.4, 'sine', 0.6); noise(0.6 + p * 0.6, 1200, 80, 0.4, 0.5); noise(0.05, 5000, 2000, 0.3, 0.5); },
    zap: () => { for (let i = 0; i < 4; i++) noise(0.05, 4000, 1500, 0.22, 3, i * 0.04, 'highpass'); tone(880, 110, 0.25, 'sawtooth', 0.1); },
    ice: () => { for (let i = 0; i < 5; i++) tone(2200 + i * 340, 2600 + i * 300, 0.12, 'triangle', 0.06, i * 0.03); noise(0.3, 6000, 3000, 0.1, 2, 0, 'highpass'); },
    holy: () => { [523, 659, 784, 1046].forEach((f, i) => tone(f, f, 0.6, 'triangle', 0.07, i * 0.05)); noise(0.5, 3000, 6000, 0.05, 1); },
    dark: () => { tone(90, 60, 0.6, 'sawtooth', 0.12); tone(93, 62, 0.6, 'sawtooth', 0.1); noise(0.5, 400, 150, 0.12, 0.6); },
    fire: () => { noise(0.45, 400, 1600, 0.25, 0.6); tone(140, 70, 0.3, 'sine', 0.2); },
    arrow: () => { noise(0.12, 2500, 5000, 0.14, 2); tone(900, 500, 0.06, 'square', 0.05); },
    heal: () => { [660, 880, 1108, 1320].forEach((f, i) => tone(f, f * 1.01, 0.35, 'sine', 0.07, i * 0.06)); },
    shield: () => { tone(420, 420, 0.4, 'triangle', 0.12); tone(630, 630, 0.4, 'triangle', 0.08, 0.04); noise(0.2, 2000, 4000, 0.06, 2); },
    charge: (dur = 0.8) => { if (!ensure() || muted) return; const t = ac.currentTime; const o = ac.createOscillator(), g = ac.createGain(); o.type = 'sawtooth'; o.frequency.setValueAtTime(110, t); o.frequency.exponentialRampToValueAtTime(880, t + dur); g.gain.setValueAtTime(0.001, t); g.gain.linearRampToValueAtTime(0.1, t + dur * 0.9); g.gain.linearRampToValueAtTime(0.001, t + dur + 0.05); const f = ac.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(400, t); f.frequency.exponentialRampToValueAtTime(5000, t + dur); o.connect(f); f.connect(g); g.connect(master); o.start(t); o.stop(t + dur + 0.1); noise(dur, 200, 3000, 0.1, 1); },
    awaken: () => { tone(55, 55, 1.2, 'sawtooth', 0.15); [262, 330, 392, 523, 659].forEach((f, i) => tone(f, f, 1.0, 'square', 0.05, 0.1 + i * 0.07)); noise(1, 100, 4000, 0.15, 0.5); },
    foeHit: () => { tone(120, 40, 0.3, 'square', 0.2); noise(0.25, 800, 150, 0.3, 0.6); },
    stone: () => { noise(0.2, 300, 120, 0.3, 1); tone(80, 50, 0.2, 'square', 0.12); },
    break: () => { noise(0.15, 2000, 600, 0.2, 1); },
    win: () => { [523, 659, 784, 1046, 784, 1046, 1318].forEach((f, i) => tone(f, f, 0.22, 'square', 0.07, i * 0.11)); },
    lose: () => { [392, 330, 262, 196].forEach((f, i) => tone(f, f * 0.98, 0.4, 'triangle', 0.1, i * 0.22)); },
    tap: () => tone(700, 900, 0.05, 'square', 0.06),
    land: () => tone(200, 120, 0.05, 'sine', 0.06),
  };
  return { SFX, ensure, setMuted: m => { muted = m; }, get muted() { return muted; } };
}

const api = { createFX, createAudio, RAMPS, COLOR_RAMP, rampAt, drawNum, ease, rnd };
if (typeof module !== 'undefined') module.exports = api; else root.FXK = api;
})(this);
