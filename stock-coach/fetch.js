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
    if (p === 1 && !out.size) { // 표를 못 읽으면 원인 확인용으로 짧게 남기고 멈춤
      console.log('flows 표 없음', code, 'len', h.length, 'title', (h.match(/<title>([^<]*)/) || [])[1], 'td', (h.match(/<td/g) || []).length, h.slice(h.search(/\d{4}\.\d{2}\.\d{2}/) - 200, h.search(/\d{4}\.\d{2}\.\d{2}/) + 300).replace(/\s+/g, ' '));
      break;
    }
    await sleep(250);
  }
  return [...out.values()].filter(r => r.close).sort((a, b) => a.d < b.d ? -1 : 1);
}

// 네이버 새 자료 경로(모바일 증권): 일별 종가·거래량·외국인/기관 순매수 수량
const MUA = { ...UA, Referer: 'https://m.stock.naver.com/' };
async function trend(code, pages = 10) {
  const out = new Map(); let biz = '';
  for (let p = 0; p < pages; p++) {
    const r = await fetch(`https://m.stock.naver.com/api/stock/${code}/trend?pageSize=60${biz ? '&bizdate=' + biz : ''}`, { headers: MUA });
    const arr = await r.json(); if (!Array.isArray(arr) || !arr.length) break;
    for (const x of arr) { const d = `${x.bizdate.slice(0, 4)}-${x.bizdate.slice(4, 6)}-${x.bizdate.slice(6, 8)}`;
      out.set(d, { d, close: n(x.closePrice), vol: n(x.accumulatedTradingVolume), inst: n(x.organPureBuyQuant), frgn: n(x.foreignerPureBuyQuant) }); }
    const last = new Date(arr.at(-1).bizdate.replace(/(\d{4})(\d{2})(\d{2})/, '$1-$2-$3')); last.setDate(last.getDate() - 1);
    biz = last.toISOString().slice(0, 10).replace(/-/g, ''); await sleep(200);
  }
  return [...out.values()].filter(r => r.close).sort((a, b) => a.d < b.d ? -1 : 1);
}
async function news2(code, pages = 60) {
  const out = [];
  for (let p = 1; p <= pages; p++) {
    let arr; try { arr = await (await fetch(`https://m.stock.naver.com/api/news/stock/${code}?pageSize=20&page=${p}`, { headers: MUA })).json(); } catch (e) { break; }
    const items = Array.isArray(arr) ? arr.flatMap(g => g.items || []) : []; if (!items.length) break;
    for (const it of items) { const t = String(it.datetime); out.push({ title: clean(it.titleFull || it.title || ''), at: `${t.slice(0, 4)}-${t.slice(4, 6)}-${t.slice(6, 8)} ${t.slice(8, 10)}:${t.slice(10, 12)}` }); }
    await sleep(150);
  }
  return out.sort((a, b) => a.at < b.at ? 1 : -1); // 최신이 앞
}
// 대체: 야후 일별 시세(수급 없음)
async function yahoo(code, range = '2y') {
  const sfx = ['247540', '086520'].includes(code) ? '.KQ' : '.KS';
  const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${code}${sfx}?range=${range}&interval=1d`, { headers: UA });
  const j = await r.json(), x = j.chart.result[0], q = x.indicators.quote[0];
  return x.timestamp.map((t, i) => ({ d: new Date((t + 9 * 3600) * 1000).toISOString().slice(0, 10), close: q.close[i], vol: q.volume[i] || 0, inst: null, frgn: null })).filter(r => r.close);
}
// 시세는 야후, 수급은 네이버에서 받아 날짜로 합침
async function series(code, pages = 26) {
  let nv = []; try { nv = await trend(code, Math.ceil(pages * 20 / 60)); } catch (e) { console.log('trend 실패', code, String(e).slice(0, 60)); }
  if (nv.length > Math.min(200, pages * 15)) return nv;
  try { const old = await flows(code, pages); if (old.length > nv.length) nv = old; } catch (e) {}
  if (nv.length > 200) return nv;
  const y = await yahoo(code); const m = new Map(nv.map(r => [r.d, r]));
  return y.map(r => m.has(r.d) ? { ...r, inst: m.get(r.d).inst, frgn: m.get(r.d).frgn } : r);
}
// 네이버 금융 종목 뉴스 목록: 제목과 날짜(시각 포함)
async function news(code, pages = 40) {
  const out = [];
  for (let p = 1; p <= pages; p++) {
    let h; try { h = await get(`https://finance.naver.com/item/news_news.naver?code=${code}&page=${p}`, { Referer: `https://finance.naver.com/item/news.naver?code=${code}` }); } catch (e) { break; }
    const rows = [...h.matchAll(/class="tit"[^>]*>([\s\S]*?)<\/a>[\s\S]*?class="date"[^>]*>\s*([\d.]+\s[\d:]+)/g)];
    if (!rows.length) { if (p === 1) console.log('news 목록 없음', code, 'len', h.length, 'title', (h.match(/<title>([^<]*)/) || [])[1]); break; }
    for (const m of rows) out.push({ title: clean(m[1]), at: m[2].replace(/\./g, '-').replace(/-\s/, ' ') });
    await sleep(250);
  }
  return out;
}
module.exports = { flows, news: news2, newsOld: news, trend, yahoo, series, sleep };
