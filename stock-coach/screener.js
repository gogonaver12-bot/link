// 조건으로 회사 고르기 (무료 자료: 네이버 모바일 증권). 진짜 주문 기능 없음.
require('./guard');
const fs = require('fs'), L = require('./screen-lib');
const UA = { 'User-Agent': 'Mozilla/5.0', Referer: 'https://m.stock.naver.com/' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const ETF_RE = /^(KODEX|TIGER|RISE|ACE|KBSTAR|ARIRANG|HANARO|SOL|KOSEF|PLUS|TIMEFOLIO|WON|1Q|KIWOOM|TREX|FOCUS|마이티|에셋플러스|파워|히어로즈|UNICORN|VITA|TRUSTON|KCGI|ITF|BNK|KTOP|SMART|TRUE|QV|신한|미래에셋|삼성|KB|한투|대신|키움|NH|하나|IBK)\s|ETN|ETF|인버스|레버리지|선물|액티브|합성|채권|머니마켓|CD금리|KOFR|TDF|리츠|스팩|우$|우B$|우\(전환\)$/;
async function json(u) { for (let i = 0; i < 3; i++) { try { const r = await fetch(u, { headers: UA }); if (r.ok) return await r.json(); } catch (e) {} await sleep(800 * (i + 1)); } return null; }
async function daily(code) { const end = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10).replace(/-/g, '');
  for (let i = 0; i < 3; i++) { try { const t = await (await fetch(`https://api.finance.naver.com/siseJson.naver?symbol=${code}&requestType=1&startTime=20240901&endTime=${end}&timeframe=day`, { headers: UA })).text();
    const r = [...t.matchAll(/\["(\d{8})",\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)/g)].map(m => ({ d: m[1], c: +m[5], v: +m[6] })).filter(x => x.c > 0); if (r.length) return r; } catch (e) {} await sleep(800); } return []; }
