// 잿빛 맹세: 크롬(WebGL)으로 실제로 켜서 봇이 플레이하며 화면·FPS·오류를 기록
const { chromium } = require('playwright-core');
const path = require('path'), fs = require('fs'), http = require('http');
const root = path.join(__dirname, 'games', 'fantasy'); const out = path.join(__dirname, 'out-fantasy'); fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html')); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(8765);
const log = [];
async function session(name, viewport, mobile) {
  const b = await chromium.launch({ channel: 'chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ viewport, deviceScaleFactor: 1, isMobile: !!mobile, hasTouch: !!mobile });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push('pageerror: ' + e.message)); p.on('response', r => { if (r.status() >= 400) errs.push('HTTP ' + r.status() + ' ' + r.url()); }); p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.type() + ': ' + m.text().slice(0, 300)); });
  await p.goto('http://localhost:8765/index.html'); await p.waitForTimeout(8000);
  let n = 0; const shot = async (s) => { await p.screenshot({ path: path.join(out, `${name}-${String(++n).padStart(2, '0')}-${s}.png`) }); };
  const fps = async (sec = 3) => p.evaluate(s => new Promise(res => { let f = 0; const t0 = performance.now(); const tick = () => { f++; if (performance.now() - t0 < s * 1000) requestAnimationFrame(tick); else res(f / s); }; requestAnimationFrame(tick); }), sec);
  const st = async () => JSON.stringify(await p.evaluate(() => { const r = window.__game && window.__game.run; if (!r) return 'no run'; const W = r.W; return { room: W.roomIndex, state: W.state, hp: W.player && Math.round(W.player.hp), enemies: W.enemies ? W.enemies.filter(e => !e.dead).length : -1 }; }));
  await shot('title'); log.push(`${name} title fps ${(await fps()).toFixed(1)}`);
  try { await p.evaluate(async () => { const { createBot } = await import('./src/game/bot.js'); const bot = createBot('skilled', 3); window.__botInput = r => bot.input(r); window.__game.start(); }); } catch (e) { log.push(name + ' start err ' + e.message); }
  await p.waitForTimeout(3000); await shot('room1');
  for (let i = 0; i < 8; i++) { await p.waitForTimeout(1800); await shot('fight' + i); }
  log.push(`${name} room fps ${(await fps()).toFixed(1)} ${await st()}`);
  try { await p.evaluate(async () => { const { RUN } = await import('./src/game/sim.js'); window.__game.run.start(RUN.length - 1); }); } catch (e) { log.push(name + ' boss err ' + e.message); }
  for (let i = 0; i < 10; i++) { await p.waitForTimeout(2000); await shot('boss' + i); }
  log.push(`${name} boss fps ${(await fps()).toFixed(1)} ${await st()}`);
  fs.writeFileSync(path.join(out, `${name}-errors.txt`), errs.slice(0, 80).join('\n') || '오류 없음');
  log.push(`${name} errors ${errs.length}: ${errs.slice(0, 6).join(' | ')}`);
  await b.close();
}
(async () => {
  try { await session('pc', { width: 1280, height: 720 }); } catch (e) { log.push('pc crash ' + e.message); }
  try { await session('mobile', { width: 412, height: 860 }, true); } catch (e) { log.push('mobile crash ' + e.message); }
  fs.writeFileSync(path.join(out, 'log.txt'), log.join('\n')); console.log(log.join('\n')); srv.close();
})();
