// 크롬으로 게임을 띄우고 몇 번 눌러 본 뒤 화면을 찍어요.
const { chromium } = require('playwright-core');
const path = require('path'), fs = require('fs');
const out = path.join(__dirname, 'out'); fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch({ channel: 'chrome', args: ['--autoplay-policy=no-user-gesture-required'] });
  const errs = [];
  for (const g of ['macaron-sort', 'color-train', 'tteok-tower']) {
    const p = await b.newPage({ viewport: { width: 390, height: 800 }, deviceScaleFactor: 2, hasTouch: false });
    p.on('pageerror', e => errs.push(g + ': ' + e.message));
    p.on('console', m => { if (m.type() === 'error' && !/fonts\.g/.test(m.text())) errs.push(g + ' console: ' + m.text()); });
    await p.goto('file://' + path.join(__dirname, 'games', g, 'index.html'));
    await p.waitForTimeout(1500);
    await p.screenshot({ path: path.join(out, g + '-1.png') });
    { const j = await p.screenshot({ type: 'jpeg', quality: 55 }); console.log('SHOT ' + g + '-1 ' + j.toString('base64')); }
    const box = await p.locator('#cv').boundingBox();
    if (g === 'macaron-sort') {
      for (let i = 0; i < 12; i++) { await p.mouse.click(box.x + 40 + (i * 71) % (box.width - 60), box.y + box.height * (i % 2 ? 0.35 : 0.7)); await p.waitForTimeout(350); }
    }
    if (g === 'color-train') {
      for (let i = 0; i < 10; i++) { await p.mouse.click(box.x + box.width * (0.2 + 0.3 * (i % 3)), box.y + box.height - 95); await p.waitForTimeout(500); }
      await p.waitForTimeout(800);
    }
    if (g === 'tteok-tower') {
      for (let i = 0; i < 9; i++) { await p.mouse.click(box.x + box.width / 2, box.y + box.height / 2); await p.waitForTimeout(720); }
    }
    await p.screenshot({ path: path.join(out, g + '-2.png') });
    await p.waitForTimeout(1200);
    await p.screenshot({ path: path.join(out, g + '-3.png') });
    for (const n of [1, 2, 3]) { const j = await p.screenshot({ type: 'jpeg', quality: 55, scale: 'css', path: n === 3 ? undefined : undefined }).catch(() => null); if (n === 2 && j) console.log('SHOT ' + g + '-2 ' + j.toString('base64')); }
    await p.close();
  }
  fs.writeFileSync(path.join(out, 'page-errors.txt'), errs.join('\n') || '오류 없음');
  console.log('page errors:', errs.length ? errs.join(' | ') : 'none');
  await b.close();
})();
