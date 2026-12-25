// 매달 담을 20종목 뽑기: '최근 오른 것(12-1개월) + 덜 흔들리는 것(60일)' 순위 합산, 거래대금 상위 100개 중.
// 2015~2021(상장폐지 포함, ETF 제외) +28.1% vs 들고 있기 +27.0%, 2022~2026 +100.2% vs +37.7% (가상 시뮬레이션). 진짜 주문 없음.
// 알림(out/alert.txt)은 달이 바뀌어 담을 종목이 바뀔 때만 채운다.
require('./guard.js')();
const fs = require('fs');
const ETF_RE = /^(KODEX|TIGER|RISE|ACE|KBSTAR|ARIRANG|HANARO|SOL|KOSEF|PLUS|TIMEFOLIO|WON|BNK|HK|1Q|KIWOOM|TREX|FOCUS|마이티|에셋플러스|파워|히어로즈|DAISHIN343|UNICORN|VITA|TRUSTON|KCGI|ITF|BNK|KTOP|SMART|TRUE|QV|신한|미래에셋|삼성|KB|한투|대신|키움|NH|하나|IBK)\s|ETN|ETF|인버스|레버리지|선물|액티브|합성|채권|머니마켓|CD금리|KOFR|TDF|리츠|스팩|우$|우B$|우\(전환\)$/;
const isStock = s => (s.stockEndType ? s.stockEndType === 'stock' : true) && !ETF_RE.test(s.stockName || s.name || '');
const UA = { 'User-Agent': 'Mozilla/5.0', Referer: 'https://m.stock.naver.com/' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function json(u) { for (let i = 0; i < 3; i++) { try { const r = await fetch(u, { headers: UA }); if (r.ok) return await r.json(); } catch (e) {} await sleep(1000); } return null; }
async function daily(code) { const end = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10).replace(/-/g, '');
  try { const t = await (await fetch(`https://api.finance.naver.com/siseJson.naver?symbol=${code}&requestType=1&startTime=20240101&endTime=${end}&timeframe=day`, { headers: UA })).text();
    return [...t.matchAll(/\["(\d{8})",\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)/g)].map(m => ({ d: m[1], c: +m[5], v: +m[6] })).filter(x => x.c > 0); } catch (e) { return []; } }
