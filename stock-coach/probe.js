// 네이버 새 페이지용 자료 경로 확인 (결과 구조만 짧게 출력)
const UA = { 'User-Agent': 'Mozilla/5.0', Referer: 'https://m.stock.naver.com/' };
const urls = [
  'https://m.stock.naver.com/api/stock/005930/trend?pageSize=10',
  'https://m.stock.naver.com/api/stock/005930/trend?pageSize=10&bizdate=20250601',
  'https://m.stock.naver.com/api/news/stock/005930?pageSize=10&page=1',
  'https://m.stock.naver.com/api/news/stock/005930?pageSize=10&page=60',
  'https://api.stock.naver.com/news/stock/005930?pageSize=10&page=1',
];
(async () => { for (const u of urls) { try { const r = await fetch(u, { headers: UA }); const t = await r.text(); console.log('==', r.status, u, '\n', t.slice(0, 600).replace(/\s+/g, ' ')); } catch (e) { console.log('==ERR', u, String(e).slice(0, 80)); } } })();
