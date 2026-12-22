// 검의 문장 — 화면, 입력, 연출 (BB=규칙, ART=그림, SpriteKit, FXK=이펙트·소리)
(function () {
'use strict';
const { createGame, HEROES, ENEMIES, STAGES, COLOR_KO, BEATS } = BB;
const { createFX, createAudio, RAMPS, COLOR_RAMP, rampAt, drawNum, ease, rnd } = FXK;
const LW = 240, LH = 432, CELL = 32, BX = 24, BY = 228; const RES = 2; // 화면 버퍼 2배: 새 그림은 2배 촘촘한 도트
const COLOR_HEX = { fire: '#ff6a3a', water: '#4aa8ff', wind: '#6ad04a', light: '#ffd040', shadow: '#b07aff', sword: '#c8d4e8', heart: '#ff5a8a', shield: '#8ab0e0' };
const scr = document.getElementById('game'); const sc = scr.getContext('2d');
const low = document.createElement('canvas'); low.width = LW * RES; low.height = LH * RES; const lc = low.getContext('2d');
const tmp1 = document.createElement('canvas'); tmp1.width = LW * RES; tmp1.height = LH * RES; const t1 = tmp1.getContext('2d');
const tmp2 = document.createElement('canvas'); tmp2.width = LW * RES; tmp2.height = LH * RES; const t2 = tmp2.getContext('2d');
const FX = createFX(); const AU = createAudio(); const SFX = AU.SFX;
let K = 1; // 화면 배율 (논리 1px = K 화면 px)

// ---------- 그림 캐시 ----------
function canvasOf(s, tintCol) {
  const c = document.createElement('canvas'); c.width = s.w; c.height = s.h; const x = c.getContext('2d');
  const id = x.createImageData(s.w, s.h); id.data.set(s.px); x.putImageData(id, 0, 0);
  if (tintCol) { x.globalCompositeOperation = 'source-in'; x.fillStyle = tintCol; x.fillRect(0, 0, s.w, s.h); }
  return c;
}
function glowOutline(cv, col) { // 각성: 실루엣 둘레 2px 빛 테
  const c = document.createElement('canvas'); c.width = cv.width + 4; c.height = cv.height + 4; const x = c.getContext('2d');
  const sil = canvasOf({ w: cv.width, h: cv.height, px: cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data }, col);
  x.globalAlpha = 0.45; for (const [dx, dy] of [[0, 2], [4, 2], [2, 0], [2, 4]]) x.drawImage(sil, dx, dy); x.globalAlpha = 1; for (const [dx, dy] of [[1, 2], [3, 2], [2, 1], [2, 3]]) x.drawImage(sil, dx, dy);
  x.drawImage(cv, 2, 2); return c;
}
const SPR = { hero: {}, heroW: {}, heroAw: {}, heroAw2: {}, weap: {}, foe: {}, foeW: {}, rune: {}, face: {} };
// 새 그림(제미나이 원화를 도트로 줄인 것): 캔버스에 hd=2 표시, 논리 크기는 절반
const hdOf = cv => cv.hd || 1, sw = cv => cv.width / hdOf(cv), sh = cv => cv.height / hdOf(cv), rr = v => Math.round(v * RES) / RES;
function dI(c, cv, x, y, k = 1) { c.drawImage(cv, x, y, sw(cv) * k, sh(cv) * k); }
function dFoot(c, cv, x, y, k = 1) { dI(c, cv, rr(x - sw(cv) * k / 2), rr(y - sh(cv) * k), k); }
const HIC = { hero: {}, aura: {}, cut: {}, foe: {}, bg: {} };
function loadHI(done) {
  const H = typeof HI !== 'undefined' ? HI : null; if (!H || typeof Image === 'undefined') { done(); return; }
  const jobs = []; for (const g of Object.keys(HIC)) for (const [id, url] of Object.entries(H[g] || {})) jobs.push(new Promise(ok => { const im = new Image(); im.onload = () => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').drawImage(im, 0, 0); c.hd = 2; HIC[g][id] = c; ok(); }; im.onerror = () => ok(); im.src = url; }));
  Promise.all(jobs).then(done);
}
function redHi(cv) { const c = document.createElement('canvas'); c.width = cv.width; c.height = cv.height; const x = c.getContext('2d'); x.drawImage(cv, 0, 0); x.globalCompositeOperation = 'source-atop'; x.globalAlpha = 0.55; x.fillStyle = '#ff2a2a'; x.fillRect(0, 0, c.width, c.height); c.hd = cv.hd; return c; }
const fsc = cv => cv && cv.hd ? 1 / cv.hd : SS; // 적 그림 배율 (새 그림은 기기 1칸 = 0.5)
function tintHi(cv, col) { const c = document.createElement('canvas'); c.width = cv.width; c.height = cv.height; const x = c.getContext('2d'); x.drawImage(cv, 0, 0); x.globalCompositeOperation = 'source-in'; x.fillStyle = col; x.fillRect(0, 0, c.width, c.height); c.hd = cv.hd; return c; }
function glowHi(cv, col) { const sil = tintHi(cv, col); const c = document.createElement('canvas'); c.width = cv.width + 8; c.height = cv.height + 8; const x = c.getContext('2d');
  x.globalAlpha = 0.45; for (const [dx, dy] of [[0, 4], [8, 4], [4, 0], [4, 8], [1, 1], [7, 1], [1, 7], [7, 7]]) x.drawImage(sil, dx, dy); x.globalAlpha = 1; for (const [dx, dy] of [[2, 4], [6, 4], [4, 2], [4, 6]]) x.drawImage(sil, dx, dy); x.drawImage(cv, 4, 4); c.hd = cv.hd; return c; }
function faceOf(cv) { // 얼굴 부분만 (머리 위쪽 무게중심)
  const w = cv.width, h = cv.height, d = cv.getContext('2d').getImageData(0, 0, w, h).data; let sx = 0, n = 0; const y0 = Math.round(h * 0.08), y1 = Math.round(h * 0.36);
  for (let y = y0; y < y1; y++) for (let x = 0; x < w; x++) if (d[(y * w + x) * 4 + 3] > 0) { sx += x; n++; }
  const cx = n ? sx / n : w / 2, side = Math.round(h * 0.4); const c = document.createElement('canvas'); c.width = 32; c.height = 24; const x = c.getContext('2d'); x.imageSmoothingEnabled = false;
  x.drawImage(cv, Math.round(cx - side / 2), Math.round(h * 0.04), side, Math.round(side * 0.75), 0, 0, 32, 24); c.hd = 2; return c; }
function buildArt() {
  for (const h of HEROES) {
    const s = SpriteKit.build(ART.HERO_MAP[h.id], ART.HERO_PAL[h.id]);
    if (HIC.hero[h.id]) { const hi = HIC.hero[h.id]; SPR.hero[h.id] = hi; SPR.heroW[h.id] = tintHi(hi, '#ffffff'); SPR.heroAw[h.id] = glowHi(hi, COLOR_HEX[h.color]); SPR.heroAw2[h.id] = glowHi(hi, '#ffffff'); SPR.weap[h.id] = null; SPR.face[h.id] = faceOf(hi); continue; }
    SPR.hero[h.id] = canvasOf(s); SPR.heroW[h.id] = canvasOf(s, '#ffffff'); SPR.heroAw[h.id] = glowOutline(SPR.hero[h.id], COLOR_HEX[h.color]); SPR.heroAw2[h.id] = glowOutline(SPR.hero[h.id], '#ffffff');
    const w = ART.WEAPONS[ART.HERO_WEAPON[h.id]]; SPR.weap[h.id] = { cv: canvasOf(SpriteKit.build(w.map, w.pal)), w };
  }
  for (const [k, e] of Object.entries(ART.ENEMY_ART)) { if (HIC.foe[k]) { const hi = HIC.foe[k]; SPR.foe[k] = hi; SPR.foeW[k] = tintHi(hi, '#ffffff'); SPR.foe[k + '_r'] = redHi(hi); continue; } const s = SpriteKit.build(e.map, e.pal); SPR.foe[k] = canvasOf(s); SPR.foeW[k] = canvasOf(s, '#ffffff'); SPR.foe[k + '_r'] = canvasOf(s, '#ff3a3a'); }
  for (const [k, r] of Object.entries(ART.RUNE)) SPR.rune[k] = runeTile(r, false);
  SPR.rune.stone = stoneTile();
}
function runeTile(r) {
  const c = document.createElement('canvas'); c.width = 30; c.height = 30; const x = c.getContext('2d');
  const [a, b, d] = r.base;
  // 깎은 보석 모양 판: 모서리 2px 깎고, 위 밝은 면 / 아래 어두운 면
  x.fillStyle = '#140c1c'; x.fillRect(2, 0, 26, 30); x.fillRect(0, 2, 30, 26); x.fillRect(1, 1, 28, 28);
  x.fillStyle = d; x.fillRect(2, 2, 26, 26);
  x.fillStyle = b; x.fillRect(2, 2, 26, 23);
  x.fillStyle = a; x.fillRect(3, 2, 24, 2); x.fillRect(2, 3, 2, 18);
  x.fillStyle = 'rgba(255,255,255,0.35)'; x.fillRect(4, 3, 6, 1); x.fillRect(3, 4, 1, 4);
  x.fillStyle = 'rgba(0,0,0,0.22)'; x.fillRect(6, 6, 18, 17);
  const g = SpriteKit.build(r.glyph, r.gp, { outline: '#140c1c', shade: false });
  const gc = canvasOf(g); x.drawImage(gc, 15 - Math.floor(gc.width / 2), 14 - Math.floor(gc.height / 2));
  return c;
}
function stoneTile() {
  const c = document.createElement('canvas'); c.width = 30; c.height = 30; const x = c.getContext('2d');
  x.fillStyle = '#140c1c'; x.fillRect(1, 1, 28, 28); x.fillStyle = '#4a4650'; x.fillRect(2, 2, 26, 26); x.fillStyle = '#6a6672'; x.fillRect(2, 2, 26, 22); x.fillStyle = '#8a8694'; x.fillRect(3, 2, 23, 2); x.fillRect(2, 3, 2, 14);
  x.fillStyle = '#2e2a36'; [[8, 6], [9, 7], [10, 8], [10, 9], [11, 10], [12, 10], [13, 11], [18, 14], [19, 15], [20, 15], [21, 16], [7, 18], [8, 18], [9, 19], [15, 20], [16, 21]].forEach(([u, v]) => x.fillRect(u, v, 1, 1));
  x.fillStyle = '#5ae08a'; x.globalAlpha = 0.5; x.fillRect(5, 22, 3, 2); x.fillRect(21, 5, 2, 2); x.globalAlpha = 1;
  return c;
}
// ---------- 배경 (막마다, 4x4 디더링) ----------
const BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];
function dgrad(x, x0, y0, w, h, cols) { // 세로 그라데이션을 색 계단 + 디더링으로
  for (let y = 0; y < h; y++) { const f = y / h * (cols.length - 1); const i = Math.floor(f), t = f - i; for (let xx = 0; xx < w; xx++) { x.fillStyle = (t * 16 > BAYER[y & 3][xx & 3]) ? cols[Math.min(cols.length - 1, i + 1)] : cols[i]; x.fillRect(x0 + xx, y0 + y, 1, 1); } }
}
const BG = {};
function buildBG() {
  // 어두운 숲
  let c = document.createElement('canvas'); c.width = LW; c.height = 200; let x = c.getContext('2d');
  dgrad(x, 0, 0, LW, 130, ['#142238', '#1a3248', '#24465a', '#325a62', '#44706a']);
  x.fillStyle = '#e8f0d0'; x.beginPath(); x.arc(186, 34, 11, 0, 7); x.fill(); x.fillStyle = '#c8d4b0'; x.fillRect(181, 30, 3, 2); x.fillRect(189, 37, 4, 2);
  const tree = (bx, by, s, col) => { x.fillStyle = col; for (let i = 0; i < 6; i++) { const w = (6 - i) * 5 * s; x.fillRect(Math.round(bx - w / 2), Math.round(by - i * 9 * s - 9 * s), Math.round(w), Math.round(10 * s)); } x.fillRect(Math.round(bx - 2 * s), Math.round(by - 6 * s), Math.round(4 * s), Math.round(8 * s)); };
  for (let i = 0; i < 14; i++) tree(i * 19 + 6, 132, 0.8, '#26404a');
  for (let i = 0; i < 10; i++) tree(i * 27 + 14, 146, 1.1, '#1a3036');
  x.fillStyle = '#0e1a1c'; x.fillRect(0, 140, LW, 60);
  dgrad(x, 0, 140, LW, 60, ['#24402a', '#1e3624', '#182c1e', '#12221a']);
  for (let i = 0; i < 90; i++) { x.fillStyle = i % 3 ? '#2e5232' : '#3a6a3a'; const gx = (i * 53) % LW, gy = 142 + (i * 31) % 56; x.fillRect(gx, gy, 1, 2); x.fillRect(gx + 1, gy - 1, 1, 2); }
  x.fillStyle = '#3a3428'; for (let i = 0; i < 40; i++) x.fillRect(40 + i * 4 - (i % 3), 170 + Math.sin(i / 4) * 6, 5, 2);
  for (let i = 0; i < 3; i++) tree(-6 + i * 250, 200, 1.9, '#0a1214');
  BG.forest = c;
  // 버려진 성
  c = document.createElement('canvas'); c.width = LW; c.height = 200; x = c.getContext('2d');
  dgrad(x, 0, 0, LW, 140, ['#1a1030', '#2a1640', '#3e2050', '#5a2c58', '#7a3a5a']);
  x.fillStyle = '#ffd8e8'; for (let i = 0; i < 30; i++) x.fillRect((i * 71) % LW, (i * 37) % 70, 1, 1);
  x.fillStyle = '#1e1428'; const tw = (tx, ty, w, h) => { x.fillRect(tx, ty, w, h); for (let k = 0; k < w; k += 4) x.fillRect(tx + k, ty - 3, 2, 3); };
  tw(20, 60, 22, 90); tw(60, 80, 40, 70); tw(110, 40, 26, 110); tw(150, 74, 50, 80); tw(200, 56, 24, 100);
  x.fillStyle = '#ffb84a'; [[28, 80], [116, 60], [124, 60], [206, 76], [80, 100], [170, 96], [118, 90]].forEach(([u, v]) => { x.fillRect(u, v, 3, 5); });
  x.fillStyle = '#140e1c'; x.fillRect(0, 140, LW, 60);
  for (let r = 0; r < 6; r++) for (let q = 0; q < 16; q++) { x.fillStyle = (r + q) % 2 ? '#2e2638' : '#3a3046'; x.fillRect(q * 16 - (r % 2) * 8, 142 + r * 10, 15, 9); x.fillStyle = '#4a3e58'; x.fillRect(q * 16 - (r % 2) * 8, 142 + r * 10, 15, 1); }
  x.fillStyle = '#7a1e2a'; x.fillRect(46, 100, 10, 30); x.fillRect(186, 100, 10, 30); x.fillStyle = '#d9a441'; x.fillRect(48, 106, 6, 6); x.fillRect(188, 106, 6, 6);
  BG.castle = c;
  // 화산 요새
  c = document.createElement('canvas'); c.width = LW; c.height = 200; x = c.getContext('2d');
  dgrad(x, 0, 0, LW, 140, ['#1a0a10', '#3a1018', '#6a1a18', '#a03018', '#d0581e']);
  x.fillStyle = '#2a1014'; x.beginPath(); x.moveTo(20, 140); x.lineTo(90, 50); x.lineTo(110, 50); x.lineTo(180, 140); x.fill();
  x.beginPath(); x.moveTo(140, 140); x.lineTo(200, 76); x.lineTo(214, 76); x.lineTo(260, 140); x.fill();
  x.fillStyle = '#ff7a2a'; x.fillRect(96, 50, 8, 3); for (let i = 0; i < 30; i++) { x.fillRect(98 + Math.round(Math.sin(i / 3) * 3) + Math.round(i * 0.8), 53 + i * 3, 2, 3); }
  x.fillStyle = '#1a0a0c'; x.fillRect(0, 140, LW, 60);
  dgrad(x, 0, 140, LW, 60, ['#3a1a14', '#2a1210', '#1e0c0c', '#140808']);
  x.fillStyle = '#ff6a1a'; for (let i = 0; i < 14; i++) { const lx = (i * 41) % LW, ly = 150 + (i * 23) % 44; x.fillRect(lx, ly, 6, 1); x.fillRect(lx + 5, ly + 1, 4, 1); x.fillStyle = i % 2 ? '#ffb84a' : '#ff6a1a'; }
  BG.volcano = c;
  for (const k of ['forest', 'castle', 'volcano']) if (HIC.bg[k]) BG[k] = HIC.bg[k]; // 새 그림 배경
  // 타이틀 성(밤)
  c = document.createElement('canvas'); c.width = LW; c.height = LH; x = c.getContext('2d');
  dgrad(x, 0, 0, LW, 300, ['#0a0818', '#141030', '#24184a', '#3a2258', '#5a2a5a', '#8a3a50']);
  x.fillStyle = '#ffffff'; for (let i = 0; i < 60; i++) x.fillRect((i * 97) % LW, (i * 53) % 200, 1, 1);
  x.fillStyle = '#ffe8c0'; x.beginPath(); x.arc(170, 70, 18, 0, 7); x.fill(); x.fillStyle = '#e8c898'; x.fillRect(162, 64, 4, 3); x.fillRect(174, 74, 5, 3);
  x.fillStyle = '#120c20'; const tw2 = (tx, ty, w, h) => { x.fillRect(tx, ty, w, h); for (let k = 0; k < w; k += 4) x.fillRect(tx + k, ty - 4, 2, 4); };
  tw2(30, 210, 30, 120); tw2(70, 170, 30, 160); tw2(104, 130, 32, 200); tw2(140, 180, 40, 150); tw2(186, 200, 30, 130);
  x.fillStyle = '#ffb84a'; [[80, 200], [114, 150], [124, 150], [118, 180], [150, 200], [196, 220], [40, 230]].forEach(([u, v]) => x.fillRect(u, v, 3, 6));
  x.fillStyle = '#0a0610'; x.fillRect(0, 300, LW, 132);
  BG.title = c;
}
// ---------- 상태 ----------
let scene = 'title', G = null, party = [], busy = false, sel = [], drag = null, target = -1, selInfo = null;
const D = { foes: [], heroes: [], board: null, hpShown: 0, shieldShown: 0, boardY: [], gone: {}, stoneFx: [], t: 0, banner: null, msg: null, victory: 0, hint: 0 };
let save = {}; try { save = JSON.parse(localStorage.getItem('bb-save') || '{}'); } catch (e) { save = {}; }
function persist() { try { localStorage.setItem('bb-save', JSON.stringify(save)); } catch (e) {} }

const SS = 2; // 전투 캐릭터 2배 (도트는 그대로 크게)
const HERO_POS = [[24, 170], [64, 191], [104, 175]];
const FOE_POS = { 1: [[186, 186]], 2: [[164, 178], [212, 190]], 3: [[152, 184], [196, 168], [214, 193]] };
function foePos(n, slot) { const P = FOE_POS[Math.min(3, Math.max(1, n))]; return P[Math.min(P.length - 1, slot)]; }
function heroD(id) { return D.heroes.find(h => h.id === id); }
function foeD(uid) { return D.foes.find(f => f.uid === uid); }
function setupStage() {
  D.foes = []; const alive = G.foes; const n = alive.length;
  alive.forEach((f, i) => { const [x, y] = f.boss ? [186, 190] : foePos(n, i); D.foes.push({ uid: f.uid, key: f.key, x, y, hp: f.hp, max: f.maxHp, flash: 0, sq: 0, kx: 0, dead: 0, enter: 1 + i * 0.15, rage: 0, frost: 0, guard: 0 }); });
  D.board = G.snap(); D.boardY = D.board.map(row => row.map(() => 0)); D.gone = {};
}
function startRun() {
  G = createGame({ seed: (Date.now() % 100000) + 1, party: party.slice() });
  D.heroes = party.map((id, i) => ({ id, x: HERO_POS[i][0], y: HERO_POS[i][1], lunge: 0, lx: 0, ly: 0, flash: 0, cast: 0, aw: 0, hidden: 0 }));
  D.hpShown = G.hp; D.shieldShown = G.shield; target = -1; G.events.length = 0; setupStage(); scene = 'battle';
  D.banner = { text: STAGES[0].name, sub: '같은 룬을 3칸 이상 이어 보세요', t: 0, life: 2.6 }; D.hint = 1;
}

// ---------- 대기 (세상 시간, 히트스톱 반영) ----------
let waits = [];
function wait(ms) { return new Promise(r => waits.push({ t: ms / 1000, r })); }

// ---------- 타격 적용 ----------
function applyHit(ev, o = {}) {
  const f = foeD(ev.foe); if (!f) return;
  const p = Math.min(1, (o.power == null ? 0.4 : o.power));
  f.hp = Math.max(0, f.hp - ev.dmg); f.flash = 0.09 * (ev.crit ? 1.5 : 1); f.sq = 1; f.kx = 6 + 10 * p;
  const cx = f.x, cy = f.y - fh(f) / 2;
  FX.spark(cx, cy, { n: Math.round(6 + 16 * p), spd: 90 + 160 * p, ramp: o.ramp || COLOR_RAMP[ev.color] || 'steel', dir: o.dir == null ? 0 : o.dir, spread: 1.6, life: 0.35, streak: 1.2, front: 1 });
  FX.ring(cx, cy, { r1: 12 + 16 * p, life: 0.24, ramp: o.ramp || COLOR_RAMP[ev.color] || 'steel', th: 3 }); FX.star(cx, cy, { len: 14 + 26 * p, ramp: o.ramp || COLOR_RAMP[ev.color] || 'steel', rot: Math.random() * 0.8 - 0.4, th: 2 + Math.round(2 * p) }); FX.disc(cx, cy, { r: 8 + 14 * p, ramp: o.ramp || COLOR_RAMP[ev.color] || 'steel' });
  FX.shake(0.18 + 0.4 * p); FX.hitstop(ev.crit ? 90 : 30 + 60 * p);
  FX.num(cx + rnd(-6, 6), cy - 8, ev.dmg, { col: ev.weak ? '#ffd040' : ev.resist ? '#9aa0aa' : '#ffffff', big: ev.crit || ev.dmg > 150 ? 1 : 0, crit: ev.crit });
  if (ev.crit) { SFX.crit(); FX.flash(1, '#ffffff'); FX.banner('치명타!', { life: 0.6, col: '#ffd040', y: cy - 24, small: 1 }); }
  if (ev.weak) FX.banner('약점!', { life: 0.55, col: '#ffe066', y: cy - 30, small: 1, x: cx });
  SFX.hit(p);
  if (f.hp <= 0) { f.dead = 0.001; FX.spark(cx, cy, { n: 40, spd: 160, ramp: 'smoke', grav: -30, life: 0.8, size: 2, add: false }); FX.spark(cx, cy, { n: 30, spd: 220, ramp: COLOR_RAMP[ev.color] || 'fire', life: 0.6, front: 1 }); SFX.boom(0.5); }
}
function fh(f) { const s = SPR.foe[f.key]; return s ? s.height * fsc(s) : 40; }
function fw(f) { const s = SPR.foe[f.key]; return s ? s.width * fsc(s) : 40; }
function partyCenter() { return [60, 168]; }
const hx = h => h.x + h.lx + 12, hy = h => h.y + h.ly - 38;
function applyHeal(ev) { if (!ev.amt) return; D.hpShown = Math.min(G.maxHp, D.hpShown + ev.amt); FX.num(56, 118, '+' + ev.amt, { col: '#5ae08a' }); for (const h of D.heroes) FX.rise(h.x, h.y - 16, { n: 8, ramp: 'heal', spd: 30, life: 0.9, shape: 'diamond' }); SFX.heal(); }
function applyShield(ev) { D.shieldShown = ev.amt; FX.ring(56, 150, { r1: 40, sq: 0.7, ramp: 'steel', life: 0.5, th: 2 }); SFX.shield(); }

// ---------- 기술 연출 ----------
const WAITMS = { 0: 1, 1: 1, 2: 1 };
function foeCenter(f) { return [f.x, f.y - fh(f) / 2]; }
const R = {}; // 기술 이름 → async 연출
function ctxFor(hev, evs) {
  const h = heroD(hev.hero); const hero = HEROES.find(x => x.id === hev.hero);
  const hits = evs.filter(e => e.e === 'hit'); const color = hero ? hero.color : 'sword'; const ramp = COLOR_RAMP[color] || 'steel';
  const tgts = [...new Set(hits.map(e => e.foe))].map(foeD).filter(Boolean);
  let hi = 0;
  const C = { h, hero, tier: hev.tier, aw: hev.awake, hits, color, ramp, tgts, evs,
    s: hev.awake ? 1.35 : 1,
    main: tgts[0] || D.foes.find(f => !f.dead) || { x: 180, y: 160, key: 'goblin' },
    impact: (n = 1, o = {}) => { for (let i = 0; i < n && hi < hits.length; i++) applyHit(hits[hi++], Object.assign({ power: 0.35 + hev.tier * 0.25 }, o)); },
    impactFoe: (f, o = {}) => { const idx = hits.findIndex((e, i) => i >= hi && e.foe === f.uid); if (idx < 0) return; const [ev] = hits.splice(idx, 1); hits.splice(hi, 0, ev); C.impact(1, o); },
    impactAll: (o = {}) => C.impact(999, o),
    rest: () => C.impact(999),
    get left() { return hits.length - hi; },
  };
  return C;
}
async function dashTo(C, f, back) { const h = C.h; if (!h) return; const tx = f.x - fw(f) / 2 - 18 - h.x, ty = f.y - h.y; SFX.whoosh(); for (let i = 1; i <= 6; i++) { h.lx = tx * ease.out(i / 6); h.ly = ty * ease.out(i / 6); FX.spark(h.x + h.lx, h.y + h.ly - 20, { n: 2, spd: 20, ramp: C.ramp, life: 0.25, grav: 0 }); await wait(16); } }
async function dashBack(C) { const h = C.h; if (!h) return; const lx = h.lx, ly = h.ly; for (let i = 1; i <= 8; i++) { h.lx = lx * (1 - ease.out(i / 8)); h.ly = ly * (1 - ease.out(i / 8)); await wait(16); } h.lx = h.ly = 0; }
async function charge(C, ms, r = 16) { const h = C.h; if (!h) return; h.cast = 1; SFX.charge(ms / 1000); const t0 = D.t; FX.circle(h.x, h.y + 1, { r: r, ramp: C.ramp, life: ms / 1000 + 0.3 });
  while (D.t - t0 < ms / 1000) { const a = Math.random() * 7; FX.spark(h.x + Math.cos(a) * r * 1.6, h.y - 20 + Math.sin(a) * r, { n: 1, spd: 1, ramp: C.ramp, life: 0.3, grav: 0, drag: 0 }); const p = FX.S.parts[FX.S.parts.length - 1]; if (p) { p.vx = -Math.cos(a) * r * 4; p.vy = -Math.sin(a) * r * 3.2; } await wait(30); }
  h.cast = 0; }
async function cutin(C, name) {
  FX.letterbox(1); FX.dim(0.45, 0.2); SFX.whoosh();
  FX.cutin({ spr: C.hero ? C.hero.id : null, ramp: C.ramp, life: 0.95, col: COLOR_HEX[C.color] }); FX.banner(name, { life: 0.95, col: '#ffffff', y: 92, cut: 1 });
  await wait(820); FX.dim(0.25, 0.3);
}
async function endCast() { FX.letterbox(0); FX.dim(0, 0.35); }
function blast(x, y, ramp, p = 1) {
  FX.flash(2); FX.disc(x, y, { r: 30 * p, ramp, life: 0.3 }); FX.star(x, y, { len: 60 * p, ramp, th: 4, life: 0.32 }); FX.ring(x, y, { r1: 22 * p, life: 0.18, ramp: 'steel', th: 4 }); FX.ring(x, y, { r1: 34 * p, life: 0.4, ramp, th: 3 }); FX.ring(x, y, { r1: 56 * p, life: 0.6, ramp, th: 1, sq: 0.45 });
  FX.spark(x, y, { n: Math.round(40 * p), spd: 220 * p, ramp, life: 0.6, streak: 1, front: 1 }); FX.spark(x, y, { n: Math.round(20 * p), spd: 60, ramp: 'smoke', grav: -25, life: 1.1, size: 3, add: false });
  FX.glow(x, y, { r: 26 * p, col: RAMPS[ramp][2], life: 0.35 }); FX.shake(0.35 * p); SFX.boom(p);
}
// --- 빛 ---
R.holySlash = async C => { const f = C.main; await dashTo(C, f); const [x, y] = foeCenter(f); FX.slash(x, y, { r: 18 * C.s, ramp: 'light', a0: -2.4, a1: 0.6 }); SFX.whoosh(); await wait(70); C.impact(1); FX.slash(x, y, { r: 18 * C.s, ramp: 'light', a0: 2.4, a1: -0.6, flip: -1 }); FX.rise(x, y, { n: 10, ramp: 'light' }); await wait(160); await dashBack(C); };
R.pillar = async C => { const f = C.main; const [x, y] = foeCenter(f); FX.circle(f.x, f.y + 1, { r: 22 * C.s, ramp: 'light', life: 1.1 }); SFX.holy(); await charge(C, 380); FX.pillar(x, { y1: f.y + 2, w: 16 * C.s, life: 0.75, ramp: 'light' }); FX.invert(1); await wait(60); C.impact(1, { power: 0.9, dir: -Math.PI / 2 }); blast(x, f.y, 'light', 0.9 * C.s); for (let i = 0; i < 4; i++) { FX.rise(x, f.y, { n: 6, ramp: 'light', jx: 10, spd: 60 }); await wait(70); } await wait(200); };
R.archangel = async C => { FX.dim(0.6, 0.3); SFX.holy(); FX.glow(120, 0, { r: 120, col: '#fff4c0', life: 1.6, a: 0.9 }); for (let i = 0; i < 40; i++) FX.spark(rnd(20, 220), -4, { n: 1, dir: Math.PI / 2, spread: 0.3, spd: 60, grav: 30, ramp: 'light', life: 1.6, shape: 'diamond', size: 2, delay: 0.8 });
  wings(C.h, 1.4); await wait(500);
  for (const f of C.tgts) { const [x] = foeCenter(f); FX.pillar(x, { y1: f.y + 2, w: 22, life: 0.9 }); FX.circle(f.x, f.y + 1, { r: 24, ramp: 'light', life: 1 }); await wait(140); }
  FX.invert(2); FX.chroma(90); C.impactAll({ power: 1, dir: -1.5 }); for (const f of C.tgts) blast(f.x, f.y - fh(f) / 2, 'light', 1.1); FX.streaks(120, 120, { col: '#fff0a0', life: 0.6 }); await wait(500); };
function wings(h, s) { if (!h) return; FX.custom((c, t) => { const a = Math.sin(t * Math.PI); c.globalCompositeOperation = 'lighter'; for (const side of [-1, 1]) for (let i = 0; i < 7; i++) for (let j = 0; j < 10 - i; j++) { c.fillStyle = RAMPS.light[1 + (i % 3)]; c.globalAlpha = a * 0.8; c.fillRect(Math.round(h.x + side * (6 + j * 2.2 * s)), Math.round(h.y - 56 - i * 3 * s + j * j * 0.18), 2, 2); } c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, 1.6); }
R.healLight = async C => { const f = C.main; const [x, y] = foeCenter(f); await charge(C, 220, 12); await FX.proj(hx(C.h), hy(C.h), x, y, { ramp: 'light', time: 0.22, size: 2 }); C.impact(1); FX.ring(x, y, { r1: 16, ramp: 'light' }); for (const h of D.heroes) FX.rise(h.x, h.y - 12, { n: 6, ramp: 'heal', shape: 'diamond' }); await wait(150); };
R.sanctuary = async C => { FX.circle(58, 162, { r: 44 * C.s, ramp: 'light', life: 1.4, sq: 0.35, sides: 6 }); SFX.holy(); await charge(C, 360); FX.custom((c, t) => { const r = 46 * ease.out(Math.min(1, t * 2)); c.globalCompositeOperation = 'lighter'; c.globalAlpha = 1 - t; FX.drawRingPix(c, 58, 160, r, 1, 0.9, '#fff0a0', 0); FX.drawRingPix(c, 58, 160, r * 0.92, 1, 0.9, '#ffd040', 0.5); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, 1.1);
  for (let i = 0; i < 18; i++) FX.rise(rnd(20, 96), 180, { n: 1, ramp: 'light', shape: 'diamond', spd: 50, delay: 0.5 }); const f = C.main; const [x, y] = foeCenter(f); FX.pillar(x, { y1: f.y, w: 8, life: 0.45 }); C.impact(1); await wait(450); };
R.miracle = async C => { FX.dim(0.5, 0.3); for (let i = 0; i < 9; i++) { const a = -Math.PI / 2 + (i - 4) * 0.22; FX.custom((c, t) => { c.globalCompositeOperation = 'lighter'; c.globalAlpha = Math.sin(t * Math.PI) * 0.5; FX.line(c, 120, -10, 120 + Math.cos(a) * -300, -10 - Math.sin(a) * 300, '#fff0a0', 3); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }, 1.4); } SFX.holy(); wings(C.h, 1.6); await wait(600);
  FX.flash(3, '#fffbe8'); for (const f of C.tgts) FX.pillar(f.x, { y1: f.y, w: 12, life: 0.7 }); C.impactAll({ power: 0.8 }); for (let i = 0; i < 40; i++) FX.rise(rnd(10, 110), rnd(120, 190), { n: 1, ramp: 'heal', shape: 'diamond', spd: 70, delay: 0.6, size: 2 }); await wait(600); };
// --- 불 ---
const drawFireball = (s) => (c, x, y) => { c.globalCompositeOperation = 'lighter'; for (let k = 3; k >= 0; k--) { c.fillStyle = RAMPS.fire[k + 1]; const r = Math.round((s + 1) * (k + 1) / 2); c.fillRect(Math.round(x - r), Math.round(y - r), r * 2 + 1, r * 2 + 1); } };
R.fireball = async C => { await charge(C, 260, 12); const T = C.tgts.length ? C.tgts : [C.main]; SFX.fire();
  await Promise.all(T.map((f, i) => wait(i * 90).then(() => FX.proj(hx(C.h), hy(C.h), f.x, f.y - fh(f) / 2, { time: 0.38, arc: 18, draw: drawFireball(2 * C.s), ramp: 'fire' })).then(() => { C.impactFoe(f); blast(f.x, f.y - fh(f) / 2, 'fire', 0.6 * C.s); })));
  await wait(220); };
R.meteor = async C => { FX.dim(0.45, 0.4); FX.tint('#ff3a10', 0.25); await charge(C, 340, 16); const T = C.tgts.length ? C.tgts : [C.main];
  for (const f of T) FX.circle(f.x, f.y + 1, { r: 18 * C.s, ramp: 'fire', life: 1.1 });
  await Promise.all(T.map((f, i) => wait(i * 160).then(() => { SFX.fire(); return FX.proj(f.x + 70, -20, f.x, f.y - 6, { time: 0.45, draw: drawFireball(4 * C.s), ramp: 'fire' }); }).then(() => { C.impactFoe(f, { power: 0.9, dir: -1.6 }); blast(f.x, f.y - 6, 'fire', 1.15 * C.s); FX.invert(1); })));
  for (let i = 0; i < 20; i++) FX.rise(rnd(140, 230), 190, { n: 1, ramp: 'ember', spd: 70, life: 1.2 }); await wait(350); };
R.phoenix = async C => { FX.dim(0.65, 0.3); FX.tint('#ff6a10', 0.5); SFX.fire(); const y0 = 120;
  FX.custom((c, t) => { const x = -40 + 340 * ease.inOut(t), y = y0 + Math.sin(t * 6) * 8; const flap = Math.sin(t * 40) * 10; c.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 26; i++) { const w = i < 13 ? i : 26 - i; c.fillStyle = RAMPS.fire[1 + (i % 4)]; c.fillRect(Math.round(x - 30 + i * 2.4), Math.round(y - w * 1.6 - flap * (w / 13)), 2, 3); c.fillRect(Math.round(x - 30 + i * 2.4), Math.round(y + w * 0.4), 2, 2); }
    c.fillStyle = '#fff4c0'; c.fillRect(Math.round(x + 4), Math.round(y - 3), 9, 5); c.fillRect(Math.round(x + 12), Math.round(y - 2), 4, 2); c.globalCompositeOperation = 'source-over';
    FX.spark(x - 10, y, { n: 3, spd: 40, ramp: 'fire', life: 0.7, grav: -10, size: 2 }); }, 1.1);
  await wait(650); FX.flash(2, '#fff0c0'); FX.chroma(90); C.impactAll({ power: 1, dir: 0 }); for (const f of C.tgts) { blast(f.x, f.y - fh(f) / 2, 'fire', 1.2); FX.pillar(f.x, { y1: f.y, w: 14, ramp: 'fire', life: 0.6 }); } await wait(700); };
R.axeSpin = async C => { const f = C.main; await dashTo(C, f); const [x, y] = foeCenter(f); for (let i = 0; i < 3; i++) { FX.slash(x - 4, y, { r: 14 * C.s, a0: i * 2.1, a1: i * 2.1 + 3, ramp: 'steel', th: 3 }); SFX.whoosh(); await wait(55); } C.impact(1, { ramp: 'blood' }); FX.spark(x, y, { n: 14, ramp: 'blood', spd: 140 }); await wait(140); await dashBack(C); };
R.rageStrike = async C => { const f = C.main; const h = C.h; FX.tint('#ff2a2a', 0.35); SFX.charge(0.4); for (let i = 0; i < 8; i++) { FX.spark(h.x, h.y - 20, { n: 4, ramp: 'blood', spd: 60, grav: -40, life: 0.4 }); await wait(40); }
  const tx = f.x - fw(f) / 2 - 10 - h.x, ty = f.y - h.y; for (let i = 1; i <= 12; i++) { const k = i / 12; h.lx = tx * k; h.ly = ty * k - Math.sin(k * Math.PI) * 50; await wait(16); }
  FX.invert(1); C.impact(1, { power: 1, dir: -1.6, ramp: 'blood' }); blast(f.x - 6, f.y, 'blood', 1.1 * C.s); for (let i = 0; i < 6; i++) { const a = rnd(-0.4, 0.4); FX.custom((c, t) => { c.globalAlpha = 1 - t; FX.line(c, f.x - 6, f.y + 1, f.x - 6 + Math.cos(a + (i < 3 ? Math.PI : 0)) * 30 * ease.out(t * 3), f.y + 1 + Math.sin(a) * 4, '#140c1c', 1); c.globalAlpha = 1; }, 0.9); }
  FX.spark(f.x, f.y, { n: 14, ramp: 'stone', spd: 140, grav: 300, add: false, size: 2, dir: -Math.PI / 2, spread: 1.4 }); await wait(260); await dashBack(C); };
R.bloodFrenzy = async C => { FX.dim(0.6, 0.2); FX.tint('#ff1a2a', 0.6); const h = C.h; const T = C.tgts.length ? C.tgts : [C.main];
  for (let i = 0; i < C.hits.length; i++) { const f = foeD(C.hits[i].foe) || T[0]; const tx = f.x - h.x + (i % 2 ? 12 : -18), ty = f.y - h.y + (i % 2 ? -8 : 6); const ox = h.lx, oy = h.ly; for (let k = 1; k <= 3; k++) { h.lx = ox + (tx - ox) * k / 3; h.ly = oy + (ty - oy) * k / 3; FX.spark(h.x + h.lx, h.y + h.ly - 20, { n: 3, ramp: 'blood', spd: 30, life: 0.3, grav: 0 }); await wait(16); }
    const [x, y] = foeCenter(f); FX.slash(x, y, { r: 20, a0: i * 1.3, a1: i * 1.3 + 2.6, ramp: 'blood', th: 4, flip: i % 2 ? -1 : 1 }); SFX.whoosh(); C.impact(1, { power: 0.6, ramp: 'blood' }); await wait(70); }
  FX.invert(2); FX.chroma(80); blast(C.main.x, C.main.y - 10, 'blood', 1.2); await wait(250); await dashBack(C); };
// --- 물 ---
const drawSpear = (c, x, y, e, f) => { const ang = Math.atan2(e.y1 - e.y0, e.x1 - e.x0); c.globalCompositeOperation = 'lighter'; for (let i = 0; i < 14; i++) { c.fillStyle = i < 3 ? '#ffffff' : RAMPS.water[Math.min(5, 1 + (i >> 2))]; const w = i < 4 ? 1 : 2; c.fillRect(Math.round(x - Math.cos(ang) * i), Math.round(y - Math.sin(ang) * i) - (w >> 1), 1, w); } };
R.iceSpear = async C => { const f = C.main; await charge(C, 240, 12); SFX.ice(); await FX.proj(hx(C.h), hy(C.h), f.x, f.y - fh(f) / 2, { time: 0.18, draw: drawSpear, ramp: 'water' }); C.impact(1, { ramp: 'water' }); FX.spark(f.x, f.y - fh(f) / 2, { n: 18, ramp: 'water', spd: 160, shape: 'diamond', grav: 200, add: true }); await wait(180); };
R.blizzard = async C => { FX.dim(0.5, 0.3); FX.tint('#8ad0ff', 0.35); SFX.ice(); await charge(C, 300, 14);
  for (let i = 0; i < 90; i++) FX.spark(rnd(100, 300), rnd(-30, 40), { n: 1, dir: 2.3, spread: 0.1, spd: 260, grav: 0, drag: 0, ramp: 'water', life: 0.9, streak: 1.4, delay: 0.7 });
  await wait(400); for (const f of C.tgts) { f.frost = 1.2; FX.ring(f.x, f.y - fh(f) / 2, { r1: 24, ramp: 'water', life: 0.5 }); } C.impactAll({ power: 0.7, ramp: 'water' }); FX.banner('동결! 적 행동 +1', { life: 0.9, col: '#a8e6ff', y: 70, small: 1 }); await wait(500); };
R.eternalWinter = async C => { FX.dim(0.7, 0.3); FX.tint('#c8f0ff', 0.6); SFX.ice(); const T = C.tgts.length ? C.tgts : [C.main];
  for (const f of T) FX.custom((c, t) => { const g = ease.outBack(Math.min(1, t * 2.2)); const [x, y] = [f.x, f.y]; c.globalCompositeOperation = 'lighter'; for (let i = 0; i < 7; i++) { const cx = x - 18 + i * 6, h = (14 + (i * 7) % 11) * g * 2; for (let k = 0; k < h; k++) { c.fillStyle = k > h - 2 ? '#ffffff' : RAMPS.water[2 + (k % 3)]; c.fillRect(cx + (k > h * 0.7 ? 1 : 0), Math.round(y - k), 3 - (k > h * 0.7 ? 1 : 0), 1); } } c.globalCompositeOperation = 'source-over'; }, 1.3);
  await wait(750); FX.invert(2); FX.flash(3, '#e8faff'); FX.chroma(100); C.impactAll({ power: 1, ramp: 'water' }); for (const f of T) { f.frost = 2; FX.spark(f.x, f.y - 14, { n: 50, ramp: 'water', spd: 240, shape: 'diamond', grav: 220, life: 0.9 }); } SFX.boom(0.8); await wait(500); };
R.chainLightning = async C => { const T = C.tgts.length ? C.tgts : [C.main]; let px = C.h.x + 12, py = C.h.y - 32; SFX.zap();
  for (const f of T) { const [x, y] = foeCenter(f); FX.bolt(px, py, x, y, { life: 0.28, w: C.s > 1 ? 2 : 1 }); FX.flash(1, '#e8f0ff'); await wait(40); C.impactFoe(f, { ramp: 'bolt' }); px = x; py = y; await wait(90); } await wait(120); };
R.thunder = async C => { FX.dim(0.7, 0.25); const f = C.main; const [x, y] = foeCenter(f); FX.custom((c, t) => { c.fillStyle = '#0a0a18'; c.globalAlpha = 0.6 * Math.sin(t * Math.PI); c.fillRect(0, 0, LW, 40); c.globalAlpha = 1; }, 1); await charge(C, 360, 14);
  FX.bolt(x, -10, x, f.y, { life: 0.4, w: 3, jit: 8, branch: 4 }); FX.bolt(x + 3, -10, x, f.y, { life: 0.3, w: 1, jit: 14, branch: 1 }); FX.invert(2); FX.flash(2, '#ffffff'); SFX.zap(); C.impact(1, { power: 1, dir: -1.6, ramp: 'bolt' }); blast(x, f.y, 'bolt', 1.1 * C.s); await wait(380); };
R.thunderGod = async C => { FX.dim(0.8, 0.25); FX.tint('#4a7aff', 0.4); SFX.zap(); for (let i = 0; i < C.hits.length; i++) { const f = foeD(C.hits[i].foe) || C.main; const x = f.x + rnd(-8, 8); FX.bolt(x, -10, x, f.y, { life: 0.22, w: 2, jit: 10 }); FX.flash(1, '#e8f0ff'); SFX.zap(); C.impact(1, { power: 0.55, ramp: 'bolt' }); await wait(95); }
  const f = C.main; FX.bolt(f.x, -10, f.x, f.y, { life: 0.5, w: 5, jit: 6, branch: 6 }); FX.invert(2); FX.chroma(100); blast(f.x, f.y - 10, 'bolt', 1.3); C.rest(); await wait(450); };
// --- 바람 ---
const drawArrow = (c, x, y, e) => { const a = Math.atan2(e.y1 - e.y0, e.x1 - e.x0); for (let i = 0; i < 9; i++) { c.fillStyle = i < 2 ? '#ffffff' : i > 6 ? '#7ad04a' : '#c8a070'; c.fillRect(Math.round(x - Math.cos(a) * i), Math.round(y - Math.sin(a) * i), 1, 1); } };
R.tripleShot = async C => { for (let i = 0; i < C.hits.length; i++) { const f = foeD(C.hits[i].foe) || C.main; SFX.arrow(); FX.proj(hx(C.h), hy(C.h), f.x, f.y - fh(f) / 2, { time: 0.13, draw: drawArrow, ramp: 'wind', trail: 0 }).then(() => C.impact(1, { ramp: 'wind', power: 0.3 })); await wait(90); } await wait(260); };
R.arrowRain = async C => { await FX.proj(hx(C.h), hy(C.h), hx(C.h) + 20, -20, { time: 0.25, draw: drawArrow, trail: 1, ramp: 'wind' }); SFX.arrow(); await wait(200);
  for (let i = 0; i < 70; i++) FX.spark(rnd(130, 240), rnd(-60, -10), { n: 1, dir: 1.9, spread: 0.05, spd: 300, drag: 0, grav: 0, ramp: 'wind', streak: 1.5, life: 0.8, delay: 0.6 });
  for (let i = 0; i < 6; i++) { await wait(90); SFX.arrow(); } C.impactAll({ ramp: 'wind', power: 0.6 }); for (const f of C.tgts) FX.spark(f.x, f.y, { n: 12, ramp: 'stone', spd: 80, grav: 200, add: false, dir: -1.6 }); await wait(300); };
R.galeArrow = async C => { FX.dim(0.6, 0.3); const h = C.h; SFX.charge(0.9); for (let i = 0; i < 26; i++) { const a = i * 0.7; FX.spark(h.x + 26 + Math.cos(a) * 18, h.y - 26 + Math.sin(a) * 10, { n: 2, spd: 10, ramp: 'wind', life: 0.4, grav: 0 }); if (i % 6 === 0) FX.ring(h.x + 26, h.y - 26, { r0: 22, r1: 4, life: 0.25, ramp: 'wind', sq: 0.6 }); await wait(32); }
  FX.invert(2); FX.chroma(90); SFX.arrow(); SFX.boom(0.6); const y = h.y - 26; FX.custom((c, t) => { c.globalCompositeOperation = 'lighter'; const len = 260 * ease.out(Math.min(1, t * 4)); const w = 6 * (1 - t); for (let k = 0; k < 3; k++) { c.fillStyle = RAMPS.wind[1 + k]; c.fillRect(h.x + 26, Math.round(y - w / 2 + k), len, Math.max(1, Math.round(w - k * 2))); } c.globalCompositeOperation = 'source-over'; }, 0.6);
  for (let i = 0; i < 6; i++) FX.ring(h.x + 30 + i * 32, y, { r1: 14, sq: 1.6, life: 0.35, ramp: 'wind' }); await wait(80); C.impactAll({ power: 1, ramp: 'wind' }); await wait(400); };
R.vines = async C => { const f = C.main; await charge(C, 200, 10); vineFx(f, 1); await wait(260); C.impact(1, { ramp: 'wind' }); FX.spark(f.x, f.y - 10, { n: 10, ramp: 'wind', shape: 'leaf', spd: 60, grav: 40, add: false }); await wait(220); };
function vineFx(f, s) { for (let v = 0; v < 4; v++) { const off = (v - 1.5) * 6; FX.custom((c, t) => { const g = ease.out(Math.min(1, t * 2.5)); for (let k = 0; k < 26 * g * s; k++) { const x = f.x + off + Math.sin(k * 0.35 + v) * 5, y = f.y - k; c.fillStyle = k % 6 === 0 ? '#a6e05a' : '#3a7a2a'; c.fillRect(Math.round(x), Math.round(y), 2, 1); } }, 0.9); } }
R.worldTree = async C => { FX.dim(0.4, 0.3); SFX.heal(); FX.custom((c, t) => { const g = ease.outBack(Math.min(1, t * 1.8)); const x = 30, y = 196; c.globalAlpha = Math.min(1, (1 - t) * 3); c.fillStyle = '#4a3020'; c.fillRect(x - 3, Math.round(y - 70 * g), 7, Math.round(70 * g)); for (let i = 0; i < 7; i++) { c.fillStyle = i % 2 ? '#3a8a3e' : '#5cb85c'; const r = 26 * g; c.beginPath(); c.arc(x + Math.cos(i) * 18 * g, y - 70 * g + Math.sin(i * 2) * 10 * g, r * 0.6, 0, 7); c.fill(); } c.globalAlpha = 1; }, 1.5);
  await wait(500); for (let i = 0; i < 40; i++) FX.spark(rnd(0, 240), -5, { n: 1, dir: 1.7, spread: 0.5, spd: 50, grav: 20, ramp: 'wind', shape: 'leaf', add: false, life: 1.6, delay: 0.5 }); for (const f of C.tgts) vineFx(f, 1.3); await wait(300); C.impactAll({ ramp: 'wind', power: 0.6 }); await wait(400); };
R.earthGiant = async C => { FX.dim(0.6, 0.3); FX.shake(0.6); SFX.boom(0.6); for (let i = 0; i < 6; i++) { FX.spark(rnd(130, 230), 192, { n: 3, ramp: 'stone', spd: 80, grav: 250, add: false, dir: -1.6, spread: 0.8, size: 2 }); await wait(60); }
  const T = C.tgts.length ? C.tgts : [C.main]; for (const f of T) FX.custom((c, t) => { const up = t < 0.35 ? ease.outBack(t / 0.35) : t < 0.6 ? 1 : 1 - (t - 0.6) / 0.4; const x = f.x - 10, y = f.y + 6 - 44 * up; c.fillStyle = '#5a564e'; c.fillRect(Math.round(x), Math.round(y), 20, Math.max(0, Math.round(f.y + 8 - y))); c.fillStyle = '#8a8478'; c.fillRect(Math.round(x), Math.round(y), 20, 4); c.fillRect(Math.round(x), Math.round(y), 3, 18); c.fillStyle = '#34322e'; for (let k = 0; k < 4; k++) c.fillRect(Math.round(x + 3 + k * 4), Math.round(y + 4), 1, 6); c.fillStyle = '#a6e05a'; c.fillRect(Math.round(x + 4), Math.round(y + 10), 3, 2); }, 1.1);
  await wait(360); FX.invert(2); FX.chroma(80); C.impactAll({ power: 1, dir: -1.6, ramp: 'stone' }); for (const f of T) blast(f.x, f.y - 8, 'wind', 1); await wait(600); };
// --- 그림자 ---
R.shadowStrike = async C => { const f = C.main; const h = C.h; FX.spark(h.x, h.y - 20, { n: 20, ramp: 'shadow', spd: 60, grav: -20, size: 2 }); h.hidden = 1; SFX.dark(); await wait(160); const [x, y] = foeCenter(f);
  FX.spark(x + 14, y, { n: 16, ramp: 'shadow', spd: 60 }); FX.slash(x, y, { r: 16 * C.s, a0: -2.6, a1: 0.5, ramp: 'shadow', th: 3 }); FX.slash(x, y, { r: 16 * C.s, a0: 2.6, a1: -0.5, ramp: 'shadow', th: 3, flip: -1 }); SFX.whoosh(); await wait(60); C.impact(1, { ramp: 'shadow' }); await wait(200); h.hidden = 0; FX.spark(h.x, h.y - 20, { n: 14, ramp: 'shadow', spd: 50, grav: -20 }); };
R.thousandBlades = async C => { const f = C.main; const [x, y] = foeCenter(f); FX.dim(0.5, 0.2); SFX.dark(); const n = 12;
  FX.custom((c, t) => { const r = 40 * (1 - ease.in(Math.min(1, t * 1.15))); for (let i = 0; i < n; i++) { const a = i / n * 6.283 + t * 9; const bx = x + Math.cos(a) * r, by = y + Math.sin(a) * r * 0.7; const da = Math.atan2(y - by, x - bx); for (let k = 0; k < 6; k++) { c.fillStyle = k < 2 ? '#ffffff' : '#c89aff'; c.fillRect(Math.round(bx - Math.cos(da) * k), Math.round(by - Math.sin(da) * k), 1, 1); } } }, 0.75);
  await wait(600); for (let i = 0; i < C.hits.length; i++) { FX.slash(x + rnd(-4, 4), y + rnd(-4, 4), { r: 12, a0: rnd(-3, 3), a1: rnd(-3, 3), ramp: 'shadow', th: 2 }); C.impact(1, { ramp: 'shadow', power: 0.4 }); await wait(55); } await wait(220); };
R.darkLord = async C => { FX.dim(0.85, 0.2); const h = C.h; FX.custom((c, t) => { c.fillStyle = '#ff2a6a'; if (t < 0.7) { c.fillRect(Math.round(h.x + 2), Math.round(h.y - 38), 3, 2); c.fillRect(Math.round(h.x + 8), Math.round(h.y - 38), 3, 2); } }, 1); SFX.dark(); await wait(500);
  FX.custom((c, t) => { c.globalCompositeOperation = 'lighter'; const a = -0.5; const len = 340 * ease.out(Math.min(1, t * 5)); for (let k = -2; k <= 2; k++) FX.line(c, -20, 190 + k, -20 + Math.cos(a) * len, 190 + k + Math.sin(a) * len, k === 0 ? '#ffffff' : '#9a5af0', 1); c.globalCompositeOperation = 'source-over'; }, 0.5);
  SFX.whoosh(); await wait(380); FX.dim(0.4, 0.1); FX.invert(2); FX.flash(2, '#f0dcff'); FX.chroma(120); C.impactAll({ power: 1, ramp: 'shadow' }); for (const f of C.tgts) blast(f.x, f.y - fh(f) / 2, 'shadow', 1.3); await wait(450); };
R.curseSlash = async C => { const f = C.main; await dashTo(C, f); const [x, y] = foeCenter(f); FX.slash(x, y, { r: 20 * C.s, a0: -2.8, a1: 1, ramp: 'blood', th: 5 }); SFX.dark(); await wait(70); C.impact(1, { ramp: 'blood' }); FX.rise(x, y, { n: 10, ramp: 'shadow', spd: 30 }); await wait(160); await dashBack(C); };
R.soulDrain = async C => { const f = C.main; const [x, y] = foeCenter(f); const h = C.h; SFX.dark(); FX.circle(f.x, f.y + 1, { r: 20, ramp: 'blood', life: 1.2 }); await wait(250); C.impact(1, { ramp: 'blood', power: 0.8 });
  for (let i = 0; i < 8; i++) FX.proj(x + rnd(-6, 6), y + rnd(-6, 6), h.x, h.y - 24, { time: 0.5 + i * 0.05, arc: rnd(-30, 30), ramp: 'blood', size: 1 }); await wait(650); FX.ring(h.x, h.y - 20, { r1: 18, ramp: 'blood' }); };
R.wraithLegion = async C => { FX.dim(0.7, 0.3); FX.tint('#6a2ad0', 0.4); SFX.dark(); const spr = SPR.heroW.morgan; const S2 = spr.hd ? 1 / spr.hd : SS;
  for (let k = 0; k < 5; k++) FX.custom((c, t) => { const x = -30 + 300 * ease.in(t), y = 120 + k * 15; c.globalAlpha = 0.45 * (1 - t * 0.5); c.globalCompositeOperation = 'lighter'; c.drawImage(spr, Math.round(x), Math.round(y - spr.height * S2), spr.width * S2, spr.height * S2); c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1; FX.spark(x, y - 10, { n: 1, ramp: 'shadow', spd: 10, life: 0.5, grav: -20 }); }, 0.9 + k * 0.05);
  await wait(520); FX.invert(1); C.impactAll({ power: 0.9, ramp: 'shadow' }); for (const f of C.tgts) { const [x, y] = foeCenter(f); FX.slash(x, y, { r: 22, ramp: 'shadow', th: 4 }); blast(x, y, 'shadow', 0.9); } await wait(500); };
// --- 검 (일제 공격) ---
R.partyStrike = async C => { const hs = D.heroes; for (let i = 0; i < C.hits.length; i++) { const ev = C.hits[i]; const h = heroD(ev.src) || hs[i % hs.length]; const f = foeD(ev.foe) || C.main; const [x, y] = foeCenter(f); h.lunge = 1; FX.slash(x, y, { r: 13, a0: -2 + i, a1: 1 + i, ramp: COLOR_RAMP[ev.color] || 'steel', th: 3 }); SFX.whoosh(); C.impact(1, { power: 0.3 }); await wait(110); } await wait(150); };

/*SKILLS2*/
// 각성 연출: 어둠 → 기운 소용돌이 → 번쩍(반전) → '각성' 도장
async function awakenSeq(id) {
  const h = heroD(id); const hero = HEROES.find(x => x.id === id); if (!h) return; const ramp = COLOR_RAMP[hero.color];
  h.focus = 1; FX.letterbox(1); FX.dim(0.62, 0.25); FX.zoom(0.18, h.x, h.y - 24); SFX.charge(1.0); FX.circle(h.x, h.y + 1, { r: 28, ramp, life: 1.6, sides: 7, spin: 3 });
  for (let i = 0; i < 30; i++) { for (let k = 0; k < 4; k++) { const a = Math.random() * 7, r = 70; FX.spark(h.x + Math.cos(a) * r, h.y - 24 + Math.sin(a) * r * 0.8, { n: 1, spd: 1, ramp, life: 0.5, grav: 0, drag: 0, size: 2, front: 1 }); const p = FX.S.parts[FX.S.parts.length - 1]; p.vx = -Math.cos(a) * r * 2; p.vy = -Math.sin(a) * r * 1.6; } if (i % 8 === 0) FX.ring(h.x, h.y - 24, { r0: 50, r1: 4, life: 0.3, ramp }); await wait(30); }
  h.aw = 1; FX.star(h.x, h.y - 24, { len: 110, ramp, th: 5, life: 0.5 }); FX.disc(h.x, h.y - 24, { r: 50, ramp, life: 0.4 }); FX.spark(h.x, h.y - 24, { n: 80, spd: 260, ramp, life: 0.8, streak: 1.3, front: 1 }); FX.invert(2); FX.flash(3); FX.chroma(140); FX.shake(0.7); FX.hitstop(150); SFX.awaken(); FX.streaks(h.x, h.y - 24, { col: COLOR_HEX[hero.color], life: 0.9, n: 30 });
  FX.ring(h.x, h.y - 24, { r1: 120, life: 0.6, ramp, th: 3 }); FX.pillar(h.x, { y1: h.y + 2, w: 40, life: 0.85, ramp: ramp === 'steel' ? 'light' : ramp }); FX.spark(h.x, h.y, { n: 30, spd: 200, dir: -Math.PI / 2, spread: 2.6, ramp, life: 0.5, size: 3, grav: 300 }); FX.ring(h.x, h.y, { r1: 60, sq: 0.3, ramp, life: 0.5, th: 3 });
  FX.banner('각성', { life: 1.3, col: COLOR_HEX[hero.color], y: 96, stamp: 1, sub: hero.title + ' ' + hero.name });
  await wait(1000); FX.dim(0.3, 0.3); h.focus = 0;
}

// ---------- 이벤트 재생 ----------
async function playEvents(evs) {
  busy = true; const q = evs.slice();
  while (q.length) {
    const ev = q.shift();
    if (ev.e === 'chain') await chainFx(ev);
    else if (ev.e === 'awaken') await awakenSeq(ev.hero);
    else if (ev.e === 'skill') {
      const group = []; while (q.length && !['skill', 'fall', 'awaken', 'foeAtk', 'win', 'lose', 'curse'].includes(q[0].e)) group.push(q.shift());
      const C = ctxFor(ev, group); const fn = R[ev.fx] || R.holySlash;
      if (C.h) C.h.lunge = 1;
      if (ev.hero !== 'party' && ev.tier === 1) await cutin(C, ev.name);
      else if (ev.tier === 2) FX.banner(ev.name, { life: 1.1, col: '#ffffff', y: 100, cut: 1 });
      else FX.banner(ev.name, { life: 0.9, col: COLOR_HEX[C.color], y: 62, small: 1 });
      try { await fn(C); } catch (e) { console.error(e); }
      C.rest();
      for (const g of group) { if (g.e === 'heal') applyHeal(g); else if (g.e === 'shield') applyShield(g); else if (g.e === 'freeze') { const f = foeD(g.foe); if (f) f.frost = Math.max(f.frost, 1); } else if (g.e === 'phase') await phaseFx(g); }
      if (ev.tier >= 1 || ev.hero === 'party') await endCast();
      await wait(120);
    }
    else if (ev.e === 'heal') { applyHeal(ev); await wait(250); }
    else if (ev.e === 'shield') { applyShield(ev); await wait(250); }
    else if (ev.e === 'phase') await phaseFx(ev);
    else if (ev.e === 'fall') await fallFx(ev.board, ev.broken);
    else if (ev.e === 'free') { FX.banner('빠른 행동! 적이 기다려요', { life: 1, col: '#8ad8ff', y: 150, small: 1 }); await wait(500); }
    else if (ev.e === 'foeAtk') await foeAtkFx(ev);
    else if (ev.e === 'guard') { const f = foeD(ev.foe); if (f) { f.guard = 1; FX.ring(f.x, f.y - fh(f) / 2, { r1: 22, ramp: 'steel', life: 0.5 }); SFX.shield(); await foeHop(f); } }
    else if (ev.e === 'curse') await curseFx(ev);
    else if (ev.e === 'summon') await summonFx(ev);
    else if (ev.e === 'unawake') { const h = heroD(ev.hero); if (h) { h.aw = 0; FX.spark(h.x, h.y - 20, { n: 14, ramp: 'smoke', add: false, spd: 40, grav: -20 }); } }
    else if (ev.e === 'shuffle') { FX.banner('이을 수가 없어 판을 섞어요', { life: 1, col: '#ffffff', y: 300, small: 1 }); await shuffleFx(ev.board); }
    else if (ev.e === 'win') { await winFx(); }
    else if (ev.e === 'lose') { await wait(500); SFX.lose(); scene = 'end'; D.victory = -1; save.best = Math.max(save.best || 0, G.stage); persist(); }
    else if (ev.e === 'victory') { SFX.win(); scene = 'end'; D.victory = 1; save.wins = (save.wins || 0) + 1; persist(); }
  }
  for (const h of D.heroes) h.aw = (G.party.find(p => p.id === h.id) || {}).awake ? 1 : 0;
  D.hpShown = G.hp; D.shieldShown = G.shield; busy = false;
}
async function chainFx(ev) {
  const col = ev.type; const ramp = COLOR_RAMP[col] || 'steel'; const len = ev.len;
  let i = 0; for (const [r, c] of ev.path) { const x = BX + c * CELL + 16, y = BY + r * CELL + 16; D.gone[r + ',' + c] = 1; FX.spark(x, y, { n: 10, ramp, spd: 90, life: 0.4, front: 1 }); FX.ring(x, y, { r1: 12, life: 0.2, ramp }); SFX.link(i++); await wait(len > 6 ? 22 : 34); }
  const hero = G.party.find(h => h.color === col);
  const tier = Math.max(0, Math.min(2, len - 3));
  const label = col === 'heart' ? ['회복', '큰 회복', '완전 회복'][tier] : col === 'shield' ? ['방어', '큰 방어', '철벽'][tier] : !hero ? ['일제 공격', '일제 공격 II', '일제 공격 III'][tier] : ['강화', '궁극기', '각성'][tier];
  if (tier >= 1) { FX.shake(0.15 * tier); }
  if (!(hero && tier >= 1)) D.chainLabel = { text: len + '칸 ' + label, col: COLOR_HEX[col], t: 0, tier };
  await wait(120);
}
async function fallFx(board, broken) {
  for (const [r, c] of broken || []) { const x = BX + c * CELL + 16, y = BY + r * CELL + 16; FX.spark(x, y, { n: 14, ramp: 'stone', spd: 90, add: false, size: 2, grav: 200 }); SFX.stone(); }
  const old = {}; D.board.forEach((row, r) => row.forEach((b, c) => { if (!D.gone[r + ',' + c]) old[b.id] = r; }));
  D.board = board; D.gone = {};
  const spawnCount = new Array(6).fill(0);
  for (let c = 0; c < 6; c++) { for (let r = 5; r >= 0; r--) { const b = board[r][c]; if (old[b.id] != null) D.boardY[r][c] = (old[b.id] - r) * CELL; else { spawnCount[c]++; D.boardY[r][c] = -(spawnCount[c] + r + 1) * CELL * 0 - (r + 1 + spawnCount[c]) * 12 - CELL * spawnCount[c]; } } }
  D.fallV = D.board.map(row => row.map(() => 0)); await wait(380);
}
async function shuffleFx(board) { for (let r = 0; r < 6; r++) for (let c = 0; c < 6; c++) FX.spark(BX + c * CELL + 16, BY + r * CELL + 16, { n: 3, ramp: 'light', spd: 60 }); D.board = board; D.boardY = board.map(row => row.map((_, c) => -200 - c * 20)); D.fallV = board.map(row => row.map(() => 0)); await wait(500); }
async function foeHop(f) { for (let i = 0; i <= 8; i++) { f.hop = Math.sin(i / 8 * Math.PI) * 6; await wait(16); } f.hop = 0; }
async function foeAtkFx(ev) {
  const f = foeD(ev.foe); if (!f || f.dead) return; const heavy = ev.kind === 'heavy' || ev.kind === 'breath';
  if (heavy) { FX.banner(ev.kind === 'breath' ? '흑룡의 숨결!' : '강공격!', { life: 0.9, col: '#ff5a5a', y: 70, small: 1 }); for (let i = 0; i < 10; i++) { FX.spark(f.x, f.y - fh(f) / 2, { n: 3, ramp: 'blood', spd: 50, grav: -20, life: 0.3 }); await wait(30); } }
  if (ev.kind === 'breath') { FX.dim(0.5, 0.2); for (let i = 0; i < 26; i++) { FX.spark(f.x - fw(f) / 2, f.y - fh(f) * 0.6, { n: 6, dir: Math.PI + 0.1, spread: 0.35, spd: 280, ramp: 'fire', life: 0.6, size: 2, front: 1 }); await wait(22); } }
  else { for (let i = 0; i <= 6; i++) { f.lunge = -16 * Math.sin(i / 6 * Math.PI / 2); await wait(16); } }
  SFX.foeHit(); FX.shake(heavy ? 0.7 : 0.35); FX.hitstop(heavy ? 90 : 50); FX.tint('#ff1a1a', heavy ? 0.45 : 0.25);
  for (const h of D.heroes) { h.flash = 0.1; h.kick = 4; }
  const [px, py] = partyCenter(); FX.spark(px, py - 10, { n: heavy ? 30 : 14, ramp: 'blood', spd: 140, dir: Math.PI, spread: 1.4, front: 1 });
  if (ev.absorbed) { FX.ring(px, py, { r1: 36, sq: 0.7, ramp: 'steel', life: 0.35 }); FX.num(px + 10, py - 34, ev.absorbed, { col: '#8ab0e0' }); }
  if (ev.dmg) FX.num(px, py - 26, ev.dmg, { col: '#ff6a6a', big: heavy ? 1 : 0 });
  D.hpShown = Math.max(0, D.hpShown - ev.dmg); D.shieldShown = Math.max(0, D.shieldShown - ev.absorbed);
  if (ev.kind === 'breath') FX.dim(0, 0.3);
  for (let i = 0; i <= 8; i++) { f.lunge = -16 * (1 - i / 8); await wait(16); } f.lunge = 0; await wait(160);
}
async function curseFx(ev) {
  const f = foeD(ev.foe); if (!f) return; FX.banner('저주! 룬이 돌로 변해요', { life: 1, col: '#c89aff', y: 70, small: 1 }); SFX.dark();
  await foeHop(f); D.hpShown = Math.max(0, G.hp + 0);
  await Promise.all(ev.cells.map(([r, c], i) => wait(i * 60).then(() => FX.proj(f.x, f.y - fh(f) / 2, BX + c * CELL + 16, BY + r * CELL + 16, { time: 0.4, arc: 40, ramp: 'shadow', size: 2 })).then(() => { FX.spark(BX + c * CELL + 16, BY + r * CELL + 16, { n: 12, ramp: 'stone', add: false, spd: 70 }); SFX.stone(); D.board[r][c] = { t: 'stone', id: -1 }; })));
  D.board = ev.board; await wait(200);
}
async function summonFx(ev) { const nf = G.foes.find(x => x.uid === ev.foe); if (!nf) return; const n = G.foes.filter(x => x.hp > 0).length; const pos = [[150, 178], [204, 162], [214, 193]][nf.slot] || [210, 170]; FX.circle(pos[0], pos[1], { r: 18, ramp: 'shadow', life: 1 }); SFX.dark(); await wait(300); FX.pillar(pos[0], { y1: pos[1], w: 12, ramp: 'shadow', life: 0.5 }); D.foes.push({ uid: nf.uid, key: nf.key, x: pos[0], y: pos[1], hp: nf.hp, max: nf.maxHp, flash: 0.2, sq: 1, kx: 0, dead: 0, enter: 0.3, frost: 0, guard: 0 }); FX.banner('소환!', { life: 0.7, col: '#c89aff', y: 70, small: 1 }); await wait(400); }
async function phaseFx(ev) { const f = foeD(ev.foe); if (!f) return; f.rage = 1; FX.banner('분노한다!', { life: 1.1, col: '#ff4a4a', y: 70 }); FX.tint('#ff1a1a', 0.5); FX.shake(0.8); SFX.boom(0.8); FX.ring(f.x, f.y - fh(f) / 2, { r1: 80, ramp: 'blood', life: 0.6, th: 3 }); await wait(700); }
async function winFx() {
  await wait(400); SFX.win(); FX.banner('승리!', { life: 1.6, col: '#ffd040', y: 96, stamp: 1 }); for (let i = 0; i < 6; i++) { FX.spark(rnd(30, 210), rnd(40, 160), { n: 24, ramp: ['light', 'fire', 'water', 'wind', 'shadow'][i % 5], spd: 140, life: 0.9 }); await wait(140); }
  await wait(600); for (const h of D.heroes) h.aw = 0;
  if (G.betweenStages) { scene = 'reward'; D.rewardT = 0; }
}

// ---------- 입력 ----------
function toLogical(e) { const r = scr.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * LW, (e.clientY - r.top) / r.height * LH]; }
function cellAt(x, y, strict) { const c = Math.floor((x - BX) / CELL), r = Math.floor((y - BY) / CELL); if (r < 0 || c < 0 || r > 5 || c > 5) return null; if (strict) { const cx = BX + c * CELL + 16, cy = BY + r * CELL + 16; if (Math.abs(x - cx) > 12 || Math.abs(y - cy) > 12) return null; } return [r, c]; }
const BUTTONS = [];
function button(id, x, y, w, h) { BUTTONS.push({ id, x, y, w, h }); }
function hitButton(x, y) { return BUTTONS.find(b => x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h); }
scr.addEventListener('pointerdown', e => {
  e.preventDefault(); AU.ensure(); const [x, y] = toLogical(e); const b = hitButton(x, y); if (b) { onButton(b.id); return; }
  if (scene === 'battle' && !busy) {
    const cell = cellAt(x, y, false);
    if (cell && D.board[cell[0]][cell[1]].t !== 'stone') { drag = { path: [cell] }; scr.setPointerCapture(e.pointerId); SFX.link(0); D.hint = 0; return; }
    for (let i = 0; i < G.foes.length; i++) { const f = G.foes[i]; if (f.hp <= 0) continue; const d = foeD(f.uid); if (d && Math.abs(x - d.x) < fw(d) / 2 + 4 && y > d.y - fh(d) - 4 && y < d.y + 4) { target = i; SFX.tap(); return; } }
  }
});
scr.addEventListener('pointermove', e => {
  if (!drag) return; const [x, y] = toLogical(e); const cell = cellAt(x, y, true); if (!cell) return; const p = drag.path;
  const last = p[p.length - 1]; if (cell[0] === last[0] && cell[1] === last[1]) return;
  if (p.length > 1) { const prev = p[p.length - 2]; if (prev[0] === cell[0] && prev[1] === cell[1]) { p.pop(); SFX.link(p.length - 1); return; } } // 되돌리기
  const save = G.board; G.board = D.board; const ok = G.canLink(p, cell); G.board = save;
  if (ok) { p.push(cell); SFX.link(p.length - 1); if (navigator.vibrate) try { navigator.vibrate(8); } catch (e) {} }
});
function endDrag() {
  if (!drag) return; const p = drag.path; drag = null;
  if (p.length >= 3 && !busy) { G.events.length = 0; G.play(p, target >= 0 && G.foes[target] && G.foes[target].hp > 0 ? target : -1); const evs = G.events.slice(); G.events.length = 0; playEvents(evs); }
}
scr.addEventListener('pointerup', endDrag); scr.addEventListener('pointercancel', () => { drag = null; });
function onButton(id) {
  SFX.tap();
  if (id === 'start') { scene = 'select'; sel = save.lastParty ? save.lastParty.slice() : []; selInfo = sel[0] || HEROES[0].id; }
  else if (id.startsWith('hero:')) { const hid = id.slice(5); selInfo = hid; const i = sel.indexOf(hid); if (i >= 0) sel.splice(i, 1); else if (sel.length < 3) sel.push(hid); }
  else if (id === 'go' && sel.length === 3) { party = sel.slice(); save.lastParty = party; persist(); startRun(); }
  else if (id === 'random') { const ids = HEROES.map(h => h.id).sort(() => Math.random() - 0.5); sel = ids.slice(0, 3); selInfo = sel[0]; }
  else if (id.startsWith('card:')) { const card = G.offer[+id.slice(5)]; G.events.length = 0; G.choose(card); for (const h of D.heroes) h.aw = 0; D.hpShown = G.hp; D.shieldShown = G.shield; setupStage(); scene = 'battle'; target = -1; D.banner = { text: STAGES[G.stage].name, sub: STAGES[G.stage].boss ? '보스가 기다려요' : '', t: 0, life: 2.2 }; G.events.length = 0; }
  else if (id === 'reroll') { G.reroll(); D.rewardT = 0; }
  else if (id === 'again') { scene = 'select'; }
  else if (id === 'title') { scene = 'title'; }
  else if (id === 'mute') { AU.setMuted(!AU.muted); }
}
function busyMsg() {}

// ---------- 그리기 ----------
function drawSprite(c, cv, x, y, o = {}) { // x,y = 발 가운데
  const sx = o.sx || 1, sy = o.sy || 1; const w = cv.width * sx, h = cv.height * sy;
  if (o.alpha != null) c.globalAlpha = o.alpha;
  const R = cv.hd ? rr : Math.round;
  if (o.flip) { c.save(); c.translate(R(x), 0); c.scale(-1, 1); c.drawImage(cv, R(-w / 2), R(y - h), R(w), R(h)); c.restore(); }
  else c.drawImage(cv, R(x - w / 2), R(y - h), R(w), R(h));
  c.globalAlpha = 1;
}
function shadow(c, x, y, w) { c.fillStyle = 'rgba(10,6,16,0.45)'; c.fillRect(Math.round(x - w / 2), Math.round(y - 1), Math.round(w), 3); c.fillRect(Math.round(x - w / 2 + 2), Math.round(y - 2), Math.round(w - 4), 5); }
const INTENT_ICON = {
  atk: ['..1..', '..1..', '..1..', '.111.', '..1..'], heavy: ['1...1', '.1.1.', '..1..', '.1.1.', '1...1'], curse: ['.111.', '1.1.1', '11111', '.1.1.', '.111.'],
  summon: ['..1..', '..1..', '11111', '..1..', '..1..'], guard: ['11111', '1...1', '1...1', '.1.1.', '..1..'], breath: ['..1..', '.11..', '.111.', '11111', '.111.'],
};
function drawIcon(c, map, x, y, col) { c.fillStyle = '#140c1c'; for (let r = 0; r < 5; r++) for (let q = 0; q < 5; q++) if (map[r][q] === '1') c.fillRect(x + q - 1, y + r - 1, 3, 3); c.fillStyle = col; for (let r = 0; r < 5; r++) for (let q = 0; q < 5; q++) if (map[r][q] === '1') c.fillRect(x + q, y + r, 1, 1); }
function bar(c, x, y, w, h, f, col, back = '#2a1d2e') { c.fillStyle = '#140c1c'; c.fillRect(x - 1, y - 1, w + 2, h + 2); c.fillStyle = back; c.fillRect(x, y, w, h); c.fillStyle = col; c.fillRect(x, y, Math.round(w * Math.max(0, Math.min(1, f))), h); c.fillStyle = 'rgba(255,255,255,0.3)'; c.fillRect(x, y, Math.round(w * Math.max(0, Math.min(1, f))), 1); }

function drawBattle(c, dt) {
  const st = STAGES[G.stage]; dI(c, BG[st.bg], 0, 0);
  // 배경 입자
  if (Math.random() < 0.3) { const k = st.bg; if (k === 'forest') FX.spark(rnd(0, LW), rnd(100, 190), { n: 1, ramp: 'wind', spd: 6, grav: -2, life: 2.5, drag: 0.2 }); else if (k === 'volcano') FX.spark(rnd(0, LW), 200, { n: 1, ramp: 'ember', spd: 20, dir: -1.7, grav: -10, life: 2 }); else FX.spark(rnd(0, LW), rnd(0, 140), { n: 1, ramp: 'smoke', spd: 4, grav: 2, life: 3, add: false }); }
  fog(c, st.bg);
  FX.drawUnder(c);
  // 적
  for (const f of D.foes) {
    const gf = G.foes.find(x => x.uid === f.uid); f.enter = Math.max(0, f.enter - dt * 1.6); f.flash = Math.max(0, f.flash - dt); f.sq = Math.max(0, f.sq - dt * 6); f.kx *= Math.pow(0.0001, dt); f.frost = Math.max(0, (f.frost || 0) - dt * 0.6);
    if (f.dead) { f.dead += dt * 1.4; if (f.dead > 1) continue; }
    const bob = Math.round(Math.sin(D.t * 2.5 + f.uid) * 1); const x = f.x + f.kx + (f.lunge || 0) + f.enter * 80, y = f.y - (f.hop || 0) + bob;
    const sq = f.sq ? 1 + 0.35 * f.sq * Math.sin(f.sq * 9) : 1;
    shadow(c, f.x + f.kx, f.y + 1, fw(f) * 0.7);
    const spr = f.flash > 0 ? SPR.foeW[f.key] : (f.rage && Math.sin(D.t * 10) > 0.6 ? SPR.foe[f.key + '_r'] : SPR.foe[f.key]);
    if (f.dead) { // 부서지며 사라짐
      const cv = SPR.foe[f.key], k = fsc(cv), st = cv.hd ? 2 : 1; c.globalAlpha = 1 - f.dead; for (let yy = 0; yy < cv.height; yy += st) c.drawImage(cv, 0, yy, cv.width, st, rr(x - cv.width * k / 2 + (Math.random() - 0.5) * f.dead * 40), rr(y - cv.height * k + yy * k - f.dead * 14 * Math.random()), cv.width * k, st * k); c.globalAlpha = 1;
    } else drawSprite(c, spr, x, y, { sx: fsc(spr) * (1 + (sq - 1) * 0.6), sy: fsc(spr) / (1 + (sq - 1) * 0.6) });
    if (f.frost > 0.05 && !f.dead) { c.globalCompositeOperation = 'lighter'; c.globalAlpha = Math.min(0.6, f.frost * 0.5); drawSprite(c, canvasTint(f.key, '#3a8ad8'), x, y, { sx: fsc(SPR.foe[f.key]), sy: fsc(SPR.foe[f.key]) }); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }
    if (!gf || gf.hp <= 0 || f.dead) continue;
    // 체력 막대, 의도, 카운트, 약점
    const bw = Math.max(24, Math.min(44, fw(f) * 0.8)); const bx = Math.round(f.x - bw / 2), by = Math.round(f.y - fh(f) - 5 + bob);
    f.hpDisp = f.hpDisp == null ? f.hp : f.hpDisp + (f.hp - f.hpDisp) * Math.min(1, dt * 6);
    bar(c, bx, by, bw, 3, f.hpDisp / f.max, '#ffd040'); c.fillStyle = '#e8452a'; c.fillRect(bx, by, Math.round(bw * f.hp / f.max), 3);
    const it = G.intentOf(gf); const ix = Math.round(f.x - 10), iy = Math.round(f.y - fh(f) - 14 + bob);
    drawIcon(c, INTENT_ICON[it] || INTENT_ICON.atk, ix, iy, it === 'heavy' || it === 'breath' ? '#ff5a5a' : it === 'curse' ? '#c89aff' : it === 'guard' ? '#8ab0e0' : '#ffffff');
    drawNum(c, String(Math.max(0, gf.cd)), ix + 12, iy, gf.cd <= 1 ? '#ff5a5a' : '#ffffff', 1);
    const weak = Object.keys(BEATS).find(k => BEATS[k] === gf.el); if (weak) { c.fillStyle = '#140c1c'; c.fillRect(bx + bw + 2, by - 2, 6, 6); c.fillStyle = COLOR_HEX[weak]; c.fillRect(bx + bw + 3, by - 1, 4, 4); }
    if (gf.guard) { c.fillStyle = '#8ab0e0'; c.fillRect(bx - 6, by - 2, 4, 6); }
    if (G.foes[target] === gf) { const a = Math.sin(D.t * 6) > 0; c.fillStyle = a ? '#ffd040' : '#ffffff'; const tx = Math.round(f.x), ty = Math.round(f.y - fh(f) - 22); c.fillRect(tx - 2, ty, 5, 1); c.fillRect(tx - 1, ty + 1, 3, 1); c.fillRect(tx, ty + 2, 1, 1); }
  }
  // 영웅
  for (const h of D.heroes.slice().sort((a, b) => a.y + a.ly - b.y - b.ly)) {
    const gh = G.party.find(p => p.id === h.id); h.flash = Math.max(0, h.flash - dt); h.lunge = Math.max(0, h.lunge - dt * 4); h.kick = Math.max(0, (h.kick || 0) - dt * 30); if (typeof heroSpring === 'function') heroSpring(h, dt);
    if (h.hidden) continue;
    const bob = Math.round(Math.sin(D.t * 3 + h.x) * 1); const x = h.x + h.lx - h.kick + Math.sin(h.lunge * Math.PI) * 6, y = h.y + h.ly + bob;
    shadow(c, h.x + h.lx, h.y + 1, 26);
    if (h.aw) { if (Math.random() < 0.6) FX.spark(x + rnd(-12, 12), y - rnd(0, 40), { n: 1, ramp: COLOR_RAMP[gh.color], spd: 14, grav: -40, life: 0.6, drag: 0.5 }); }
    const W = SPR.weap[h.id]; const swing = W && h.lunge > 0 && !W.w.noSwing ? -Math.sin(h.lunge * Math.PI) * 2.2 : (h.cast ? -0.4 : 0);
    const spr = h.flash > 0 ? SPR.heroW[h.id] : h.aw ? (Math.floor(D.t * 10 + h.x) % 3 === 0 ? SPR.heroAw2[h.id] : SPR.heroAw[h.id]) : SPR.hero[h.id];
    if (h.aw) auraFlames(c, x, y, COLOR_RAMP[gh.color]);
    drawHeroAt(c, h, spr, W, x, y, swing);
    if (gh.awake) { drawNum(c, String(gh.awake - 1 > 0 ? gh.awake - 1 : gh.awake), x + 14, y - 54, COLOR_HEX[gh.color], 1); }
  }
  FX.drawOver(c);
}
function drawHeroAt(c, h, spr, W, x, y, swing) { const base = SPR.hero[h.id];
  if (base.hd) { const p = spr.width > base.width ? 2 : 0; const lean = (h.lean || 0) + (h.lunge > 0 ? Math.sin(h.lunge * Math.PI) * 0.06 : 0); const sq = Math.max(-0.12, Math.min(0.12, h.sq || 0));
    const breath = h.cast || h.lunge > 0 ? 0 : (Math.floor((D.t + h.x * 0.013) * 2.2) % 2) * 0.5; // 숨쉬기: 기기 1px, 계단식
    c.save(); c.translate(rr(x), rr(y)); if (Math.abs(lean) > 0.004) c.rotate(lean); if (Math.abs(sq) > 0.006) c.scale(1 + sq * 0.6, 1 - sq); dI(c, spr, rr(-sw(base) / 2) - p, -sh(base) - p + breath); c.restore(); return; }
  const pad = spr.width > base.width ? 2 : 0; c.save(); c.translate(Math.round(x), Math.round(y)); c.scale(SS, SS); const ox = -Math.round(base.width / 2), oy = -base.height; c.drawImage(spr, ox - pad, oy - pad); c.translate(ox + W.w.hand[0] + 1, oy + W.w.hand[1] + 1); c.rotate(swing + Math.sin(D.t * 3 + h.x) * 0.04); c.drawImage(W.cv, -W.w.px - 1, -W.w.py - 1); c.restore(); }
function auraFlames(c, x, y, ramp) { c.globalCompositeOperation = 'lighter'; for (let i = 0; i < 14; i++) { const ph = (D.t * 1.6 + i * 0.137) % 1; const px = x + Math.sin(i * 2.3 + D.t * 3) * (14 - ph * 6) ; const py = y - ph * 54; const sz = ph < 0.5 ? 3 : ph < 0.8 ? 2 : 1; c.fillStyle = rampAt(ramp, 0.15 + ph * 0.6); c.globalAlpha = 0.85 * (1 - ph); c.fillRect(Math.round(px), Math.round(py), sz, sz + 1); } c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }
function fog(c, bg) { const col = bg === 'volcano' ? '#ff8a4a' : bg === 'castle' ? '#c890d8' : '#a8d8c8'; c.fillStyle = col; for (let k = 0; k < 2; k++) { const y0 = 118 + k * 22; c.globalAlpha = 0.07 + k * 0.03; for (let i = 0; i < 9; i++) { const x = ((i * 47 + D.t * (6 + k * 5)) % (LW + 80)) - 40; c.fillRect(Math.round(x), y0 + (i % 3) * 3, 46, 4); c.fillRect(Math.round(x) + 6, y0 + (i % 3) * 3 - 2, 30, 2); } } c.globalAlpha = 1; }
const tintCache = {}; function canvasTint(key, col) { const k = key + col; if (!tintCache[k]) { const s = SPR.foe[key]; const cv = document.createElement('canvas'); cv.width = s.width; cv.height = s.height; const x = cv.getContext('2d'); x.drawImage(s, 0, 0); x.globalCompositeOperation = 'source-in'; x.fillStyle = col; x.fillRect(0, 0, s.width, s.height); cv.hd = s.hd; tintCache[k] = cv; } return tintCache[k]; }

function drawHud(c) {
  c.fillStyle = '#140c1c'; c.fillRect(0, 196, LW, 30); c.fillStyle = '#24182e'; c.fillRect(0, 197, LW, 28); c.fillStyle = '#3a2a46'; c.fillRect(0, 197, LW, 1);
  const f = D.hpShown / G.maxHp; D.hpLag = D.hpLag == null ? f : D.hpLag + (f - D.hpLag) * 0.06;
  c.fillStyle = '#8c7b58'; c.fillRect(5, 200, 166, 15); c.fillStyle = '#4a3e30'; c.fillRect(6, 201, 164, 13); c.fillStyle = '#c8b080'; c.fillRect(6, 200, 164, 1);
  bar(c, 8, 203, 160, 7, D.hpLag, '#ffffff'); c.fillStyle = f > 0.5 ? '#5ae08a' : f > 0.25 ? '#ffd040' : '#ff4a4a'; c.fillRect(8, 203, Math.round(160 * Math.max(0, f)), 7); c.fillStyle = 'rgba(255,255,255,0.35)'; c.fillRect(8, 203, Math.round(160 * Math.max(0, f)), 2);
  if (D.shieldShown > 0) { c.fillStyle = '#8ab0e0'; c.fillRect(8, 211, Math.round(160 * Math.min(1, D.shieldShown / G.maxHp)), 2); }
  // 영웅 각성 표시 / 색
  D.heroes.forEach((h, i) => { const gh = G.party.find(p => p.id === h.id); const x = 178 + i * 20; c.fillStyle = '#140c1c'; c.fillRect(x - 1, 200, 18, 22); c.fillStyle = gh.awake ? COLOR_HEX[gh.color] : '#3a2a46'; c.fillRect(x, 201, 16, 20); if (SPR.face[h.id]) dI(c, SPR.face[h.id], x, 202, 0.5); else c.drawImage(SPR.hero[h.id], 0, 0, 20, 14, x - 1, 203, 18, 12.6); c.fillStyle = COLOR_HEX[gh.color]; c.fillRect(x, 218, 16, 3); });
  // 판 바탕
  c.fillStyle = '#140c1c'; c.fillRect(0, 226, LW, LH - 226); c.fillStyle = '#1e1428'; c.fillRect(BX - 6, BY - 6, CELL * 6 + 12, CELL * 6 + 12);
  c.fillStyle = '#3a2a46'; c.fillRect(BX - 6, BY - 6, CELL * 6 + 12, 1); c.fillRect(BX - 6, BY - 6, 1, CELL * 6 + 12); c.fillStyle = '#0a0610'; c.fillRect(BX - 6, BY + CELL * 6 + 5, CELL * 6 + 12, 1);
  for (let r = 0; r < 6; r++) for (let q = 0; q < 6; q++) { c.fillStyle = (r + q) % 2 ? '#22182e' : '#281c36'; c.fillRect(BX + q * CELL, BY + r * CELL, CELL, CELL); }
}
function drawBoard(c, dt) {
  const path = drag ? drag.path : null; const inPath = {}; if (path) path.forEach(([r, q], i) => inPath[r + ',' + q] = i + 1);
  c.save(); c.beginPath(); c.rect(BX - 2, BY - 2, CELL * 6 + 4, CELL * 6 + 4); c.clip();
  for (let r = 0; r < 6; r++) for (let q = 0; q < 6; q++) {
    if (D.gone[r + ',' + q]) continue; const b = D.board[r][q];
    if (D.fallV && D.boardY[r][q] < 0) { D.fallV[r][q] += 1400 * dt; D.boardY[r][q] = Math.min(0, D.boardY[r][q] + D.fallV[r][q] * dt); if (D.boardY[r][q] === 0) { D.fallV[r][q] = -D.fallV[r][q] * 0.18; if (Math.abs(D.fallV[r][q]) < 30) D.fallV[r][q] = 0; } }
    else if (D.fallV && D.fallV[r][q] < 0) { D.boardY[r][q] += D.fallV[r][q] * dt; D.fallV[r][q] += 1400 * dt; if (D.boardY[r][q] >= 0) { D.boardY[r][q] = 0; D.fallV[r][q] = 0; } }
    const sel = inPath[r + ',' + q]; const x = BX + q * CELL + 1, y = BY + r * CELL + 1 + Math.round(D.boardY[r][q]) - (sel ? 2 : 0);
    const spr = SPR.rune[b.t] || SPR.rune.stone;
    if (path && !sel && path.length) { const f = D.board[path[0][0]][path[0][1]]; if (b.t !== f.t) c.globalAlpha = 0.45; }
    c.drawImage(spr, x, y); c.globalAlpha = 1;
    if (b.glow) { const tw = (D.t * 2 + r * 0.3 + q * 0.7) % 2; c.globalCompositeOperation = 'lighter'; c.fillStyle = '#fff8d0'; if (tw < 0.4) { const k = Math.round(tw * 10); c.fillRect(x + 22, y + 5 - k, 1, k * 2 + 1); c.fillRect(x + 22 - k, y + 5, k * 2 + 1, 1); } c.globalAlpha = 0.18 + 0.1 * Math.sin(D.t * 5 + q); c.fillRect(x + 2, y + 2, 26, 26); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }
    if (sel) { c.globalCompositeOperation = 'lighter'; c.globalAlpha = 0.35; c.fillStyle = COLOR_HEX[b.t] || '#fff'; c.fillRect(x, y, 30, 30); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }
  }
  c.restore();
  if (path && path.length) { // 이은 선: 빛나는 2겹
    const col = D.board[path[0][0]][path[0][1]].t; const ramp = COLOR_RAMP[col] || 'steel';
    c.globalCompositeOperation = 'lighter';
    for (let i = 0; i < path.length - 1; i++) { const [r0, q0] = path[i], [r1, q1] = path[i + 1]; const x0 = BX + q0 * CELL + 16, y0 = BY + r0 * CELL + 14, x1 = BX + q1 * CELL + 16, y1 = BY + r1 * CELL + 14; FX.line(c, x0, y0, x1, y1, RAMPS[ramp][3], 5); FX.line(c, x0, y0, x1, y1, RAMPS[ramp][1], 2); }
    c.globalCompositeOperation = 'source-over';
    if (Math.random() < 0.5) { const [r, q] = path[path.length - 1]; FX.spark(BX + q * CELL + 16, BY + r * CELL + 14, { n: 1, ramp, spd: 30, life: 0.3, front: 1 }); }
  }
}
function drawTitle(c) { c.drawImage(BG.title, 0, 0); if (Math.random() < 0.5) FX.spark(rnd(0, LW), LH, { n: 1, ramp: 'ember', dir: -1.6, spread: 0.4, spd: 30, grav: -8, life: 4 }); FX.drawUnder(c);
  // 영웅 행렬
  HEROES.forEach((h, i) => { const x = 20 + i * 22, y = 380 + (i % 2) * 6 + Math.round(Math.sin(D.t * 3 + i) * 1); shadow(c, x, y + 1, 12); { const s = SPR.hero[h.id]; if (s.hd) dFoot(c, s, x, y, 0.42); else c.drawImage(s, Math.round(x - 10), Math.round(y - 26)); } });
  FX.drawOver(c); }
function drawSelect(c) {
  c.fillStyle = '#140c1c'; c.fillRect(0, 0, LW, LH); dgradCached(c);
  HEROES.forEach((h, i) => { const col = i % 5, row = Math.floor(i / 5); const x = 10 + col * 45, y = 52 + row * 62; const on = sel.includes(h.id), info = selInfo === h.id;
    c.fillStyle = '#140c1c'; c.fillRect(x - 1, y - 1, 42, 58); c.fillStyle = on ? '#3a2a1a' : '#22182e'; c.fillRect(x, y, 40, 56); c.fillStyle = COLOR_HEX[h.color]; c.fillRect(x, y, 40, 3);
    if (on) { c.fillStyle = '#ffd040'; c.fillRect(x, y + 53, 40, 3); c.fillRect(x, y, 2, 56); c.fillRect(x + 38, y, 2, 56); }
    if (info && !on) { c.fillStyle = '#6a5a7a'; c.fillRect(x, y + 53, 40, 3); }
    const spr = on && !SPR.hero[h.id].hd ? SPR.heroAw[h.id] : SPR.hero[h.id]; const b = on ? Math.round(Math.sin(D.t * 6) * 1) : 0; shadow(c, x + 20, y + 41, 14); if (spr.hd) dFoot(c, spr, x + 20, y + 41 + b, Math.min(0.72, 40 / sw(spr))); else c.drawImage(spr, Math.round(x + 20 - spr.width / 2), Math.round(y + 40 - spr.height + b));
    button('hero:' + h.id, x, y, 40, 56); });
  const h = HEROES.find(x => x.id === selInfo); if (h) { c.fillStyle = '#1e1428'; c.fillRect(8, 182, 224, 154); c.fillStyle = '#140c1c'; c.fillRect(8, 182, 224, 1); if (HIC.aura[h.id]) { const A = HIC.aura[h.id]; dI(c, A, rr(35 - sw(A) / 2), rr(262 - sh(A) / 2)); } else c.drawImage(SPR.heroAw[h.id], 14, 190, SPR.heroAw[h.id].width * 2, SPR.heroAw[h.id].height * 2); const ic = SPR.rune[h.color]; c.drawImage(ic, 200, 188); }
  btn(c, 124, 386, 108, 34, sel.length === 3 ? '#ffd040' : '#4a3a56', sel.length === 3 ? '#b07a1e' : '#2a1d36'); button('go', 124, 386, 108, 34);
  btn(c, 8, 386, 108, 34, '#4a3a5a', '#2a1d36'); button('random', 8, 386, 108, 34);
  sel.forEach((id, i) => { const s = SPR.hero[id]; if (s.hd) dFoot(c, s, 80 + i * 34, 372, 0.5); else c.drawImage(s, 70 + i * 34, 344); });
}
let selBG = null; function dgradCached(c) { if (!selBG) { selBG = document.createElement('canvas'); selBG.width = LW; selBG.height = LH; dgrad(selBG.getContext('2d'), 0, 0, LW, LH, ['#140c1c', '#1e1430', '#24183a', '#1a1028']); } c.drawImage(selBG, 0, 0); }
function drawReward(c, dt) {
  drawBattle(c, dt); drawHud(c); drawBoard(c, dt); c.fillStyle = 'rgba(10,6,16,0.78)'; c.fillRect(0, 0, LW, LH); D.rewardT = (D.rewardT || 0) + dt;
  G.offer.forEach((card, i) => { const k = ease.outBack(Math.min(1, Math.max(0, D.rewardT * 3 - i * 0.3))); const y = 96 + i * 86 + (1 - k) * 60; const x = 20; c.globalAlpha = Math.min(1, k);
    c.fillStyle = '#140c1c'; c.fillRect(x - 1, y - 1, 202, 74); c.fillStyle = '#2a1e36'; c.fillRect(x, y, 200, 72); c.fillStyle = '#3a2a4a'; c.fillRect(x, y, 200, 2);
    const hh = card.hero && HEROES.find(h => h.id === card.hero); c.fillStyle = hh ? COLOR_HEX[hh.color] : '#ffd040'; c.fillRect(x, y, 4, 72);
    if (hh) { const s = SPR.heroAw[hh.id]; if (s.hd) dFoot(c, s, x + 24, y + 56, 0.55); else c.drawImage(s, x + 10, y + 22); } else { const icon = { glow: 'light', heart: 'heart', awake: 'shadow', maxhp: 'shield', startShield: 'shield', crit: 'sword', long: 'wind' }[card.id] || 'light'; c.drawImage(SPR.rune[icon], x + 8, y + 21); }
    c.globalAlpha = 1; button('card:' + i, x, y, 200, 72); });
  if (G.rerolls > 0) { btn(c, 70, 370, 100, 28, '#4a3a5a', '#2a1d36'); button('reroll', 70, 370, 100, 28); }
}
function drawEnd(c, dt) { c.drawImage(BG.title, 0, 0); if (D.victory > 0 && Math.random() < 0.2) FX.spark(rnd(20, 220), rnd(40, 200), { n: 16, ramp: ['light', 'fire', 'water', 'wind'][Math.floor(Math.random() * 4)], spd: 120, life: 0.9 }); FX.drawUnder(c); FX.drawOver(c);
  D.heroes.forEach((h, i) => { const spr = D.victory > 0 ? SPR.heroAw[h.id] : SPR.hero[h.id]; const by = 250 + (D.victory > 0 ? Math.round(Math.abs(Math.sin(D.t * 5 + i)) * -4) : 4); if (spr.hd) dFoot(c, spr, 80 + i * 40, by + 28, 0.7); else c.drawImage(spr, 70 + i * 36, by); });
  btn(c, 60, 330, 120, 32, '#ffd040', '#b07a1e'); button('again', 60, 330, 120, 32); btn(c, 60, 372, 120, 28, '#4a3a5a', '#2a1d36'); button('title', 60, 372, 120, 28); }

// ---------- 글자 층 (화면 해상도, 한글 글꼴) ----------
const FONT = "'Jua', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif", FONT_B = "'Black Han Sans', 'Jua', sans-serif";
function btn(c, x, y, w, h, col, dark) { c.fillStyle = '#140c1c'; c.fillRect(x - 1, y - 1, w + 2, h + 3); c.fillStyle = dark; c.fillRect(x, y + h - 3, w, 3); c.fillStyle = col; c.fillRect(x, y, w, h - 3); c.fillStyle = 'rgba(255,255,255,0.45)'; c.fillRect(x + 2, y + 1, w - 4, 1); c.fillRect(x + 1, y + 2, 1, h - 7); }
function txt(s, x, y, size, col, align = 'center', font = FONT, stroke = '#140c1c', sw = 3) { sc.font = `${size}px ${font}`; sc.textAlign = align; sc.textBaseline = 'middle'; sc.lineJoin = 'round'; if (stroke) { sc.strokeStyle = stroke; sc.lineWidth = sw; sc.strokeText(s, x, y); } sc.fillStyle = col; sc.fillText(s, x, y); }
function wrap(s, max, size, font = FONT) { sc.font = `${size}px ${font}`; const out = []; let line = ''; for (const w of s.split(' ')) { const t = line ? line + ' ' + w : w; if (sc.measureText(t).width > max && line) { out.push(line); line = w; } else line = t; } if (line) out.push(line); return out; }
function drawText(dt) {
  sc.setTransform(K, 0, 0, K, 0, 0);
  const [sx, sy] = FX.shakeOff();
  if (scene === 'title') {
    const pulse = 1 + Math.sin(D.t * 2) * 0.02;
    txt('검의 문장', 120, 118, 44 * pulse, '#ffe08a', 'center', FONT_B, '#3a1408', 6);
    txt('같은 룬을 이어 영웅의 기술을 터뜨리는 턴제 배틀', 120, 152, 10.5, '#e8d8f0', 'center', FONT, '#140c1c', 3);
    btn(sc, 60, 300, 120, 36, '#ffd040', '#b07a1e');
    txt('출정하기', 120, 317, 18, '#3a1408', 'center', FONT, null); button('start', 60, 300, 120, 36);
    if (save.wins) txt('클리어 ' + save.wins + '번', 120, 350, 10, '#c8b8d8');
    txt(AU.muted ? '소리 꺼짐' : '소리 켜짐', 210, 14, 9, '#a898b8'); button('mute', 180, 2, 60, 24);
  } else if (scene === 'select') {
    txt('영웅 3명을 골라요', 120, 22, 17, '#ffe08a', 'center', FONT_B, '#140c1c', 4); txt('같은 색 룬을 이으면 그 색 영웅이 공격해요', 120, 40, 9.5, '#c8b8d8');
    HEROES.forEach((h, i) => { const col = i % 5, row = Math.floor(i / 5); const x = 10 + col * 45, y = 52 + row * 62; txt(h.name, x + 20, y + 47, 9.5, sel.includes(h.id) ? '#ffe08a' : '#ffffff'); });
    const h = HEROES.find(x => x.id === selInfo); if (h) {
      txt(h.title + ' ' + h.name, 62, 196, 14, '#ffffff', 'left', FONT_B); txt(COLOR_KO[h.color] + ' 룬', 196, 198, 9, COLOR_HEX[h.color], 'right');
      const tiers = ['3칸 강화', '4칸 궁극기', '5칸 각성'];
      h.sk.forEach((s, i) => { const y = 228 + i * 34; txt(tiers[i], 62, y, 9, ['#c8d4e8', '#ffd040', '#ff7a9a'][i], 'left'); txt(s.n, 62, y + 13, 12.5, '#ffffff', 'left'); txt(skillDesc(s), 228, y + 13, 8.5, '#b8a8c8', 'right', FONT, null); });
    }
    if (!sel.length) txt('카드를 눌러 3명을 골라요', 120, 360, 11, '#a898b8');
    txt('출정 (' + sel.length + '/3)', 178, 403, 15, sel.length === 3 ? '#3a1408' : '#8a7a96', 'center', FONT, null); txt('무작위', 62, 403, 14, '#e8d8f0', 'center', FONT, null);
  } else if (scene === 'battle' || scene === 'reward') {
    const st = STAGES[G.stage]; txt(st.name, 8 + sx, 12 + sy, 10.5, '#ffffff', 'left'); txt((G.stage + 1) + ' / 9', 232 + sx, 12 + sy, 10, '#c8b8d8', 'right');
    txt(Math.max(0, Math.round(D.hpShown)) + ' / ' + G.maxHp, 88, 217.5, 7.5, '#ffffff', 'center', FONT, '#140c1c', 2.5);
    if (D.shieldShown > 0) txt('보호막 ' + Math.round(D.shieldShown), 166, 217.5, 7.5, '#8ab0e0', 'right', FONT, '#140c1c', 2.5);
    for (const f of D.foes) { const gf = G.foes.find(x => x.uid === f.uid); if (gf && gf.hp > 0 && !f.dead && gf.boss) txt(gf.name, f.x, f.y - fh(f) - 24, 9, '#ffb0b0'); }
    if (drag && drag.path.length) { const p = drag.path; const t = D.board[p[0][0]][p[0][1]].t; const len = p.length; const tier = Math.max(0, Math.min(2, len - 3)); const hero = G.party.find(h => h.color === t);
      const lab = len < 3 ? (3 - len) + '칸 더' : t === 'heart' ? ['회복', '큰 회복 · 빠른 행동', '완전 회복 · 빠른 행동'][tier] : t === 'shield' ? ['방어', '큰 방어 · 빠른 행동', '철벽 · 빠른 행동'][tier] : !hero ? '일제 공격' : [hero.sk[0].n, '궁극기 · ' + hero.sk[1].n, '각성 · ' + hero.sk[2].n][tier];
      const [r, q] = p[p.length - 1]; const lx = Math.min(200, Math.max(40, BX + q * CELL + 16)), ly = BY + r * CELL - 8;
      txt(len + '', lx, ly - 2, 16, COLOR_HEX[t] || '#fff', 'center', FONT_B, '#140c1c', 4); sc.fillStyle = 'rgba(10,6,16,0.55)'; sc.fillRect(0, 178, LW, 16); txt(lab, 120, 186, len >= 5 ? 12 : 10.5, len >= 5 ? '#ff9ab8' : len === 4 ? '#ffe08a' : '#ffffff'); }
    if (D.hint && !busy && !drag) { const a = 0.6 + Math.sin(D.t * 4) * 0.4; sc.globalAlpha = a; sc.fillStyle = 'rgba(10,6,16,0.55)'; sc.fillRect(0, 178, LW, 16); txt('아래 반짝이는 노란 길을 손가락으로 그어 보세요', 120, 186, 9.5, '#ffe08a'); sc.globalAlpha = 1; }
    if (D.chainLabel) { const L = D.chainLabel; L.t += dt; const k = Math.min(1, L.t * 6); if (L.t > 1.1) D.chainLabel = null; else { sc.globalAlpha = Math.min(1, (1.1 - L.t) * 4); txt(L.text, 120, 168 - 6 * k, (14 + L.tier * 4) * (1.4 - 0.4 * k), L.col, 'center', FONT_B, '#140c1c', 5); sc.globalAlpha = 1; } }
    if (scene === 'reward') {
      txt('강화 카드를 1장 골라요', 120, 70, 16, '#ffe08a', 'center', FONT_B, '#140c1c', 4);
      G.offer.forEach((card, i) => { const k = ease.outBack(Math.min(1, Math.max(0, D.rewardT * 3 - i * 0.3))); const y = 96 + i * 86 + (1 - k) * 60; sc.globalAlpha = Math.min(1, Math.max(0, k)); txt(card.n, 58, y + 22, 13, '#ffffff', 'left'); wrap(card.d, 150, 9.5).forEach((l, j) => txt(l, 58, y + 40 + j * 13, 9.5, '#c8b8d8', 'left', FONT, null)); const n = G.up[card.key] || 0; if (n) txt('보유 ' + n, 214, y + 12, 8, '#ffd040', 'right', FONT, null); sc.globalAlpha = 1; });
      if (G.rerolls > 0) txt('다시 뽑기 (' + G.rerolls + ')', 120, 384, 11, '#e8d8f0', 'center', FONT, null);
      txt('싸움 사이에 체력을 40% 회복했어요', 120, 412, 9, '#8ad8a8');
    }
  } else if (scene === 'end') {
    txt(D.victory > 0 ? '흑룡을 쓰러뜨렸다!' : '원정 실패', 120, 120, 26, D.victory > 0 ? '#ffe08a' : '#ff8a8a', 'center', FONT_B, '#140c1c', 5);
    txt(D.victory > 0 ? '왕국에 평화가 돌아왔어요' : STAGES[G.stage].name + '에서 쓰러졌어요', 120, 150, 11, '#e8d8f0');
    txt('이은 횟수 ' + G.stats.turns + ' · 받은 피해 ' + G.stats.dmgTaken, 120, 170, 9.5, '#b8a8c8');
    txt('다시 도전', 120, 346, 15, '#3a1408', 'center', FONT, null); txt('처음으로', 120, 386, 12, '#e8d8f0', 'center', FONT, null);
  }
  // 이펙트 글자 (배너·컷인·피해 숫자는 저해상도)
  for (const e of FX.S.list) {
    const t = Math.min(1, e.age / e.life);
    if (e.t === 'banner') {
      if (e.stamp) { const k = t < 0.15 ? 2.2 - 1.2 * ease.out(t / 0.15) : 1; const a = t > 0.8 ? (1 - t) / 0.2 : 1; sc.globalAlpha = a;
        if (FX.S.chroma > 0) { txt(e.text, 120 - 3, e.y, 62 * k, 'rgba(255,40,80,0.8)', 'center', FONT_B, null); txt(e.text, 120 + 3, e.y, 62 * k, 'rgba(40,200,255,0.8)', 'center', FONT_B, null); }
        txt(e.text, 120, e.y, 62 * k, e.col, 'center', FONT_B, '#140c1c', 7); txt(e.text, 120, e.y, 62 * k, '#ffffff', 'center', FONT_B, null); sc.globalAlpha = a * 0.85; txt(e.text, 120, e.y + 1, 62 * k, e.col, 'center', FONT_B, null);
        if (e.sub) txt(e.sub, 120, e.y + 34, 12, '#ffffff'); sc.globalAlpha = 1; }
      else if (e.cut) { const k = t < 0.15 ? ease.outBack(t / 0.15) : 1; const a = t > 0.8 ? (1 - t) / 0.2 : 1; sc.globalAlpha = a; txt(e.text, 120 + (1 - k) * 80, e.y + 16, 22, '#ffffff', 'center', FONT_B, '#140c1c', 6); sc.globalAlpha = 1; }
      else { if (e.dy == null) { e.dy = 0; for (const o of FX.S.list) if (o !== e && o.t === 'banner' && !o.stamp && !o.cut && o.dy != null && Math.abs((o.y - o.dy) - (e.y - e.dy)) < 13 && Math.abs((o.x || 120) - (e.x || 120)) < 70) e.dy += 14; } const a = t > 0.7 ? (1 - t) / 0.3 : 1; sc.globalAlpha = a; txt(e.text, e.x || 120, e.y - e.dy - t * 8, e.small ? 11 : 20, e.col, 'center', e.small ? FONT : FONT_B, '#140c1c', e.small ? 3 : 5); sc.globalAlpha = 1; }
    }
  }
  if (D.banner) { const B = D.banner; B.t += dt; const t = B.t / B.life; if (t >= 1) D.banner = null; else { const a = t < 0.15 ? t / 0.15 : t > 0.75 ? (1 - t) / 0.25 : 1; sc.globalAlpha = a; sc.fillStyle = 'rgba(10,6,16,0.6)'; sc.fillRect(0, 74, LW, 50); txt(B.text, 120, 92, 22, '#ffe08a', 'center', FONT_B, '#140c1c', 5); if (B.sub) txt(B.sub, 120, 112, 10, '#e8d8f0'); sc.globalAlpha = 1; } }
  sc.setTransform(1, 0, 0, 1, 0, 0);
}
function skillDesc(s) { const k = { single: '한 명', aoe: '전체', multi: s.hits + '연타', chain: '연쇄' }[s.k] || ''; const ex = []; if (s.heal) ex.push('회복'); if (s.shield) ex.push('보호막'); if (s.freeze) ex.push('동결'); if (s.bind) ex.push('묶기'); if (s.drain) ex.push('흡혈'); if (s.crit) ex.push('치명타'); if (s.rage) ex.push('분노'); return [k, ...ex].join(' · '); }

const HERO_BAND = { adel: '#1a1a3e', elis: '#5a2a4a', luka: '#3a0a1e', bron: '#4a160c', seryl: '#0e2a4e', zero: '#10204a', fin: '#143a20', mora: '#1a3a16', kai: '#1e0a36', morgan: '#2a0c0c' }; // 영웅마다 컷인 띠 색
// 컷인 띠 (저해상도에 그림)
function drawCutins(c) { for (const e of FX.S.list) { if (e.t !== 'cutin') continue; const t = Math.min(1, e.age / e.life); const open = t < 0.12 ? ease.out(t / 0.12) : t > 0.85 ? 1 - (t - 0.85) / 0.15 : 1; const h = Math.round(64 * open); if (h < 1) continue; const y = 96 - (h >> 1);
  c.fillStyle = '#140c1c'; c.fillRect(0, y - 2, LW, h + 4); c.fillStyle = HERO_BAND[e.spr] || RAMPS[e.ramp][4]; c.fillRect(0, y, LW, h); c.fillStyle = RAMPS[e.ramp][3]; for (let i = 0; i < 18; i++) { const lx = ((i * 53 - e.age * 600) % (LW + 40) + LW + 40) % (LW + 40) - 20; c.fillRect(Math.round(lx), y + (i * 7) % Math.max(1, h), 24 + (i % 3) * 10, 1); }
  c.fillStyle = RAMPS[e.ramp][2]; c.fillRect(0, y, LW, 1); c.fillRect(0, y + h - 1, LW, 1);
  if (e.spr && HIC.cut[e.spr]) { const A = HIC.cut[e.spr], aw = sw(A), ah = sh(A); const sx = rr(-aw + (aw + 26) * ease.out(Math.min(1, t * 5)) + t * 12); c.save(); c.beginPath(); c.rect(0, y, LW, h); c.clip(); dI(c, A, sx, rr(y + h / 2 - ah * 0.36)); c.fillStyle = RAMPS[e.ramp][1]; c.fillRect(sx + aw, y, 1, h); c.fillStyle = '#140c1c'; c.fillRect(sx + aw + 1, y, 1, h); c.restore(); }
  else if (e.spr && SPR.heroAw[e.spr]) { const s = SPR.heroAw[e.spr]; const k = 3; const sx = -60 + 100 * ease.out(Math.min(1, t * 5)) + t * 10; c.save(); c.beginPath(); c.rect(0, y, LW, h); c.clip(); c.drawImage(s, Math.round(sx), Math.round(y + h - s.height * k * 0.72), s.width * k, s.height * k); c.restore(); } } }
function drawNums(c) { for (const e of FX.S.list) { if (e.t !== 'num') continue; const t = Math.min(1, e.age / e.life); const k = t < 0.12 ? 1 + (1 - t / 0.12) * 0.8 : 1; const y = e.y - ease.out(t) * 12; if (t > 0.75 && Math.random() < 0.3) continue; drawNum(c, e.v, e.x, y, e.col, Math.round((e.big ? 3 : 2) * k)); } }

// ---------- 화면 맞추기 / 반복 ----------
function fit() { const vw = window.innerWidth, vh = window.innerHeight; let s = Math.min(vw / LW, vh / LH); if (s >= 2) s = Math.floor(s * 2) / 2; const cw = Math.floor(LW * s), ch = Math.floor(LH * s); scr.style.width = cw + 'px'; scr.style.height = ch + 'px'; const dpr = Math.min(3, window.devicePixelRatio || 1); scr.width = Math.round(cw * dpr); scr.height = Math.round(ch * dpr); K = scr.width / LW; }
window.addEventListener('resize', fit);
let last = performance.now();
function frame(now) {
  const dtReal = Math.min(0.05, (now - last) / 1000); last = now; const dt = FX.update(dtReal); D.t += dt;
  for (const w of waits) w.t -= dt; const done = waits.filter(w => w.t <= 0); waits = waits.filter(w => w.t > 0); done.forEach(w => w.r());
  BUTTONS.length = 0; lc.setTransform(RES, 0, 0, RES, 0, 0); lc.imageSmoothingEnabled = false; t1.imageSmoothingEnabled = false; t2.imageSmoothingEnabled = false; lc.clearRect(0, 0, LW, LH);
  const [ox, oy] = FX.shakeOff(); lc.save(); lc.translate(ox, oy);
  if (FX.S.zoom > 0) { const z = 1 + FX.S.zoom; lc.translate(FX.S.zoomX, FX.S.zoomY); lc.scale(z, z); lc.translate(-FX.S.zoomX, -FX.S.zoomY); }
  if (scene === 'title') drawTitle(lc); else if (scene === 'select') drawSelect(lc); else if (scene === 'battle') { drawBattle(lc, dt); } else if (scene === 'reward') drawReward(lc, dt); else if (scene === 'end') drawEnd(lc, dt);
  lc.restore();
  if (scene === 'battle') { // 화면 효과는 전투 장면 위, 판 아래 경계에서
    if (FX.S.tintA > 0) { lc.globalCompositeOperation = 'lighter'; lc.globalAlpha = FX.S.tintA * 0.5; lc.fillStyle = FX.S.tint; lc.fillRect(0, 0, LW, 196); lc.globalAlpha = 1; lc.globalCompositeOperation = 'source-over'; }
    if (FX.S.dim > 0) { lc.fillStyle = 'rgba(8,4,14,' + FX.S.dim.toFixed(3) + ')'; lc.fillRect(0, 0, LW, 196); lc.save(); lc.translate(ox, oy); drawFxTop(lc); lc.restore(); }
    lc.save(); lc.translate(0, 0); drawHud(lc); drawBoard(lc, dt); lc.restore();
    if (FX.S.box > 0) { const bh = Math.round(16 * FX.S.box); lc.fillStyle = '#05030a'; lc.fillRect(0, 0, LW, bh); lc.fillRect(0, 196 - bh, LW, bh); }
    drawCutins(lc); lc.save(); lc.translate(ox, oy); drawNums(lc); lc.restore();
  } else if (scene === 'reward') { }
  else { drawNums(lc); }
  // 화면으로 확대
  sc.setTransform(1, 0, 0, 1, 0, 0); sc.imageSmoothingEnabled = false; sc.globalCompositeOperation = 'source-over';
  if (FX.S.chroma > 0) { sc.fillStyle = '#000'; sc.fillRect(0, 0, scr.width, scr.height); t1.globalCompositeOperation = 'source-over'; t1.clearRect(0, 0, tmp1.width, tmp1.height); t1.drawImage(low, 0, 0); t1.globalCompositeOperation = 'multiply'; t1.fillStyle = '#ff0000'; t1.fillRect(0, 0, tmp1.width, tmp1.height); t2.globalCompositeOperation = 'source-over'; t2.clearRect(0, 0, tmp2.width, tmp2.height); t2.drawImage(low, 0, 0); t2.globalCompositeOperation = 'multiply'; t2.fillStyle = '#00ffff'; t2.fillRect(0, 0, tmp2.width, tmp2.height);
    const o = Math.round(2 * K); sc.drawImage(tmp1, -o, 0, scr.width, scr.height); sc.globalCompositeOperation = 'lighter'; sc.drawImage(tmp2, o, 0, scr.width, scr.height); sc.globalCompositeOperation = 'source-over'; }
  else sc.drawImage(low, 0, 0, scr.width, scr.height);
  if (FX.S.flash > 0) { sc.globalAlpha = Math.min(1, FX.S.flash * 30) * 0.85; sc.fillStyle = FX.S.flashCol; sc.fillRect(0, 0, scr.width, scr.height); sc.globalAlpha = 1; }
  if (FX.S.invert > 0) { sc.globalCompositeOperation = 'difference'; sc.fillStyle = '#ffffff'; sc.fillRect(0, 0, scr.width, scr.height); sc.globalCompositeOperation = 'source-over'; }
  drawText(dt);
  requestAnimationFrame(frame);
}
function drawFxTop(c) { // 어두워진 뒤에도 기술 주인공·이펙트는 밝게
  for (const h of D.heroes) { if (h.cast || h.lunge > 0 || h.aw || h.focus) { const spr = h.aw ? SPR.heroAw[h.id] : SPR.hero[h.id]; if (!h.hidden) drawHeroAt(c, h, spr, SPR.weap[h.id], h.x + h.lx, h.y + h.ly, 0); } }
  for (const f of D.foes) { if (f.dead) continue; c.globalAlpha = 0.55; drawSprite(c, SPR.foe[f.key], f.x + f.kx + (f.lunge || 0), f.y, { sx: fsc(SPR.foe[f.key]), sy: fsc(SPR.foe[f.key]) }); c.globalAlpha = 1; }
  FX.drawUnder(c); FX.drawOver(c);
}
// 시작
loadHI(() => { buildArt(); buildBG(); fit(); requestAnimationFrame(frame); });
window.__bb = { goStage: (i) => { G.startStage(i); G.events.length = 0; setupStage(); }, HEROES, get G() { return G; }, get scene() { return scene; }, get busy() { return busy; }, D, startRun: (p) => { party = p; startRun(); }, playEvents, R, onButton, best: () => { if (!G) return null; const save = G.board; G.board = D.board; let bestP = null, sc = -1; for (const g of G.groups()) { if (g.cells.length < 3 || g.t === 'stone') continue; const p = G.longestPath(g.cells, 2000); const own = G.party.some(h => h.color === g.t); const v = p.length * 10 + (own ? 15 : 0) + (g.t === 'heart' && G.hp < G.maxHp * 0.4 ? 40 : 0); if (v > sc) { sc = v; bestP = p; } } G.board = save; return bestP; } };
})();
