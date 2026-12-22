// 검의 문장: 기술 31개를 하나씩 실제 크롬에서 터뜨리며 순간마다 찍어요 (전투 화면만 잘라서)
const { chromium } = require('playwright-core');
const path = require('path'), fs = require('fs');
const out = path.join(__dirname, 'out-bb'); fs.mkdirSync(out, { recursive: true });
const PARTIES = [['adel', 'elis', 'luka'], ['bron', 'seryl', 'zero'], ['fin', 'mora', 'kai'], ['morgan', 'adel', 'elis']];
(async () => {
  const b = await chromium.launch({ channel: 'chrome' });
  const p = await b.newPage({ viewport: { width: 390, height: 760 }, deviceScaleFactor: 2 });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
  await p.goto('file://' + path.join(__dirname, 'games', 'block-battle', 'index.html')); await p.waitForTimeout(2500);
  const box = await p.evaluate(() => { const r = document.getElementById('game').getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; });
  const clip = { x: box.x, y: box.y, width: box.w, height: box.h * 200 / 432 };
  let n = 0; const shot = async name => p.screenshot({ path: path.join(out, String(++n).padStart(3, '0') + '-' + name + '.png'), clip });
  const done = new Set();
  for (const party of PARTIES) {
    await p.evaluate(pt => window.__bb.startRun(pt), party); await p.waitForTimeout(2600); await shot('stand-' + party.join('+'));
    for (const hid of party) { if (done.has(hid)) continue; done.add(hid);
      for (let tier = 0; tier < 3; tier++) {
        const info = await p.evaluate(([hid, tier]) => { const B = window.__bb; const H = B.HEROES.find(h => h.id === hid); const s = H.sk[tier]; const foes = B.G.foes.filter(f => f.hp > 0);
          const hits = (s.k === 'aoe' ? foes : s.k === 'multi' ? Array.from({ length: s.hits }, () => foes[0]) : s.k === 'chain' ? foes : [foes[0]]).map(f => ({ e: 'hit', foe: f.uid, dmg: 1, color: H.color, src: hid }));
          B.playEvents([{ e: 'skill', hero: hid, tier, fx: s.fx, name: s.n, awake: tier === 2 }].concat(hits)); return s.fx; }, [hid, tier]);
        for (const ms of (tier === 0 ? [260, 330, 330, 360] : [1000, 380, 380, 420])) { await p.waitForTimeout(ms); await shot(hid + '-' + tier + '-' + info); }
        for (let k = 0; k < 40; k++) { if (!(await p.evaluate(() => window.__bb.busy))) break; await p.waitForTimeout(150); }
        await p.evaluate(() => { const G = window.__bb.G; G.foes.forEach(f => { f.hp = f.maxHp; }); }); await p.waitForTimeout(300);
      }
    }
  }
  fs.writeFileSync(path.join(out, 'page-errors.txt'), errs.length ? errs.join('\n') : '오류 없음'); await b.close();
})();
