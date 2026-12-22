// 검의 문장 — 게임 규칙 (그리기와 분리, Node에서 시뮬레이션 가능)
(function (root) {
'use strict';
const COLORS = ['fire', 'water', 'wind', 'light', 'shadow'];
const COLOR_KO = { sword: '검', fire: '불', water: '물', wind: '바람', light: '빛', shadow: '그림자', heart: '하트', shield: '방패', stone: '돌' };
// 상성: 키가 값에게 강함
const BEATS = { fire: 'wind', wind: 'water', water: 'fire', light: 'shadow', shadow: 'light' };
const W = 6, H = 6;

function rng(seed) { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }

// 영웅: atk = 3칸 기본 피해. sk[0]=강화(3칸) sk[1]=궁극기(4칸) sk[2]=각성(5칸+)
const HEROES = [
  { id: 'adel', name: '루나', title: '별의 마녀', color: 'light', atk: 34, sk: [
    { n: '별빛 일격', k: 'single', m: 1.0, heal: 0.03, fx: 'holySlash' },
    { n: '월광 기둥', k: 'single', m: 2.4, fx: 'pillar' },
    { n: '은하 강림', k: 'aoe', m: 3.2, heal: 0.12, fx: 'archangel' }] },
  { id: 'elis', name: '리라', title: '음유시인', color: 'light', atk: 22, sk: [
    { n: '치유의 노래', k: 'single', m: 0.8, heal: 0.07, fx: 'healLight' },
    { n: '수호의 화음', k: 'single', m: 1.4, shield: 0.22, heal: 0.06, fx: 'sanctuary' },
    { n: '천상의 합창', k: 'aoe', m: 2.0, heal: 0.35, shield: 0.2, fx: 'miracle' }] },
  { id: 'luka', name: '벨라', title: '화염 소환사', color: 'fire', atk: 26, sk: [
    { n: '지옥불 구체', k: 'aoe', m: 0.85, fx: 'fireball' },
    { n: '악마의 유성', k: 'aoe', m: 1.8, fx: 'meteor' },
    { n: '불새 소환', k: 'aoe', m: 2.9, fx: 'phoenix' }] },
  { id: 'bron', name: '드락', title: '용기사', color: 'fire', atk: 36, sk: [
    { n: '용창 회전', k: 'single', m: 1.0, rage: 1, fx: 'axeSpin' },
    { n: '화룡 일격', k: 'single', m: 2.3, rage: 1.5, fx: 'rageStrike' },
    { n: '용의 광란', k: 'multi', hits: 5, m: 0.8, rage: 1.5, fx: 'bloodFrenzy' }] },
  { id: 'seryl', name: '세릴', title: '서리 궁수', color: 'water', atk: 24, sk: [
    { n: '얼음 화살', k: 'single', m: 1.0, fx: 'iceSpear' },
    { n: '눈보라 화살비', k: 'aoe', m: 1.3, freeze: 1, fx: 'blizzard' },
    { n: '영원한 겨울', k: 'aoe', m: 2.4, freeze: 2, fx: 'eternalWinter' }] },
  { id: 'zero', name: '제로', title: '번개 검사', color: 'water', atk: 30, sk: [
    { n: '뇌전 베기', k: 'chain', m: 0.9, fx: 'chainLightning' },
    { n: '천둥 내려찍기', k: 'single', m: 2.5, fx: 'thunder' },
    { n: '뇌신 강림', k: 'multi', hits: 7, m: 0.62, fx: 'thunderGod' }] },
  { id: 'fin', name: '게일', title: '바람 검사', color: 'wind', atk: 30, sk: [
    { n: '질풍 3연참', k: 'multi', hits: 3, m: 0.42, fx: 'tripleShot' },
    { n: '칼바람 폭우', k: 'aoe', m: 1.6, fx: 'arrowRain' },
    { n: '폭풍 일섬', k: 'single', m: 4.0, pierce: 1, fx: 'galeArrow' }] },
  { id: 'mora', name: '모라', title: '약초 마법사', color: 'wind', atk: 22, sk: [
    { n: '덩굴 묶기', k: 'single', m: 0.8, bind: 1, heal: 0.05, fx: 'vines' },
    { n: '세계수의 축복', k: 'aoe', m: 1.2, heal: 0.16, fx: 'worldTree' },
    { n: '대지 거인', k: 'aoe', m: 2.4, heal: 0.15, bind: 1, fx: 'earthGiant' }] },
  { id: 'kai', name: '녹스', title: '공허 술사', color: 'shadow', atk: 33, sk: [
    { n: '공허의 손길', k: 'single', m: 1.0, critUp: 0.25, fx: 'shadowStrike' },
    { n: '천 개의 공허 조각', k: 'multi', hits: 6, m: 0.42, critUp: 0.25, fx: 'thousandBlades' },
    { n: '공허의 문', k: 'single', m: 3.6, crit: 1, fx: 'darkLord' }] },
  { id: 'morgan', name: '모르간', title: '흑요석 기사', color: 'shadow', atk: 30, sk: [
    { n: '저주 베기', k: 'single', m: 1.0, drain: 0.2, fx: 'curseSlash' },
    { n: '영혼 흡수', k: 'single', m: 2.1, drain: 0.45, fx: 'soulDrain' },
    { n: '망령 군단', k: 'aoe', m: 2.5, drain: 0.3, fx: 'wraithLegion' }] },
];

// 적: hp, atk, cd(행동 간격), weak(약점 색), pat(행동 순서)
const ENEMIES = {
  goblin:   { name: '고블린', hp: 140, atk: 18, cd: 2, el: 'wind', pat: ['atk', 'atk', 'heavy'] },
  wolf:     { name: '잿빛 늑대', hp: 120, atk: 22, cd: 1, el: 'wind', pat: ['atk', 'atk', 'atk', 'heavy'] },
  orc:      { name: '오크 족장', hp: 620, atk: 34, cd: 2, el: 'fire', boss: 1, pat: ['atk', 'guard', 'heavy', 'atk', 'curse'] },
  skeleton: { name: '해골 병사', hp: 260, atk: 28, cd: 2, el: 'shadow', pat: ['atk', 'curse', 'atk', 'heavy'] },
  gargoyle: { name: '가고일', hp: 340, atk: 30, cd: 3, el: 'water', pat: ['guard', 'heavy', 'atk'] },
  lich:     { name: '리치 왕', hp: 1050, atk: 36, cd: 2, el: 'shadow', boss: 1, pat: ['curse', 'atk', 'summon', 'heavy', 'atk'] },
  imp:      { name: '화염 임프', hp: 280, atk: 30, cd: 2, el: 'fire', pat: ['atk', 'atk', 'curse', 'atk'] },
  wyvern:   { name: '와이번', hp: 560, atk: 42, cd: 2, el: 'wind', pat: ['atk', 'heavy', 'atk', 'guard'] },
  dragon:   { name: '흑룡 바르가스', hp: 2000, atk: 50, cd: 2, el: 'fire', boss: 1, pat: ['atk', 'curse', 'heavy', 'atk', 'summon', 'breath'] },
};
const STAGES = [
  { name: '어두운 숲 1', bg: 'forest', foes: ['goblin', 'goblin'] },
  { name: '어두운 숲 2', bg: 'forest', foes: ['wolf', 'goblin', 'wolf'] },
  { name: '숲의 왕좌', bg: 'forest', foes: ['orc'], boss: 1 },
  { name: '버려진 성 1', bg: 'castle', foes: ['skeleton', 'skeleton'] },
  { name: '버려진 성 2', bg: 'castle', foes: ['gargoyle', 'skeleton', 'gargoyle'] },
  { name: '망자의 옥좌', bg: 'castle', foes: ['lich'], boss: 1 },
  { name: '화산 요새 1', bg: 'volcano', foes: ['imp', 'imp', 'imp'] },
  { name: '화산 요새 2', bg: 'volcano', foes: ['wyvern', 'imp'] },
  { name: '흑룡의 둥지', bg: 'volcano', foes: ['dragon'], boss: 1 },
];
const SUMMON = { lich: 'skeleton', dragon: 'imp' };

const UPGRADES = [
  { id: 'heroDmg', n: '{h}의 힘', d: '{h} 피해 +25%', hero: 1 },
  { id: 'heroAwake', n: '{h}의 각성 문장', d: '{h}의 궁극기·각성 피해 +35%', hero: 1 },
  { id: 'glow', n: '룬 세공', d: '빛나는 룬 확률 +6%' },
  { id: 'heart', n: '생명의 성배', d: '하트 회복 +40%' },
  { id: 'awake', n: '각성의 서', d: '각성 지속 +1턴, 각성 중 피해 +20%' },
  { id: 'maxhp', n: '수호의 갑주', d: '최대 체력 +20%, 바로 그만큼 회복' },
  { id: 'startShield', n: '선제 방벽', d: '싸움 시작마다 보호막 (최대 체력 25%)' },
  { id: 'crit', n: '예리한 칼끝', d: '치명타 확률 +8%, 치명타 피해 +25%' },
  { id: 'long', n: '연결의 대가', d: '5칸부터 칸마다 피해 +15% 추가' },
];

function createGame(opt) {
  const R = rng(opt.seed || 1);
  const party = opt.party.map(id => Object.assign({}, HEROES.find(h => h.id === id), { awake: 0, dmgUp: 0, tierUp: 0 }));
  const cols = [...new Set(party.map(h => h.color))];
  // 판은 늘 6종: 같은 색 영웅이 있어도 빈 자리를 주인 없는 색으로 채움 (쉬워지는 꼼수 막기)
  for (const c of COLORS) if (cols.length < 3 && !cols.includes(c)) cols.push(c);
  const types = cols.concat(['sword', 'heart', 'shield']);
  const G = {
    R, party, cols, types, board: [], stage: 0, foes: [], maxHp: 500, hp: 500, shield: 0,
    up: {}, rerolls: 2, glowP: 0.08, critP: 0.05, critM: 1.5, turn: 0, over: 0, log: [], events: [], stats: { chains: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], turns: 0, dmgTaken: 0 },
  };
  G.weights = types.map(t => (t === 'heart' ? 0.75 : t === 'shield' ? 0.55 : t === 'sword' ? 0.9 : 1));
  function upN(id) { return G.up[id] || 0; }
  function randType() {
    const ws = G.weights; let s = 0; for (const w of ws) s += w; let x = R() * s;
    for (let i = 0; i < ws.length; i++) { x -= ws[i]; if (x <= 0) return types[i]; } return types[0];
  }
  function newBlock() { return { t: randType(), glow: R() < G.glowP + 0.06 * upN('glow'), id: (G._bid = (G._bid || 0) + 1) }; }
  function fillBoard() { G.board = []; for (let r = 0; r < H; r++) { G.board.push([]); for (let c = 0; c < W; c++) G.board[r].push(newBlock()); } if (!hasMove()) fillBoard(); }

  function startStage(i) {
    G.stage = i; const st = STAGES[i];
    G.foes = st.foes.map((k, j) => makeFoe(k, j));
    G.shield = upN('startShield') ? Math.round(G.maxHp * 0.25) : 0;
    G.events.push({ e: 'stage', i });
  }
  function makeFoe(k, slot) { const d = ENEMIES[k]; return { key: k, name: d.name, maxHp: d.hp, hp: d.hp, atk: d.atk, el: d.el, boss: !!d.boss, pat: d.pat, pi: 0, cd: d.cd + (slot % 2), cdMax: d.cd, guard: 0, phase: 1, slot, uid: (G._fid = (G._fid || 0) + 1) }; }

  const N8 = opt.diag ? [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]] : [[-1, 0], [1, 0], [0, -1], [0, 1]];
  function adj(a, b) { const dr = Math.abs(a[0] - b[0]), dc = Math.abs(a[1] - b[1]); return opt.diag ? Math.max(dr, dc) === 1 : dr + dc === 1; }
  function canLink(path, cell) {
    const [r, c] = cell; const b = G.board[r] && G.board[r][c]; if (!b || b.t === 'stone') return false;
    if (!path.length) return true;
    const f = G.board[path[0][0]][path[0][1]];
    if (b.t !== f.t) return false;
    if (path.some(p => p[0] === r && p[1] === c)) return false;
    return adj(path[path.length - 1], cell);
  }
  // 같은 색 연결 덩어리 크기 (최장 경로의 상한, 봇 평가용)
  function groups() {
    const seen = {}; const out = [];
    for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
      const b = G.board[r][c]; if (b.t === 'stone' || seen[r * W + c]) continue;
      const q = [[r, c]]; seen[r * W + c] = 1; const cells = [];
      while (q.length) { const p = q.pop(); cells.push(p); for (const d of N8) { const rr = p[0] + d[0], cc = p[1] + d[1]; if (rr < 0 || cc < 0 || rr >= H || cc >= W || seen[rr * W + cc]) continue; const o = G.board[rr][cc]; if (o.t !== b.t) continue; seen[rr * W + cc] = 1; q.push([rr, cc]); } }
      out.push({ t: b.t, cells });
    }
    return out;
  }
  // 덩어리 안에서 긴 경로 찾기 (깊이 우선, 탐색 예산 제한)
  function longestPath(cells, budget = 4000) {
    const set = new Set(cells.map(p => p[0] * W + p[1])); let best = []; let n = 0;
    const used = new Set();
    function dfs(path) {
      if (++n > budget) return; if (path.length > best.length) best = path.slice(); if (best.length === cells.length) return;
      const [r, c] = path[path.length - 1];
      for (const d of N8) { const k = (r + d[0]) * W + (c + d[1]); if (r + d[0] < 0 || r + d[0] >= H || c + d[1] < 0 || c + d[1] >= W) continue; if (!set.has(k) || used.has(k)) continue; used.add(k); path.push([r + d[0], c + d[1]]); dfs(path); path.pop(); used.delete(k); }
    }
    for (const s of cells) { used.clear(); used.add(s[0] * W + s[1]); dfs([s]); if (best.length === cells.length || n > budget) break; }
    return best;
  }
  function hasMove() { return groups().some(g => g.cells.length >= 3); }
  function shuffle() {
    const all = []; for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) all.push(G.board[r][c]);
    for (let k = 0; k < 30; k++) { for (let i = all.length - 1; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [all[i], all[j]] = [all[j], all[i]]; }
      for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) G.board[r][c] = all[r * W + c]; if (hasMove()) return; }
    fillBoard();
  }

  function tierOf(len, hero) { const t = len - 3 + (hero ? hero.tierUp : 0); return Math.max(0, Math.min(2, t)); }
  function aliveFoes() { return G.foes.filter(f => f.hp > 0); }
  function pickTarget(ti) { const a = aliveFoes(); if (!a.length) return null; const t = G.foes[ti]; if (t && t.hp > 0) return t; return a.slice().sort((x, y) => x.cd - y.cd || x.hp - y.hp)[0]; }

  function dealDamage(foe, amt, color, crit, src) {
    let m = 1; if (BEATS[color] === foe.el) m = 1.5; else if (BEATS[foe.el] === color) m = 0.75;
    let dmg = Math.round(amt * m * (foe.guard ? 0.5 : 1));
    foe.hp = Math.max(0, foe.hp - dmg);
    G.events.push({ e: 'hit', foe: foe.uid, dmg, crit, weak: m > 1, resist: m < 1, color, src });
    if (foe.boss && foe.phase === 1 && foe.hp > 0 && foe.hp <= foe.maxHp / 2) { foe.phase = 2; foe.cdMax = Math.max(1, foe.cdMax - 1); G.events.push({ e: 'phase', foe: foe.uid }); }
    if (foe.hp <= 0) G.events.push({ e: 'kill', foe: foe.uid });
    return dmg;
  }

  // 플레이어가 경로를 이었을 때
  function play(path, targetIdx) {
    if (G.over || path.length < 3) return false;
    const first = G.board[path[0][0]][path[0][1]]; const type = first.t; const len = path.length;
    const glow = path.some(p => G.board[p[0]][p[1]].glow);
    G.turn++; G.stats.turns++; G.stats.chains[Math.min(len, 36)]++;
    G.events.push({ e: 'chain', type, len, path: path.map(p => p.slice()), glow });
    const lenBonus = 1 + 0.15 * Math.max(0, len - 5) + 0.15 * upN('long') * Math.max(0, len - 4);
    if (type === 'heart') {
      const pct = [0.09, 0.15, 0.24][tierOf(len)] + 0.03 * Math.max(0, len - 5);
      heal(Math.round(G.maxHp * pct * (1 + 0.4 * upN('heart'))), 'heart');
    } else if (type === 'shield') {
      const pct = [0.12, 0.2, 0.32][tierOf(len)] + 0.03 * Math.max(0, len - 5);
      G.shield += Math.round(G.maxHp * pct); G.events.push({ e: 'shield', amt: G.shield });
    } else if (type === 'sword' || !G.party.some(h => h.color === type)) {
      const m = [0.45, 0.8, 1.25][tierOf(len)] * lenBonus * (type === 'sword' ? 1 : 0.6); const tgt = pickTarget(targetIdx);
      G.events.push({ e: 'skill', hero: 'party', tier: tierOf(len), name: '일제 공격', fx: 'partyStrike' });
      for (const h of G.party) { const t = pickTarget(targetIdx); if (!t) break; const c = glow || R() < G.critP + 0.08 * upN('crit'); dealDamage(t, h.atk * (1 + 0.25 * h.dmgUp) * m * (h.awake ? 1.3 : 1) * (c ? G.critM + 0.25 * upN('crit') : 1), h.color, c, h.id); }
    } else {
      const heroes = G.party.filter(h => h.color === type);
      for (const h of heroes) {
        let tier = tierOf(len, h);
        const awakening = tier === 2;
        if (awakening && !h.awake) G.events.push({ e: 'awaken', hero: h.id });
        if (awakening) h.awake = 3 + upN('awake') + 1; // +1: 이번 턴 끝에 1 줄어듦
        const sk = h.sk[tier];
        const awM = h.awake ? 1.6 + 0.2 * upN('awake') : 1;
        const rage = sk.rage ? 1 + (1 - G.hp / G.maxHp) * 1.5 * sk.rage : 1;
        let base = h.atk * (1 + 0.25 * h.dmgUp) * (tier ? 1 + 0.35 * (h.ultUp || 0) : 1) * sk.m * lenBonus * awM * rage;
        const crit = () => sk.crit || (h.id === 'kai' && h.awake && tier < 2) || glow || R() < G.critP + 0.08 * upN('crit') + (sk.critUp || 0);
        const critM = G.critM + 0.25 * upN('crit');
        G.events.push({ e: 'skill', hero: h.id, tier, name: sk.n, fx: sk.fx, awake: !!h.awake });
        let total = 0;
        const tgt = pickTarget(targetIdx);
        if (!tgt) break;
        if (sk.k === 'single') { const c = crit(); total += dealDamage(tgt, base * (c ? critM : 1) * (sk.pierce ? 1 : 1), type, c, h.id); if (sk.pierce) for (const f of aliveFoes()) if (f !== tgt) total += dealDamage(f, base * 0.5, type, false, h.id); }
        else if (sk.k === 'aoe') { for (const f of aliveFoes()) { const c = crit(); total += dealDamage(f, base * (c ? critM : 1), type, c, h.id); } }
        else if (sk.k === 'multi') { for (let i = 0; i < sk.hits; i++) { const t = pickTarget(targetIdx); if (!t) break; const c = crit(); total += dealDamage(t, base * (c ? critM : 1), type, c, h.id); } }
        else if (sk.k === 'chain') { let m = 1; const order = [tgt].concat(aliveFoes().filter(f => f !== tgt)); for (const f of order) { const c = crit(); total += dealDamage(f, base * m * (c ? critM : 1), type, c, h.id); m *= 0.7; } }
        if (sk.heal) heal(Math.round(G.maxHp * sk.heal * (h.awake ? 1.3 : 1)), h.id);
        if (sk.shield) { G.shield += Math.round(G.maxHp * sk.shield); G.events.push({ e: 'shield', amt: G.shield }); }
        if (sk.drain) heal(Math.round(total * sk.drain), h.id);
        if (sk.freeze) for (const f of aliveFoes()) { f.cd += sk.freeze; G.events.push({ e: 'freeze', foe: f.uid }); }
        if (sk.bind) { const t = sk.k === 'aoe' ? aliveFoes() : [tgt]; for (const f of t) if (f.hp > 0) { f.cd += sk.bind; G.events.push({ e: 'freeze', foe: f.uid }); } }
      }
    }
    // 이은 칸 옆 돌 부수기
    const broken = [];
    for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) if (G.board[r][c].t === 'stone' && path.some(p => adj(p, [r, c]))) broken.push([r, c]);
    const rm = path.concat(broken);
    for (const p of rm) G.board[p[0]][p[1]] = null;
    collapse();
    G.events.push({ e: 'fall', broken, board: snap() });
    const free = (type === 'heart' || type === 'shield') && len >= 4;
    if (free) { G.events.push({ e: 'free' }); if (!hasMove()) { shuffle(); G.events.push({ e: 'shuffle', board: snap() }); } }
    else endTurn();
    return true;
  }
  function snap() { return G.board.map(row => row.map(b => ({ t: b.t, id: b.id, glow: !!b.glow }))); }
  function heal(a, src) { const before = G.hp; G.hp = Math.min(G.maxHp, G.hp + a); G.events.push({ e: 'heal', amt: G.hp - before, src }); }
  function collapse() {
    for (let c = 0; c < W; c++) {
      const col = []; for (let r = H - 1; r >= 0; r--) if (G.board[r][c]) col.push(G.board[r][c]);
      for (let r = H - 1, i = 0; r >= 0; r--, i++) { if (i < col.length) { col[i].fallFrom = col[i].fallFrom; G.board[r][c] = col[i]; } else { const b = newBlock(); b.spawn = 1; G.board[r][c] = b; } }
    }
  }
  function intentOf(f) { return f.pat[f.pi % f.pat.length]; }
  function endTurn() {
    for (const h of G.party) if (h.awake) { h.awake--; if (!h.awake) G.events.push({ e: 'unawake', hero: h.id }); }
    if (!aliveFoes().length) return winStage();
    for (const f of G.foes) {
      if (f.hp <= 0) continue; f.cd--; if (f.guard) f.guard--;
      if (f.cd <= 0) { foeAct(f); if (G.over) return; }
    }
    if (!hasMove()) { shuffle(); G.events.push({ e: 'shuffle', board: snap() }); }
  }
  function foeAct(f) {
    let a = intentOf(f); f.pi++;
    const pm = f.phase === 2 ? 1.25 : 1;
    if (a === 'atk') hurt(f, f.atk * pm, 'atk');
    else if (a === 'heavy') hurt(f, f.atk * 2.0 * pm, 'heavy');
    else if (a === 'breath') hurt(f, f.atk * 2.6 * pm, 'breath');
    else if (a === 'guard') { f.guard = 2; G.events.push({ e: 'guard', foe: f.uid }); }
    else if (a === 'curse') {
      const n = f.boss ? 4 : 3; const cand = []; for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) if (G.board[r][c].t !== 'stone') cand.push([r, c]);
      const picked = []; for (let i = 0; i < n && cand.length; i++) { const j = Math.floor(R() * cand.length); const p = cand.splice(j, 1)[0]; G.board[p[0]][p[1]] = { t: 'stone', id: (G._bid = (G._bid || 0) + 1) }; picked.push(p); }
      hurt(f, f.atk * 0.5 * pm, 'curse'); G.events.push({ e: 'curse', foe: f.uid, cells: picked, board: snap() });
    } else if (a === 'summon') {
      if (G.foes.filter(x => x.hp > 0).length < 3) { const k = SUMMON[f.key] || 'goblin'; const slot = [0, 1, 2].find(s => !G.foes.some(x => x.hp > 0 && x.slot === s)); const nf = makeFoe(k, slot == null ? 2 : slot); nf.cd = nf.cdMax + 1; G.foes = G.foes.filter(x => x.hp > 0 || x === f); G.foes.push(nf); G.events.push({ e: 'summon', foe: nf.uid, by: f.uid }); }
      else hurt(f, f.atk * pm, 'atk');
    }
    f.cd = f.cdMax + (intentOf(f) === 'heavy' || intentOf(f) === 'breath' ? 1 : 0);
  }
  function hurt(f, amt, kind) {
    amt = Math.round(amt); let absorbed = Math.min(G.shield, amt); G.shield -= absorbed; const d = amt - absorbed;
    G.hp = Math.max(0, G.hp - d); G.stats.dmgTaken += d;
    G.events.push({ e: 'foeAtk', foe: f.uid, kind, dmg: d, absorbed });
    if (G.hp <= 0) { G.over = -1; G.events.push({ e: 'lose' }); }
  }
  function winStage() {
    G.events.push({ e: 'win', stage: G.stage });
    for (const h of G.party) h.awake = 0;
    if (G.stage >= STAGES.length - 1) { G.over = 1; G.events.push({ e: 'victory' }); return; }
    G.offer = makeOffer(); G.betweenStages = 1;
  }
  function makeOffer() {
    const pool = [];
    for (const u of UPGRADES) {
      if (u.hero) for (const h of G.party) { const key = u.id + ':' + h.id; if ((G.up[key] || 0) < (u.max || 3)) pool.push({ id: u.id, key, hero: h.id, n: u.n.replace('{h}', h.name), d: u.d.replace(/\{h\}/g, h.name) }); }
      else if ((G.up[u.id] || 0) < (u.max || 3)) pool.push({ id: u.id, key: u.id, n: u.n, d: u.d });
    }
    const out = []; while (out.length < 3 && pool.length) out.push(pool.splice(Math.floor(R() * pool.length), 1)[0]);
    return out;
  }
  function reroll() { if (G.rerolls <= 0 || !G.offer) return false; G.rerolls--; G.offer = makeOffer(); return true; }
  function choose(card) {
    G.up[card.key] = (G.up[card.key] || 0) + 1; G.up[card.id] = (G.up[card.id] || 0) + (card.hero ? 0 : 0);
    if (!card.hero) G.up[card.id] = G.up[card.key];
    const h = card.hero && G.party.find(x => x.id === card.hero);
    if (card.id === 'heroDmg') h.dmgUp++;
    if (card.id === 'heroAwake') h.ultUp = (h.ultUp || 0) + 1;
    if (card.id === 'maxhp') { const add = Math.round(G.maxHp * 0.2); G.maxHp += add; G.hp += add; }
    G.hp = Math.min(G.maxHp, G.hp + Math.round(G.maxHp * 0.4)); // 싸움 사이 휴식 회복 40%
    G.offer = null; G.betweenStages = 0; startStage(G.stage + 1); fillBoard();
  }

  G.startStage = startStage; fillBoard(); startStage(0);
  if (opt.tutorial !== false) { // 첫 판: 5칸이 바로 보이게 (첫 수에 각성 연출)
    const c = party[0].color; const cells = [[5, 1], [5, 2], [5, 3], [4, 3], [4, 4]];
    for (const [r, cc] of cells) G.board[r][cc] = { t: c, glow: false, id: (G._bid = (G._bid || 0) + 1) };
    for (const [r, cc] of [[5, 0], [5, 4], [4, 2], [3, 3], [3, 4], [4, 5], [4, 1]]) if (G.board[r][cc].t === c) G.board[r][cc] = { t: 'sword', glow: false, id: (G._bid = (G._bid || 0) + 1) };
  }
  Object.assign(G, { snap, play, choose, reroll, canLink, groups, longestPath, hasMove, intentOf, aliveFoes, tierOf, W, H });
  return G;
}

const api = { createGame, HEROES, ENEMIES, STAGES, COLORS, COLOR_KO, BEATS, UPGRADES, rng };
if (typeof module !== 'undefined') module.exports = api; else root.BB = api;
})(this);
