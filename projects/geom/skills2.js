// ===== 스킬 이펙트 2판 (game.js 안에 끼워 넣음: build.js가 /*SKILLS2*/ 자리에) =====
// 원칙(링크 메인 스킬 pixelcore motion + threejs-aaa-vfx-builder):
//  1) 5박자: 예비동작(손끝으로 빨려듦) → 예고(표적에 표식) → 멈춤+타격(50~110ms 정지 후 한 번에) → 본타 → 여운(그을음·서리·잔불)
//  2) 기술마다 다른 모양: 초승달·별·음표·오각 인장·용 머리·불새·얼음 가시·덩굴·검은 구멍… 같은 원을 색만 바꿔 쓰지 않음
//  3) 영웅 그림과 같은 촘촘함: 이펙트 도트는 기기 1px(논리 0.5px) 단위, 움직임은 계단식(두 칸 유지)
//  4) 공통 원인: 흔들림·바람은 하나의 시계(D.t)에서
const Q = v => Math.round(v * RES) / RES, U = 1 / RES;
function px(c, x, y, w = U, h = U) { c.fillRect(Q(x), Q(y), w, h); }
function lineQ(c, x0, y0, x1, y1, w = 2 * U) { const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) * RES)); for (let i = 0; i <= n; i++) { const t = i / n; px(c, x0 + (x1 - x0) * t - w / 2 + U / 2, y0 + (y1 - y0) * t - w / 2 + U / 2, w, w); } }
function polyQ(c, pts) { // 다각형 채우기 (기기 픽셀 줄 단위)
  let y0 = 1e9, y1 = -1e9; for (const p of pts) { y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
  for (let y = Q(y0); y <= y1; y += U) { const xs = []; for (let i = 0; i < pts.length; i++) { const a = pts[i], b = pts[(i + 1) % pts.length]; if ((a[1] <= y && b[1] > y) || (b[1] <= y && a[1] > y)) xs.push(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0])); }
    xs.sort((p, q) => p - q); for (let i = 0; i + 1 < xs.length; i += 2) c.fillRect(Q(xs[i]), y, Math.max(U, Q(xs[i + 1]) - Q(xs[i])), U); }
}
function discQ(c, x, y, r, sq = 1) { for (let yy = -r; yy <= r; yy += U) { const w = Math.sqrt(Math.max(0, r * r - yy * yy)); c.fillRect(Q(x - w), Q(y + yy * sq), Math.max(U, Q(w * 2)), U); } }
function ringQ(c, x, y, r, th = 2 * U, sq = 1, gap = 0, rot = 0) { const n = Math.max(16, Math.round(r * 6.3 * RES)); for (let i = 0; i < n; i++) { const a = rot + i / n * Math.PI * 2; if (gap && ((i * 13) % 17) / 17 < gap) continue; px(c, x + Math.cos(a) * r, y + Math.sin(a) * r * sq, th, th); } }
const hold2 = (t, fps = 30) => Math.floor(t * fps) / fps; // 계단식 시간 (두 칸 유지)
function addU(fn, life) { const e = { t: 'custom', fn, life, age: 0 }; FX.S.under.push(e); return e; }
const add2 = (fn, life) => FX.custom(fn, life);

// ---- 고운 입자 (기기 1px) ----
const VP = []; let vpT = 0;
function vp(x, y, o = {}) { const n = o.n || 10; for (let i = 0; i < n; i++) { const a = o.dir == null ? Math.random() * 6.283 : o.dir + (Math.random() - 0.5) * (o.spread == null ? 1 : o.spread); const s = rnd((o.spd || 80) * 0.3, o.spd || 80);
  VP.push({ x: x + rnd(-(o.jx || 0), o.jx || 0), y: y + rnd(-(o.jy || 0), o.jy || 0), vx: Math.cos(a) * s + (o.vx || 0), vy: Math.sin(a) * s + (o.vy || 0), g: o.grav == null ? 40 : o.grav, drag: o.drag == null ? 2 : o.drag, age: -(o.delay ? rnd(0, o.delay) : 0), life: rnd(o.life || 0.6, (o.life || 0.6) * 1.5), ramp: o.ramp || 'light', sz: o.size || 2, streak: o.streak || 0, add: o.add !== false, shape: o.shape, floor: o.floor, to: o.to, spin: rnd(-6, 6), rot: rnd(0, 6.28) }); } if (VP.length > 1600) VP.splice(0, VP.length - 1600); }
function vpSuck(x, y, r, o = {}) { // 바깥에서 한 점으로 빨려드는 입자 (예비동작)
  const n = o.n || 3; for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, rr = r * rnd(0.7, 1.2); VP.push({ x: x + Math.cos(a) * rr, y: y + Math.sin(a) * rr * (o.sq || 0.8), vx: 0, vy: 0, g: 0, drag: 0, age: 0, life: o.life || 0.32, ramp: o.ramp, sz: o.size || 1, streak: 1, add: true, to: [x, y] }); } }
function vpStep() { const t = FX.S.time; let dt = t - vpT; vpT = t; if (dt <= 0 || dt > 0.1) return;
  for (const p of VP) { if (p.age < 0) { p.age += dt; continue; } p.age += dt; if (p.to) { const k = Math.min(1, p.age / p.life); const e = k * k; p.px = p.x; p.py = p.y; p.x = p.x + (p.to[0] - p.x) * Math.min(1, e * 0.5 + dt * 6); p.y = p.y + (p.to[1] - p.y) * Math.min(1, e * 0.5 + dt * 6); p.vx = (p.x - p.px) / dt; p.vy = (p.y - p.py) / dt; continue; }
    p.vy += p.g * dt; const d = Math.exp(-p.drag * dt); p.vx *= d; p.vy *= d; p.x += p.vx * dt; p.y += p.vy * dt; p.rot += p.spin * dt; if (p.floor && p.y > p.floor) { p.y = p.floor; p.vy *= -0.35; p.vx *= 0.6; } }
  for (let i = VP.length - 1; i >= 0; i--) if (VP[i].age >= VP[i].life) VP.splice(i, 1); }
function vpDraw(c) { vpStep();
  for (const p of VP) { if (p.age < 0) continue; const t = p.age / p.life; c.globalCompositeOperation = p.add ? 'lighter' : 'source-over'; c.fillStyle = rampAt(p.ramp, t); const s = Math.max(1, Math.round(p.sz * (t < 0.55 ? 1 : t < 0.8 ? 0.7 : 0.45))) * U;
    if (p.shape === 'shard') { const r = p.sz * U * 2.2; polyQ(c, [[p.x + Math.cos(p.rot) * r, p.y + Math.sin(p.rot) * r], [p.x + Math.cos(p.rot + 2.4) * r * 0.6, p.y + Math.sin(p.rot + 2.4) * r * 0.6], [p.x + Math.cos(p.rot + 3.9) * r * 0.6, p.y + Math.sin(p.rot + 3.9) * r * 0.6]]); }
    else if (p.shape === 'note') { glyph(c, 'note', p.x, p.y, p.sz * 0.5, 0); }
    else if (p.shape === 'leaf') { glyph(c, 'leaf', p.x, p.y, p.sz * 0.5, p.rot); }
    else if (p.shape === 'flake') { glyph(c, 'flake', p.x, p.y, p.sz * 0.5, p.rot); }
    else if (p.shape === 'star4') { const L = p.sz * U * 2 * (1 - t * 0.5); c.fillRect(Q(p.x - L), Q(p.y), Q(L * 2) + U, U); c.fillRect(Q(p.x), Q(p.y - L), U, Q(L * 2) + U); }
    else if (p.streak) { const sp = Math.hypot(p.vx, p.vy) || 1, L = Math.min(5, sp * 0.02 * p.streak); for (let k = 0; k < L * RES; k++) px(c, p.x - p.vx / sp * k * U, p.y - p.vy / sp * k * U, s, s); }
    else px(c, p.x - s / 2, p.y - s / 2, s, s); }
  c.globalCompositeOperation = 'source-over'; }
FX.custom(c => vpDraw(c), 1e9); // 언제나 떠 있는 고운 입자 층

