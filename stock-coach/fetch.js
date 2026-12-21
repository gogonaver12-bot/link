// 무료 공개 페이지에서 일별 시세·외국인/기관 순매매 수량·종목 뉴스 제목을 받는다. 키 필요 없음.
const UA = { 'User-Agent': 'Mozilla/5.0 (compatible; stock-coach/1.0)' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const utf = new TextDecoder('utf-8', { fatal: true }), euc = new TextDecoder('euc-kr');
const dec = { decode: b => { try { return utf.decode(b); } catch (e) { return euc.decode(b); } } }; // 페이지마다 글자 방식이 달라서 자동 판별
const clean = s => s.replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();
const n = s => { const m = String(s).replace(/,/g, '').match(/[-+]?\d+(\.\d+)?/); return m ? +m[0] : null; };
async function get(url, extra = {}) {
  for (let i = 0; i < 3; i++) {
    try { const r = await fetch(url, { headers: { ...UA, ...extra } }); if (r.ok) return dec.decode(await r.arrayBuffer()); } catch (e) {}
    await sleep(1500 * (i + 1));
  }
  throw new Error('fetch failed ' + url);
}
// 네이버 금융 '외국인·기관 순매매' 표: 날짜, 종가, 전일비, 등락률, 거래량, 기관 순매매량, 외국인 순매매량, ...
async function flows(code, pages = 26) {
  const out = new Map();
  for (let p = 1; p <= pages; p++) {
    const h = await get(`https://finance.naver.com/item/frgn.naver?code=${code}&page=${p}`);
    for (const tr of h.split(/<tr[\s>]/i)) {
      const tds = [...tr.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/gi)].map(m => clean(m[1]));
      if (tds.length < 7 || !/^\d{4}\.\d{2}\.\d{2}$/.test(tds[0])) continue;
      const d = tds[0].replace(/\./g, '-');
      out.set(d, { d, close: n(tds[1]), vol: n(tds[4]), inst: n(tds[5]), frgn: n(tds[6]) });
    }
    await sleep(250);
  }
  return [...out.values()].filter(r => r.close).sort((a, b) => a.d < b.d ? -1 : 1);
}
// 네이버 금융 종목 뉴스 목록: 제목과 날짜(시각 포함)
async function news(code, pages = 40) {
  const out = [];
  for (let p = 1; p <= pages; p++) {
    let h; try { h = await get(`https://finance.naver.com/item/news_news.naver?code=${code}&page=${p}`, { Referer: `https://finance.naver.com/item/news.naver?code=${code}` }); } catch (e) { break; }
    const rows = [...h.matchAll(/class="tit"[^>]*>([\s\S]*?)<\/a>[\s\S]*?class="date"[^>]*>\s*([\d.]+\s[\d:]+)/g)];
    if (!rows.length) break;
    for (const m of rows) out.push({ title: clean(m[1]), at: m[2].replace(/\./g, '-').replace(/-\s/, ' ') });
    await sleep(250);
  }
  return out;
}
module.exports = { flows, news, sleep };
