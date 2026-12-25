// 조건으로 회사 고르기: 숫자 읽기·지표 계산·조건 거르기 (자료 받기와 분리해 시험 가능)
const num = s => { if (s == null) return null; const t = String(s).replace(/[,%배원\s]/g, ''); if (t === '' || t === '-' || t === 'N/A') return null; const v = Number(t); return Number.isFinite(v) ? v : null; };
const sd = a => { const m = a.reduce((s, x) => s + x, 0) / a.length; return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / a.length); };
// integration 응답 → 기본 값
function fromIntegration(j) {
  const o = {}; for (const t of j?.totalInfos || []) o[t.code] = num(t.value);
  return { per: o.per, pbr: o.pbr, eps: o.eps, divYield: o.dividendYieldRatio, foreignRate: o.foreignRate, hi52: o.highPriceOf52Weeks, lo52: o.lowPriceOf52Weeks };
}
// finance/annual 응답 → 실제(추정 아닌) 최근 2년으로 성장률, ROE, 부채비율
function fromAnnual(j) {
  const fi = j?.financeInfo; if (!fi) return {};
  const keys = (fi.trTitleList || []).filter(x => x.isConsensus === 'N').map(x => x.key).sort();
  const row = t => (fi.rowList || []).find(r => r.title === t)?.columns || {};
  const last = keys.at(-1), prev = keys.at(-2), g = (t) => { const c = row(t); const a = num(c[last]?.value), b = num(c[prev]?.value); return a != null && b != null && b > 0 ? a / b - 1 : null; };
  return { fy: last, revGrowth: g('매출액'), opGrowth: g('영업이익'), roe: num(row('ROE')[last]?.value), debt: num(row('부채비율')[last]?.value), opMargin: num(row('영업이익률')[last]?.value) };
}
// 일별 [{d,c,v}] → 1년 오른 정도(최근 1달 빼고), 60일 흔들림, 52주 고점 대비
function fromPrices(r) {
  const c = r.map(x => x.c), n = c.length; if (n < 260) return { mom: null, vol: null, nearHi: null };
  const rr = []; for (let j = n - 60; j < n; j++) rr.push(c[j] / c[j - 1] - 1);
  const hi = Math.max(...c.slice(-250));
  return { mom: c[n - 22] / c[n - 253] - 1, vol: sd(rr), nearHi: c[n - 1] / hi };
}
// trend 응답(최근 날짜부터) → 20일 외국인 순매수 금액 / 시가총액
function foreign20(rows, mcap) {
  const xs = (rows || []).slice(0, 20); if (!xs.length || !mcap) return null;
  return xs.reduce((s, x) => s + (num(x.foreignerPureBuyQuant) || 0) * (num(x.closePrice) || 0), 0) / mcap;
}
// 조건 문자열: "per<12, roe>=10, debt<100" → 함수. 값이 없는 회사는 그 조건에서 빠짐.
const FIELDS = ['per', 'pbr', 'roe', 'debt', 'divYield', 'revGrowth', 'opGrowth', 'opMargin', 'mom', 'vol', 'nearHi', 'frgn20', 'mcapEok', 'tvEok', 'foreignRate'];
function parseRule(text) {
  const parts = String(text).split(',').map(s => s.trim()).filter(Boolean);
  const conds = parts.map(p => { const m = p.match(/^([a-zA-Z0-9]+)\s*(<=|>=|<|>|=)\s*(-?[\d.]+)$/); if (!m || !FIELDS.includes(m[1])) throw new Error('모르는 조건: ' + p); return { f: m[1], op: m[2], v: +m[3] }; });
  return x => conds.every(({ f, op, v }) => { const a = x[f]; if (a == null || !Number.isFinite(a)) return false; return op === '<' ? a < v : op === '<=' ? a <= v : op === '>' ? a > v : op === '>=' ? a >= v : a === v; });
}
// 미리 정한 조건 묶음(이름, 쉬운 설명, 조건, 정렬)
const PRESETS = [
  { id: 'value', name: '싸고 튼튼한 회사', desc: 'PER 12배 미만, PBR 1.5배 미만, ROE 10% 이상, 부채비율 100% 미만', rule: 'per>0, per<12, pbr<1.5, roe>=10, debt<100', sort: ['per', 1] },
  { id: 'growth', name: '실적이 크게 는 회사', desc: '최근 결산 매출 10%↑, 영업이익 20%↑, 영업이익률 5% 이상', rule: 'revGrowth>=0.10, opGrowth>=0.20, opMargin>=5', sort: ['opGrowth', -1] },
  { id: 'dividend', name: '배당 많이 주는 회사', desc: '배당수익률 4% 이상, 부채비율 150% 미만, ROE 5% 이상', rule: 'divYield>=4, debt<150, roe>=5', sort: ['divYield', -1] },
  { id: 'trend', name: '오르는 흐름 + 외국인 매수', desc: '1년 오른 정도 플러스, 52주 고점의 90% 이상, 20일 외국인 순매수', rule: 'mom>0, nearHi>=0.9, frgn20>0', sort: ['mom', -1] },
  { id: 'calm', name: '덜 흔들리는 큰 회사', desc: '시총 1조 이상, 하루 흔들림 1.5% 미만, 부채비율 150% 미만', rule: 'mcapEok>=10000, vol<0.015, debt<150', sort: ['vol', 1] },
];
function screen(list, rule, sort, limit = 20) {
  const f = typeof rule === 'function' ? rule : parseRule(rule);
  const out = list.filter(f); if (sort) { const [k, d] = sort; out.sort((a, b) => d * (a[k] - b[k])); }
  return { count: out.length, items: out.slice(0, limit) };
}
module.exports = { num, fromIntegration, fromAnnual, fromPrices, foreign20, parseRule, PRESETS, screen, FIELDS };
