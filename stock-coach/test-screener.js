const a = require('assert'), L = require('./screen-lib');
a.strictEqual(L.num('5.78배'), 5.78); a.strictEqual(L.num('31,809원'), 31809); a.strictEqual(L.num('45.56%'), 45.56); a.strictEqual(L.num('-'), null); a.strictEqual(L.num('N/A'), null); a.strictEqual(L.num('-1,234'), -1234);
const integ = { totalInfos: [{ code: 'per', value: '5.78배' }, { code: 'pbr', value: '1.98배' }, { code: 'dividendYieldRatio', value: '3.27%' }, { code: 'eps', value: '31,809원' }] };
const I = L.fromIntegration(integ); a.strictEqual(I.per, 5.78); a.strictEqual(I.divYield, 3.27); a.strictEqual(I.eps, 31809);
const ann = { financeInfo: { trTitleList: [{ isConsensus: 'N', key: '202412' }, { isConsensus: 'N', key: '202512' }, { isConsensus: 'Y', key: '202612' }], rowList: [
  { title: '매출액', columns: { 202412: { value: '3,008,709' }, 202512: { value: '3,336,059' }, 202612: { value: '7,184,987' } } },
  { title: '영업이익', columns: { 202412: { value: '327,260' }, 202512: { value: '436,011' }, 202612: { value: '3,806,449' } } },
  { title: 'ROE', columns: { 202512: { value: '10.85' } } }, { title: '부채비율', columns: { 202512: { value: '29.94' }, 202612: { value: '-' } } }, { title: '영업이익률', columns: { 202512: { value: '13.07' } } }] } };
const A = L.fromAnnual(ann); a.strictEqual(A.fy, '202512'); // 추정치(2026) 안 씀
a.ok(Math.abs(A.revGrowth - (3336059 / 3008709 - 1)) < 1e-12); a.ok(Math.abs(A.opGrowth - (436011 / 327260 - 1)) < 1e-12); a.strictEqual(A.roe, 10.85); a.strictEqual(A.debt, 29.94);
// 가격 지표: 매일 1%씩 오르는 300일 → 흔들림 0, 고점 대비 1
const r = Array.from({ length: 300 }, (_, i) => ({ d: String(i), c: 100 * 1.01 ** i }));
const P = L.fromPrices(r); a.ok(P.vol < 1e-12); a.ok(Math.abs(P.nearHi - 1) < 1e-12); a.ok(Math.abs(P.mom - (1.01 ** 231 - 1)) < 1e-9);
a.strictEqual(L.fromPrices(r.slice(0, 100)).mom, null);
a.ok(Math.abs(L.foreign20([{ foreignerPureBuyQuant: '+1,000', closePrice: '10,000' }, { foreignerPureBuyQuant: '-500', closePrice: '10,000' }], 1e8) - 0.05) < 1e-12);
// 조건 거르기
const list = [{ n: 'A', per: 8, pbr: 1, roe: 12, debt: 50 }, { n: 'B', per: 15, pbr: 1, roe: 12, debt: 50 }, { n: 'C', per: 9, pbr: 1, roe: null, debt: 50 }, { n: 'D', per: -3, pbr: 0.5, roe: 20, debt: 10 }, { n: 'E', per: 6, pbr: 1.2, roe: 10, debt: 99 }];
const s = L.screen(list, L.PRESETS[0].rule, L.PRESETS[0].sort); a.deepStrictEqual(s.items.map(x => x.n), ['E', 'A']); // B 비쌈, C 값 없음, D 적자
a.throws(() => L.parseRule('hack>1')); a.throws(() => L.parseRule('per<<1'));
for (const p of L.PRESETS) L.parseRule(p.rule);
console.log('screener 시험 통과');
