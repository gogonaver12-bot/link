// 2012~2021 시세(야후 수정주가)·외국인/기관 수량(네이버) 받기 — yearly.js와 factors.js가 같이 씀
const ETF_RE = /^(KODEX|TIGER|RISE|ACE|KBSTAR|ARIRANG|HANARO|SOL|KOSEF|PLUS|TIMEFOLIO|WON|BNK|HK|1Q|KIWOOM|TREX|FOCUS|마이티|에셋플러스|파워|히어로즈|DAISHIN343|UNICORN|VITA|TRUSTON|KCGI|ITF|BNK|KTOP|SMART|TRUE|QV|신한|미래에셋|삼성|KB|한투|대신|키움|NH|하나|IBK)\s|ETN|ETF|인버스|레버리지|선물|액티브|합성|채권|머니마켓|CD금리|KOFR|TDF|리츠|스팩|우$|우B$|우\(전환\)$/;
const isStock = s => (s.stockEndType ? s.stockEndType === 'stock' : true) && !ETF_RE.test(s.stockName || s.name || '');
const UA = { 'User-Agent': 'Mozilla/5.0', Referer: 'https://m.stock.naver.com/' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const num = s => { const m = String(s ?? '').replace(/,/g, '').match(/[-+]?\d+(\.\d+)?/); return m ? +m[0] : null; };
const FALLBACK = '005930 000660 005380 000270 005490 051910 006400 035420 012330 105560 055550 086790 316140 028260 032830 000810 096770 017670 030200 066570 003550 034730 015760 033780 009150 018260 010130 011170 010950 024110 034020 012450 009540 010140 042660 047050 011200 003670 000720 006800 016360 071050 005830 001450 036570 251270 035720 090430 051900 097950 271560 004020 011780 010620 267250 000880 009830 088350 078930 006360 028050 047810 064350 079550 011070 034220 032640 004370 007310 139480 023530 069960 021240 161390 000100 128940 185750 006280 008770 035250 003490 020560 180640 002380 010060 001040 000120 086280 004990 002790 000150 241560 042670 005940 039490 138040 029780 138930 175330 139130 036460 052690 051600 018880 204320 011210 005850 073240 103140 001230 001120 003410 300720 026960 282330 007070 069620 000990 012750 030000 093370 298050 004800 006260 010120 267260 112610 000080 005300 081660 192820 017800 012630 294870 047040 000210 004170 031430 057050 007570 001800 009240 008930 000670 014680 011790 285130 326030'.split(' ');

async function json(u) { for (let i = 0; i < 3; i++) { try { const r = await fetch(u, { headers: UA }); if (r.ok) return await r.json(); } catch (e) {} await sleep(1000 * (i + 1)); } return null; }
async function universe() {
  const out = new Map();
  for (let p = 1; p <= 4; p++) { // 지금 시가총액 상위 → 그중 2013년 이전부터 있던 종목만 씀(아래에서 걸러짐)
    const j = await json(`https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=${p}&pageSize=100`);
    const arr = j?.stocks || j?.result?.stocks || (Array.isArray(j) ? j : []);
    for (const s of arr) { const code = s.itemCode || s.reutersCode || s.code; if (code && /^\d{6}$/.test(code) && isStock(s)) out.set(code, s.stockName || s.name || code); }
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
  const out = new Map(); let biz = process.env.STOCK_END || '20220105';
  for (let p = 0; p < 45; p++) {
    const arr = await json(`https://m.stock.naver.com/api/stock/${code}/trend?pageSize=60&bizdate=${biz}`);
    if (!Array.isArray(arr) || !arr.length) break;
    for (const x of arr) out.set(`${x.bizdate.slice(0, 4)}-${x.bizdate.slice(4, 6)}-${x.bizdate.slice(6, 8)}`, { inst: num(x.organPureBuyQuant), frgn: num(x.foreignerPureBuyQuant) });
    const last = arr.at(-1).bizdate; if (last < (process.env.STOCK_START || '20120701')) break;
    const d = new Date(`${last.slice(0, 4)}-${last.slice(4, 6)}-${last.slice(6, 8)}`); d.setDate(d.getDate() - 1); biz = d.toISOString().slice(0, 10).replace(/-/g, '');
  }
  return out;
}
async function pool(items, n, fn) { let i = 0; await Promise.all(Array.from({ length: n }, async () => { while (i < items.length) { const it = items[i++]; await fn(it); } })); }

// 네이버 차트 자료(상장폐지 종목도 나옴): 날짜, 시가, 고가, 저가, 종가, 거래량
async function naverDaily(code) {
  for (let i = 0; i < 3; i++) { try {
    const r = await fetch(`https://api.finance.naver.com/siseJson.naver?symbol=${code}&requestType=1&startTime=${process.env.STOCK_START || '20120701'}&endTime=${process.env.STOCK_END || '20220105'}&timeframe=day`, { headers: UA });
    const t = await r.text(); const rows = [...t.matchAll(/\["(\d{8})",\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)/g)];
    return rows.map(m => ({ d: `${m[1].slice(0, 4)}-${m[1].slice(4, 6)}-${m[1].slice(6, 8)}`, close: +m[5], raw: +m[5], vol: +m[6] })).filter(x => x.close > 0);
  } catch (e) { await sleep(1000); } }
  return [];
}
async function load(opt = {}) {
  if (opt.full) return loadFull();
  const U = await universe(); const S = {};
  await pool([...U.keys()], 6, async code => { const px = await yahoo(code); if (px.length < 300) return; const fl = await trend(code);
    S[code] = px.map(r => ({ ...r, ...(fl.get(r.d) || { inst: null, frgn: null }) })); });
  const days = [...new Set(Object.values(S).flatMap(r => r.map(x => x.d)))].sort();
  const idxOf = Object.fromEntries(days.map((d, i) => [d, i]));
  const R = {}; for (const k in S) { const a = new Array(days.length).fill(null); for (const r of S[k]) a[idxOf[r.d]] = r;
    for (let i = 1; i < a.length; i++) if (!a[i] && a[i - 1]) a[i] = { ...a[i - 1], vol: 0, inst: 0, frgn: 0, filled: true }; R[k] = a; }
  return { days, R, names: U };
}
// 생존 편향 없는 판: 지금 코스피 전체 + 2013년 이후 상장폐지 종목. 시세는 모두 네이버(같은 기준), 수급은 거래대금 상위에 든 종목만.
async function loadFull() {
  const fs = require('fs');
  const U = new Map();
  for (let p = 1; p <= 12; p++) { const j = await json(`https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=${p}&pageSize=100`);
    const arr = j?.stocks || (Array.isArray(j) ? j : []); if (!arr.length) break; for (const s of arr) if (/^\d{6}$/.test(s.itemCode || '') && isStock(s)) U.set(s.itemCode, { name: s.stockName }); }
    if (p === 1 && arr[0]) console.log('목록 항목 예', JSON.stringify(arr[0]).slice(0, 300));
  for (const c of FALLBACK) if (!U.has(c)) U.set(c, { name: c });
  const DL = fs.existsSync('out/delisted.json') ? JSON.parse(fs.readFileSync('out/delisted.json')) : [];
  for (const x of DL) U.set(x.code, { name: x.name, delist: x.delist, bad: x.bad });
  console.log('전체 후보', U.size, '그중 상장폐지', DL.length);
  const S = {};
  await pool([...U.keys()], 8, async code => { const px = await naverDaily(code); if (px.length >= 120) S[code] = px; });
  const days = [...new Set(Object.values(S).flatMap(r => r.map(x => x.d)))].sort().filter(d => d >= (process.env.STOCK_START || '20120701').replace(/(\d{4})(\d{2})(\d{2})/, '$1-$2-$3'));
  const idxOf = Object.fromEntries(days.map((d, i) => [d, i]));
  const R = {}, META = {};
  for (const k in S) { const a = new Array(days.length).fill(null); let lo = 1e9, hi = -1;
    for (const r of S[k]) { const i = idxOf[r.d]; if (i == null) continue; a[i] = { ...r, inst: null, frgn: null }; lo = Math.min(lo, i); hi = Math.max(hi, i); }
    for (let i = lo + 1; i <= hi; i++) if (!a[i] && a[i - 1]) a[i] = { ...a[i - 1], vol: 0, filled: true }; // 거래 정지 사이만 채움(폐지 뒤는 비움)
    // 하루 ±40% 넘고 다음 날 되돌지 않는 큰 계단 = 액면분할 등으로 보고 그 이전 가격을 맞춤
    for (let i = hi; i > lo; i--) { const b = a[i], p = a[i - 1]; if (!b || !p) continue; const r = b.close / p.close; if (r < 0.55 || r > 1.8) { const f = r; if (Math.abs(Math.log(f)) > 0.6) for (let j = lo; j < i; j++) if (a[j]) a[j] = { ...a[j], close: a[j].close * f }; } }
    R[k] = a; META[k] = { ...U.get(k), last: hi, delisted: !!U.get(k).delist && hi < days.length - 5 };
  }
  // 수급: 상위권에 한 번이라도 든 종목만(속도)
  const cand = new Set();
  for (let y = +(process.env.Y0 || 2013); y <= +(process.env.Y1 || 2021); y++) { const t = days.findIndex(d => d >= `${y}-01-01`) - 1; if (t < 60) continue;
    Object.keys(R).filter(k => R[k][t]).map(k => ({ k, v: R[k].slice(t - 59, t + 1).reduce((s, r) => s + (r ? r.raw * r.vol : 0), 0) })).sort((a, b) => b.v - a.v).slice(0, 130).forEach(x => cand.add(x.k)); }
  await pool([...cand], 6, async code => { const fl = await trend(code); for (let i = 0; i < days.length; i++) { const r = R[code][i]; if (r) { const f = fl.get(days[i]); if (f) { r.inst = f.inst; r.frgn = f.frgn; } } } });
  console.log('시세 받은 종목', Object.keys(R).length, '수급 받은 종목', cand.size, '상장폐지 중 시세 있음', Object.keys(META).filter(k => META[k].delist).length);
  return { days, R, META };
}
module.exports = { load };
