// 검증된 팩터 방식 연도별 걷기 전진 2015~2021 (진짜 주문 없음)
// 한 달마다(20거래일) 상위 100종목 중 점수 높은 N개를 같은 비중으로 다시 담는다.
// 팩터: 모멘텀(12-1개월), 저변동성(60일), 외국인 순매수(20일), 섞기. 시장 필터: 100종목 지수가 200일선 아래면 현금.
// 해마다 직전 2년 성적으로 방식을 고르고(학습), 그해에 적용(검증). 고정 방식들도 같이 기록해 과적합 여부를 본다.
require('./guard.js')();
const fs = require('fs'), { load } = require('./loadhist.js');
const FEE_BUY = 0.00015, FEE_SELL = 0.00215, Y0 = 2015, Y1 = 2021;
(async () => {
  fs.mkdirSync('out', { recursive: true });
  const t0 = Date.now(); const { days, R } = await load(); const K = Object.keys(R);
  console.log('종목', K.length, '거래일', days.length, Math.round((Date.now() - t0) / 1000) + '초');
  const firstIdx = y => days.findIndex(d => d >= `${y}-01-01`);
  const ok = (k, t, back) => R[k][t] && R[k][t - back] && !R[k][t].filled;
  function top100(t) { return K.filter(k => ok(k, t, 300)).map(k => ({ k, v: R[k].slice(t - 59, t + 1).reduce((s, r) => s + (r ? r.raw * r.vol : 0), 0) })).sort((a, b) => b.v - a.v).slice(0, 100).map(x => x.k); }
  const sd = a => { const m = a.reduce((s, x) => s + x, 0) / a.length; return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / a.length); };
  function score(f, k, t) {
    const c = i => R[k][t - i].close;
    if (f === 'mom') return c(21) / c(252) - 1;
    if (f === 'lowvol') { const r = []; for (let i = 0; i < 60; i++) r.push(c(i) / c(i + 1) - 1); return -sd(r); }
    if (f === 'frgn') { let s = 0, v = 0; for (let i = 0; i < 20; i++) { s += R[k][t - i].frgn || 0; v += R[k][t - i].vol || 0; } return v ? s / v : 0; }
    if (f === 'reversal') return -(c(0) / c(21) - 1);
  }
  const rankAvg = (ks, fs, t) => { const sc = {}; for (const f of fs) { const arr = ks.map(k => [k, score(f, k, t)]).filter(x => isFinite(x[1])).sort((a, b) => a[1] - b[1]); arr.forEach(([k], i) => sc[k] = (sc[k] || 0) + i / arr.length); }
    return Object.entries(sc).sort((a, b) => b[1] - a[1]).map(x => x[0]); };
  // 시장 지수(그때그때 상위 100 같은 비중) 200일선
  const idx = new Array(days.length).fill(null); { let v = 1; for (let t = 260; t < days.length; t++) { const ks = K.filter(k => R[k][t] && R[k][t - 1]); v *= 1 + ks.reduce((s, k) => s + R[k][t].close / R[k][t - 1].close - 1, 0) / Math.max(1, ks.length); idx[t] = v; } }
  const ma = (t, n) => { let s = 0, c = 0; for (let i = 0; i < n; i++) if (idx[t - i] != null) { s += idx[t - i]; c++; } return c === n ? s / n : null; };
  function sim(p, from, to) {
    let val = 1, w = {}; let pk = 1, mdd = 0, trades = 0;
    for (let t = from; t < to; t++) {
      if ((t - from) % 20 === 0) {
        let want = [];
        const on = !p.timing || (idx[t] != null && ma(t, 200) != null && idx[t] >= ma(t, 200));
        if (on) { const U = top100(t).filter(k => ok(k, t, 260)); want = rankAvg(U, p.f, t).slice(0, p.n); }
        const nw = {}; for (const k of want) nw[k] = 1 / want.length;
        let turn = 0; for (const k of new Set([...Object.keys(w), ...Object.keys(nw)])) { const d = (nw[k] || 0) - (w[k] || 0); turn += d > 0 ? d * FEE_BUY : -d * FEE_SELL; if (Math.abs(d) > 1e-9) trades++; }
        val *= 1 - turn; w = nw;
      }
      let r = 0; for (const k in w) { const a = R[k][t], b = R[k][t + 1]; if (a && b) r += w[k] * (b.close / a.close - 1); }
      val *= 1 + r; // 현금 비중(빈 w)은 0% 수익
      // 비중 흐름 반영
      const tot = Object.keys(w).reduce((s, k) => s + w[k] * ((R[k][t + 1]?.close || 1) / (R[k][t]?.close || 1)), 0);
      if (tot > 0) for (const k in w) w[k] = w[k] * ((R[k][t + 1]?.close || 1) / (R[k][t]?.close || 1)) / tot;
      pk = Math.max(pk, val); mdd = Math.min(mdd, val / pk - 1);
    }
    return { ret: val - 1, mdd, trades };
  }
  function holdRet(from, to) { let val = 1, pk = 1, mdd = 0; let w = {};
    for (let t = from; t < to; t++) { if ((t - from) % 20 === 0) { const U = top100(t); w = Object.fromEntries(U.map(k => [k, 1 / U.length])); }
      let r = 0; for (const k in w) { const a = R[k][t], b = R[k][t + 1]; if (a && b) r += w[k] * (b.close / a.close - 1); } val *= 1 + r; pk = Math.max(pk, val); mdd = Math.min(mdd, val / pk - 1); }
    return { ret: val - 1, mdd }; }
  const S = []; for (const f of [['mom'], ['lowvol'], ['frgn'], ['reversal'], ['mom', 'lowvol'], ['lowvol', 'frgn'], ['mom', 'lowvol', 'frgn']]) for (const n of [10, 20]) for (const timing of [false, true]) S.push({ f, n, timing, name: f.join('+') + ` ${n}개${timing ? ' +시장필터' : ''}` });
  const FIX = ['lowvol 20개', 'mom+lowvol 20개', 'mom+lowvol 20개 +시장필터', 'lowvol+frgn 20개 +시장필터'];
  const years = []; let mW = 1, mH = 1; const mF = Object.fromEntries(FIX.map(n => [n, 1]));
  for (let y = Y0; y <= Y1; y++) {
    const a = firstIdx(y) - 1, b = firstIdx(y + 1) - 1, tr = firstIdx(y - 2) - 1;
    let best = null; for (const p of S) { const r = sim(p, tr, a); if (!best || r.ret > best.r.ret) best = { p, r }; }
    const r = sim(best.p, a, b), h = holdRet(a, b);
    const fixed = Object.fromEntries(FIX.map(n => { const p = S.find(s => s.name === n); return [n, sim(p, a, b).ret]; }));
    mW *= 1 + r.ret; mH *= 1 + h.ret; for (const n of FIX) mF[n] *= 1 + fixed[n];
    years.push({ year: y, pick: best.p.name, trainRet: best.r.ret, ret: r.ret, mdd: r.mdd, hold: h.ret, holdMdd: h.mdd, fixed });
    console.log(y, best.p.name, (r.ret * 100).toFixed(1), '들고있기', (h.ret * 100).toFixed(1), JSON.stringify(Object.fromEntries(Object.entries(fixed).map(([k, v]) => [k, +(v * 100).toFixed(1)]))));
  }
  const res = { at: new Date().toISOString(), years, totalWalk: mW - 1, totalHold: mH - 1, totalFixed: Object.fromEntries(FIX.map(n => [n, mF[n] - 1])),
    note: '종목은 지금 상장된 회사 중 그때 거래대금 상위 100개(생존 편향 남음). 수수료 0.015%, 매도세 포함 0.215%. 뉴스 없음.' };
  fs.writeFileSync('out/factors.json', JSON.stringify(res, null, 1));
  const P = v => (v * 100).toFixed(1) + '%';
  const md = ['# 팩터 방식 연도별 걷기 전진 2015~2021 (' + res.at.slice(0, 10) + ')', '',
    `7년 누적: 해마다 고르기 **${P(res.totalWalk)}** · 그냥 들고 있기 ${P(res.totalHold)}`,
    ...FIX.map(n => `- 고정 '${n}': ${P(res.totalFixed[n])}`), '',
    '| 해 | 고른 방식 | 결과 | 들고 있기 | ' + FIX.join(' | ') + ' |', '|---|---|---|---|' + FIX.map(() => '---|').join(''),
    ...years.map(x => `| ${x.year} | ${x.pick} | ${P(x.ret)} | ${P(x.hold)} | ` + FIX.map(n => P(x.fixed[n])).join(' | ') + ' |'), '', res.note, '숫자는 과거 시뮬레이션이지 앞으로의 보장이 아님. 투자 결정은 본인 몫, 손실 가능.'].join('\n');
  fs.writeFileSync('out/factors.md', md); console.log(md);
})();
