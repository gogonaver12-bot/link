// 2년 걷기 전진 시뮬레이션 + 스스로 고치기(학습 70% / 검증 30%).
require('./guard.js')();
// 각 날짜엔 그날 장 마감까지 나온 시세·수급·뉴스만 쓰고, 체결은 다음 날 종가. 가상 100만 원, 수수료 0.015%×2 + 매도세 0.2%.
// 진짜 주문 기능 없음.
const fs = require('fs'), { series: flows, news } = require('./fetch.js'), { features } = require('./lib.js');
const WATCH = { '005930': '삼성전자', '000660': 'SK하이닉스', '005380': '현대차', '373220': 'LG에너지솔루션', '207940': '삼성바이오로직스',
  '105560': 'KB금융', '034020': '두산에너빌리티', '329180': 'HD현대중공업', '035420': 'NAVER', '012450': '한화에어로스페이스' };
const FEE_BUY = 1.00015, FEE_SELL = 1 - 0.00215;
(async () => {
  fs.mkdirSync('out', { recursive: true });
  const D = {}, NEWS = {};
  for (const code of Object.keys(WATCH)) {
    try { D[code] = await flows(code, 26); NEWS[code] = await news(code, 80); console.log(WATCH[code], D[code].length, '일', NEWS[code].length, '뉴스'); }
    catch (e) { console.log('실패', WATCH[code], String(e).slice(0, 80)); }
  }
  const K = Object.keys(D).filter(k => D[k].length > 200);
  // 모든 종목에 있는 날짜만
  const days = D[K[0]].map(r => r.d).filter(d => K.every(k => D[k].some(r => r.d === d)));
  const R = {}; for (const k of K) { const m = new Map(D[k].map(r => [r.d, r])); R[k] = days.map(d => m.get(d)); }
  const N = days.length, idx = days.map((_, t) => K.reduce((s, k) => s + R[k][t].close / R[k][0].close, 0) / K.length);
  const sma = (a, t, n) => t + 1 >= n ? a.slice(t + 1 - n, t + 1).reduce((s, x) => s + x, 0) / n : null;
  const cache = new Map();
  const F = (k, t, fd) => { const key = k + t + ':' + fd; if (!cache.has(key)) cache.set(key, features(R[k], t, NEWS[k], { flowDays: fd })); return cache.get(key); };
  function sim(p, from, to) {
    let cash = 1e6; const pos = {}, tr = [], curve = [], below = {};
    for (let t = from; t < to && t < N - 1; t++) {
      const mktOk = !p.mkt || idx[t] >= sma(idx, t, p.mkt);
      for (const k of K) {
        const f = F(k, t, p.fd), px = R[k][t + 1].close;
        below[k] = f.ind.ma20 && f.last < f.ind.ma20 ? (below[k] || 0) + 1 : 0;
        if (pos[k]) {
          const r = f.last / pos[k].px - 1;
          let out = r <= -p.stop || (p.take && r >= p.take) || t - pos[k].t >= p.hold;
          if (p.mode === 'trend') out = out || f.score < p.exit || below[k] >= 2;
          if (p.mode === 'revert') out = out || (f.ind.ma20 && f.last >= f.ind.ma20);
          if (out) { const got = pos[k].q * px * FEE_SELL; cash += got; tr.push({ k, d: days[t + 1], r: got / pos[k].cost - 1 }); delete pos[k]; }
        } else if (Object.keys(pos).length < p.max && mktOk) {
          const flowOk = p.flow === 'none' || (p.flow === 'frgn' && f.frgn > 0) || (p.flow === 'inst' && f.inst > 0) || (p.flow === 'both' && f.frgn > 0 && f.inst > 0);
          const newsOk = !p.news || f.news.bad.length === 0;
          let go = false;
          if (p.mode === 'trend') go = f.score >= p.th;
          if (p.mode === 'revert') go = f.ind.rsi != null && f.ind.rsi <= p.rsi && f.ind.ma20 && f.last <= f.ind.ma20 * (1 - p.gap);
          if (go && flowOk && newsOk) { const q = Math.floor(Math.min(1e6 / p.max, cash) / (px * FEE_BUY)); if (q > 0) { const cost = q * px * FEE_BUY; cash -= cost; pos[k] = { q, px, cost, t }; } }
        }
      }
      curve.push(cash + Object.entries(pos).reduce((s, [k, x]) => s + x.q * R[k][t + 1].close, 0));
    }
    const end = curve.at(-1) ?? 1e6; let pk = 1e6, mdd = 0; for (const v of curve) { pk = Math.max(pk, v); mdd = Math.min(mdd, v / pk - 1); }
    return { ret: end / 1e6 - 1, mdd, n: tr.length, win: tr.length ? tr.filter(x => x.r > 0).length / tr.length : null, trades: tr.slice(-20) };
  }
  const hold = (a, b) => K.reduce((s, k) => s + R[k][Math.min(b, N - 1)].close / R[k][a + 1].close, 0) / K.length - 1;
  function rand(from, to, target, runs = 20000) {
    let x = 7; const U = () => (x = (x * 1664525 + 1013904223) >>> 0) / 4294967296; let beat = 0;
    for (let r = 0; r < runs; r++) { let cash = 1e6; const pos = {};
      for (let t = from; t < to && t < N - 1; t++) for (const k of K) { const px = R[k][t + 1].close;
        if (pos[k]) { if (U() < 0.15) { cash += pos[k] * px * FEE_SELL; delete pos[k]; } }
        else if (U() < 0.03 && Object.keys(pos).length < 3) { const q = Math.floor(Math.min(333333, cash) / (px * FEE_BUY)); if (q > 0) { cash -= q * px * FEE_BUY; pos[k] = q; } } }
      const end = cash + Object.entries(pos).reduce((s, [k, q]) => s + q * R[k][Math.min(to, N - 1)].close, 0);
      if (end / 1e6 - 1 >= target) beat++; }
    return beat / runs;
  }
  const START = 60, MID = Math.floor(START + (N - 1 - START) * 0.7), END = N - 1;
  const grid = (base, over) => { let out = [base]; for (const [k, vals] of Object.entries(over)) out = out.flatMap(o => vals.map(v => ({ ...o, [k]: v }))); return out; };
  const T = { mode: 'trend', th: 70, exit: 45, stop: 0.07, take: 0, hold: 999, mkt: 0, flow: 'none', news: false, fd: 3, max: 3 };
  const log = []; let best = null;
  const step = (name, why, ps) => { let b = null; for (const p of ps) { const r = sim(p, START, MID); if (!b || r.ret > b.r.ret) b = { p, r }; }
    log.push({ name, why, tried: ps.length, best: b.p, train: { ret: b.r.ret, n: b.r.n, win: b.r.win, mdd: b.r.mdd } });
    if (!best || b.r.ret > best.r.ret) best = b; return b; };
  const s0 = step('1. 처음 규칙(차트+수급+뉴스 점수)', '기준선', [T]);
  const s1 = step('2. 기준점·손절·익절', '진 거래가 어디서 났는지: 기준점과 손절 폭', grid(T, { th: [60, 65, 70, 75, 80], stop: [0.05, 0.07, 0.1], take: [0, 0.1, 0.2] }));
  const s2 = step('3. 외국인·기관 수량 조건', '수급이 받쳐줄 때만 산다', grid(s1.p, { flow: ['none', 'frgn', 'inst', 'both'], fd: [1, 3, 5] }));
  const s3 = step('4. 시장 방향·악재 뉴스 필터', '하락장·악재 날엔 안 산다', grid(s2.p, { mkt: [0, 10, 20], news: [false, true] }));
  const RV = { mode: 'revert', rsi: 30, gap: 0.08, stop: 0.07, take: 0, hold: 10, mkt: 0, flow: 'none', news: false, fd: 3, max: 3 };
  const s4 = step('5. 방법 바꾸기: 낙폭 과대 반등', '추세가 늦을 때 대안', grid(RV, { rsi: [25, 30, 35], gap: [0.05, 0.08, 0.12], stop: [0.05, 0.1], flow: ['none', 'frgn', 'both'] }));
  const test = sim(best.p, MID, END), testBase = sim(T, MID, END);
  const res = { at: new Date().toISOString(), stocks: K.map(k => WATCH[k]), days: N,
    train: `${days[START + 1]}~${days[MID]}`, testPeriod: `${days[MID + 1]}~${days[END]}`,
    newsCoverageFrom: Object.fromEntries(K.map(k => [WATCH[k], NEWS[k].at(-1)?.at || null])),
    log, final: best.p, test: { ...test, trades: undefined }, testTrades: test.trades,
    testOriginal: { ret: testBase.ret, n: testBase.n }, testHold: hold(MID, END), testRandomBeat: rand(MID, END, test.ret),
    trainHold: hold(START, MID) };
  fs.writeFileSync('out/data.json', JSON.stringify({ days, names: Object.fromEntries(K.map(k => [k, WATCH[k]])), rows: Object.fromEntries(K.map(k => [k, R[k]])), news: Object.fromEntries(K.map(k => [k, NEWS[k]])), START, MID, END }));
  fs.writeFileSync('out/backtest2y.json', JSON.stringify(res, null, 1));
  const P = v => v == null ? '-' : (v * 100).toFixed(1) + '%';
  const md = [`# 2년 걷기 전진 시뮬레이션 (${res.at.slice(0, 10)})`, `종목 ${K.length}개, ${N}거래일. 학습 ${res.train}, 검증(안 본 구간) ${res.testPeriod}.`, '',
    `**검증 결과: ${P(test.ret)}** (최대 손실 ${P(test.mdd)}, 거래 ${test.n}번, 이긴 거래 ${P(test.win)})`,
    `- 처음 규칙 ${P(testBase.ret)} · 그냥 들고 있기 ${P(res.testHold)} · 무작위 2만 번 중 더 잘한 비율 ${P(res.testRandomBeat)}`, '',
    '## 스스로 고친 순서 (학습 구간 성적)', ...log.map(l => `- ${l.name}: ${P(l.train.ret)} (거래 ${l.train.n}, 승률 ${P(l.train.win)}) — ${l.why}`), '',
    `최종 규칙: \`${JSON.stringify(best.p)}\``, '', '뉴스는 네이버 종목 뉴스 목록이 닿는 기간만 반영(그 전 날짜는 뉴스 없음으로 처리).',
    '숫자는 과거 시뮬레이션이지 앞으로의 보장이 아님. 투자 결정은 본인 몫, 손실 가능.'].join('\n');
  fs.writeFileSync('out/backtest2y.md', md); console.log(md);
})();
