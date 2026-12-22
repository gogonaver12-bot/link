// 검의 문장: 스테이지 9곳의 몬스터를 실제 크롬에서 찍어요 (서 있기, 맞기, 쓰러지기)
const { chromium } = require('playwright-core');
const path = require('path'), fs = require('fs');
const out = path.join(__dirname, 'out-bb'); fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch({ channel: 'chrome' });
  const p = await b.newPage({ viewport: { width: 390, height: 760 }, deviceScaleFactor: 2 });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
  await p.goto('file://' + path.join(__dirname, 'games', 'block-battle', 'index.html')); await p.waitForTimeout(2500);
  const box = await p.evaluate(() => { const r = document.getElementById('game').getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; });
  const full = { x: box.x, y: box.y, width: box.w, height: box.h * 200 / 432 };
  const foe = { x: box.x + box.w * 0.45, y: box.y + box.h * 40 / 432, width: box.w * 0.55, height: box.h * 165 / 432 };
  let n = 0; const shot = async (name, clip) => p.screenshot({ path: path.join(out, String(++n).padStart(3, '0') + '-' + name + '.png'), clip });
  await p.evaluate(() => window.__bb.startRun(['adel', 'bron', 'seryl'])); await p.waitForTimeout(2600);
  for (let i = 0; i < 9; i++) {
    await p.evaluate(i => window.__bb.goStage(i), i); await p.waitForTimeout(2400);
    const keys = await p.evaluate(() => window.__bb.G.foes.map(f => f.key).join('+'));
    await shot(`stage${i}-${keys}`, full); await shot(`stage${i}-${keys}-close`, foe);
    await p.evaluate(() => { const B = window.__bb; const f = B.G.foes[0]; B.playEvents([{ e: 'hit', foe: f.uid, dmg: 1, color: 'red', src: 'bron' }]); });
    await p.waitForTimeout(40); await shot(`stage${i}-hit`, foe);
    for (let k = 0; k < 30; k++) { if (!(await p.evaluate(() => window.__bb.busy))) break; await p.waitForTimeout(100); }
    if (i === 8) { await p.evaluate(() => { const B = window.__bb; const f = B.G.foes[0]; B.D.foes[0].rage = 1; }); await p.waitForTimeout(500); await shot(`stage${i}-rage`, foe); }
  }
  fs.writeFileSync(path.join(out, 'page-errors.txt'), errs.length ? errs.join('\n') : '오류 없음'); await b.close();
})();
