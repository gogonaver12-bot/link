// 검의 문장: 크롬으로 실제로 플레이하며 이펙트 순간을 찍어요 (새 파일)
const { chromium } = require('playwright-core');
const path = require('path'), fs = require('fs');
const out = path.join(__dirname, 'out-bb'); fs.mkdirSync(out, { recursive: true });
(async () => {
  const b = await chromium.launch({ channel: 'chrome' });
  const p = await b.newPage({ viewport: { width: 390, height: 760 }, deviceScaleFactor: 2 });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
  await p.goto('file://' + path.join(__dirname, 'games', 'block-battle', 'index.html'));
  await p.waitForTimeout(2500); let n = 0; const shot = async (name) => { await p.screenshot({ path: path.join(out, String(++n).padStart(2, '0') + '-' + name + '.png') }); };
  await shot('title');
  const box = await p.locator('canvas').boundingBox(); const L = (x, y) => [box.x + x * box.width / 240, box.y + y * box.height / 432];
  const click = async (x, y) => { const [a, c] = L(x, y); await p.mouse.click(a, c); await p.waitForTimeout(250); };
  await click(120, 318); // 출정하기
  const hero = i => [10 + (i % 5) * 45 + 20, 52 + Math.floor(i / 5) * 62 + 28];
  for (const i of [0, 2, 6]) await click(...hero(i)); await shot('select');
  await click(178, 403); await p.waitForTimeout(1500); await shot('battle-start');
  const cell = (r, c) => L(24 + c * 32 + 16, 228 + r * 32 + 16);
  async function drag(path) { const [x0, y0] = cell(...path[0]); await p.mouse.move(x0, y0); await p.mouse.down(); for (const pt of path.slice(1)) { const [x, y] = cell(...pt); await p.mouse.move(x, y, { steps: 4 }); await p.waitForTimeout(40); } }
  // 첫 수: 준비된 5칸 → 각성
  await drag([[5, 1], [5, 2], [5, 3], [4, 3], [4, 4]]); await shot('dragging-5'); await p.mouse.up();
  for (let i = 0; i < 9; i++) { await p.waitForTimeout(260); await shot('awaken-' + i); }
  await p.waitForTimeout(1500);
  for (let m = 0; m < 14; m++) {
    for (let k = 0; k < 60; k++) { const busy = await p.evaluate(() => window.__bb.busy || window.__bb.scene !== 'battle'); if (!busy) break; const sc = await p.evaluate(() => window.__bb.scene); if (sc === 'reward') { await shot('reward'); await click(120, 132); await p.waitForTimeout(800); } await p.waitForTimeout(200); }
    const path_ = await p.evaluate(() => window.__bb.best()); if (!path_) break;
    await drag(path_); await p.mouse.up(); const len = path_.length;
    for (let i = 0; i < (len >= 4 ? 5 : 2); i++) { await p.waitForTimeout(len >= 4 ? 330 : 380); if (m < 10 || len >= 4) await shot('move' + m + '-len' + len + '-' + i); }
  }
  await shot('later');
  fs.writeFileSync(path.join(out, 'page-errors.txt'), errs.join('\n') || '오류 없음'); console.log('page errors:', errs.length ? errs.join(' | ') : 'none', 'shots', n);
  await b.close();
})();
