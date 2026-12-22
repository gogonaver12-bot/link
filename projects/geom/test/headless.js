// 브라우저 없이 화면 코드를 돌려 오류를 찾는 시험 (가짜 캔버스)
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.join(__dirname, '..');
function fakeCtx(cv) {
  const st = { globalAlpha: 1, globalCompositeOperation: 'source-over', fillStyle: '#000', font: '', lineWidth: 1 };
  return new Proxy(st, { get(t, k) { if (k in t) return t[k]; if (k === 'canvas') return cv; if (k === 'getImageData') return (x, y, w, h) => ({ data: new Uint8ClampedArray(w * h * 4) }); if (k === 'createImageData') return (w, h) => ({ data: new Uint8ClampedArray(w * h * 4), set() {} }); if (k === 'measureText') return s => ({ width: String(s).length * 6 }); return () => {}; }, set(t, k, v) { t[k] = v; return true; } });
}
function makeCanvas() { const cv = { width: 300, height: 150, style: {}, getContext() { return this._c || (this._c = fakeCtx(this)); }, addEventListener() {}, getBoundingClientRect() { return { left: 0, top: 0, width: 240, height: 432 }; }, setPointerCapture() {} }; return cv; }
let rafCb = null, now = 0; const listeners = {};
const gameCv = makeCanvas(); gameCv.addEventListener = (k, f) => { listeners[k] = f; };
const sandbox = { setImmediate, console, Math, Date, JSON, Promise, setTimeout, Uint8Array, Uint8ClampedArray, Set, Map, Object, Array, String, Number, parseInt, isNaN,
  window: { innerWidth: 390, innerHeight: 800, devicePixelRatio: 2, addEventListener() {} }, localStorage: { getItem() { return null; }, setItem() {} }, navigator: {},
  performance: { now: () => now }, requestAnimationFrame: f => { rafCb = f; },
  document: { getElementById: () => gameCv, createElement: () => makeCanvas() } };
sandbox.window.AudioContext = undefined; if (process.env.HI !== '0') sandbox.Image = class { set src(v) { this.width = 80; this.height = 90; setImmediate(() => this.onload && this.onload()); } }; sandbox.self = sandbox; sandbox.this = sandbox;
vm.createContext(sandbox);
for (const f of ['engine.js', 'art.js', 'spritekit.js', 'fx.js', 'game.js']) vm.runInContext(fs.readFileSync(path.join(root, f), 'utf8').replace('/*SKILLS2*/', () => fs.readFileSync(path.join(root, 'skills2.js'), 'utf8')), sandbox, { filename: f });
let errors = 0; const origErr = console.error; console.error = (...a) => { errors++; origErr('ERR', ...a); };
function step(n = 1, ms = 16) { for (let i = 0; i < n; i++) { now += ms; const cb = rafCb; rafCb = null; try { cb(now); } catch (e) { errors++; console.log('FRAME ERROR', e.stack.split('\n').slice(0, 4).join('\n')); if (errors > 5) process.exit(1); } } }
let bb, B;
const parties = [['adel', 'luka', 'fin'], ['elis', 'zero', 'kai'], ['bron', 'seryl', 'morgan'], ['mora', 'luka', 'kai'], ['fin', 'mora', 'zero']];
const sim = require(path.join(root, 'sim.js'));
let totalTurns = 0;
(async () => { const fxSeen = new Set(); while (!rafCb) await new Promise(r => setImmediate(r)); bb = sandbox.window.__bb || sandbox.__bb; step(10); B = vm.runInContext('BB', sandbox);
for (const p of parties) {
  bb.startRun(p); step(5); let guard = 0;
  while (bb.scene !== 'end' && guard++ < 400) {
    const G = bb.G;
    if (bb.scene === 'reward') { bb.onButton('card:0'); step(5); continue; }
    if (bb.scene !== 'battle') { step(30); continue; }
    // 연출이 끝날 때까지
    let w = 0; while (bb.busy && w++ < 3000) { step(1, 33); await new Promise(r => setImmediate(r)); } if (w >= 3000) { console.log('STUCK busy'); errors++; break; }
    if (bb.scene !== 'battle') continue;
    const m = sim.bestMove(G, 'greedy', Math.random); if (!m) break;
    G.events.length = 0; G.play(m.path, m.target); const evs = G.events.slice(); G.events.length = 0; evs.filter(e => e.e === 'skill').forEach(e => fxSeen.add(e.fx));
    bb.playEvents(evs); totalTurns++; await new Promise(r => setImmediate(r)); step(1, 33);
  }
  console.log(p.join('+'), 'scene', bb.scene, 'stage', bb.G.stage + 1, 'over', bb.G.over, 'turns', bb.G.stats.turns);
}
function busyNow() { return vm.runInContext('typeof __busy', sandbox) === 'x'; }
await 0; console.log('frame errors', errors, 'fx seen', fxSeen.size, [...fxSeen].join(','));
})();