const sd = a => { const m = a.reduce((s, x) => s + x, 0) / a.length; return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / a.length); };
(async () => {
  fs.mkdirSync('out', { recursive: true });
  const U = new Map();
  for (let p = 1; p <= 5; p++) { const j = await json(`https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=${p}&pageSize=100`);
    for (const s of (j?.stocks || [])) if (/^\d{6}$/.test(s.itemCode || '') && isStock(s)) U.set(s.itemCode, s.stockName); }
  const rows = [];
  const keys = [...U.keys()]; let i = 0;
  await Promise.all(Array.from({ length: 8 }, async () => { while (i < keys.length) { const k = keys[i++]; const r = await daily(k); if (r.length >= 260) rows.push({ k, name: U.get(k), r }); } }));
  const lastDay = rows.reduce((m, x) => x.r.at(-1).d > m ? x.r.at(-1).d : m, '');
  const live = rows.filter(x => x.r.at(-1).d === lastDay);
  const top = live.map(x => ({ ...x, tv: x.r.slice(-60).reduce((s, y) => s + y.c * y.v, 0) })).sort((a, b) => b.tv - a.tv).slice(0, 100);
  for (const x of top) { const c = x.r.map(y => y.c), n = c.length; x.mom = c[n - 22] / c[n - 253] - 1; const rr = []; for (let j = n - 60; j < n; j++) rr.push(c[j] / c[j - 1] - 1); x.vol = sd(rr); }
  const rank = (arr, key, asc) => { const s = [...arr].sort((a, b) => asc ? a[key] - b[key] : b[key] - a[key]); s.forEach((x, j) => x['r_' + key] = j); };
  rank(top, 'mom', false); rank(top, 'vol', true);
  const picks = top.map(x => ({ ...x, score: x.r_mom + x.r_vol })).sort((a, b) => a.score - b.score).slice(0, 20);
  const P = v => (v * 100).toFixed(0) + '%';
  const kospi = await daily('KOSPI').catch(() => []);
  // 지난번 목록이 그 뒤로 얼마나 움직였는지(같은 금액씩 담았다고 치고)
  let since = null;
  if (fs.existsSync('out/picks.json')) { const pv = JSON.parse(fs.readFileSync('out/picks.json'));
    const byName = new Map(rows.map(x => [x.name, x]));
    const rs = pv.names.map(n => { const x = byName.get(n); if (!x) return null; const a = x.r.find(y => y.d >= pv.day) ; const i = x.r.indexOf(a); return a ? { n, r: x.r.at(-1).c / x.r[i].c - 1 } : null; }).filter(Boolean);
    if (rs.length) since = { from: pv.day, avg: rs.reduce((s, x) => s + x.r, 0) / rs.length, best: [...rs].sort((a, b) => b.r - a.r).slice(0, 3), worst: [...rs].sort((a, b) => a.r - b.r).slice(0, 2), n: rs.length };
    if (since) { const k0 = kospi.find(y => y.d >= pv.day), k1 = kospi.at(-1); const anyR = rows.find(x => x.r.length)?.r || []; const i0 = anyR.findIndex(y => y.d >= pv.day); since.to = anyR.at(-1)?.d; since.days = i0 >= 0 ? anyR.length - 1 - i0 : null; since.kospi = k0 && k1 ? k1.c / k0.c - 1 : null; } }
  const month = lastDay.slice(0, 6), prevF = 'out/picks.json';
  const prev = fs.existsSync(prevF) ? JSON.parse(fs.readFileSync(prevF)) : null;
  const names = picks.map(x => x.name);
  const md = [`# 이번 달 담을 20종목 (${lastDay.slice(0, 4)}-${lastDay.slice(4, 6)}-${lastDay.slice(6)} 장 마감 기준)`, '',
    '방식: 거래대금 상위 100개 중 "1년간 오른 정도(최근 1달 빼고)"와 "60일 동안 덜 흔들린 정도" 순위를 합쳐 상위 20개를 같은 금액으로. 한 달마다 다시 뽑음.', '',
    ...picks.map((x, j) => `${j + 1}. ${x.name} (${x.k}) · 1년 오른 정도 ${P(x.mom)} · 하루 흔들림 ${(x.vol * 100).toFixed(1)}%`), '',
    '과거 가상 결과(상장폐지 포함, ETF 제외): 2015~2021 +25.1%(들고 있기 +27.4%), 2022~2026 +102.6%(들고 있기 +38.3%), 12-25 다시 계산. 12년 중 7년만 들고 있기보다 나았음.',
    '숫자는 과거 시뮬레이션이지 앞으로의 보장이 아님. 투자 결정은 본인 몫, 손실 가능.'].join('\n');
  const sinceMd = since ? `\n지난 목록(${since.from} 종가 → ${since.to} 종가, ${since.days}거래일, ${since.n}종목) 평균 ${(since.avg * 100).toFixed(1)}%, 같은 기간 코스피 ${since.kospi == null ? '?' : (since.kospi * 100).toFixed(1) + '%'} · 많이 오른 것 ${since.best.map(x => x.n + ' ' + (x.r * 100).toFixed(1) + '%').join(', ')} · 많이 내린 것 ${since.worst.map(x => x.n + ' ' + (x.r * 100).toFixed(1) + '%').join(', ')}` : '';
  fs.writeFileSync('out/picks.md', md + sinceMd); if (since) fs.writeFileSync('out/picks-since.json', JSON.stringify(since, null, 1));
  let alert = '';
  if (!prev || prev.month !== month) {
    const added = prev ? names.filter(n => !prev.names.includes(n)) : names, removed = prev ? prev.names.filter(n => !names.includes(n)) : [];
    alert = `이번 달 20종목이 정해졌어요. 새로 들어온 것: ${added.join(', ') || '없음'}${removed.length ? ' / 빠진 것: ' + removed.join(', ') : ''}. 과거 시뮬레이션 기준이며 투자 결정은 본인 몫, 손실 가능.`;
    fs.writeFileSync(prevF, JSON.stringify({ month, day: lastDay, names }, null, 1));
  }
  fs.writeFileSync('out/alert.txt', alert);
  console.log(md); console.log('알림:', alert || '(이번 달은 이미 보냄)');
})();
