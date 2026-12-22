// 공통: 뉴스 점수, 수급 특징, 걷기 전진 시뮬레이션(미래 정보 금지)
const C = require('./engine.js');
const GOOD = ['수주', '역대 최대', '최대 실적', '흑자', '상향', '협력', '계약', '승인', '배당', '자사주', '신고가', '호실적', '수혜'];
const BAD = ['통제', '규제', '소송', '적자', '하향', '조사', '리콜', '감산', '유상증자', '담합', '급락', '쇼크', '부진'];
function newsOn(newsList, day, back = 5) { // day 장 마감 뒤 판단: day까지 나온 뉴스만
  const end = day + ' 23:59', startD = new Date(day); startD.setDate(startD.getDate() - back);
  const start = startD.toISOString().slice(0, 10);
  const g = [], b = [];
  for (const x of newsList) { if (x.at > end || x.at < start) continue;
    if (BAD.some(k => x.title.includes(k))) b.push(x.title.slice(0, 40)); else if (GOOD.some(k => x.title.includes(k))) g.push(x.title.slice(0, 40)); }
  return { good: g, bad: b, covered: newsList.length && newsList.at(-1).at <= end };
}
function features(rows, t, newsList, p = {}) {
  const s0 = Math.max(0, t - 320); // 계산에 필요한 최근 320일만 (속도)
  const c = rows.slice(s0, t + 1).map(r => r.close), v = rows.slice(s0, t + 1).map(r => r.vol);
  const k = p.flowDays || 3, w = rows.slice(Math.max(0, t - k + 1), t + 1);
  const frgn = w.reduce((s, r) => s + (r.frgn || 0), 0), inst = w.reduce((s, r) => s + (r.inst || 0), 0);
  const nw = newsList ? newsOn(newsList, rows[t].d) : { good: [], bad: [], covered: false };
  const known = w.some(r => r.frgn != null);
  const ext = known ? { foreignBuy: frgn > 0, instBuy: inst > 0 } : {};
  if (nw.covered) { ext.goodNews = nw.good.slice(0, 3); ext.badNews = nw.bad.slice(0, 3); }
  const ind = C.indicators(c, v), j = C.judge(ind, ext);
  return { score: j.score, j, ind, frgn, inst, news: nw, last: c.at(-1) };
}
module.exports = { features, newsOn };
