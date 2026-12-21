// 주식 판단 엔진 v1 — 진짜 주문 기능 없음. 판단·가상 장부만.
(function (root) {
  const avg = a => a.reduce((s, x) => s + x, 0) / a.length;
  const sma = (a, n) => a.length >= n ? avg(a.slice(-n)) : null;
  function rsi(c, n = 14) {
    if (c.length <= n) return null;
    let g = 0, l = 0;
    for (let i = c.length - n; i < c.length; i++) { const d = c[i] - c[i - 1]; d > 0 ? g += d : l -= d; }
    return l === 0 ? 100 : 100 - 100 / (1 + g / l);
  }
  // 차트 숫자 → 지표
  function indicators(closes, volumes = []) {
    const last = closes.at(-1), prev = closes.at(-2);
    const ma20 = sma(closes, 20), ma60 = sma(closes, 60);
    const ma60prev = closes.length > 65 ? avg(closes.slice(-65, -5)) : null;
    const y = closes.slice(-250), hi = Math.max(...y), lo = Math.min(...y);
    let volSpike = null, upVol = null;
    if (volumes.length >= 21) {
      const v20 = avg(volumes.slice(-21, -1));
      volSpike = last > prev && volumes.at(-1) >= v20 * 1.5;
      let u = 0, d = 0;
      for (let i = closes.length - 5; i < closes.length; i++) closes[i] > closes[i - 1] ? u += volumes[i] : d += volumes[i];
      upVol = u > d;
    }
    return {
      last, prev, ma20, ma60, rsi: rsi(closes),
      aboveMa20: ma20 != null ? last > ma20 : null,
      ma20AboveMa60: ma20 != null && ma60 != null ? ma20 > ma60 : null,
      ma60Rising: ma60 != null && ma60prev != null ? ma60 > ma60prev : null,
      nearHigh: last >= hi * 0.75, farFromLow: last >= lo * 1.3,
      gap20: ma20 ? (last / ma20 - 1) * 100 : null,
      jumpYesterday: prev ? (last / prev - 1) * 100 >= 10 : false,
      volSpike, upVol,
    };
  }
  // 지표 + 수급 + 뉴스 → 점수·판단·이유
  function judge(ind, ext = {}) {
    const why = [], risk = [], unknown = [];
    let s = 0;
    const add = (ok, pts, yes, no, label) => {
      if (ok == null) { unknown.push(label); return; }
      if (ok) { s += pts; why.push(yes); } else if (no) risk.push(no);
    };
    add(ind.aboveMa20, 8, '종가가 20일선 위(단기 상승)', '종가가 20일선 아래', '20일선');
    add(ind.ma20AboveMa60, 9, '20일선이 60일선 위(정배열)', '20일선이 60일선 아래(역배열)', '60일선');
    add(ind.ma60Rising, 8, '60일선이 오르는 중(와인스타인 2단계)', '60일선이 꺾임', '60일선 방향');
    add(ind.nearHigh, 8, '52주 고점 -25% 안(미너비니 기준)', '52주 고점에서 25% 넘게 떨어짐', '52주 고점');
    add(ind.farFromLow, 7, '52주 저점보다 30% 이상 위', null, '52주 저점');
    add(ind.volSpike, 10, '오른 날 거래량 1.5배+(오닐 돌파)', null, '거래량');
    add(ind.upVol, 5, '최근 5일 오른 날 거래량이 더 큼(매집)', '최근 5일 내린 날 거래량이 더 큼(분산)', '거래량 흐름');
    add(ext.foreignBuy, 8, '외국인 연속 순매수', '외국인 순매도', '외국인 수급');
    add(ext.instBuy, 7, '기관 연속 순매수', '기관 순매도', '기관 수급');
    if (ext.foreignBuy === false && ext.instBuy === false) s -= 5;
    const good = ext.goodNews || [], bad = ext.badNews || [];
    s += Math.min(15, good.length * 5) - bad.length * 5;
    good.forEach(n => why.push('호재: ' + n)); bad.forEach(n => risk.push('악재: ' + n));
    let heat = 15;
    if (ind.rsi != null && ind.rsi > 70) { heat -= 7; risk.push(`RSI ${ind.rsi.toFixed(0)}로 과열`); }
    if (ind.gap20 != null && ind.gap20 > 10) { heat -= 5; risk.push(`20일선보다 ${ind.gap20.toFixed(0)}% 위, 추격 위험`); }
    if (ind.jumpYesterday) { heat -= 5; risk.push('하루 +10% 급등 뒤라 추격 금지'); }
    s += Math.max(0, heat);
    s = Math.max(0, Math.min(100, Math.round(s)));
    let call = s >= 70 ? '살 만함' : s >= 45 ? '관망' : '팔 때';
    if (call === '살 만함' && ext.marketDown) { call = '관망'; risk.push('코스피가 20일선 아래라 시장 방향이 나쁨(오닐 M)'); }
    if (ext.entry && ind.last <= ext.entry * 0.93) { call = '팔 때'; risk.push('산 값보다 -7% 이하, 손절 규칙'); }
    const conf = unknown.length >= 4 ? '낮음' : unknown.length >= 2 ? '보통' : '높음';
    const when = call === '살 만함' ? '9:30~11:00 1차, 14:30~15:20 2차로 나눠서(9:00~9:30 추격 금지)'
      : call === '팔 때' ? '9:30 이후 반등 때 정리, 늦어도 15:20 전' : '오늘은 지켜보기';
    return { score: s, call, why, risk, unknown, conf, when };
  }
  // 가상 장부: 진짜 돈 아님
  function newLedger(budget = 1000000) { return { budget, cash: budget, pos: [], log: [], calls: [] }; }
  function buy(L, name, price, won, date) {
    const max = L.budget * 0.3;
    if (L.pos.length >= 3 && !L.pos.find(p => p.name === name)) throw new Error('최대 3종목');
    if (won > max) throw new Error('한 종목 최대 ' + max.toLocaleString() + '원');
    if (won > L.cash) throw new Error('가상 현금 부족');
    const qty = Math.floor(won / price); if (qty < 1) throw new Error('1주도 못 삼');
    const cost = qty * price; L.cash -= cost;
    L.pos.push({ name, qty, price, date }); L.log.push({ t: '매수', name, qty, price, date });
    return qty;
  }
  function sell(L, name, price, date) {
    const i = L.pos.findIndex(p => p.name === name); if (i < 0) throw new Error('없는 종목');
    const p = L.pos[i]; L.cash += p.qty * price; L.pos.splice(i, 1);
    const pnl = (price - p.price) * p.qty;
    L.log.push({ t: '매도', name, qty: p.qty, price, date, pnl }); return pnl;
  }
  function record(L, name, call, price, date) { L.calls.push({ name, call, price, date, next: null }); }
  function grade(L, name, nextPrice) {
    const c = L.calls.find(x => x.name === name && x.next == null); if (!c) return null;
    c.next = nextPrice;
    const up = nextPrice > c.price;
    c.hit = c.call === '살 만함' ? up : c.call === '팔 때' ? !up : Math.abs(nextPrice / c.price - 1) < 0.02;
    return c.hit;
  }
  function stats(L) {
    const g = L.calls.filter(c => c.next != null), hit = g.filter(c => c.hit).length;
    const value = L.cash + L.pos.reduce((s, p) => s + p.qty * p.price, 0);
    return { graded: g.length, hitRate: g.length ? hit / g.length : null, value, pnl: value - L.budget };
  }

  // ---- 계산 부분: 확률·시뮬레이션·백테스트 ----
  function rng(seed) { let x = seed >>> 0 || 1; return () => (x = (x * 1664525 + 1013904223) >>> 0) / 4294967296; }
  const rets = c => c.slice(1).map((x, i) => x / c[i] - 1);
  // 몬테카를로: 최근 250일 하루 수익률을 무작위로 다시 뽑아 days일 뒤 가격을 n번 그려 봄
  function monteCarlo(closes, days = 5, n = 50000, seed = 7) {
    const r = Float64Array.from(rets(closes.slice(-251))); if (r.length < 30) return null;
    const R = rng(seed), out = new Float64Array(n), L = r.length;
    let up = 0, l7 = 0;
    for (let k = 0; k < n; k++) { let v = 1; for (let d = 0; d < days; d++) v *= 1 + r[(R() * L) | 0]; v -= 1; out[k] = v; if (v > 0) up++; if (v <= -0.07) l7++; }
    out.sort();
    const q = p => out[Math.floor(p * (n - 1))];
    return { days, runs: n, pUp: up / n, median: q(0.5), low: q(0.1), high: q(0.9),
      pLoss7: l7 / n };
  }
  // 과거 날마다 점수를 매겨 보고, 그 뒤 h일 수익을 기록 (뉴스·수급은 과거치가 없어 차트 점수만)
  function history(closes, vols, h = 5, from = 70) {
    const rows = [];
    for (let t = from; t + h < closes.length; t++) {
      const c = closes.slice(0, t + 1), v = vols.length ? vols.slice(0, t + 1) : [];
      const sc = judge(indicators(c, v), {}).score;
      rows.push({ t, score: sc, fwd: closes[t + h] / closes[t] - 1 });
    }
    return rows;
  }
  const winRate = rows => rows.length ? rows.filter(r => r.fwd > 0).length / rows.length : null;
  // 앞 70%로 기준점 고르고(학습), 뒤 30%로 맞는지 확인(검증) — 과적합 막기
  function backtest(closes, vols = [], h = 5) {
    const rows = history(closes, vols, h); if (rows.length < 60) return null;
    const cut = Math.floor(rows.length * 0.7), train = rows.slice(0, cut), test = rows.slice(cut);
    let best = null;
    for (let th = 30; th <= 80; th += 5) {
      const pick = train.filter(r => r.score >= th); if (pick.length < 15) continue;
      const w = winRate(pick), avgR = pick.reduce((s, r) => s + r.fwd, 0) / pick.length;
      if (!best || avgR > best.avgR) best = { th, w, avgR, n: pick.length };
    }
    if (!best) return null;
    const tp = test.filter(r => r.score >= best.th);
    return { horizon: h, threshold: best.th,
      train: { n: best.n, winRate: best.w, avg: best.avgR },
      test: { n: tp.length, winRate: winRate(tp), avg: tp.length ? tp.reduce((s, r) => s + r.fwd, 0) / tp.length : null },
      baseline: winRate(test), // 아무 때나 샀을 때
      trustworthy: tp.length >= 10 && winRate(tp) > winRate(test) };
  }
  // 오늘 점수와 비슷했던 과거 날들의 실제 승률
  function similarDays(closes, vols, score, h = 5) {
    const rows = history(closes, vols, h).filter(r => Math.abs(r.score - score) <= 10);
    return { n: rows.length, winRate: winRate(rows), avg: rows.length ? rows.reduce((s, r) => s + r.fwd, 0) / rows.length : null };
  }
  // 한 종목 전체 계산: 판단 + 확률
  function forecast(closes, vols = [], ext = {}, h = 5) {
    const j = judge(indicators(closes, vols), ext), mc = monteCarlo(closes, h);
    const sim = similarDays(closes, vols, j.score, h), bt = backtest(closes, vols, h);
    // 확률 = 비슷한 날 승률(표본 많으면 무게↑)과 몬테카를로를 섞음
    let p = mc ? mc.pUp : 0.5;
    if (sim.n >= 20) { const w = Math.min(0.7, sim.n / 100); p = w * sim.winRate + (1 - w) * p; }
    return { ...j, pUp: p, mc, similar: sim, backtest: bt };
  }
  const api = { monteCarlo, history, backtest, similarDays, forecast, sma, rsi, indicators, judge, newLedger, buy, sell, record, grade, stats };
  if (typeof module !== 'undefined') module.exports = api; else root.Coach = api;
})(this);
