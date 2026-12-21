// 매일 계산: 후보 종목의 시세·외국인/기관 수량·뉴스로 점수와 5일 뒤 오를 확률을 낸다.
// 알림 파일(out/alert.txt)은 기준(확률 60%+, 살 만함, 검증 통과)을 넘는 종목이 있을 때만 채운다. 진짜 주문 기능 없음.
require('./guard.js')();
const C = require('./engine.js'), fs = require('fs'), { series: flows, news } = require('./fetch.js'), { features } = require('./lib.js');
const WATCH = { '005930': '삼성전자', '000660': 'SK하이닉스', '005380': '현대차', '373220': 'LG에너지솔루션', '207940': '삼성바이오로직스',
  '105560': 'KB금융', '034020': '두산에너빌리티', '329180': 'HD현대중공업', '035420': 'NAVER', '012450': '한화에어로스페이스' };
(async () => {
  fs.mkdirSync('out', { recursive: true });
  const out = [], all = {};
  for (const [code, name] of Object.entries(WATCH)) {
    try {
      const rows = await flows(code, 13), nl = await news(code, 3); all[code] = rows;
      const t = rows.length - 1, f = features(rows, t, nl);
      const fc = C.forecast(rows.map(r => r.close), rows.map(r => r.vol), { foreignBuy: f.frgn > 0, instBuy: f.inst > 0, goodNews: f.news.good.slice(0, 3), badNews: f.news.bad.slice(0, 3) });
      out.push({ name, code, date: rows[t].d, last: rows[t].close, frgn3: f.frgn, inst3: f.inst, ...fc });
    } catch (e) { out.push({ name, code, error: String(e).slice(0, 80) }); }
  }
  out.sort((a, b) => (b.pUp || 0) - (a.pUp || 0));
  const pct = x => x == null ? '-' : (x * 100).toFixed(0) + '%', q = x => x == null ? '-' : (x > 0 ? '+' : '') + Math.round(x).toLocaleString();
  const ok = out.filter(o => !o.error);
  const md = [`# 오늘의 계산 (${ok[0]?.date || ''} 장 마감 기준)`, '',
    ...ok.map(o => `- **${o.name}** ${o.call} · ${o.score}점 · 5일 뒤 오를 확률 ${pct(o.pUp)} · 범위 ${pct(o.mc?.low)}~${pct(o.mc?.high)} · 외국인 3일 ${q(o.frgn3)}주 · 기관 3일 ${q(o.inst3)}주 · 검증 ${o.backtest?.trustworthy ? '통과' : '미통과'}\n  - 이유: ${o.why.slice(0, 3).join(', ') || '-'}\n  - 위험: ${o.risk.slice(0, 3).join(', ') || '-'}\n  - 시간대: ${o.when}`),
    '', '숫자는 확률이지 확정이 아님. 투자 결정은 본인 몫, 손실 가능.'].join('\n');
  const hits = ok.filter(o => o.pUp >= 0.6 && o.call === '살 만함' && o.backtest?.trustworthy);
  fs.writeFileSync('out/alert.txt', hits.map(o => `${o.name}: 5일 뒤 오를 확률 ${pct(o.pUp)}, ${o.when}`).join('\n'));
  fs.writeFileSync('out/report.md', md); fs.writeFileSync('out/results.json', JSON.stringify({ at: new Date().toISOString(), out }, null, 1));
  console.log(md);
})();
