// 네이버 모바일 증권 자료 구조 확인(조건 검색용)
const UA = { 'User-Agent': 'Mozilla/5.0', Referer: 'https://m.stock.naver.com/' };
const urls = [
  'https://m.stock.naver.com/api/stock/005930/integration',
  'https://m.stock.naver.com/api/stock/005930/finance/annual',
  'https://m.stock.naver.com/api/stock/005930/basic',
  'https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=1&pageSize=2',
];
(async () => { for (const u of urls) { try { const r = await fetch(u, { headers: UA }); const t = await r.text(); console.log('==', r.status, u, '\n', t.slice(0, 2500).replace(/\s+/g, ' ')); } catch (e) { console.log('==ERR', u, String(e).slice(0, 80)); } } })();
