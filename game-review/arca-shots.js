// ARCA 3D: 크롬(WebGL)으로 실제로 켜서 자동 플레이하며 화면·FPS·오류를 기록해요.
const { chromium } = require('playwright-core');
const path = require('path'), fs = require('fs'), http = require('http');
const root = path.join(__dirname, 'games', 'arca'); const out = path.join(__dirname, 'out-arca'); fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html')); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(8765);
const log = [];
const SCEN = process.env.SCEN || 'all';
async function session(name, viewport, mobile) {
  const b = await chromium.launch({ channel: 'chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ viewport, deviceScaleFactor: 1, isMobile: !!mobile, hasTouch: !!mobile });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push('pageerror: ' + e.message)); p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.type() + ': ' + m.text().slice(0, 300)); });
  await p.goto('http://localhost:8765/index.html'); await p.waitForTimeout(7000);
  let n = 0; const shot = async (s) => { await p.screenshot({ path: path.join(out, `${name}-${String(++n).padStart(2, '0')}-${s}.png`) }); };
  const fps = async (sec = 4) => p.evaluate(s => new Promise(res => { let f = 0; const t0 = performance.now(); const tick = () => { f++; if (performance.now() - t0 < s * 1000) requestAnimationFrame(tick); else res(f / s); }; requestAnimationFrame(tick); }), sec);
  const st = async () => JSON.stringify(await p.evaluate(() => window.__arca ? window.__arca.state : 'no __arca'));
  await shot('title'); log.push(`${name} title fps ${(await fps(3)).toFixed(1)} ${await st()}`);
  await p.evaluate(() => { window.__arca.start(); window.__arca.bot(true); }); await p.waitForTimeout(1500); await shot('start');
  for (let i = 0; i < 6; i++) { await p.waitForTimeout(2200); await shot('swing' + i); }
  log.push(`${name} swing fps ${(await fps(4)).toFixed(1)} state ${await st()}`);
  await p.evaluate(() => { window.__arca.mission(5); }); for (let i = 0; i < 5; i++) { await p.waitForTimeout(1600); await shot('combat' + i); }
  log.push(`${name} combat state ${await st()}`);
  await p.evaluate(() => { window.__arca.teleport(0, 302, -24); window.__arca.mission(8); }); for (let i = 0; i < 6; i++) { await p.waitForTimeout(2200); await shot('boss' + i); }
  log.push(`${name} boss state ${await st()} fps ${(await fps(3)).toFixed(1)}`);
  await p.evaluate(() => { window.__arca.bot(false); window.__arca.teleport(-120, 160, -160); window.__arca.look.yaw = Math.atan2(120, 160); window.__arca.look.pitch = -0.25; window.__arca.look.idle = -99; }); await p.waitForTimeout(700); await shot('aerial');
  fs.writeFileSync(path.join(out, `${name}-errors.txt`), errs.slice(0, 80).join('\n') || '오류 없음');
  log.push(`${name} errors ${errs.length}: ${errs.slice(0, 6).join(' | ')}`);
  await b.close();
}
(async () => {
  try { await session('pc', { width: 1280, height: 720 }); } catch (e) { log.push('pc crash ' + e.message); }
  if (SCEN === 'all') { try { await session('mobile', { width: 412, height: 860 }, true); } catch (e) { log.push('mobile crash ' + e.message); } }
  fs.writeFileSync(path.join(out, 'log.txt'), log.join('\n')); console.log(log.join('\n')); srv.close();
})();