async function pool(items, n, fn) { let i = 0; await Promise.all(Array.from({ length: n }, async () => { while (i < items.length) { const k = i++; await fn(items[k], k); } })); }
(async () => {
  fs.mkdirSync('out', { recursive: true });
  const U = [];
  for (const [mk, pages] of [['KOSPI', 4], ['KOSDAQ', 3]]) for (let p = 1; p <= pages; p++) {
    const j = await json(`https://m.stock.naver.com/api/stocks/marketValue/${mk}?page=${p}&pageSize=100`); const arr = j?.stocks || []; if (!arr.length) break;
    for (const s of arr) if (/^\d{6}$/.test(s.itemCode || '') && s.stockEndType === 'stock' && !ETF_RE.test(s.stockName || '')) U.push({ k: s.itemCode, name: s.stockName, mk, close: +s.closePriceRaw, mcapEok: +s.marketValueRaw / 1e8, tvEok: +s.accumulatedTradingValueRaw / 1e8 });
  }
  const pk = U.filter(x => x.mk === 'KOSPI').slice(0, 300), kq = U.filter(x => x.mk === 'KOSDAQ').slice(0, 200), list = [...pk, ...kq];
  console.log('대상', list.length, '(코스피', pk.length, '코스닥', kq.length + ')');
  const t0 = Date.now();
  await pool(list, 6, async (x) => {
    const [ig, an, tr, px] = await Promise.all([json(`https://m.stock.naver.com/api/stock/${x.k}/integration`), json(`https://m.stock.naver.com/api/stock/${x.k}/finance/annual`), json(`https://m.stock.naver.com/api/stock/${x.k}/trend?pageSize=20`), daily(x.k)]);
    Object.assign(x, L.fromIntegration(ig), L.fromAnnual(an), L.fromPrices(px)); x.frgn20 = L.foreign20(Array.isArray(tr) ? tr : tr?.trends || tr?.items, x.mcapEok * 1e8); x.days = px.length; x.last = px.at(-1)?.d;
  });
  console.log('받기', ((Date.now() - t0) / 1000).toFixed(0) + '초');
  // 맞는지 확인: (1) PER ≈ 종가/EPS (2) 값 빠진 비율 (3) 가격 날짜가 모두 같은 날인지
  const chk = { n: list.length, perMismatch: [], missing: {}, lastDays: {} };
  for (const x of list) { if (x.per > 0 && x.eps > 0) { const est = x.close / x.eps; if (Math.abs(est / x.per - 1) > 0.05) chk.perMismatch.push({ n: x.name, per: x.per, est: +est.toFixed(2) }); }
    chk.lastDays[x.last] = (chk.lastDays[x.last] || 0) + 1; }
  for (const f of L.FIELDS) chk.missing[f] = list.filter(x => x[f] == null || !Number.isFinite(x[f])).length;
  chk.perOkRate = 1 - chk.perMismatch.length / list.filter(x => x.per > 0 && x.eps > 0).length;
  const picks = fs.existsSync('out/picks.json') ? JSON.parse(fs.readFileSync('out/picks.json')).names : [];
  const P = v => v == null ? '-' : (v * 100).toFixed(0) + '%', F = (v, d = 1) => v == null ? '-' : v.toFixed(d);
  const day = Object.entries(chk.lastDays).sort((a, b) => b[1] - a[1])[0]?.[0] || '';
  const md = [`# 조건으로 회사 고르기 (${day.slice(0, 4)}-${day.slice(4, 6)}-${day.slice(6)} 장 마감 기준)`, '', `대상: 코스피 시총 상위 ${pk.length}개 + 코스닥 상위 ${kq.length}개(ETF·우선주·스팩·리츠 뺌). 자료: 네이버 증권(무료). 재무는 최근 결산(추정치 안 씀).`, ''];
  const res = {};
  const rules = [...L.PRESETS]; if (process.env.SCREEN_RULE) rules.push({ id: 'custom', name: '직접 넣은 조건', desc: process.env.SCREEN_RULE, rule: process.env.SCREEN_RULE, sort: null });
  for (const p of rules) { const s = L.screen(list, p.rule, p.sort, 10); const all = list.filter(L.parseRule(p.rule)); const ov = all.filter(x => picks.includes(x.name)).map(x => x.name);
    res[p.id] = { count: s.count, top: s.items.map(x => x.name), overlapWithPicks: ov };
    md.push(`## ${p.name} — ${s.count}곳`, `조건: ${p.desc}`, ...s.items.map((x, j) => `${j + 1}. ${x.name} (${x.mk}) · PER ${F(x.per)} · ROE ${F(x.roe)}% · 부채 ${F(x.debt, 0)}% · 배당 ${F(x.divYield)}% · 영업이익 ${P(x.opGrowth)} · 1년 ${P(x.mom)}`),
      `이번 달 20종목과 겹침: ${ov.length ? ov.join(', ') : '없음'}`, ''); }
  md.push(`확인: PER과 '종가÷EPS'가 5% 안에서 맞는 비율 ${(chk.perOkRate * 100).toFixed(1)}%, 가격 마지막 날 ${Object.keys(chk.lastDays).length}종류.`, '', '고르기 결과는 조건에 맞는 회사 목록일 뿐 추천이 아님. 투자 결정은 본인 몫, 손실 가능.');
  fs.writeFileSync('out/screen.md', md.join('\n'));
  fs.writeFileSync('out/screen.json', JSON.stringify({ day, res, check: { ...chk, perMismatch: chk.perMismatch.slice(0, 20) } }, null, 1));
  fs.writeFileSync('out/screen-data.json', JSON.stringify(list.map(({ k, name, mk, close, mcapEok, tvEok, per, pbr, roe, debt, divYield, revGrowth, opGrowth, opMargin, mom, vol, nearHi, frgn20, foreignRate, fy }) => ({ k, name, mk, close, mcapEok: Math.round(mcapEok), tvEok: Math.round(tvEok), per, pbr, roe, debt, divYield, revGrowth, opGrowth, opMargin, mom, vol, nearHi, frgn20, foreignRate, fy }))));
  console.log(md.join('\n')); console.log(JSON.stringify({ missing: chk.missing, perOkRate: chk.perOkRate, lastDays: chk.lastDays, perMismatch: chk.perMismatch.slice(0, 8) }));
})();
