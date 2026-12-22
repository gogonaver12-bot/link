// 연도별 걷기 전진: 2015~2021년, 해마다 '그 전 2년'만 보고 규칙을 고른 뒤 그해를 가상으로 돌린다. 진짜 주문 없음.
// 종목: 매년 1월 첫 거래일 직전 60일 거래대금 상위 100개(그때 상장돼 있던 종목 중). 시세는 야후 수정주가, 수급은 네이버.
require('./guard.js')();
const fs = require('fs'), { features } = require('./lib.js');
const UA = { 'User-Agent': 'Mozilla/5.0', Referer: 'https://m.stock.naver.com/' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const num = s => { const m = String(s ?? '').replace(/,/g, '').match(/[-+]?\d+(\.\d+)?/); return m ? +m[0] : null; };
const FALLBACK = '005930 000660 005380 000270 005490 051910 006400 035420 012330 105560 055550 086790 316140 028260 032830 000810 096770 017670 030200 066570 003550 034730 015760 033780 009150 018260 010130 011170 010950 024110 034020 012450 009540 010140 042660 047050 011200 003670 000720 006800 016360 071050 005830 001450 036570 251270 035720 090430 051900 097950 271560 004020 011780 010620 267250 000880 009830 088350 078930 006360 028050 047810 064350 079550 011070 034220 032640 004370 007310 139480 023530 069960 021240 161390 000100 128940 185750 006280 008770 035250 003490 020560 180640 002380 010060 001040 000120 086280 004990 002790 000150 241560 042670 005940 039490 138040 029780 138930 175330 139130 036460 052690 051600 018880 204320 011210 005850 073240 103140 001230 001120 003410 300720 026960 282330 007070 069620 000990 012750 030000 093370 298050 004800 006260 010120 267260 112610 000080 005300 081660 192820 017800 012630 294870 047040 000210 004170 031430 057050 007570 001800 009240 008930 000670 014680 011790 285130 326030'.split(' ');
const Y0 = 2015, Y1 = 2021, FEE_BUY = 1.00015, FEE_SELL = 1 - 0.00215;
async function json(u) { for (let i = 0; i < 3; i++) { try { const r = await fetch(u, { headers: UA }); if (r.ok) return await r.json(); } catch (e) {} await sleep(1000 * (i + 1)); } return null; }
async function universe() {
  const out = new Map();
  for (let p = 1; p <= 4; p++) { // 지금 시가총액 상위 → 그중 2013년 이전부터 있던 종목만 씀(아래에서 걸러짐)
    const j = await json(`https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=${p}&pageSize=100`);
    const arr = j?.stocks || j?.result?.stocks || (Array.isArray(j) ? j : []);
    for (const s of arr) { const code = s.itemCode || s.reutersCode || s.code; if (code && /^\d{6}$/.test(code)) out.set(code, s.stockName || s.name || code); }
  }
  for (const c of FALLBACK) if (!out.has(c)) out.set(c, c); // 목록 API가 안 되면 대형주 목록으로
  console.log('종목 후보', out.size);
  return out;
}
async function yahoo(code) {
  const p1 = Math.floor(Date.UTC(2012, 6, 1) / 1000), p2 = Math.floor(Date.UTC(2022, 0, 5) / 1000);
  const j = await json(`https://query1.finance.yahoo.com/v8/finance/chart/${code}.KS?period1=${p1}&period2=${p2}&interval=1d`);
  const x = j?.chart?.result?.[0]; if (!x?.timestamp) return [];
  const q = x.indicators.quote[0], adj = x.indicators.adjclose?.[0]?.adjclose || q.close;
  return x.timestamp.map((t, i) => ({ d: new Date((t + 9 * 3600) * 1000).toISOString().slice(0, 10), close: adj[i], raw: q.close[i], vol: q.volume[i] || 0 })).filter(r => r.close && r.raw);
}
async function trend(code) {
  const out = new Map(); let biz = '20220105';
  for (let p = 0; p < 45; p++) {
    const arr = await json(`https://m.stock.naver.com/api/stock/${code}/trend?pageSize=60&bizdate=${biz}`);
    if (!Array.isArray(arr) || !arr.length) break;
    for (const x of arr) out.set(`${x.bizdate.slice(0, 4)}-${x.bizdate.slice(4, 6)}-${x.bizdate.slice(6, 8)}`, { inst: num(x.organPureBuyQuant), frgn: num(x.foreignerPureBuyQuant) });
    const last = arr.at(-1).bizdate; if (last < '20120701') break;
    const d = new Date(`${last.slice(0, 4)}-${last.slice(4, 6)}-${last.slice(6, 8)}`); d.setDate(d.getDate() - 1); biz = d.toISOString().slice(0, 10).replace(/-/g, '');
  }
  return out;
}
async function pool(items, n, fn) { let i = 0; await Promise.all(Array.from({ length: n }, async () => { while (i < items.length) { const it = items[i++]; await fn(it); } })); }
(async () => {
  fs.mkdirSync('out', { recursive: true });
  const U = await universe(); const S = {}; const t0 = Date.now();
  await pool([...U.keys()], 6, async code => {
    const px = await yahoo(code); if (px.length < 300) return;
    const fl = await trend(code);
    S[code] = px.map(r => ({ ...r, ...(fl.get(r.d) || { inst: null, frgn: null }) }));
  });
  console.log('받은 종목', Object.keys(S).length, Math.round((Date.now() - t0) / 1000) + '초');
  // 공통 거래일
  const days = [...new Set(Object.values(S).flatMap(r => r.map(x => x.d)))].sort();
  const idxOf = Object.fromEntries(days.map((d, i) => [d, i]));
  const R = {}; for (const k in S) { const a = new Array(days.length).fill(null); for (const r of S[k]) a[idxOf[r.d]] = r; for (let i = 1; i < a.length; i++) if (!a[i] && a[i - 1]) a[i] = { ...a[i - 1], vol: 0, inst: 0, frgn: 0, filled: true }; R[k] = a; }
  const cache = new Map();
  const F = (k, t, fd) => { const key = k + ':' + t + ':' + fd; let v = cache.get(key); if (!v) { const rows = R[k]; let s = t; while (s > 0 && rows[s - 1]) s--; v = features(rows.slice(s, t + 1), t - s, null, { flowDays: fd }); cache.set(key, v); } return v; };
  const firstIdx = y => days.findIndex(d => d >= `${y}-01-01`);
  function pick100(y) { const t = firstIdx(y) - 1; return Object.keys(R).filter(k => R[k][t] && R[k][t - 300] && !R[k][t].filled)
    .map(k => ({ k, v: R[k].slice(t - 59, t + 1).reduce((s, r) => s + (r ? r.raw * r.vol : 0), 0) })).sort((a, b) => b.v - a.v).slice(0, 100).map(x => x.k); }
  function sim(p, K, from, to) {
    let cash = 1e6; const pos = {}, below = {}; let n = 0, win = 0; const curve = [];
    for (let t = from; t < to; t++) {
      for (const k of K) {
        const r = R[k][t], nx = R[k][t + 1]; if (!r || !nx) continue;
        const f = F(k, t, p.fd), px = nx.raw;
        below[k] = f.ind.ma20 && f.last < f.ind.ma20 ? (below[k] || 0) + 1 : 0;
        if (pos[k]) {
          const ret = f.last / pos[k].adj - 1;
          let out = ret <= -p.stop || (p.take && ret >= p.take);
          if (p.mode === 'trend') out = out || f.score < 45 || below[k] >= 2;
          else out = out || (f.ind.ma20 && f.last >= f.ind.ma20) || t - pos[k].t >= 10;
          if (out) { const got = pos[k].q * px * FEE_SELL; cash += got; n++; if (got > pos[k].cost) win++; delete pos[k]; }
        } else if (Object.keys(pos).length < p.max) {
          const flowOk = p.flow === 'none' || (f.frgn != null && ((p.flow === 'frgn' && f.frgn > 0) || (p.flow === 'inst' && f.inst > 0) || (p.flow === 'both' && f.frgn > 0 && f.inst > 0)));
          const go = p.mode === 'trend' ? f.score >= p.th : (f.ind.rsi != null && f.ind.rsi <= p.rsi && f.ind.ma20 && f.last <= f.ind.ma20 * (1 - p.gap));
          if (go && flowOk) { const q = Math.floor(Math.min(1e6 / p.max, cash) / (px * FEE_BUY)); if (q > 0) { const cost = q * px * FEE_BUY; cash -= cost; pos[k] = { q, adj: f.last, cost, t, raw: px }; } }
        }
      }
      // 가치 = 현금 + 보유(원가 대비 수정주가 비율로 평가)
      curve.push(cash + Object.entries(pos).reduce((s, [k, x]) => s + x.cost / FEE_BUY * ((R[k][t + 1]?.close || x.adj) / x.adj), 0));
    }
    // 끝에 남은 건 마지막 날 값으로 정리
    const end = curve.at(-1) ?? cash; let pk = 1e6, mdd = 0; for (const v of curve) { pk = Math.max(pk, v); mdd = Math.min(mdd, v / pk - 1); }
    return { ret: end / 1e6 - 1, mdd, n, win: n ? win / n : null };
  }
  const hold = (K, a, b) => { const v = K.filter(k => R[k][a + 1] && R[k][b]).map(k => R[k][b].close / R[k][a + 1].close); return v.reduce((s, x) => s + x, 0) / v.length - 1; };
  function rand(K, from, to, target, runs = 3000) {
    let x = 11; const U2 = () => (x = (x * 1664525 + 1013904223) >>> 0) / 4294967296; let beat = 0;
    for (let r = 0; r < runs; r++) { let cash = 1e6; const pos = {};
      for (let t = from; t < to; t++) {
        for (const k in pos) if (U2() < 0.15 && R[k][t + 1]) { cash += pos[k].q * R[k][t + 1].raw * FEE_SELL; delete pos[k]; }
        if (Object.keys(pos).length < 5 && U2() < 0.2) { const k = K[(U2() * K.length) | 0]; const nx = R[k][t + 1]; if (nx && !pos[k]) { const q = Math.floor(Math.min(2e5, cash) / (nx.raw * FEE_BUY)); if (q > 0) { cash -= q * nx.raw * FEE_BUY; pos[k] = { q, a: R[k][t + 1].close, c: q * nx.raw }; } } }
      }
      const end = cash + Object.entries(pos).reduce((s, [k, p]) => s + p.c * ((R[k][to]?.close || p.a) / p.a), 0);
      if (end / 1e6 - 1 >= target) beat++; }
    return beat / runs;
  }
  const grid = []; for (const th of [60, 70, 80]) for (const stop of [0.05, 0.1]) for (const flow of ['none', 'frgn', 'both']) for (const max of [3, 5]) grid.push({ mode: 'trend', th, stop, take: 0, flow, fd: 3, max });
  for (const rsi of [25, 35]) for (const gap of [0.06, 0.12]) for (const flow of ['none', 'frgn']) grid.push({ mode: 'revert', rsi, gap, stop: 0.07, take: 0, flow, fd: 3, max: 5 });
  const years = []; let prev = null; let money = 1e6, holdMoney = 1e6;
  for (let y = Y0; y <= Y1; y++) {
    const K = pick100(y), a = firstIdx(y) - 1, b = firstIdx(y + 1) - 1, tr0 = firstIdx(y - 2) - 1;
    let best = null; for (const p of grid) { const r = sim(p, K, tr0, a); if (r.n >= 5 && (!best || r.ret > best.r.ret)) best = { p, r }; }
    const r = sim(best.p, K, a, b), h = hold(K, a, b), rb = rand(K, a, b, r.ret);
    const changed = prev ? Object.keys(best.p).filter(k => best.p[k] !== prev[k]).map(k => `${k}: ${prev[k]}→${best.p[k]}`) : ['처음 고름'];
    money *= 1 + r.ret; holdMoney *= 1 + h;
    years.push({ year: y, stocks: K.length, rule: best.p, trainRet: best.r.ret, ret: r.ret, mdd: r.mdd, trades: r.n, win: r.win, hold: h, randomBeat: rb, changed });
    console.log(y, '종목', K.length, '수익', (r.ret * 100).toFixed(1) + '%', '들고있기', (h * 100).toFixed(1) + '%', '무작위가 더 나음', (rb * 100).toFixed(0) + '%', '거래', r.n, '고친 점', changed.join(', '));
    prev = best.p;
  }
  const res = { at: new Date().toISOString(), years, total: money / 1e6 - 1, totalHold: holdMoney / 1e6 - 1, note: '종목은 지금 상장된 회사 중 그해 거래대금 상위 100개(상장폐지 종목은 데이터가 없어 빠짐). 뉴스는 과거 기록이 없어 차트+수급만.' };
  fs.writeFileSync('out/yearly.json', JSON.stringify(res, null, 1));
  const P = v => v == null ? '-' : (v * 100).toFixed(1) + '%';
  const md = ['# 연도별 걷기 전진 2015~2021 (' + res.at.slice(0, 10) + ')', '', `7년 누적: 규칙 **${P(res.total)}** · 그냥 들고 있기 ${P(res.totalHold)}`, '',
    '| 해 | 규칙 | 들고 있기 | 무작위가 더 나은 비율 | 거래 | 고친 점 |', '|---|---|---|---|---|---|',
    ...years.map(x => `| ${x.year} | ${P(x.ret)} | ${P(x.hold)} | ${P(x.randomBeat)} | ${x.trades} | ${x.changed.join(', ')} |`), '', res.note, '숫자는 과거 시뮬레이션이지 앞으로의 보장이 아님. 투자 결정은 본인 몫, 손실 가능.'].join('\n');
  fs.writeFileSync('out/yearly.md', md); console.log(md);
})();