// ---- 모양 (기호) ----
function glyph(c, k, x, y, s, rot = 0) { const R2 = (px_, py_) => [x + (px_ * Math.cos(rot) - py_ * Math.sin(rot)) * s, y + (px_ * Math.sin(rot) + py_ * Math.cos(rot)) * s];
  if (k === 'note') { discQ(c, x - 1.5 * s, y + 2.5 * s, 1.6 * s, 0.75); c.fillRect(Q(x - 0.2 * s), Q(y - 4 * s), U, Q(6.5 * s)); polyQ(c, [[x - 0.2 * s, y - 4 * s], [x + 2.4 * s, y - 2.6 * s], [x + 2 * s, y - 1.6 * s], [x - 0.2 * s, y - 2.8 * s]]); }
  else if (k === 'leaf') polyQ(c, [R2(-3, 0), R2(-1, -1.4), R2(2, -1), R2(3.2, 0), R2(2, 1), R2(-1, 1.4)]);
  else if (k === 'flake') { for (let i = 0; i < 6; i++) { const a = rot + i * Math.PI / 3; lineQ(c, x, y, x + Math.cos(a) * 3 * s, y + Math.sin(a) * 3 * s); lineQ(c, x + Math.cos(a) * 1.8 * s, y + Math.sin(a) * 1.8 * s, x + Math.cos(a + 0.5) * 2.6 * s, y + Math.sin(a + 0.5) * 2.6 * s); } }
  else if (k === 'star') { const pts = []; for (let i = 0; i < 10; i++) { const a = rot - Math.PI / 2 + i * Math.PI / 5, r = (i % 2 ? 1.6 : 4) * s; pts.push([x + Math.cos(a) * r, y + Math.sin(a) * r]); } polyQ(c, pts); }
  else if (k === 'crescent') { for (let yy = -4 * s; yy <= 4 * s; yy += U) { const w = Math.sqrt(Math.max(0, 16 * s * s - yy * yy)); const w2 = Math.sqrt(Math.max(0, 11 * s * s - (yy + 0.6 * s) * (yy + 0.6 * s))); const xa = x - w, xb = x + w, cut = x + 1.6 * s - w2; if (w2 > 0 && cut > xa) c.fillRect(Q(xa), Q(y + yy), Math.max(U, Q(cut - xa)), U); else c.fillRect(Q(xa), Q(y + yy), Math.max(U, Q(xb - xa)), U); } }
  else if (k === 'bat') polyQ(c, [R2(0, -1), R2(1.5, -2.2), R2(2.4, -1), R2(4.5, -2.4), R2(3.6, 0.4), R2(1.4, 0.6), R2(0, 1.6), R2(-1.4, 0.6), R2(-3.6, 0.4), R2(-4.5, -2.4), R2(-2.4, -1), R2(-1.5, -2.2)]);
  else if (k === 'shard') polyQ(c, [R2(0, -4), R2(1.2, 0), R2(0, 4), R2(-1.2, 0)]);
}
// 마법진: 속성마다 다른 무늬, 선이 그려지며 나타나고 돌다가 흩어짐
function sigil(x, y, o = {}) { const life = o.life || 1, r = o.r || 20, sq = o.sq == null ? 0.4 : o.sq, kind = o.kind || 'light', ramp = o.ramp || 'light';
  const draw = (c, t) => { const g = Math.min(1, t / 0.25), out = t > 0.8 ? (1 - t) / 0.2 : 1; c.globalAlpha = out * 0.8; c.fillStyle = RAMPS[ramp][5] || '#2a1040'; ringQ(c, x, y, r + U * 2, U * 3, sq, 0, 0); c.globalCompositeOperation = 'lighter'; const rot = hold2(t * life, 15) * (o.spin || 0.8) * (o.dir || 1); c.globalAlpha = out;
    const col = RAMPS[ramp]; const n = Math.round(r * 6.3 * RES * g);
    for (let i = 0; i < n; i++) { const a = rot + i / (r * 6.3 * RES) * 6.283; c.fillStyle = col[3]; px(c, x + Math.cos(a) * r - U, y + Math.sin(a) * r * sq - U, U * 3, U * 2); c.fillStyle = col[1]; px(c, x + Math.cos(a) * r, y + Math.sin(a) * r * sq, U, U); c.fillStyle = col[2]; px(c, x + Math.cos(a) * r * 0.78, y + Math.sin(a) * r * 0.78 * sq, U * 2, U * 2); }
    if (g >= 1) { c.fillStyle = col[1];
      const P = (a, rr) => [x + Math.cos(a + rot * -1.5) * rr, y + Math.sin(a + rot * -1.5) * rr * sq];
      if (kind === 'light') { for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; const p = P(a, r * 0.76), q = P(a + Math.PI / 4 * 3, r * 0.76); lineQ(c, p[0], p[1], q[0], q[1]); } }
      else if (kind === 'fire') { for (let i = 0; i < 5; i++) { const p = P(i * 1.2566 - 1.57, r * 0.76), q = P((i + 2) * 1.2566 - 1.57, r * 0.76); lineQ(c, p[0], p[1], q[0], q[1]); } for (let i = 0; i < 10; i++) { const p = P(i * 0.628, r * 0.9); px(c, p[0], p[1] - U * 2, U, U * 3); } }
      else if (kind === 'water') { for (let k = 0; k < 2; k++) for (let i = 0; i < 3; i++) { const p = P(i * 2.094 + k * 1.047, r * 0.76), q = P((i + 1) * 2.094 + k * 1.047, r * 0.76); lineQ(c, p[0], p[1], q[0], q[1]); } }
      else if (kind === 'wind') { for (let i = 0; i < 6; i++) { const p = P(i * 1.047, r * 0.5); for (let j = 0; j < 8; j++) { const q = P(i * 1.047 + j * 0.09, r * (0.5 + j * 0.04)); px(c, q[0], q[1]); } c.fillRect(Q(p[0]), Q(p[1]), U * 2, U * 2); } }
      else if (kind === 'shadow') { for (let k = 1; k <= 3; k++) ringQ(c, x, y, r * (0.2 + k * 0.17), U, sq, 0.35, rot * k); discQ(c, x, y, r * 0.12, sq); }
      else if (kind === 'bolt') { for (let i = 0; i < 3; i++) { const p = P(i * 2.094, r * 0.76), q = P(i * 2.094 + 1.047, r * 0.4), s2 = P((i + 1) * 2.094, r * 0.76); lineQ(c, p[0], p[1], q[0], q[1]); lineQ(c, q[0], q[1], s2[0], s2[1]); } }
      for (let i = 0; i < 12; i++) { const p = P(i * 0.5236, r * 0.89); c.fillStyle = col[i % 3 ? 3 : 1]; px(c, p[0] - U, p[1], U * 2, U); } }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; };
  return o.under ? addU(draw, life) : add2(draw, life); }
// 잔상: 돌진하는 영웅의 그림자 사본
function ghost(h, o = {}) { const spr = o.spr || SPR.hero[h.id]; const x = h.x + h.lx, y = h.y + h.ly; const tint = tintHi2(spr, o.col || '#ffffff'); add2((c, t) => { c.globalCompositeOperation = 'lighter'; c.globalAlpha = 0.5 * (1 - t); dI(c, tint, Q(x - sw(spr) / 2), Q(y - sh(spr))); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, o.life || 0.28); }
const tintCache2 = {}; function tintHi2(cv, col) { if (!cv.hd) return cv; const k = (cv.__id || (cv.__id = Math.random())) + col; return tintCache2[k] || (tintCache2[k] = tintHi(cv, col)); }
// 손끝(기술이 나가는 곳) 위치: 그림 크기에 대한 비율
const SOCK = { adel: [0.86, 0.34], elis: [0.62, 0.6], luka: [0.82, 0.52], bron: [0.95, 0.86], seryl: [0.9, 0.52], zero: [0.84, 0.4], fin: [0.92, 0.44], mora: [0.82, 0.26], kai: [0.84, 0.18], morgan: [0.94, 0.86] };
function sock(h) { const s = SPR.hero[h.id]; const f = SOCK[h.id] || [0.8, 0.5]; const w = s ? sw(s) : 24, hh = s ? sh(s) : 40; return [h.x + h.lx + (f[0] - 0.5) * w, h.y + h.ly - hh * (1 - f[1])]; }
function heroMid(h) { const s = SPR.hero[h.id]; return [h.x + h.lx, h.y + h.ly - (s ? sh(s) : 40) * 0.5]; }
function groundOf(f) { return f.y + 1; }

// ---- 영웅 움직임 (스프링: 젖힘·눌림이 튕기며 제자리로) ----
function heroSpring(h, dt) { for (const k of ['lean', 'sq']) { const v = k + 'V', T = k + 'T'; h[k] = h[k] || 0; h[v] = h[v] || 0; const tgt = h[T] || 0; h[v] += ((tgt - h[k]) * 220 - h[v] * 18) * dt; h[k] += h[v] * dt; } }
async function antic(C, ms, o = {}) { // 1박: 예비동작
  const h = C.h; if (!h) { await wait(ms); return; } h.leanT = -0.08; h.sqT = 0.05; h.cast = 1; SFX.charge(ms / 1000);
  sigil(h.x, h.y + 1, { r: o.r || 17, kind: o.kind || C.color, ramp: C.ramp, life: ms / 1000 + 0.35, under: 1, spin: 1.2 });
  const t0 = D.t; while (D.t - t0 < ms / 1000) { const [sx, sy] = sock(h); vpSuck(sx, sy, 16, { ramp: C.ramp, n: 3 }); await wait(33); }
  const [sx, sy] = sock(h); vp(sx, sy, { n: 14, spd: 50, ramp: C.ramp, life: 0.3, grav: 0 }); h.cast = 0; }
function release(C, k = 1) { const h = C.h; if (!h) return; h.leanT = 0; h.sqT = 0; h.leanV = (h.leanV || 0) + 3.2 * k; h.sqV = (h.sqV || 0) - 1.6 * k; h.lunge = 1; }
async function dash2(C, f, o = {}) { const h = C.h; if (!h) return; h.leanT = -0.06; h.sqT = 0.06; await wait(90); h.leanT = 0.12; h.sqT = -0.04; const tx = f.x - fw(f) / 2 - 16 - h.x, ty = f.y - h.y; SFX.whoosh();
  for (let i = 1; i <= 6; i++) { ghost(h, { col: COLOR_HEX[C.color] }); h.lx = tx * ease.out(i / 6); h.ly = ty * ease.out(i / 6); await wait(16); } h.leanT = 0; h.sqT = 0; }
async function back2(C) { const h = C.h; if (!h) return; const lx = h.lx, ly = h.ly; h.leanT = -0.04; for (let i = 1; i <= 8; i++) { h.lx = lx * (1 - ease.inOut(i / 8)); h.ly = ly * (1 - ease.inOut(i / 8)); await wait(16); } h.lx = h.ly = 0; h.leanT = 0; }
// 3박: 멈춤 → 한 번에 터짐
function climax(x, y, ramp, p = 1, o = {}) {
  FX.hitstop(55 + 55 * p); FX.flash(1 + Math.round(p), '#ffffff'); FX.shake(0.25 + 0.4 * p); SFX.boom(0.4 + 0.5 * p);
  add2((c, t) => { c.globalCompositeOperation = 'lighter'; const col = RAMPS[ramp]; // 들쭉날쭉 번쩍 (1~2프레임)
    const fr = Math.floor(t * 0.42 * 60 / 3); if (fr < 4) { const L = 26 * p * [1, 0.8, 0.55, 0.3][fr], th = Math.max(2, Math.round(5 * p * [1, 0.8, 0.6, 0.4][fr])) * U;
      c.fillStyle = fr < 1 ? '#ffffff' : col[fr < 2 ? 1 : 2]; c.fillRect(Q(x - L), Q(y - th / 2), Q(L * 2), th); c.fillRect(Q(x - th / 2), Q(y - L * 0.85), th, Q(L * 1.7)); c.fillStyle = col[2]; const d = L * 0.45; for (const [sx2, sy2] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) lineQ(c, x, y, x + sx2 * d, y + sy2 * d * 0.85, th * 0.7);
      c.fillStyle = fr < 1 ? '#ffffff' : col[1]; discQ(c, x, y, (8 - fr * 2) * p); }
    const r = 6 + 44 * p * ease.out(t); c.fillStyle = col[t < 0.4 ? 2 : 3]; ringQ(c, x, y, r, U * (t < 0.5 ? 4 : 2), 0.9, t > 0.5 ? (t - 0.5) * 1.8 : 0);
    c.fillStyle = col[2]; ringQ(c, x, y, r * 0.62, U * 2, 0.9, t > 0.3 ? t : 0, 1); c.globalCompositeOperation = 'source-over'; }, 0.42);
  vp(x, y, { n: Math.round(30 * p), spd: 230 * p, ramp, life: 0.5, streak: 1.4, grav: 60 });
  vp(x, y, { n: Math.round(10 * p), spd: 120 * p, ramp: o.debris || 'stone', life: 0.9, shape: 'shard', size: 2, grav: 260, floor: o.floor || y + 20, add: false });
  vp(x, y, { n: Math.round(12 * p), spd: 40, ramp: 'smoke', life: 1.1, size: 3, grav: -18, add: false, jx: 6, jy: 4 }); }
// 5박: 여운 (바닥 자국)
function scorch(x, y, kind = 'fire', r = 16, life = 1.8) { addU((c, t) => { const a = t < 0.1 ? t / 0.1 : 1 - (t - 0.1) / 0.9; c.globalAlpha = 0.75 * a;
  if (kind === 'fire') { c.fillStyle = '#1a0c0e'; discQ(c, x, y, r, 0.3); c.globalCompositeOperation = 'lighter'; c.fillStyle = '#ff7a2a'; for (let i = 0; i < 14; i++) { if (Math.floor(D.t * 8 + i * 3) % 4) continue; const a2 = i * 2.4, rr = r * ((i * 37 % 10) / 10); px(c, x + Math.cos(a2) * rr, y + Math.sin(a2) * rr * 0.3); } }
  else if (kind === 'frost') { c.fillStyle = '#a8e6ff'; c.globalCompositeOperation = 'lighter'; ringQ(c, x, y, r, U, 0.3); for (let i = 0; i < 9; i++) { const a2 = i * 0.7; lineQ(c, x, y, x + Math.cos(a2) * r, y + Math.sin(a2) * r * 0.3); } }
  else if (kind === 'void') { c.fillStyle = '#12062a'; discQ(c, x, y, r, 0.3); c.globalCompositeOperation = 'lighter'; c.fillStyle = '#9a5af0'; for (let i = 0; i < 6; i++) { const a2 = i * 1.05 + 0.3; lineQ(c, x + Math.cos(a2) * r * 0.3, y + Math.sin(a2) * r * 0.1, x + Math.cos(a2) * r, y + Math.sin(a2) * r * 0.3); } }
  else if (kind === 'leaf') { c.fillStyle = '#2a5a28'; discQ(c, x, y, r, 0.28); c.fillStyle = '#7ad04a'; for (let i = 0; i < 8; i++) glyph(c, 'leaf', x + Math.cos(i * 0.8) * r * 0.7, y + Math.sin(i * 0.8) * r * 0.2, 0.5, i); }
  else if (kind === 'light') { c.globalCompositeOperation = 'lighter'; c.fillStyle = '#e0a020'; ringQ(c, x, y, r, U, 0.3); c.fillStyle = '#fff0a0'; ringQ(c, x, y, r * 0.6, U, 0.3, 0.4); }
  c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, life); }
// 혜성(머리 + 꼬리 리본)
function comet(x0, y0, x1, y1, o = {}) { const life = o.time || 0.4, ramp = o.ramp || 'fire', sz = o.size || 4; const hist = [];
  add2((c, t) => { const k = o.ease ? o.ease(t) : ease.in(t); const x = x0 + (x1 - x0) * k, y = y0 + (y1 - y0) * k - (o.arc || 0) * Math.sin(Math.PI * t); hist.push([x, y]); if (hist.length > 14) hist.shift();
    c.globalCompositeOperation = 'lighter'; const col = RAMPS[ramp];
    for (let i = 0; i < hist.length - 1; i++) { const a = hist[i], b = hist[i + 1], w = Math.max(U, Q(sz * (i / hist.length) * 0.9)); c.fillStyle = col[Math.min(col.length - 1, 4 - Math.floor(i / hist.length * 3))]; lineQ(c, a[0], a[1], b[0], b[1], w); }
    c.fillStyle = col[2]; discQ(c, x, y, sz * 0.75); c.fillStyle = '#ffffff'; discQ(c, x, y, sz * 0.4);
    if (Math.random() < 0.7) vp(x, y, { n: 1, spd: 20, ramp: o.trail || ramp, life: 0.4, grav: o.grav == null ? 30 : o.grav });
    c.globalCompositeOperation = 'source-over'; }, life); return wait(life * 1000); }
// 번개 (굵은 흐린 빛 + 1px 심) — 두 칸마다 새로 갈라짐
function zap(x0, y0, x1, y1, o = {}) { const life = o.life || 0.3; let seed = 1, segs = null, lastK = -1;
  add2((c, t) => { const k = Math.floor(t * life * 30); if (k !== lastK) { lastK = k; segs = []; const n = o.seg || 10; let px_ = x0, py_ = y0; for (let i = 1; i <= n; i++) { const f = i / n; const nx = x0 + (x1 - x0) * f + (i < n ? rnd(-1, 1) * (o.jit || 8) : 0), ny = y0 + (y1 - y0) * f + (i < n ? rnd(-1, 1) * (o.jit || 8) * 0.5 : 0); segs.push([px_, py_, nx, ny, 0]); if (i < n - 1 && Math.random() < (o.branch || 0.25)) { const a = Math.atan2(ny - py_, nx - px_) + rnd(-1.2, 1.2), L = rnd(6, 16); segs.push([nx, ny, nx + Math.cos(a) * L, ny + Math.sin(a) * L, 1]); } px_ = nx; py_ = ny; } }
    c.globalCompositeOperation = 'lighter'; const a = t < 0.2 ? 1 : 1 - (t - 0.2) / 0.8; const col = RAMPS[o.ramp || 'bolt'];
    for (const s of segs) { c.fillStyle = col[3]; c.globalAlpha = 0.5 * a; lineQ(c, s[0], s[1], s[2], s[3], s[4] ? U * 2 : U * 4); c.globalAlpha = a; c.fillStyle = s[4] ? col[2] : '#ffffff'; lineQ(c, s[0], s[1], s[2], s[3], U * (s[4] ? 1 : 2)); }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, life); }
// 초승달 베기 (앞날은 희고 굵게, 꼬리는 가늘게)
function crescent(x, y, o = {}) { const r = o.r || 22, a0 = o.a0 == null ? -2.3 : o.a0, a1 = o.a1 == null ? 0.9 : o.a1, life = o.life || 0.24, th = o.th || 5, ramp = o.ramp || 'steel', sq = o.sq || 0.8;
  add2((c, t) => { const head = Math.min(1, t / 0.45), tail = Math.max(0, (t - 0.25) / 0.75); c.globalCompositeOperation = 'lighter'; const col = RAMPS[ramp]; const n = Math.ceil(Math.abs(a1 - a0) * r * RES);
    for (let i = 0; i <= n; i++) { const f = i / n; if (f > head || f < tail) continue; const a = a0 + (a1 - a0) * f, rel = (f - tail) / Math.max(0.01, head - tail); const w = th * Math.sin(Math.PI * Math.min(1, rel)) * (0.3 + 0.7 * rel);
      for (let k = 0; k < w * RES; k++) { const rr = r - k * U; c.fillStyle = k < 2 ? '#ffffff' : col[Math.min(col.length - 1, 1 + Math.floor(k / (w * RES) * 3))]; px(c, x + Math.cos(a) * rr, y + Math.sin(a) * rr * sq); } }
    c.globalCompositeOperation = 'source-over'; }, life); }
// 빛 기둥 (열림 → 유지 → 닫힘, 바닥 물보라)
function beam(x, y1, o = {}) { const life = o.life || 0.8, w0 = o.w || 16, ramp = o.ramp || 'light', y0 = o.y0 == null ? -10 : o.y0;
  add2((c, t) => { const open = t < 0.12 ? ease.out(t / 0.12) : t > 0.7 ? 1 - ease.in((t - 0.7) / 0.3) : 1; const w = w0 * open * (1 + 0.08 * Math.sin(hold2(t * life, 20) * 40)); const col = RAMPS[ramp]; c.globalCompositeOperation = 'lighter';
    const st = Math.floor(t * life * 20); for (let yy = Q(y0); yy < y1; yy += U * 2) { const n = Math.sin(yy * 0.37 + st * 1.7) * 0.5 + Math.sin(yy * 0.11 - st) * 0.5; const ww = w * (1 + 0.14 * n); if (ww < U) continue;
      c.fillStyle = col[4]; if (((yy * RES) >> 1) % 2) c.fillRect(Q(x - ww / 2 - 3), yy, U, U * 2); else c.fillRect(Q(x + ww / 2 + 2), yy, U, U * 2);
      c.fillStyle = col[3]; c.fillRect(Q(x - ww / 2 - 1.5), yy, Q(ww + 3), U * 2); c.fillStyle = col[2]; c.fillRect(Q(x - ww / 2), yy, Q(ww), U * 2); c.fillStyle = col[1]; c.fillRect(Q(x - ww * 0.3), yy, Math.max(U, Q(ww * 0.6)), U * 2); c.fillStyle = '#ffffff'; c.fillRect(Q(x - ww * 0.1), yy, Math.max(U, Q(ww * 0.2)), U * 2); }
    for (let i = 0; i < 6; i++) { const yy = y0 + ((hold2(t * life, 20) * 260 + i * 37) % (y1 - y0)); c.fillStyle = col[1]; c.fillRect(Q(x - w / 2 + (i * 5) % w), Q(yy), U, Q(6)); }
    c.fillStyle = col[2]; ringQ(c, x, y1, w * 0.9 + t * 14, U * 2, 0.28); c.fillStyle = col[1]; discQ(c, x, y1, w * 0.55 * open, 0.3); c.globalCompositeOperation = 'source-over'; }, life); }
// 실루엣 (불새·용 머리·거인 손…): 점 목록을 크기·위치에 맞춰 그리고 색은 위아래로 단계
function silhouette(pts0, x, y, s, o = {}) { const life = o.life || 0.8, ramp = o.ramp || 'fire'; add2((c, t) => { const pts = o.frames ? o.frames[Math.floor(t * life * 10) % o.frames.length] : pts0; const k = o.move ? o.move(t) : [0, 0, 1]; const ss = s * k[2]; const P = pts.map(p => [x + k[0] + p[0] * ss * (o.flip ? -1 : 1), y + k[1] + p[1] * ss]);
    c.globalAlpha = t > 0.75 ? (1 - t) / 0.25 : 1; const col = o.pal || RAMPS[ramp]; const S_ = f => P.map(p => [x + k[0] + (p[0] - x - k[0]) * f, y + k[1] + (p[1] - y - k[1]) * f + (1 - f) * (o.solid ? 2 : 0)]);
    if (o.solid) { c.fillStyle = '#0e0a12'; polyQ(c, P.map(p => [p[0] + U * 2, p[1] + U * 2])); c.fillStyle = col[2]; polyQ(c, P); c.fillStyle = col[3]; polyQ(c, S_(0.9)); c.fillStyle = col[4]; polyQ(c, S_(0.55)); }
    else { c.globalCompositeOperation = 'lighter'; c.fillStyle = col[4]; polyQ(c, P.map(p => [p[0], p[1] + U * 2])); c.fillStyle = col[3]; polyQ(c, P); c.fillStyle = col[2]; polyQ(c, S_(0.7)); c.fillStyle = col[1]; polyQ(c, S_(0.38)); }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; if (o.each) o.each(P, t); }, life); }
const PHOENIX = [[14, -3], [10, -6], [6, -5], [5, -6], [7, -14], [3, -11], [0, -18], [-3, -12], [-8, -17], [-5, -6], [-8, -2], [-16, -4], [-26, -1], [-18, 2], [-27, 6], [-17, 6], [-23, 11], [-11, 6], [-4, 5], [4, 4], [9, -1], [14, -2]];
const PHOENIX2 = [[14, -3], [10, -6], [6, -5], [5, -3], [8, 6], [3, 4], [0, 10], [-3, 4], [-8, 8], [-5, 1], [-8, -2], [-16, -4], [-26, -1], [-18, 2], [-27, 6], [-17, 6], [-23, 11], [-11, 6], [-4, 5], [4, 4], [9, -1], [14, -2]];
const DRAGON = [[-12, -2], [-4, -6], [2, -10], [3, -6], [8, -7], [14, -3], [18, -1], [12, 1], [16, 4], [8, 4], [2, 6], [-6, 6], [-12, 3]];
const WOLFTREE = [[-3, 0], [-2, -10], [-6, -14], [-2, -13], [0, -18], [2, -13], [6, -14], [2, -10], [3, 0]];

// ================= 기술 31개 =================
const R2 = {};
// --- 루나 (별의 마녀, 빛) ---
R2.holySlash = async C => { const f = C.main, [x, y] = foeCenter(f); await antic(C, 160, { kind: 'light' }); release(C); const [sx, sy] = sock(C.h);
  vp(x, y, { n: 10, spd: 1, ramp: 'light', life: 0.3, grav: 0, shape: 'star4', size: 3, jx: 14, jy: 10 }); await comet(sx, sy, x, y, { time: 0.2, ramp: 'light', size: 3, arc: 8 });
  glyphBurst(x, y, 'star', 'light', 1.4); C.impact(1); crescent(x, y, { r: 18 * C.s, ramp: 'light', a0: -2.4, a1: 0.7 }); vp(x, y, { n: 14, spd: 70, ramp: 'light', shape: 'star4', size: 2, grav: -10, life: 0.8 }); await wait(260); };
R2.pillar = async C => { const f = C.main, [x] = foeCenter(f); sigil(f.x, groundOf(f), { r: 22 * C.s, kind: 'light', ramp: 'light', life: 1.3, under: 1 }); await antic(C, 360, { kind: 'light' }); release(C, 1.3);
  add2((c, t) => { c.globalCompositeOperation = 'lighter'; c.fillStyle = '#fff0a0'; const yy = -10 + 40 * ease.out(Math.min(1, t * 2)); c.fillStyle = '#e8faff'; glyph(c, 'crescent', x, yy, 3.4); c.fillStyle = '#ffffff'; glyph(c, 'crescent', x - 1, yy - 1, 2.6); c.globalCompositeOperation = 'source-over'; }, 0.6); SFX.holy(); await wait(300);
  beam(x, groundOf(f), { w: 28 * C.s, life: 0.85, ramp: 'water' }); climax(x, f.y - fh(f) * 0.4, 'light', 0.9 * C.s, { debris: 'light' }); FX.invert(1); C.impact(1, { power: 0.9, dir: -Math.PI / 2 }); scorch(f.x, groundOf(f), 'light', 18);
  for (let i = 0; i < 5; i++) { vp(x, groundOf(f), { n: 6, spd: 70, dir: -Math.PI / 2, spread: 0.5, ramp: 'light', shape: 'star4', size: 2, grav: -40, life: 0.9, jx: 8 }); await wait(70); } await wait(150); };
R2.archangel = async C => { FX.dim(0.7, 0.3); SFX.holy(); await antic(C, 300, { kind: 'light', r: 22 }); release(C, 1.5);
  add2((c, t) => { c.globalCompositeOperation = 'lighter'; const cx = 120, cy = 50, rot = hold2(t, 20) * 3; for (let arm = 0; arm < 4; arm++) for (let i = 0; i < 240; i++) { const f2 = i / 240, a = rot + arm * 1.571 + f2 * 4.2, r = f2 * 70 * Math.min(1, t * 2.5); const shrink = t > 0.45 ? Math.max(0, 1 - (t - 0.45) / 0.2) : 1; const rr2 = r * shrink; c.fillStyle = ['#7b2cbf', '#9a5af0', '#e0aaff', '#fff0a0'][Math.floor(f2 * 4)]; px(c, cx + Math.cos(a) * rr2 - U, cy + Math.sin(a) * rr2 * 0.45 - U, U * (4 - Math.floor(f2 * 2)), U * 3); } c.fillStyle = '#ffffff'; discQ(c, cx, cy, (5 + 4 * Math.sin(hold2(t, 15) * 20)) * Math.min(1, t * 3) * (t > 0.6 ? Math.max(0, 1 - (t - 0.6) * 4) : 1), 0.6); c.globalCompositeOperation = 'source-over'; }, 1.6);
  await wait(450); for (const f of C.tgts) { const [x, y] = foeCenter(f); comet(120, 50, x, y, { time: 0.26, ramp: 'shadow', size: 6, trail: 'light' }).then(() => { climax(x, y, 'shadow', 1.1 * C.s); C.impactFoe(f, { power: 0.9 }); scorch(f.x, groundOf(f), 'light', 16); }); await wait(140); }
  await wait(420); for (let i = 0; i < 26; i++) vp(rnd(20, 220), -4, { n: 1, dir: Math.PI / 2, spread: 0.3, spd: 50, grav: 25, ramp: 'light', life: 1.4, shape: 'star4', size: 2 }); await wait(300); };
function glyphBurst(x, y, k, ramp, s) { add2((c, t) => { c.globalCompositeOperation = 'lighter'; c.globalAlpha = 1 - t; c.fillStyle = RAMPS[ramp][t < 0.3 ? 0 : 2]; glyph(c, k, x, y, s * (1 + t * 1.5), t * 1.5); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, 0.35); }
// --- 리라 (음유시인, 빛·회복) ---
function notes(x0, y0, x1, y1, n, ramp, spread = 10) { for (let i = 0; i < n; i++) { const d = i * 0.06, ph = rnd(0, 6); add2((c, t) => { const k = Math.max(0, Math.min(1, (t - d / 0.9) / 0.8)); if (k <= 0) return; const x = x0 + (x1 - x0) * ease.inOut(k) + Math.sin(hold2(t, 12) * 12 + ph) * spread * (1 - k), y = y0 + (y1 - y0) * ease.inOut(k) - Math.sin(Math.PI * k) * 18; c.globalCompositeOperation = 'lighter'; c.fillStyle = RAMPS[ramp][k < 0.8 ? 1 + (i % 2) : 3]; glyph(c, 'note', x, y, 0.75); c.globalCompositeOperation = 'source-over'; }, 0.9); } }
function staffLines(x, y, w, ramp, life = 0.9) { add2((c, t) => { c.globalCompositeOperation = 'lighter'; const g = ease.out(Math.min(1, t * 3)), out = t > 0.75 ? (1 - t) / 0.25 : 1; c.globalAlpha = out; c.fillStyle = RAMPS[ramp][2]; for (let k = 0; k < 5; k++) for (let i = 0; i < w * g * RES; i++) { const xx = x - w / 2 + i * U; px(c, xx, y + k * 2.5 + Math.sin(xx * 0.15 + hold2(t, 15) * 10) * 2); } c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, life); }
R2.healLight = async C => { const f = C.main, [x, y] = foeCenter(f); await antic(C, 200, { kind: 'light' }); release(C, 0.8); SFX.heal(); const [sx, sy] = sock(C.h);
  staffLines(sx + 30, sy - 4, 60, 'light', 0.6); notes(sx, sy, x, y, 4, 'light', 6); await wait(560); C.impact(1, { power: 0.5 }); glyphBurst(x, y, 'star', 'light', 1);
  const [px_, py_] = partyCenter(); notes(x, y - 10, px_, py_ - 20, 5, 'heal', 14); await wait(500); for (let i = 0; i < 8; i++) vp(px_ + rnd(-30, 30), py_ + 10, { n: 1, dir: -Math.PI / 2, spread: 0.2, spd: 30, grav: -10, ramp: 'heal', life: 0.9, shape: 'star4', size: 2 }); await wait(200); };
R2.sanctuary = async C => { await antic(C, 260, { kind: 'light' }); release(C); SFX.shield(); const [cx, cy] = partyCenter();
  add2((c, t) => { c.globalCompositeOperation = 'lighter'; const g = ease.outBack(Math.min(1, t * 2)), out = t > 0.8 ? (1 - t) / 0.2 : 1; c.globalAlpha = out; for (let k = 0; k < 4; k++) { c.fillStyle = RAMPS.light[1 + k % 3]; const r = (40 + k * 4) * g; for (let i = 0; i < r * 3.2 * RES; i++) { const a = Math.PI + i / (r * 3.2 * RES) * Math.PI; px(c, cx + Math.cos(a) * r, cy + 18 + Math.sin(a) * r * 0.9 + Math.sin(a * 6 + hold2(t, 15) * 9 + k) * 1.2); } } c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, 1.3);
  notes(cx - 30, cy + 10, cx, cy - 30, 6, 'light', 16); await wait(380); const f = C.main, [x, y] = foeCenter(f); zap(cx + 20, cy - 10, x, y, { ramp: 'light', life: 0.22, jit: 4, branch: 0 }); C.impact(1, { power: 0.5 }); await wait(520); };
R2.miracle = async C => { FX.dim(0.55, 0.3); await antic(C, 320, { kind: 'light', r: 22 }); release(C, 1.4); SFX.holy(); const [cx, cy] = partyCenter();
  for (let k = 0; k < 3; k++) add2((c, t) => { c.globalCompositeOperation = 'lighter'; c.fillStyle = RAMPS.light[1 + k]; ringQ(c, cx, cy - 46 - k * 3, 14 + k * 6, U * 2, 0.3, 0, t * (k % 2 ? -3 : 3)); c.globalCompositeOperation = 'source-over'; }, 1.6);
  for (const hh of D.heroes) beam(hh.x, hh.y + 1, { w: 12, life: 1.1, ramp: 'heal', y0: -10 });
  await wait(300); for (let i = 0; i < 18; i++) { vp(rnd(10, 230), -6, { n: 1, dir: Math.PI / 2, spread: 0.2, spd: 60, grav: 20, ramp: 'light', life: 1.4, shape: 'note', size: 2 }); }
  for (const f of C.tgts) { const [x, y] = foeCenter(f); beam(x, groundOf(f), { w: 20, life: 0.6, ramp: 'light' }); climax(x, y, 'light', 0.6); C.impactFoe(f, { power: 0.6 }); await wait(110); } notes(cx, cy - 50, cx, cy, 8, 'heal', 26); await wait(700); };
// --- 벨라 (화염 소환사) ---
R2.fireball = async C => { await antic(C, 240, { kind: 'fire' }); release(C); const [sx, sy] = sock(C.h); const T = C.tgts.length ? C.tgts : [C.main]; SFX.fire();
  glyphBurst(sx, sy, 'star', 'fire', 0.8); const ps = T.map((f, i) => { const [x, y] = foeCenter(f); return wait(i * 70).then(() => comet(sx, sy, x, y, { time: 0.26, ramp: 'fire', size: 4, arc: 14 + i * 6, trail: 'ember' })).then(() => { climax(x, y, 'fire', 0.55); C.impactFoe(f, { power: 0.5 }); scorch(f.x, groundOf(f), 'fire', 11); }); });
  await Promise.all(ps); await wait(220); };
R2.meteor = async C => { FX.dim(0.5, 0.3); FX.tint('#ff3a10', 0.25); await antic(C, 240, { kind: 'fire', r: 20 }); release(C, 1.3); const T = C.tgts.length ? C.tgts : [C.main];
  sigil(170, 24, { r: 38, kind: 'fire', ramp: 'fire', life: 1.2, sq: 0.35, spin: 1.5 }); for (let i = 0; i < 4; i++) glyphBurst(140 + i * 20, 20, 'bat', 'blood', 1.6); await wait(200);
  for (const f of T) { const [x, y] = foeCenter(f); sigil(f.x, groundOf(f), { r: 14, kind: 'fire', ramp: 'fire', life: 0.6, under: 1 }); }
  await wait(60); const ps = T.map((f, i) => { const [x, y] = foeCenter(f); return wait(i * 110).then(() => comet(x + 70, -30, x, y, { time: 0.4, ramp: 'blood', size: 10, trail: 'ember' })).then(() => { climax(x, y, 'fire', 1.4 * C.s, { floor: groundOf(f), debris: 'ember' }); vp(x, y, { n: 18, spd: 160, ramp: 'light', size: 2, grav: 300, floor: groundOf(f), life: 0.8 }); C.impactFoe(f, { power: 0.85 }); scorch(f.x, groundOf(f), 'fire', 22); }); }); await Promise.all(ps); await wait(320); };
R2.phoenix = async C => { FX.dim(0.65, 0.3); FX.tint('#ff6a10', 0.4); await antic(C, 340, { kind: 'fire', r: 22 }); release(C, 1.6); SFX.fire();
  silhouette(PHOENIX, -40, 120, 2.6, { life: 1.1, ramp: 'fire', frames: [PHOENIX, PHOENIX, PHOENIX2, PHOENIX2], move: t => [ease.inOut(t) * 330, -Math.sin(t * Math.PI) * 24, 1], each: (P, t) => { if (Math.random() < 0.9) vp(P[14][0], P[14][1], { n: 5, spd: 50, ramp: 'ember', life: 0.7, grav: -20, size: 3 }); vp(P[6][0], P[6][1], { n: 2, spd: 30, ramp: 'fire', life: 0.5, grav: -10 }); } });
  const T = C.tgts.length ? C.tgts : [C.main]; await wait(360); for (const f of T) { const [x, y] = foeCenter(f); climax(x, y, 'fire', 0.8 * C.s); C.impactFoe(f, { power: 0.9 }); scorch(f.x, groundOf(f), 'fire', 16); await wait(110); }
  await wait(380); vp(120, 100, { n: 40, spd: 120, ramp: 'ember', life: 1, grav: 30, size: 2 }); await wait(200); };
// --- 드락 (용기사, 불·창) ---
function spearThrust(x, y, ramp, len = 34) { add2((c, t) => { c.globalCompositeOperation = 'lighter'; const k = t < 0.3 ? ease.out(t / 0.3) : 1, out = 1 - Math.max(0, (t - 0.3) / 0.7); c.globalAlpha = out; const x0 = x - len, x1 = x0 + len * 1.4 * k; const col = RAMPS[ramp];
  for (let w = 3; w >= 0; w--) { c.fillStyle = w ? col[w + 1] : '#ffffff'; c.fillRect(Q(x0), Q(y - w * 0.8), Q(x1 - x0), Math.max(U, Q(w * 1.6 + U))); } polyQ(c, [[x1, y - 3], [x1 + 8, y], [x1, y + 3]]); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, 0.3); }
R2.axeSpin = async C => { const f = C.main; await dash2(C, f); const [x, y] = foeCenter(f); for (let i = 0; i < 3; i++) { crescent(x - 2, y, { r: 16 + i * 3, a0: -3 + i * 2.1, a1: -0.3 + i * 2.1, ramp: 'fire', th: 4, life: 0.2 }); SFX.whoosh(); if (i === 1) { C.impact(1); } await wait(70); }
  spearThrust(x, y, 'fire'); climax(x, y, 'fire', 0.5); C.rest(); scorch(f.x, groundOf(f), 'fire', 10); await wait(160); await back2(C); };
R2.rageStrike = async C => { const f = C.main, h = C.h, [x, y] = foeCenter(f); FX.tint('#ff2a2a', 0.3); await antic(C, 240, { kind: 'fire' }); release(C, 1.4);
  if (h) { const lx0 = h.lx; for (let i = 1; i <= 8; i++) { ghost(h, { col: '#ff6a2a' }); h.lx = (f.x - 24 - h.x) * ease.out(i / 8); h.ly = -40 * Math.sin(i / 8 * Math.PI * 0.9); await wait(18); } }
  silhouette(DRAGON, x - 34, y - 6, 2.4, { life: 0.5, ramp: 'fire', move: t => [ease.out(t) * 30, 0, 1] }); await wait(90);
  beam(x, groundOf(f), { w: 14, life: 0.5, ramp: 'fire', y0: y - 50 }); climax(x, y, 'fire', 1 * C.s, { floor: groundOf(f) }); C.impact(1, { power: 1, dir: Math.PI / 2 }); scorch(f.x, groundOf(f), 'fire', 20); await wait(240); if (h) { h.ly = 0; await back2(C); } };
R2.bloodFrenzy = async C => { FX.dim(0.6, 0.2); FX.tint('#ff1a2a', 0.5); const f0 = C.main; await dash2(C, f0); for (let i = 0; i < C.hits.length; i++) { const f = foeD(C.hits[i].foe) || C.main, [x, y] = foeCenter(f);
  if (i % 2) spearThrust(x, y + rnd(-6, 6), 'fire', 28); else crescent(x, y, { r: 18, a0: -3 + i, a1: i, ramp: 'blood', th: 4, life: 0.18 }); SFX.whoosh(); C.impact(1, { power: 0.4 }); if (C.h) ghost(C.h, { col: '#ff3a2a' }); await wait(90); }
  const [x, y] = foeCenter(f0); silhouette(DRAGON, x - 20, y, 2.4, { life: 0.6, ramp: 'fire' }); climax(x, y, 'fire', 0.9 * C.s); await wait(260); await back2(C); };
// --- 세릴 (서리 궁수) ---
function arrowQ(c, x, y, a, col, L = 10) { const dx = Math.cos(a), dy = Math.sin(a); c.fillStyle = col; lineQ(c, x - dx * L, y - dy * L, x, y, U * 2); polyQ(c, [[x + dx * 4, y + dy * 4], [x - dy * 2, y + dx * 2], [x + dy * 2, y - dx * 2]]); }
function iceArrow(x0, y0, x1, y1, o = {}) { const life = o.time || 0.22, a = Math.atan2(y1 - y0, x1 - x0); add2((c, t) => { const k = ease.in(t), x = x0 + (x1 - x0) * k, y = y0 + (y1 - y0) * k; c.globalCompositeOperation = 'lighter'; c.fillStyle = '#5ab8ff'; lineQ(c, x - Math.cos(a) * 26 * k, y - Math.sin(a) * 26 * k, x, y, U); arrowQ(c, x, y, a, '#e8faff'); if (Math.random() < 0.6) vp(x, y, { n: 1, spd: 10, ramp: 'water', shape: 'flake', size: 2, life: 0.5, grav: 10 }); c.globalCompositeOperation = 'source-over'; }, life); return wait(life * 1000); }
function iceSpikes(x, y, n = 5, s = 1, life = 1.2) { const sp = []; for (let i = 0; i < n; i++) sp.push([rnd(-12, 12) * s, rnd(10, 22) * s, rnd(-0.35, 0.35), i * 0.04]); add2((c, t) => { c.globalCompositeOperation = 'lighter'; for (const [dx, h, lean, d] of sp) { const g = ease.outBack(Math.max(0, Math.min(1, (t - d) * 5))), out = t > 0.75 ? 1 - (t - 0.75) / 0.25 : 1; if (g <= 0) continue; const hh = h * g * out, bx = x + dx; const tip = [bx + Math.sin(lean) * hh, y - hh];
  c.fillStyle = '#2a6fd8'; polyQ(c, [[bx - 3 * s, y], tip, [bx + 3 * s, y]]); c.fillStyle = '#a8e6ff'; polyQ(c, [[bx - 1.5 * s, y], tip, [bx + 0.5 * s, y]]); c.fillStyle = '#ffffff'; lineQ(c, bx - 0.8 * s, y - 1, tip[0], tip[1]); } c.globalCompositeOperation = 'source-over'; }, life); }
R2.iceSpear = async C => { const f = C.main, [x, y] = foeCenter(f); await antic(C, 220, { kind: 'water' }); release(C); SFX.ice(); const [sx, sy] = sock(C.h); await iceArrow(sx, sy, x, y);
  C.impact(1); climax(x, y, 'water', 0.5, { debris: 'water' }); vp(x, y, { n: 10, spd: 120, ramp: 'water', shape: 'shard', size: 2, grav: 200, floor: groundOf(f), add: false }); scorch(f.x, groundOf(f), 'frost', 12); await wait(260); };
R2.blizzard = async C => { FX.dim(0.5, 0.3); FX.tint('#8ad0ff', 0.3); await antic(C, 280, { kind: 'water' }); release(C, 1.2); SFX.ice(); const [sx, sy] = sock(C.h);
  for (let i = 0; i < 3; i++) iceArrow(sx, sy, sx + 20 + i * 10, -20, { time: 0.18 }); await wait(260); for (let i = 0; i < 30; i++) vp(rnd(110, 240), -4, { n: 1, dir: Math.PI / 2 + 0.5, spread: 0.2, spd: 90, grav: 20, ramp: 'water', life: 1.1, shape: 'flake', size: 2 });
  const T = C.tgts.length ? C.tgts : [C.main]; for (let w = 0; w < 3; w++) { for (const f of T) { const [x, y] = foeCenter(f); iceArrow(x - 16, y - 70, x + rnd(-6, 6), y + rnd(-4, 8), { time: 0.16 }); } await wait(140); }
  for (const f of T) { const [x, y] = foeCenter(f); climax(x, y, 'water', 0.6); C.impactFoe(f, { power: 0.6 }); scorch(f.x, groundOf(f), 'frost', 14); } await wait(380); };
R2.eternalWinter = async C => { FX.dim(0.7, 0.3); FX.tint('#c8f0ff', 0.5); await antic(C, 320, { kind: 'water', r: 22 }); release(C, 1.5); SFX.ice(); const T = C.tgts.length ? C.tgts : [C.main];
  for (let i = 0; i < 46; i++) vp(rnd(-10, 250), rnd(-30, 60), { n: 1, dir: Math.PI / 2 + 0.35, spread: 0.3, spd: 45, grav: 12, drag: 0.5, ramp: 'water', life: 1.6, shape: 'flake', size: rnd(2, 4), delay: 0.5 });
  for (const f of T) scorch(f.x, groundOf(f), 'frost', 22, 2.4); await wait(400); for (const f of T) { const [x] = foeCenter(f); iceSpikes(f.x, groundOf(f), 7, 1.3 * C.s, 1.4); await wait(110); }
  await wait(200); for (const f of T) { const [x, y] = foeCenter(f); climax(x, y, 'water', 0.9 * C.s, { debris: 'water' }); C.impactFoe(f, { power: 0.9 }); vp(x, y, { n: 16, spd: 140, ramp: 'water', shape: 'shard', size: 3, grav: 240, floor: groundOf(f), add: false }); } await wait(600); };
// --- 제로 (번개 검사) ---
R2.chainLightning = async C => { const T = C.tgts.length ? C.tgts : [C.main]; await antic(C, 180, { kind: 'bolt' }); release(C); SFX.zap(); let [x0, y0] = sock(C.h);
  if (C.h) crescent(x0 + 8, y0, { r: 14, ramp: 'bolt', a0: -2, a1: 1, th: 3 }); for (const f of T) { const [x, y] = foeCenter(f); zap(x0, y0, x, y, { life: 0.28 }); vp(x, y, { n: 10, spd: 120, ramp: 'bolt', streak: 1.5, life: 0.3, grav: 0 }); C.impactFoe(f, { power: 0.45 }); FX.flash(1, '#c8e0ff'); [x0, y0] = [x, y]; await wait(110); } await wait(200); };
R2.thunder = async C => { FX.dim(0.75, 0.25); const f = C.main, [x, y] = foeCenter(f); await antic(C, 300, { kind: 'bolt' }); release(C, 1.3); sigil(f.x, groundOf(f), { r: 16, kind: 'bolt', ramp: 'bolt', life: 0.7, under: 1 });
  add2((c, t) => { c.globalAlpha = 0.6 * (1 - t); c.fillStyle = '#0a0a18'; c.fillRect(0, 0, LW, 196); c.globalAlpha = 1; }, 0.4); await wait(260); zap(x + rnd(-10, 10), -10, x, groundOf(f), { life: 0.4, jit: 10, seg: 14, branch: 0.4 }); zap(x, -10, x, groundOf(f), { life: 0.3, jit: 6, seg: 12 });
  beam(x, groundOf(f), { w: 6, life: 0.3, ramp: 'bolt' }); climax(x, y, 'bolt', 1 * C.s, { floor: groundOf(f) }); FX.invert(1); C.impact(1, { power: 1, dir: Math.PI / 2 }); scorch(f.x, groundOf(f), 'fire', 14); await wait(380); };
R2.thunderGod = async C => { FX.dim(0.85, 0.25); FX.tint('#4a7aff', 0.4); await antic(C, 280, { kind: 'bolt', r: 22 }); release(C, 1.5); SFX.zap();
  const h = C.h; if (h) { const [sx, sy] = sock(h); for (let k = 0; k < 4; k++) zap(sx, sy, sx + rnd(-30, 30), -10, { life: 0.4, jit: 6 }); } await wait(260);
  for (let i = 0; i < C.hits.length; i++) { const f = foeD(C.hits[i].foe) || C.main, [x, y] = foeCenter(f); zap(x + rnd(-14, 14), -10, x + rnd(-4, 4), groundOf(f), { life: 0.24, jit: 9, seg: 12, branch: 0.35 }); vp(x, groundOf(f), { n: 8, spd: 110, ramp: 'bolt', streak: 1.4, life: 0.3, dir: -Math.PI / 2, spread: 2 }); C.impact(1, { power: 0.5 }); FX.flash(1, '#c8e0ff'); if (i === C.hits.length - 1) climax(x, y, 'bolt', 1); await wait(85); } await wait(320); };
// --- 핀/게일 (바람) ---
R2.tripleShot = async C => { await antic(C, 150, { kind: 'wind' }); release(C, 0.7); const [sx, sy] = sock(C.h); for (let i = 0; i < C.hits.length; i++) { const f = foeD(C.hits[i].foe) || C.main, [x, y] = foeCenter(f); SFX.arrow();
  crescent(sx + 14 + i * 6, sy, { r: 10, ramp: 'wind', a0: -1.2, a1: 1.2, th: 3, life: 0.18 }); comet(sx, sy, x, y + (i - 1) * 4, { time: 0.18, ramp: 'wind', size: 2, trail: 'wind', grav: 0 }).then(() => { C.impact(1, { power: 0.35 }); vp(x, y, { n: 6, spd: 80, ramp: 'wind', shape: 'leaf', size: 2, life: 0.6, grav: 40 }); }); await wait(110); } await wait(260); };
R2.arrowRain = async C => { await antic(C, 220, { kind: 'wind' }); release(C); const [sx, sy] = sock(C.h); comet(sx, sy, sx + 18, -20, { time: 0.22, ramp: 'wind', size: 2, grav: 0 }); await wait(300); const T = C.tgts.length ? C.tgts : [C.main];
  for (let w = 0; w < 4; w++) { for (const f of T) { const [x, y] = foeCenter(f); const x0 = x - 30 + rnd(-6, 6); add2((c, t) => { c.globalCompositeOperation = 'lighter'; const k = ease.in(t), xx = x0 + (x + rnd(-1, 1) - x0) * k, yy = -10 + (y + 6 - (-10)) * k; arrowQ(c, xx, yy, Math.atan2(y + 16, x - x0), '#c0f08a', 8); c.globalCompositeOperation = 'source-over'; }, 0.2); } SFX.arrow(); await wait(90); }
  await wait(120); for (const f of T) { const [x, y] = foeCenter(f); C.impactFoe(f, { power: 0.5 }); vp(x, y, { n: 10, spd: 90, ramp: 'wind', shape: 'leaf', size: 2, life: 0.8 }); } await wait(260); };
R2.galeArrow = async C => { FX.dim(0.65, 0.3); const f = C.main, [x, y] = foeCenter(f); await antic(C, 420, { kind: 'wind', r: 22 }); release(C, 1.6); const [sx, sy] = sock(C.h);
  add2((c, t) => { c.globalCompositeOperation = 'lighter'; for (let k = 0; k < 3; k++) { c.fillStyle = RAMPS.wind[1 + k]; for (let i = 0; i < 60; i++) { const a = i * 0.25 + hold2(t, 20) * 18 + k * 2, r = 6 + i * 0.25; const xx = sx + (x - sx) * Math.min(1, t * 2) * (i / 60) + Math.cos(a) * r * 0.3, yy = sy + (y - sy) * (i / 60) * Math.min(1, t * 2) + Math.sin(a) * r * 0.5; px(c, xx, yy); } } c.globalCompositeOperation = 'source-over'; }, 0.7);
  await comet(sx, sy, x, y, { time: 0.16, ramp: 'wind', size: 5, grav: 0 }); climax(x, y, 'wind', 1 * C.s); C.impact(1, { power: 1 }); for (let i = 0; i < 14; i++) vp(x, y, { n: 1, dir: rnd(-0.4, 0.4), spd: 260, ramp: 'wind', shape: 'leaf', size: 3, life: 0.7, grav: 0 }); await wait(420); };
// --- 모라 (약초 마법사, 덩굴·회복) ---
function vineGrow(x, y, h, s = 1, life = 1.1, ramp = 'wind') { const ph = rnd(0, 6); add2((c, t) => { const g = ease.out(Math.min(1, t * 2.2)), out = t > 0.8 ? (1 - t) / 0.2 : 1; c.globalAlpha = out; const n = Math.round(h * g * RES);
  for (let i = 0; i < n; i++) { const yy = y - i * U, xx = x + Math.sin(i * U * 0.3 + ph) * 4 * s; c.fillStyle = '#1e5a28'; px(c, xx - U, yy, U * 3, U); c.fillStyle = '#7ad04a'; px(c, xx, yy); if (i % (7 * RES) === 0 && i) { c.fillStyle = '#c0f08a'; glyph(c, 'leaf', xx + (i % 2 ? 3 : -3), yy, 0.45, i % 2 ? 0.4 : 2.7); } }
  c.globalAlpha = 1; }, life); }
R2.vines = async C => { const f = C.main, [x, y] = foeCenter(f); await antic(C, 200, { kind: 'wind' }); release(C, 0.8); scorch(f.x, groundOf(f), 'leaf', 14); for (let v = 0; v < 4; v++) vineGrow(f.x + (v - 1.5) * 6, groundOf(f), fh(f) * 0.8, 1, 1.1); await wait(260);
  C.impact(1, { ramp: 'wind' }); vp(x, y, { n: 12, spd: 70, ramp: 'wind', shape: 'leaf', size: 2, life: 0.8 }); const [cx, cy] = partyCenter(); for (let i = 0; i < 6; i++) vp(cx + rnd(-30, 30), cy + 8, { n: 1, dir: -Math.PI / 2, spread: 0.3, spd: 30, grav: -10, ramp: 'heal', shape: 'leaf', size: 2, life: 0.9 }); await wait(420); };
R2.worldTree = async C => { FX.dim(0.4, 0.3); await antic(C, 260, { kind: 'wind', r: 20 }); release(C, 1.2); SFX.heal(); const [cx, cy] = partyCenter();
  add2((c, t) => { const g = ease.outBack(Math.min(1, t * 1.6)), out = t > 0.8 ? (1 - t) / 0.2 : 1; c.globalAlpha = out; const x = 20, y = 196; c.fillStyle = '#3a2a1a'; for (let i = 0; i < 70 * g; i++) px(c, x + Math.sin(i * 0.05) * 3 - 2, y - i, U * 8, U); c.fillStyle = '#5a3e24'; for (let i = 0; i < 70 * g; i++) px(c, x + Math.sin(i * 0.05) * 3, y - i, U * 3, U);
    c.globalCompositeOperation = 'lighter'; for (let k = 0; k < 120 * g; k++) { const a = k * 2.4, r = Math.sqrt(k) * 3.2; c.fillStyle = RAMPS.heal[1 + k % 4]; px(c, x + Math.cos(a) * r * 1.6, y - 74 + Math.sin(a) * r * 0.8, U * 2, U * 2); } c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, 1.6);
  await wait(420); for (let i = 0; i < 24; i++) vp(rnd(0, 130), 100 + rnd(-20, 10), { n: 1, dir: Math.PI / 2, spread: 0.6, spd: 30, grav: 20, ramp: 'heal', shape: 'leaf', size: 2, life: 1.2 });
  for (const f of C.tgts) { for (let v = 0; v < 2; v++) vineGrow(f.x + (v - 0.5) * 8, groundOf(f), fh(f) * 0.6, 0.8, 0.8); C.impactFoe(f, { power: 0.5 }); await wait(90); } await wait(500); };
R2.earthGiant = async C => { FX.dim(0.65, 0.3); await antic(C, 300, { kind: 'wind', r: 22 }); release(C, 1.5); FX.shake(0.5); SFX.stone(); const T = C.tgts.length ? C.tgts : [C.main];
  add2((c, t) => { const up = t < 0.35 ? ease.outBack(t / 0.35) : t < 0.55 ? 1 : 1 - ease.in((t - 0.55) / 0.45) * 0.15; const out = t > 0.85 ? (1 - t) / 0.15 : 1; c.globalAlpha = out; const bx = 200, by = 196 + (1 - up) * 110;
    c.fillStyle = '#0e0a12'; polyQ(c, [[bx - 16, by], [bx - 9, by - 40], [bx - 26, by - 52], [bx - 8, by - 48], [bx, by - 62], [bx + 8, by - 48], [bx + 24, by - 54], [bx + 9, by - 40], [bx + 16, by]]);
    c.fillStyle = '#4a3622'; polyQ(c, [[bx - 14, by], [bx - 8, by - 40], [bx - 24, by - 51], [bx - 8, by - 46], [bx, by - 60], [bx + 7, by - 46], [bx + 22, by - 53], [bx + 8, by - 40], [bx + 14, by]]); c.fillStyle = '#6a5032'; polyQ(c, [[bx - 10, by], [bx - 5, by - 42], [bx, by - 56], [bx + 2, by - 42], [bx - 2, by]]);
    for (const [dx, dy, r, col] of [[-16, -64, 13, '#1e5a28'], [14, -66, 14, '#1e5a28'], [0, -76, 16, '#2e7a32'], [-8, -70, 10, '#3a9a3a'], [10, -74, 9, '#7ad04a']]) { c.fillStyle = col; discQ(c, bx + dx, by + dy, r, 0.85); }
    c.globalCompositeOperation = 'lighter'; c.fillStyle = Math.floor(t * 20) % 5 ? '#e8ffc0' : '#7ad04a'; discQ(c, bx - 5, by - 34, 2); discQ(c, bx + 5, by - 34, 2); c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1; }, 1.3); for (let i = 0; i < 8; i++) vp(rnd(140, 240), 194, { n: 2, spd: 90, dir: -Math.PI / 2, spread: 1, ramp: 'stone', shape: 'shard', size: 3, grav: 260, floor: 196, add: false, life: 0.9 });
  await wait(520); for (const f of T) { const [x, y] = foeCenter(f); climax(x, y, 'wind', 1 * C.s, { floor: groundOf(f) }); C.impactFoe(f, { power: 0.9 }); scorch(f.x, groundOf(f), 'leaf', 18, 2); for (let v = 0; v < 3; v++) vineGrow(f.x + (v - 1) * 8, groundOf(f), fh(f) * 0.9, 1.2, 1); await wait(100); } await wait(500); };
// --- 녹스 (공허 술사, 어둠) ---
function voidHole(x, y, r, life, o = {}) { add2((c, t) => { const g = ease.out(Math.min(1, t * 3)), out = t > 0.8 ? 1 - (t - 0.8) / 0.2 : 1, rr = r * g * out; c.fillStyle = '#05020c'; discQ(c, x, y, rr * 0.7, 0.8); c.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 70; i++) { const a = i * 0.9 + hold2(t, 20) * 8, d = rr * (0.75 + (i % 7) * 0.06); c.fillStyle = RAMPS.shadow[1 + i % 4]; px(c, x + Math.cos(a) * d, y + Math.sin(a) * d * 0.8, U * 2, U); }
  c.fillStyle = '#f0dcff'; ringQ(c, x, y, rr * 0.72, U, 0.8); c.globalCompositeOperation = 'source-over'; if (o.suck && Math.random() < 0.8) vpSuck(x, y, rr * 2.4, { ramp: 'shadow', n: 2, life: 0.4 }); }, life); }
R2.shadowStrike = async C => { const f = C.main, [x, y] = foeCenter(f); await antic(C, 200, { kind: 'shadow' }); release(C); const [sx, sy] = sock(C.h);
  voidHole(x, y - 2, 10, 0.5); await wait(150); add2((c, t) => { c.globalCompositeOperation = 'lighter'; const k = ease.out(Math.min(1, t * 3)); c.fillStyle = '#c89aff'; for (let i = 0; i < 4; i++) { const a = -0.6 + i * 0.4; lineQ(c, x, y, x + Math.cos(a) * 14 * k, y + Math.sin(a) * 14 * k - 10 * k, U * 2); } c.globalCompositeOperation = 'source-over'; }, 0.3);
  C.impact(1, { ramp: 'shadow' }); climax(x, y, 'shadow', 0.55); scorch(f.x, groundOf(f), 'void', 11); await wait(280); };
R2.thousandBlades = async C => { const f = C.main, [x, y] = foeCenter(f); FX.dim(0.55, 0.2); await antic(C, 260, { kind: 'shadow' }); release(C, 1.2); SFX.dark(); const n = 12;
  const pts = []; for (let i = 0; i < n; i++) { const a = i / n * 6.283; pts.push([x + Math.cos(a) * 34, y + Math.sin(a) * 22]); vp(pts[i][0], pts[i][1], { n: 4, spd: 20, ramp: 'shadow', life: 0.3, grav: 0 }); } await wait(240);
  for (let i = 0; i < C.hits.length; i++) { const p = pts[i % n]; add2((c, t) => { c.globalCompositeOperation = 'lighter'; const k = ease.in(Math.min(1, t * 1.3)), xx = p[0] + (x - p[0]) * k, yy = p[1] + (y - p[1]) * k, a = Math.atan2(y - p[1], x - p[0]); c.fillStyle = '#9a5af0'; glyph(c, 'shard', xx, yy, 0.9, a + Math.PI / 2); c.fillStyle = '#f0dcff'; glyph(c, 'shard', xx, yy, 0.45, a + Math.PI / 2); c.globalCompositeOperation = 'source-over'; }, 0.16); await wait(55); C.impact(1, { power: 0.3, ramp: 'shadow' }); }
  climax(x, y, 'shadow', 0.8); scorch(f.x, groundOf(f), 'void', 14); await wait(300); };
R2.darkLord = async C => { FX.dim(0.88, 0.2); const f = C.main, [x, y] = foeCenter(f); await antic(C, 360, { kind: 'shadow', r: 22 }); release(C, 1.6); SFX.dark();
  voidHole(x, y - 6, 26 * C.s, 1.2, { suck: 1 }); add2((c, t) => { if (t > 0.5) return; c.globalCompositeOperation = 'lighter'; c.fillStyle = '#ff2a6a'; const o = Math.sin(t * 20) > 0 ? 1 : 0; px(c, x - 6, y - 8, U * 4, U * 2); px(c, x + 3, y - 8, U * 4, U * 2); c.globalCompositeOperation = 'source-over'; }, 1);
  await wait(700); climax(x, y, 'shadow', 1.2 * C.s); FX.invert(2); FX.chroma(120); C.impact(1, { power: 1, crit: 1 }); scorch(f.x, groundOf(f), 'void', 22, 2.2); vp(x, y, { n: 30, spd: 200, ramp: 'shadow', streak: 1.5, life: 0.6 }); await wait(500); };
// --- 모르간 (흑요석 기사, 어둠의 불꽃) ---
R2.curseSlash = async C => { const f = C.main; await dash2(C, f); const [x, y] = foeCenter(f); crescent(x, y, { r: 20 * C.s, a0: -2.8, a1: 0.6, ramp: 'fire', th: 6 }); crescent(x, y, { r: 15 * C.s, a0: -2.6, a1: 0.4, ramp: 'shadow', th: 3, life: 0.3 }); SFX.whoosh(); await wait(60);
  C.impact(1); climax(x, y, 'fire', 0.5); const [hx_, hy_] = C.h ? heroMid(C.h) : [60, 150]; for (let i = 0; i < 6; i++) vp(x, y, { n: 1, spd: 1, ramp: 'blood', life: 0.5, size: 2, grav: 0 }); VP.slice(-6).forEach(p => p.to = [hx_, hy_]); await wait(200); await back2(C); };
R2.soulDrain = async C => { const f = C.main, [x, y] = foeCenter(f); await antic(C, 240, { kind: 'shadow' }); release(C); SFX.dark(); sigil(f.x, groundOf(f), { r: 18, kind: 'shadow', ramp: 'shadow', life: 1.2, under: 1 });
  await wait(200); C.impact(1, { power: 0.6, ramp: 'shadow' }); const [hx_, hy_] = C.h ? heroMid(C.h) : [60, 150];
  for (let i = 0; i < 6; i++) { const ox = rnd(-8, 8), oy = rnd(-10, 6); add2((c, t) => { const k = ease.inOut(t), xx = x + ox + (hx_ - x - ox) * k, yy = y + oy + (hy_ - y - oy) * k - Math.sin(Math.PI * k) * 26; c.globalCompositeOperation = 'lighter'; c.fillStyle = '#c89aff'; discQ(c, xx, yy, 2.2); c.fillStyle = '#ffffff'; discQ(c, xx, yy, 1); for (let j = 1; j < 5; j++) { c.fillStyle = RAMPS.shadow[2 + j % 3]; px(c, xx - j * 1.5, yy + Math.sin(j + t * 20) * 1.2); } c.globalCompositeOperation = 'source-over'; }, 0.7); await wait(60); }
  await wait(600); if (C.h) { const h = C.h; h.sqV = (h.sqV || 0) + 2; ghost(h, { col: '#c89aff', life: 0.4 }); } await wait(200); };
R2.wraithLegion = async C => { FX.dim(0.75, 0.3); FX.tint('#6a2ad0', 0.35); await antic(C, 320, { kind: 'shadow', r: 22 }); release(C, 1.5); SFX.dark(); const spr = SPR.hero.morgan;
  for (let k = 0; k < 5; k++) { const tint = tintHi2(spr, k % 2 ? '#9a5af0' : '#ff6a2a'); add2((c, t) => { const x = -30 + 300 * ease.in(t), y = 130 + k * 14 + Math.sin(hold2(t, 12) * 10 + k) * 2; c.globalCompositeOperation = 'lighter'; c.globalAlpha = 0.4 * (1 - t * 0.4); dI(c, tint, Q(x - sw(tint) / 2), Q(y - sh(tint))); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; if (Math.random() < 0.6) vp(x - 6, y - 10, { n: 1, spd: 10, ramp: 'shadow', life: 0.5, grav: -20 }); }, 0.9 + k * 0.05); }
  await wait(520); FX.invert(1); for (const f of C.tgts) { const [x, y] = foeCenter(f); crescent(x, y, { r: 22, ramp: 'fire', th: 5 }); climax(x, y, 'shadow', 0.8); scorch(f.x, groundOf(f), 'void', 16); } C.impactAll({ power: 0.9, ramp: 'shadow' }); await wait(520); };
// --- 일제 공격 ---
R2.partyStrike = async C => { const hs = D.heroes; for (let i = 0; i < C.hits.length; i++) { const ev = C.hits[i]; const h = heroD(ev.src) || hs[i % hs.length]; const f = foeD(ev.foe) || C.main, [x, y] = foeCenter(f); if (h) { h.lunge = 1; h.leanV = (h.leanV || 0) + 2.5; }
  crescent(x, y, { r: 14, a0: -2 + i, a1: 1 + i, ramp: COLOR_RAMP[ev.color] || 'steel', th: 4 }); SFX.whoosh(); C.impact(1, { power: 0.3 }); await wait(110); } await wait(150); };
for (const k of Object.keys(R2)) R[k] = R2[k];
