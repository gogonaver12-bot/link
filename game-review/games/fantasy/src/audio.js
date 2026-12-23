// 잿빛 맹세 — Ashen Oath · audio.js
// Every sound and every note here is synthesized live with the Web Audio API:
// oscillators, noise buffers, biquad filters, envelopes, Karplus-Strong harp buffers,
// FM bells, formant "choir" and convolution reverb fed by generated impulse responses.
// No audio files, no network.
//
//   import { createAudio } from './audio.js';
//   const audio = createAudio();
//   window.addEventListener('pointerdown', () => audio.unlock(), { once: true });
//   audio.play('hit', { vol: 1, pitch: 1, pan: 0, x, z });     // x,z = optional world position
//   audio.setListener(x, z, yaw);   // yaw = camera rotation.y (three.js: yaw 0 looks down -Z, right = +X)
//   audio.music('explore');         // 'title'|'explore'|'combat'|'boss'|'boss2'|'victory'|'death'|'off'
//   audio.ambience('crypt');        // 'crypt'|'garden'|'forge'|'off'
//   audio.setVolume({ master, sfx, music, ambience });   // 0..1
//   audio.duck(0.6, 1.2);           // dip music (and a little ambience) for big moments
//   audio.play('lowHp', { on: true });  // heartbeat loop + muffled music; { on:false } stops it
//   audio.play('swing', { combo: 0|1|2 })  // or 'swing1' | 'swing2' | 'swing3'
//
// Never throws: without an AudioContext (Node, old browsers) every call is a no-op.

export const SFX_NAMES = [
  'swing', 'hit', 'crit', 'parry', 'perfectParry', 'dodge', 'step', 'cast', 'bolt', 'boltHit',
  'nova', 'skill', 'enemyHit', 'enemyDie', 'bruteRoar', 'wraithShriek', 'slam', 'stomp', 'roar',
  'rockThrow', 'charge', 'hurt', 'death', 'boon', 'door', 'uiClick', 'uiHover', 'victory', 'lowHp',
];
export const MUSIC_STATES = ['title', 'explore', 'combat', 'boss', 'boss2', 'victory', 'death', 'off'];
export const AMBIENCES = ['crypt', 'garden', 'forge', 'off'];

const SFX_MAX = 24;         // simultaneous SFX voices
const MUS_MAX = 72;         // simultaneous music notes before low-priority notes are skipped
const FADE = 1.5;           // music crossfade (s)
const TICK_MS = 25;

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const num = (x, d) => (typeof x === 'number' && Number.isFinite(x) ? x : d);
const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);

function mulberry(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function noopApi() {
  const f = () => {};
  return {
    available: false, unlock: f, play: f, setListener: f, music: f, setVolume: f, duck: f, ambience: f,
    stopAll: f, state: () => ({ available: false }),
  };
}

export function createAudio(opts = {}) {
  const AC = opts.context ? null : (globalThis.AudioContext || globalThis.webkitAudioContext);
  if (!opts.context && !AC) return noopApi();

  let ctx = null, ok = false, NYQ = 20000;
  let B = null;                                  // buses / shared nodes
  let BUF = null;                                // noise buffers, curves
  const harpCache = new Map();
  let rand = opts.seed != null ? mulberry(opts.seed) : Math.random;
  const rnd = (a, b) => a + rand() * (b - a);
  const pick = (arr) => arr[Math.floor(rand() * arr.length) % arr.length];
  const fq = (f) => clamp(f, 10, NYQ);

  const vol = { master: 0.9, sfx: 1, music: 0.7, ambience: 0.8 };
  const listener = { x: 0, z: 0, yaw: 0 };
  const voices = [];
  const lastPlay = Object.create(null);
  let wantMusic = 'off', wantAmb = 'off';
  const cues = [];                               // running music cues (incl. fading ones)
  let curCue = null;
  let musActive = [];                            // end times of scheduled music notes
  let amb = null;                                // current ambience bed
  const ambDying = [];
  let heart = { on: false, next: 0 };
  let burst = [];
  let timer = null, lookahead = 0.16;

  // ================================================================ buffers & curves
  function noiseBuf(seconds, kind) {
    const sr = ctx.sampleRate, len = Math.floor(sr * seconds);
    const b = ctx.createBuffer(1, len, sr), d = b.getChannelData(0);
    const r = mulberry(kind === 'pink' ? 7 : kind === 'brown' ? 11 : 3);
    if (kind === 'white') for (let i = 0; i < len; i++) d[i] = r() * 2 - 1;
    else if (kind === 'pink') {
      let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
      for (let i = 0; i < len; i++) {
        const w = r() * 2 - 1;
        b0 = 0.99886 * b0 + w * 0.0555179; b1 = 0.99332 * b1 + w * 0.0750759;
        b2 = 0.969 * b2 + w * 0.153852; b3 = 0.8665 * b3 + w * 0.3104856;
        b4 = 0.55 * b4 + w * 0.5329522; b5 = -0.7616 * b5 - w * 0.016898;
        d[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11; b6 = w * 0.115926;
      }
    } else { // brown
      let y = 0;
      for (let i = 0; i < len; i++) { y = (y + 0.02 * (r() * 2 - 1)) / 1.02; d[i] = y * 3.5; }
    }
    // crossfade the loop seam
    const x = Math.floor(sr * 0.02);
    for (let i = 0; i < x; i++) { const k = i / x; d[len - x + i] = d[len - x + i] * (1 - k) + d[i] * k; }
    return b;
  }

  // Generated impulse response: sparse early reflections + dense decorrelated tail that
  // darkens over time (stone crypt / hall character).
  function makeIR(seconds, decay, bright, early, seed) {
    const sr = ctx.sampleRate, len = Math.floor(sr * seconds);
    const b = ctx.createBuffer(2, len, sr);
    const r = mulberry(seed);
    for (let ch = 0; ch < 2; ch++) {
      const d = b.getChannelData(ch);
      let lp = 0, lp2 = 0;
      for (let i = 0; i < len; i++) {
        const k = i / len;
        const n = (r() * 2 - 1) * Math.pow(1 - k, decay) * Math.exp(-k * 2.2);
        const a = bright * (1 - 0.85 * k) + 0.03;            // one-pole lowpass closing over time
        lp += a * (n - lp); lp2 += a * (lp - lp2);
        const onset = i < sr * 0.008 ? 0 : Math.min(1, (i - sr * 0.008) / (sr * 0.03));
        d[i] = (lp2 * 1.6 + lp * 0.4) * onset;
      }
      for (let e = 0; e < early; e++) {                      // early reflections
        const t = Math.floor(sr * (0.009 + r() * 0.075));
        if (t < len) d[t] += (r() < 0.5 ? -1 : 1) * (0.5 - e / (early * 2.4)) * 0.6;
      }
    }
    return b;
  }

  function curve(k, lim = 1) {
    const n = 2048, c = new Float32Array(n), nm = Math.tanh(k);
    for (let i = 0; i < n; i++) { const x = (i / (n - 1)) * 2 - 1; c[i] = lim * Math.tanh(k * x) / nm; }
    return c;
  }
  // Final safety limiter: linear to 0.7, soft knee into 0.87 (≈ -1.2 dBFS). Input pre-scaled ×0.5.
  function limiterCurve() {
    const n = 4096, c = new Float32Array(n), K = 0.7, H = 0.87 - K;
    for (let i = 0; i < n; i++) {
      const s = ((i / (n - 1)) * 2 - 1) * 2, a = Math.abs(s);
      c[i] = Math.sign(s) * (a <= K ? a : K + H * Math.tanh((a - K) / H));
    }
    return c;
  }

  // Karplus-Strong harp string, rendered once per pitch at 22.05 kHz and cached.
  function harpBuf(midi) {
    const key = midi | 0;
    if (harpCache.has(key)) return harpCache.get(key);
    const sr = 22050, f = mtof(key), dur = clamp(4.2 - (key - 50) * 0.06, 1.8, 4.2);
    const len = Math.floor(sr * dur);
    const b = ctx.createBuffer(1, len, sr), d = b.getChannelData(0);
    const r = mulberry(key * 31 + 5);
    const strings = [f, f * 1.0021];
    for (let s = 0; s < 2; s++) {
      const N = sr / strings[s];
      const L = Math.max(2, Math.floor(N)), frac = N - L;
      const line = new Float32Array(L + 2);
      // finger pluck: triangle displacement plucked ~28% along the string + a little noise
      const pp = 0.28; let prev = 0;
      for (let i = 0; i < L + 2; i++) {
        const x = (i % L) / L, tri = x < pp ? x / pp : (1 - x) / (1 - pp);
        const w = r() * 2 - 1; prev = prev * 0.6 + w * 0.4;
        line[i] = (tri - 0.5) * 1.6 + prev * 0.35;
      }
      // per-sample loss tuned so T60 ≈ dur at every pitch
      const loops = f * dur * 1.8, g = Math.pow(0.001, 1 / Math.max(1, loops));   // the averaging filter adds its own loss
      let idx = 0, last = 0;
      for (let i = 0; i < len; i++) {
        const a = line[idx], nx = line[(idx + 1) % L];
        const y = g * (0.5 * (a + nx) * (1 - frac * 0.5) + last * frac * 0.5);
        last = a; line[idx] = y; idx = (idx + 1) % L;
        d[i] += a * (s === 0 ? 0.6 : 0.4);
      }
    }
    // pluck transient + gentle fade-out
    let e = 0; const n0 = Math.floor(sr * 0.08); for (let i = 0; i < n0; i++) e += d[i] * d[i];
    let pk = 0; for (let i = 0; i < len; i++) pk = Math.max(pk, Math.abs(d[i]));
    const nrm = Math.min(0.25 / Math.sqrt(e / n0 + 1e-12), 0.95 / Math.max(1e-6, pk));   // equal early loudness per pitch
    for (let i = 0; i < len; i++) { const k = i / len; d[i] *= nrm * (k > 0.85 ? (1 - k) / 0.15 : 1); }
    harpCache.set(key, b);
    return b;
  }

  // Reverse metallic swell for the perfect parry (rendered once).
  function swellBuf() {
    const sr = ctx.sampleRate, len = Math.floor(sr * 0.7);
    const b = ctx.createBuffer(2, len, sr);
    const fs = [1174.7, 1760, 2349.3, 2960, 3520, 4698.6];
    const r = mulberry(99);
    for (let ch = 0; ch < 2; ch++) {
      const d = b.getChannelData(ch);
      let lp = 0;
      for (let i = 0; i < len; i++) {
        const t = i / sr, k = i / len, e = Math.pow(k, 2.6);
        let s = 0;
        for (let j = 0; j < fs.length; j++) s += Math.sin(2 * Math.PI * fs[j] * (1 + ch * 0.0013) * t + j) * (1 / (j + 1.4));
        lp += 0.25 * ((r() * 2 - 1) - lp);
        d[i] = (s * 0.32 + ((r() * 2 - 1) - lp) * 0.5) * e * (k > 0.985 ? (1 - k) / 0.015 : 1);
      }
    }
    return b;
  }

  // ================================================================ graph
  function G(v, to) { const g = ctx.createGain(); g.gain.value = v; if (to) g.connect(to); return g; }
  function F(type, f, q, to) {
    const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = fq(f);
    if (q != null) b.Q.value = q; if (to) b.connect(to); return b;
  }
  function panner(p, to) {
    if (!ctx.createStereoPanner) return G(1, to);
    const n = ctx.createStereoPanner(); n.pan.value = clamp(p, -1, 1); if (to) n.connect(to); return n;
  }

  function build() {
    NYQ = ctx.sampleRate * 0.45;
    BUF = {
      white: noiseBuf(3, 'white'), pink: noiseBuf(4, 'pink'), brown: noiseBuf(4, 'brown'),
      soft: curve(1.6), drive: curve(4.5), grit: curve(9),
    };
    const master = G(vol.master, ctx.destination);
    const lim = ctx.createWaveShaper(); lim.curve = limiterCurve(); lim.oversample = '2x'; lim.connect(master);
    const limIn = G(0.5, lim);
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -14; comp.knee.value = 8; comp.ratio.value = 3.2;
    comp.attack.value = 0.004; comp.release.value = 0.2;
    comp.connect(limIn);
    const pre = G(0.62, comp);

    // two rooms: big crypt hall (music + big SFX) and a short stone room (impacts, steps)
    const hall = ctx.createConvolver(); hall.buffer = makeIR(3.4, 2.2, 0.55, 10, 21);
    const hallOut = G(0.55, pre); hall.connect(hallOut);
    const hallIn = F('highpass', 220, 0.3, F('lowpass', 7000, 0, hall));
    const room = ctx.createConvolver(); room.buffer = makeIR(0.75, 3.2, 0.8, 14, 37);
    const roomOut = G(0.5, pre); room.connect(roomOut);
    const roomIn = F('highpass', 160, 0.3, room);

    const sfx = G(vol.sfx, pre);
    const sfxHall = G(vol.sfx, hallIn), sfxRoom = G(vol.sfx, roomIn);

    // music: cues -> musicIn -> lowpass (lowHp muffle) -> duck -> volume
    const musicVol = G(vol.music, pre);
    const musicDuck = G(1, musicVol);
    const musicLP = F('lowpass', 20000, 0, musicDuck);
    const musicIn = G(1, musicLP);
    const musicWetVol = G(vol.music, hallIn);
    const musicWetDuck = G(1, musicWetVol);
    const musicWetIn = G(1, musicWetDuck);

    const ambVol = G(vol.ambience * 0.9, pre);
    const ambDuck = G(1, ambVol);
    const ambIn = G(1, ambDuck);
    const ambWet = G(vol.ambience, hallIn);

    B = { master, comp, pre, hall, hallIn, room, roomIn, sfx, sfxHall, sfxRoom, musicVol, musicDuck, musicLP, musicIn, musicWetVol, musicWetDuck, musicWetIn, ambVol, ambDuck, ambIn, ambWet };
    BUF.swell = swellBuf();
  }

  // ================================================================ envelopes / automation
  function env(g, t0, a, hold, d, peak, expAtk) {
    const P = Math.max(peak, 1e-4);
    if (expAtk) { g.setValueAtTime(1e-4, t0); g.exponentialRampToValueAtTime(P, t0 + Math.max(a, 0.001)); }
    else { g.setValueAtTime(0, t0); g.linearRampToValueAtTime(P, t0 + Math.max(a, 0.0005)); }
    if (hold > 0) g.setValueAtTime(P, t0 + a + hold);
    g.exponentialRampToValueAtTime(1e-4, t0 + a + hold + Math.max(d, 0.002));
    g.setValueAtTime(0, t0 + a + hold + d + 0.002);
    return t0 + a + hold + d + 0.003;
  }
  // pts: number | [v0, [dt, v], [dt, v], ...] (dt relative to t0, exponential moves)
  function auto(param, t0, pts, mul, lin, lo = 10) {
    if (typeof pts === 'number') { param.setValueAtTime(clamp(pts * mul, lo, NYQ * 2), t0); return; }
    param.setValueAtTime(clamp(pts[0] * mul, lo, NYQ * 2), t0);
    for (let i = 1; i < pts.length; i++) {
      const [dt, v] = pts[i], val = clamp(v * mul, lo, NYQ * 2), t = t0 + Math.max(dt, 0.001);
      if (lin) param.linearRampToValueAtTime(val, t); else param.exponentialRampToValueAtTime(val, t);
    }
  }
  // filter spec: [type, freqPts, q] or array of those (in series)
  function chain(src, t0, spec, p, nodes) {
    if (!spec) return src;
    const list = typeof spec[0] === 'string' ? [spec] : spec;
    let n = src;
    for (const s of list) {
      const [type, f, q, gain] = s;
      const b = ctx.createBiquadFilter(); b.type = type;
      if (q != null) b.Q.value = q;
      if (gain != null) b.gain.value = gain;
      auto(b.frequency, t0, f, p);
      n.connect(b); n = b; if (nodes) nodes.push(b);
    }
    return n;
  }
  function shaper(c, from) { const w = ctx.createWaveShaper(); w.curve = c; from.connect(w); return w; }

  // ================================================================ SFX voices
  function spatial(x, z) {
    const dx = x - listener.x, dz = z - listener.z, d = Math.hypot(dx, dz);
    const rx = Math.cos(listener.yaw), rz = -Math.sin(listener.yaw);
    const pan = clamp((dx * rx + dz * rz) / (d + 3), -1, 1) * 0.8;
    const g = d <= 3 ? 1 : Math.pow(1 + (d - 3) / 7, -1.3);
    return { pan, g: Math.max(0.08, g), wet: 1 + clamp(d / 14, 0, 1.2) };
  }

  function prune(now) {
    for (let i = voices.length - 1; i >= 0; i--) {
      const v = voices[i];
      if (v.end < now) { for (const n of v.tail) { try { n.disconnect(); } catch (e) { /* gone */ } } voices.splice(i, 1); }
    }
  }
  function kill(v, now) {
    try { v.out.gain.cancelScheduledValues(now); v.out.gain.setValueAtTime(v.lvl, now); v.out.gain.setTargetAtTime(0, now, 0.012); } catch (e) { /* ignore */ }
    for (const s of v.srcs) { try { s.stop(now + 0.08); } catch (e) { /* ignore */ } }
    v.end = Math.min(v.end, now + 0.1);
    v.killed = true;
  }

  function makeVoice(name, o, spec) {
    const now = ctx.currentTime;
    prune(now);
    const live = voices.filter((v) => !v.killed);
    const same = live.filter((v) => v.name === name);
    if (same.length >= (spec.max || 4)) kill(same[0], now);
    const alive = voices.filter((v) => !v.killed);
    if (alive.length >= SFX_MAX) {
      // steal the oldest, quietest-class voice first (ui/steps before impacts)
      alive.sort((a, b) => (a.pri - b.pri) || (a.t - b.t));
      kill(alive[0], now);
    }
    let level = clamp(num(o.vol, 1), 0, 4) * (spec.gain || 1);
    if (lastPlay[name] != null && now - lastPlay[name] < 0.025) level *= 0.6;  // same-frame stacks
    lastPlay[name] = now;
    let pan = clamp(num(o.pan, 0), -1, 1), wet = 1;
    if (Number.isFinite(o.x) && Number.isFinite(o.z)) { const s = spatial(o.x, o.z); level *= s.g; pan = clamp(pan + s.pan, -1, 1); wet = s.wet; }
    const out = G(level);
    const pn = panner(pan, B.sfx); out.connect(pn);
    const tail = [out, pn];
    if (spec.hall) { const s = G(spec.hall * wet, B.sfxHall); pn.connect(s); tail.push(s); }
    if (spec.room) { const s = G(spec.room * wet, B.sfxRoom); pn.connect(s); tail.push(s); }
    const jit = spec.jit == null ? 0.04 : spec.jit;
    const v = {
      name, out, pn, tail, lvl: level, srcs: [], t: now + 0.006, end: now + 0.08, pri: spec.pri || 1,
      p: clamp(num(o.pitch, 1), 0.25, 4) * (1 + rnd(-jit, jit)), o,
    };
    voices.push(v);
    return v;
  }
  function track(v, src, t1) { v.srcs.push(src); if (t1 + 0.05 > v.end) v.end = t1 + 0.05; }

  // oscillator note: {type,f,at,a,hold,d,peak,expAtk,det,filt,shape,to,vib:[rate,cents],fixed}
  function tone(v, o) {
    const t0 = v.t + (o.at || 0), p = o.fixed ? 1 : v.p;
    const a = o.a == null ? 0.002 : o.a, hold = o.hold || 0, d = o.d == null ? 0.2 : o.d;
    const osc = ctx.createOscillator(); osc.type = o.type || 'sine';
    auto(osc.frequency, t0, o.f, p, false, 1);
    if (o.det) osc.detune.value = o.det;
    let n = chain(osc, t0, o.filt, p);
    if (o.shape) n = shaper(o.shape, n);
    const g = ctx.createGain(); n.connect(g); g.connect(o.to || v.out);
    const t1 = env(g.gain, t0, a, hold, d, o.peak == null ? 0.5 : o.peak, o.expAtk);
    osc.start(t0); osc.stop(t1 + 0.02); track(v, osc, t1);
    if (o.vib) {
      const l = ctx.createOscillator(); l.frequency.value = o.vib[0];
      const lg = G(o.vib[1], osc.detune); l.connect(lg); l.start(t0); l.stop(t1 + 0.02); track(v, l, t1);
    }
    return { osc, g };
  }
  // noise burst: {kind:'white'|'pink'|'brown',at,a,hold,d,peak,expAtk,filt,shape,rate,to,am:[rate,depth,type]}
  function noise(v, o) {
    const t0 = v.t + (o.at || 0), p = o.fixed ? 1 : v.p;
    const a = o.a == null ? 0.001 : o.a, hold = o.hold || 0, d = o.d == null ? 0.2 : o.d;
    const s = ctx.createBufferSource(); s.buffer = BUF[o.kind || 'white']; s.loop = true;
    if (o.rate) s.playbackRate.value = o.rate;
    let n = chain(s, t0, o.filt, p);
    if (o.shape) n = shaper(o.shape, n);
    const g = ctx.createGain(); n.connect(g);
    let last = g;
    if (o.am) {                       // amplitude modulation (flutter / growl rattle / grinding)
      const m = G(1 - o.am[1]); g.connect(m);
      const l = ctx.createOscillator(); l.type = o.am[2] || 'sine'; auto(l.frequency, t0, o.am[0], 1, false, 0.05);
      const lg = G(o.am[1], m.gain); l.connect(lg);
      l.start(t0); last = m;
      v.srcs.push(l); o._lfo = l;
    }
    last.connect(o.to || v.out);
    const t1 = env(g.gain, t0, a, hold, d, o.peak == null ? 0.5 : o.peak, o.expAtk);
    s.start(t0, rnd(0, s.buffer.duration * 0.8)); s.stop(t1 + 0.02); track(v, s, t1);
    if (o._lfo) o._lfo.stop(t1 + 0.02);
    return { src: s, g };
  }
  // inharmonic metal partials: {f, r:[], amp:[], dec:[], at, a, peak, beat, to}
  function partials(v, o) {
    const t0 = v.t + (o.at || 0), p = v.p;
    const bus = G(1, o.to || v.out);
    let end = t0;
    o.r.forEach((ratio, i) => {
      const reps = o.beat && i < 3 ? 2 : 1;
      for (let k = 0; k < reps; k++) {
        const osc = ctx.createOscillator();
        osc.frequency.value = fq(o.f * ratio * p + k * (1.7 + i));
        const g = ctx.createGain(); osc.connect(g); g.connect(bus);
        const t1 = env(g.gain, t0, o.a || 0.001, 0, o.dec[i] * rnd(0.85, 1.15), (o.peak || 0.1) * (o.amp[i] || 0.3) / reps, false);
        osc.start(t0); osc.stop(t1 + 0.02); track(v, osc, t1); end = Math.max(end, t1);
      }
    });
    return end;
  }
  // FM bell: {f, at, d, peak, ratio, index, to}
  function bell(v, o) {
    const t0 = v.t + (o.at || 0), f = o.f * (o.fixed ? 1 : v.p), d = o.d || 1.2;
    const car = ctx.createOscillator(); car.frequency.value = fq(f);
    const mod = ctx.createOscillator(); mod.frequency.value = fq(f * (o.ratio || 3.5));
    const mg = ctx.createGain(); mod.connect(mg); mg.connect(car.frequency);
    const idx = (o.index || 2.2) * f;
    mg.gain.setValueAtTime(idx, t0); mg.gain.exponentialRampToValueAtTime(Math.max(1, idx * 0.06), t0 + d * 0.7);
    const g = ctx.createGain(); car.connect(g); g.connect(o.to || v.out);
    const t1 = env(g.gain, t0, 0.0015, 0, d, o.peak || 0.15);
    car.start(t0); mod.start(t0); car.stop(t1 + 0.02); mod.stop(t1 + 0.02);
    track(v, car, t1); track(v, mod, t1);
  }
  // pitch-dropping sine thump
  function thump(v, f0, f1, gd, d, peak, at = 0, shape) {
    const k = rnd(0.88, 1.12);
    return tone(v, { f: [f0 * k, [gd * rnd(0.8, 1.2), f1 * rnd(0.92, 1.08)]], d: d * rnd(0.85, 1.15), peak: peak * rnd(0.9, 1), at, a: 0.0015, shape });
  }
  // scatter grains (crumble / clatter / crackle): fn(i, u) -> {at, ...noise-or-tone opts}
  function grains(v, n, fn) { for (let i = 0; i < n; i++) fn(i, n > 1 ? i / (n - 1) : 0); }
  function panSweep(v, from, to, at, dur) {
    if (!v.pn.pan) return;
    const t0 = v.t + at, base = v.pn.pan.value;
    v.pn.pan.setValueAtTime(clamp(base + from, -1, 1), t0);
    v.pn.pan.linearRampToValueAtTime(clamp(base + to, -1, 1), t0 + dur);
  }

  // ----------------------------------------------------------- the sounds
  function swingBody(v, lvl) {
    const L = [0.17, 0.23, 0.36][lvl] * rnd(0.9, 1.1);
    const pk = [2300, 2700, 2500][lvl] * rnd(0.85, 1.15);
    const dir = rand() < 0.5 ? -1 : 1;
    panSweep(v, -0.35 * dir, 0.35 * dir, 0, L);
    // air: bandpassed noise, brightness up in the middle then down
    noise(v, { kind: 'white', a: L * 0.42, d: L * 0.6, peak: [0.8, 0.75, 0.7][lvl], expAtk: true,
      filt: [['bandpass', [500, [L * 0.42, pk], [L, 650]], 1.1], ['highpass', 250, 0]] });
    // heavier blades push more low air
    noise(v, { kind: 'pink', a: L * 0.45, d: L * 0.7, peak: [0.18, 0.32, 0.6][lvl], expAtk: true,
      filt: ['lowpass', [220, [L * 0.45, 700 + 200 * lvl], [L, 260]], 2] });
    // blade "sing": faint ringing steel as the edge cuts air
    tone(v, { f: [rnd(3100, 3700), [L, rnd(2600, 3000)]], a: L * 0.35, d: L * 0.9, peak: [0.018, 0.026, 0.04][lvl], expAtk: true });
    if (lvl === 2) {
      thump(v, 110, 42, 0.18, 0.3, 0.45, L * 0.35);
      noise(v, { kind: 'white', at: L * 0.2, a: 0.03, d: 0.22, peak: 0.16, filt: ['bandpass', 900, 1.2], am: [rnd(20, 26), 0.8, 'square'] });
      partials(v, { f: rnd(1800, 2100), r: [1, 1.51, 2.27], amp: [1, 0.6, 0.35], dec: [0.55, 0.4, 0.3], at: L * 0.4, a: 0.04, peak: 0.03 });
    }
  }

  function fleshHit(v, k, bony) {
    noise(v, { kind: 'white', d: 0.006, peak: 0.9 * k, filt: ['highpass', 3000, 0] });                          // click
    noise(v, { kind: 'white', d: 0.035, peak: 0.75 * k, filt: ['bandpass', (bony ? 3200 : 2300) * rnd(0.8, 1.2), 2.2], shape: BUF.grit }); // crack
    thump(v, 170 * rnd(0.9, 1.1), 50, 0.08, 0.17, 0.95 * k);                                                    // body
    noise(v, { kind: 'pink', a: 0.002, d: 0.09, peak: 0.7 * k, filt: ['lowpass', [1000, [0.08, 280]], 1] });   // flesh
    grains(v, bony ? 4 : 2, (i) => noise(v, { kind: 'white', at: 0.006 + i * rnd(0.006, 0.012), d: rnd(0.008, 0.015), peak: 0.28 * k, filt: ['bandpass', rnd(3000, 5500), 6] }));
  }

  const SFX = {
    swing: { hall: 0.12, room: 0.15, max: 3, fn: (v, o) => swingBody(v, clamp(Math.round(num(o.combo, num(o.variant, 0))), 0, 2)) },
    swing1: { hall: 0.12, room: 0.15, max: 3, fn: (v) => swingBody(v, 0) },
    swing2: { hall: 0.12, room: 0.15, max: 3, fn: (v) => swingBody(v, 1) },
    swing3: { hall: 0.14, room: 0.15, max: 3, fn: (v) => swingBody(v, 2) },

    hit: { hall: 0.12, room: 0.35, max: 4, pri: 2, fn: (v) => fleshHit(v, 1, rand() < 0.5) },

    crit: { hall: 0.35, room: 0.3, max: 2, pri: 3, fn: (v) => {
      fleshHit(v, 1, true);
      fleshHit({ ...v, t: v.t + 0.038, p: v.p * 0.92 }, 0.55, true);           // double-tap crack
      thump(v, 85, 30, 0.2, 0.5, 0.85, 0, BUF.soft);                         // sub
      partials(v, { f: rnd(2100, 2400), r: [1, 1.41, 2.23, 2.94], amp: [1, 0.7, 0.45, 0.3], dec: [0.6, 0.45, 0.35, 0.25], peak: 0.06 });
      noise(v, { kind: 'white', a: 0.004, d: 0.4, peak: 0.22, filt: [['highpass', 2000, 0], ['bandpass', [5500, [0.3, 9500]], 1.5]] }); // shing
    } },

    parry: { hall: 0.42, room: 0.25, max: 2, pri: 3, fn: (v) => {
      const f = rnd(1080, 1250);
      noise(v, { kind: 'white', d: 0.008, peak: 1, filt: ['highpass', 2500, 0] });
      thump(v, 260, 105, 0.05, 0.08, 0.5);
      noise(v, { kind: 'white', a: 0.001, d: 0.05, peak: 0.45, filt: ['bandpass', 4200, 1] });
      partials(v, { f, r: [1, 1.483, 1.932, 2.546, 2.98, 3.76, 4.4, 5.9], amp: [1, 0.75, 0.6, 0.5, 0.38, 0.28, 0.2, 0.14],
        dec: [1.2, 0.9, 0.75, 0.55, 0.45, 0.35, 0.3, 0.2], peak: 0.16, beat: true });
      partials(v, { f: f * rnd(1.9, 2.1), r: [1, 1.38, 2.05], amp: [1, 0.6, 0.4], dec: [0.45, 0.3, 0.2], peak: 0.07 });   // second blade
      noise(v, { kind: 'white', a: 0.01, d: 0.75, peak: 0.1, filt: ['bandpass', rnd(7000, 9000), 3], am: [rnd(9, 13), 0.5] }); // shimmer
    } },

    perfectParry: { hall: 0.6, room: 0.2, max: 1, pri: 4, fn: (v) => {
      const f = rnd(960, 1020);
      noise(v, { kind: 'white', d: 0.01, peak: 1, filt: ['highpass', 2000, 0] });
      thump(v, 95, 38, 0.25, 0.6, 0.9, 0, BUF.soft);
      thump(v, 280, 110, 0.05, 0.1, 0.45);
      partials(v, { f, r: [1, 1.483, 1.932, 2.546, 2.98, 3.76, 4.4, 5.9], amp: [1, 0.8, 0.65, 0.5, 0.4, 0.3, 0.22, 0.15],
        dec: [1.8, 1.3, 1.0, 0.8, 0.6, 0.45, 0.38, 0.25], peak: 0.09, beat: true });
      // slow reverse swell rising into a bright bell chord (time-slow moment)
      const s = ctx.createBufferSource(); s.buffer = BUF.swell; s.playbackRate.value = v.p;
      const sg = G(0.32); const hp = F('highpass', 900, 0.4, sg); s.connect(hp); sg.connect(v.out);
      s.start(v.t + 0.08); track(v, s, v.t + 0.08 + BUF.swell.duration / v.p);
      const at = 0.08 + BUF.swell.duration / v.p;
      [1174.7, 1760, 2349.3].forEach((fr, i) => bell(v, { f: fr, at: at + i * 0.012, d: 2.2 - i * 0.4, peak: 0.1 - i * 0.02, ratio: 3.01, index: 1.2 }));
      noise(v, { kind: 'white', at, a: 0.005, d: 1.6, peak: 0.07, filt: ['bandpass', 9000, 2.5], am: [9, 0.5] });
      v.o._duck = [0.35, 0.9];
    } },

    dodge: { hall: 0.1, room: 0.12, max: 2, fn: (v) => {
      const L = rnd(0.28, 0.34), dir = rand() < 0.5 ? -1 : 1;
      panSweep(v, -0.5 * dir, 0.5 * dir, 0, L);
      noise(v, { kind: 'white', a: L * 0.4, d: L * 0.65, peak: 0.5, expAtk: true, filt: ['bandpass', [380, [L * 0.4, 1500], [L, 480]], 0.9] });
      noise(v, { kind: 'pink', a: L * 0.3, d: L * 0.6, peak: 0.25, expAtk: true, filt: ['lowpass', [300, [L * 0.4, 600], [L, 200]], 1] });
      noise(v, { kind: 'pink', at: 0.02, a: 0.04, d: 0.22, peak: 0.2, filt: ['bandpass', 1200, 1.5], am: [rnd(24, 32), 0.85, 'square'] }); // cloak flutter
      noise(v, { kind: 'white', at: L * 0.85, d: 0.05, peak: 0.13, filt: ['bandpass', 2400, 1.3] });                                // foot scuff
    } },

    step: { room: 0.3, hall: 0.04, max: 3, pri: 0, gain: 0.7, jit: 0.07, fn: (v) => {
      const toe = rand() < 0.6 ? rnd(0.025, 0.055) : 0;              // heel-toe roll or flat step
      thump(v, rnd(80, 115), rnd(45, 60), 0.04, rnd(0.05, 0.08), rnd(0.24, 0.34));
      if (toe) thump(v, rnd(120, 160), 70, 0.03, 0.05, rnd(0.12, 0.2), toe);
      noise(v, { kind: rand() < 0.5 ? 'white' : 'pink', at: toe * rnd(0, 1), a: rnd(0.002, 0.008), d: rnd(0.03, 0.08), peak: rnd(0.14, 0.28), filt: [['bandpass', rnd(1100, 2800), rnd(0.8, 1.8)], ['lowpass', rnd(3500, 6000), 0]] });
      grains(v, 1 + Math.floor(rand() * 3), () => noise(v, { kind: 'white', at: rnd(0.005, 0.05), d: rnd(0.005, 0.012), peak: rnd(0.03, 0.09), filt: ['bandpass', rnd(3500, 7000), 4] }));
    } },

    cast: { hall: 0.45, room: 0.1, max: 2, pri: 2, fn: (v) => {
      const C = 0.42;
      tone(v, { type: 'sawtooth', f: [170, [C, 700]], a: C * 0.9, d: 0.08, peak: 0.12, expAtk: true, filt: ['bandpass', [340, [C, 1500]], 7] });
      tone(v, { f: [440, [C, 1320]], a: C * 0.8, d: 0.1, peak: 0.06, expAtk: true, vib: [14, 40] });
      noise(v, { kind: 'white', a: C * 0.9, d: 0.06, peak: 0.07, expAtk: true, filt: ['highpass', [3000, [C, 7000]], 0] });
      // release
      noise(v, { kind: 'white', at: C, d: 0.28, peak: 0.42, filt: ['bandpass', [2600, [0.25, 550]], 1.1] });
      thump(v, 130, 48, 0.12, 0.22, 0.45, C);
      bell(v, { f: 880, at: C, d: 1.1, peak: 0.1, ratio: 2.41 });
      bell(v, { f: 1318.5, at: C + 0.015, d: 0.9, peak: 0.07, ratio: 2.41 });
    } },

    bolt: { hall: 0.3, room: 0.05, max: 4, pri: 1, fn: (v) => {
      const D = 0.78;
      tone(v, { type: 'sawtooth', f: [196, [D, 168]], a: 0.04, hold: 0.25, d: 0.5, peak: 0.16, filt: ['lowpass', [1100, [D, 600]], 7], vib: [9, 22] });
      tone(v, { type: 'sawtooth', f: [207.7, [D, 178]], a: 0.04, hold: 0.25, d: 0.5, peak: 0.13, filt: ['lowpass', 900, 5] });
      tone(v, { f: [1450, [D, 980]], a: 0.06, hold: 0.2, d: 0.5, peak: 0.04, vib: [6.5, 35] });
      noise(v, { kind: 'white', a: 0.05, hold: 0.25, d: 0.45, peak: 0.08, filt: ['bandpass', 3200, 2], am: [33, 0.9, 'square'] });
    } },

    boltHit: { hall: 0.3, room: 0.3, max: 4, pri: 2, fn: (v) => {
      noise(v, { kind: 'white', d: 0.3, peak: 0.65, filt: ['bandpass', [1500, [0.25, 380]], 1.2] });
      thump(v, 520, 75, 0.18, 0.26, 0.5);
      grains(v, 6, (i, u) => noise(v, { kind: 'white', at: 0.01 + u * 0.22 + rnd(0, 0.03), d: 0.01, peak: 0.18 * (1 - u * 0.6), filt: ['bandpass', rnd(3000, 6500), 5] }));
      tone(v, { type: 'sawtooth', f: 311, a: 0.004, d: 0.5, peak: 0.06, filt: ['lowpass', [2000, [0.4, 400]], 2] });
      tone(v, { type: 'sawtooth', f: 329.6, a: 0.004, d: 0.5, peak: 0.05, filt: ['lowpass', [2000, [0.4, 400]], 2] });
    } },

    nova: { hall: 0.6, room: 0.15, max: 1, pri: 4, fn: (v) => {
      const S = 0.28;
      noise(v, { kind: 'pink', a: S, d: 0.03, peak: 0.7, expAtk: true, filt: ['bandpass', [300, [S, 3200]], 1.4] });      // suck-in
      thump(v, 72, 27, 0.4, 1.1, 1, S, BUF.soft);
      noise(v, { kind: 'white', at: S, d: 1.2, peak: 0.75, filt: ['lowpass', [6500, [0.9, 170]], 1] });
      [146.8, 207.65, 311.1, 415.3].forEach((fr) => tone(v, { type: 'sawtooth', f: [fr, [1.4, fr * 0.94]], at: S, a: 0.005, d: 1.4, peak: 0.07, filt: ['lowpass', [1700, [1.2, 280]], 3] }));
      noise(v, { kind: 'white', at: S, a: 0.02, d: 1.5, peak: 0.06, filt: ['bandpass', 7500, 2], am: [13, 0.5] });
      v.o._duck = [0.3, 0.7];
    } },

    skill: { hall: 0.28, room: 0.1, max: 1, pri: 3, fn: (v) => {
      const D = 0.95;
      // rotating blade: bandpass noise whose centre and level pulse with each revolution
      const s = ctx.createBufferSource(); s.buffer = BUF.white; s.loop = true;
      const bp = F('bandpass', 1800, 2.4); s.connect(bp);
      const g = ctx.createGain(); bp.connect(g);
      const am = G(0.35); g.connect(am); am.connect(v.out);
      const t0 = v.t, t1 = env(g.gain, t0, 0.06, D - 0.3, 0.3, 0.7);
      const lfo = ctx.createOscillator(); lfo.frequency.setValueAtTime(8, t0); lfo.frequency.linearRampToValueAtTime(13, t0 + D * 0.7);
      const fd = G(900 * v.p, bp.frequency); lfo.connect(fd);
      const ad = G(0.65, am.gain); lfo.connect(ad);
      if (v.pn.pan) { const pd = G(0.45, v.pn.pan); lfo.connect(pd); }
      s.start(t0, rnd(0, 2)); s.stop(t1 + 0.02); lfo.start(t0); lfo.stop(t1 + 0.02);
      track(v, s, t1); track(v, lfo, t1);
      partials(v, { f: rnd(1500, 1700), r: [1, 1.5, 2.31], amp: [1, 0.6, 0.4], dec: [0.9, 0.7, 0.5], a: 0.08, peak: 0.045 });
      tone(v, { type: 'sawtooth', f: [100, [D, 135]], a: 0.08, hold: D - 0.35, d: 0.3, peak: 0.1, filt: ['lowpass', 420, 3] });
      partials(v, { f: rnd(2300, 2500), r: [1, 1.41, 2.0], amp: [1, 0.6, 0.4], dec: [0.6, 0.4, 0.3], at: D - 0.12, peak: 0.07 });
      noise(v, { kind: 'white', at: D - 0.12, d: 0.25, peak: 0.25, filt: ['bandpass', 4500, 1.2] });
    } },

    enemyHit: { hall: 0.1, room: 0.3, max: 4, pri: 2, gain: 0.85, fn: (v) => {
      noise(v, { kind: 'white', d: 0.005, peak: 0.8, filt: ['highpass', 3500, 0] });
      noise(v, { kind: 'white', d: 0.03, peak: 0.7, filt: ['bandpass', rnd(2600, 3800), 3], shape: BUF.grit });
      thump(v, rnd(140, 160), 58, 0.07, 0.13, 0.8);
      noise(v, { kind: 'pink', d: 0.07, peak: 0.45, filt: ['lowpass', [1400, [0.06, 400]], 1] });
      grains(v, 3, (i) => tone(v, { f: rnd(700, 1300), at: 0.01 + i * rnd(0.012, 0.025), d: rnd(0.02, 0.04), peak: 0.12, filt: ['highpass', 400, 0] })); // bone rattle
    } },

    enemyDie: { hall: 0.25, room: 0.35, max: 3, pri: 2, fn: (v) => {
      thump(v, 115, 45, 0.15, 0.28, 0.6);
      noise(v, { kind: 'pink', a: 0.01, d: 0.9, peak: 0.22, filt: ['lowpass', [1500, [0.8, 300]], 1] });             // dust
      let t = 0.04;
      grains(v, 14, (i, u) => {                                                                                       // falling bones
        t += u < 0.5 ? rnd(0.015, 0.05) : rnd(0.04, 0.12);
        const pk = rnd(0.12, 0.34) * (1 - u * 0.5);
        if (rand() < 0.55) noise(v, { kind: 'white', at: t, d: rnd(0.015, 0.05), peak: pk, filt: ['bandpass', rnd(1200, 4200), rnd(7, 14)] });
        else { const f = rnd(480, 1100); tone(v, { f, at: t, d: rnd(0.03, 0.07), peak: pk * 0.6 }); tone(v, { f: f * 2.71, at: t, d: 0.025, peak: pk * 0.25 }); }
      });
    } },

    bruteRoar: { hall: 0.3, room: 0.1, max: 1, pri: 3, fn: (v) => {
      const k1 = rnd(0.85, 1.15), k2 = rnd(0.8, 1.2);
      voiceGrowl(v, { f0: [95 * k1, [rnd(0.2, 0.45), 128 * k2], [1.05, 78 * rnd(0.85, 1.1)]], D: rnd(0.95, 1.25), form: [[700, [1.0, 520]], [1100, [1.0, 860]], [2500, [1.0, 2300]]], peak: 0.32, rasp: 0.32, sub: 0.5 });
    } },

    wraithShriek: { hall: 0.6, room: 0.05, max: 1, pri: 3, gain: 1.7, fn: (v) => {
      const D = 1.3, t0 = v.t;
      const bank = G(1);
      bank.connect(F('bandpass', 2300, 5, v.out));
      bank.connect(F('bandpass', 3100, 7, G(0.6, v.out)));
      bank.connect(F('bandpass', 1400, 3, G(0.35, v.out)));
      const rm = G(0); rm.connect(bank);                                         // ring modulator (eerie, inharmonic)
      const car = ctx.createOscillator(); car.frequency.value = 47; car.connect(rm.gain);
      car.start(t0); car.stop(t0 + D + 0.1); track(v, car, t0 + D);
      const dry = G(0.35, bank);
      [1100, 1172, 1650].forEach((f, i) => {
        tone(v, { type: i === 2 ? 'sine' : 'sawtooth', f: [f * 0.8, [0.35, f * 1.15], [D, f * 0.82]], a: 0.15, hold: 0.45, d: 0.7, peak: 0.24, expAtk: true, vib: [rnd(7, 11), rnd(60, 95)], to: i === 1 ? rm : dry });
      });
      noise(v, { kind: 'white', a: 0.2, hold: 0.4, d: 0.6, peak: 0.12, expAtk: true, filt: [['highpass', 2000, 0], ['bandpass', [2400, [0.5, 3400], [D, 2600]], 2]] });
      // hollow low moan under the scream (gives it body) + a breathy inhale before it
      const mf = rnd(150, 190);
      tone(v, { type: 'sawtooth', f: [mf, [0.4, mf * 1.25], [D, mf * 0.8]], a: 0.25, hold: 0.4, d: 0.6, peak: 0.2, expAtk: true, filt: [['bandpass', [450, [D, 350]], 3]], vib: [5.5, 45] });
      noise(v, { kind: 'pink', a: 0.12, d: 0.15, peak: 0.12, expAtk: true, filt: ['bandpass', [800, [0.25, 2400]], 1.5] });
    } },

    slam: { hall: 0.38, room: 0.25, max: 2, pri: 4, fn: (v) => {
      noise(v, { kind: 'white', d: 0.005, peak: 1, filt: ['highpass', 1500, 0] });
      thump(v, 78, 26, 0.35, 0.95, 1, 0, BUF.soft);
      thump(v, 185, 70, 0.08, 0.16, 0.5);
      noise(v, { kind: 'pink', a: 0.002, d: 0.55, peak: 0.9, filt: ['lowpass', [1300, [0.45, 140]], 1] });
      grains(v, 18, (i, u) => {
        const at = 0.07 + 1.15 * u * u + rnd(0, 0.04);
        noise(v, { kind: 'white', at, d: rnd(0.03, 0.12), peak: rnd(0.1, 0.32) * (1 - u * 0.7), filt: ['bandpass', rnd(250, 2200), rnd(2, 6)] });
      });
      noise(v, { kind: 'brown', at: 0.03, a: 0.05, d: 1.6, peak: 0.35, filt: ['lowpass', [650, [1.4, 200]], 1] });
      v.o._duck = [0.35, 0.6];
    } },

    stomp: { hall: 0.25, room: 0.25, max: 3, pri: 3, fn: (v) => {
      noise(v, { kind: 'white', d: 0.003, peak: 0.5, filt: ['highpass', 1500, 0] });
      thump(v, rnd(55, 70), 32, 0.2, 0.45, 0.85, 0, BUF.soft);
      noise(v, { kind: rand() < 0.5 ? 'pink' : 'brown', d: rnd(0.22, 0.4), peak: 0.6, filt: ['lowpass', [rnd(600, 1100), [0.25, rnd(120, 200)]], 1] });
      if (rand() < 0.5) noise(v, { kind: 'white', at: rnd(0.01, 0.04), d: 0.05, peak: 0.2, filt: ['bandpass', rnd(900, 1800), 2] });
      grains(v, 7, (i, u) => noise(v, { kind: 'white', at: 0.03 + u * 0.35 + rnd(0, 0.03), d: rnd(0.02, 0.07), peak: rnd(0.08, 0.2) * (1 - u * 0.6), filt: ['bandpass', rnd(400, 2500), 3] }));
    } },

    roar: { hall: 0.5, room: 0.1, max: 1, pri: 4, fn: (v) => {
      voiceGrowl(v, { f0: [56 * rnd(0.9, 1.1), [rnd(0.3, 0.6), 72 * rnd(0.85, 1.15)], [rnd(1.3, 1.8), 64 * rnd(0.9, 1.1)], [2.5, 48 * rnd(0.85, 1.1)]], D: rnd(2.4, 2.8), form: [[620, [2.4, 440]], [1020, [2.4, 790]], [2450, [2.4, 2200]]], peak: 0.36, rasp: 0.45, sub: 0.6, big: true });
      tone(v, { f: 38, a: 0.3, hold: 1.4, d: 0.9, peak: 0.45 });                                     // sub rumble
      noise(v, { kind: 'brown', a: 0.3, hold: 1.2, d: 1.0, peak: 0.25, filt: ['lowpass', 320, 2], am: [2.3, 0.5] }); // stone grind
      grains(v, 10, (i) => noise(v, { kind: 'white', at: rnd(0.1, 2.4), d: 0.01, peak: rnd(0.05, 0.12), filt: ['highpass', 3200, 0] })); // embers
      v.o._duck = [0.4, 2.0];
    } },

    rockThrow: { hall: 0.3, room: 0.15, max: 2, pri: 3, fn: (v) => {
      noise(v, { kind: 'brown', a: 0.08, d: 0.32, peak: 0.45, filt: ['lowpass', 420, 2] });
      grains(v, 5, (i) => noise(v, { kind: 'white', at: rnd(0, 0.25), d: rnd(0.02, 0.05), peak: 0.15, filt: ['bandpass', rnd(600, 2000), 4] }));
      panSweep(v, -0.4, 0.4, 0.15, 0.8);
      noise(v, { kind: 'pink', at: 0.15, a: 0.35, d: 0.45, peak: 0.7, expAtk: true, filt: ['bandpass', [160, [0.35, 520], [0.8, 180]], 0.8] });
      thump(v, 70, 40, 0.3, 0.5, 0.25, 0.15);
    } },

    charge: { hall: 0.3, room: 0.1, max: 1, pri: 3, fn: (v) => {
      noise(v, { kind: 'pink', a: 0.9, d: 0.4, peak: 0.6, expAtk: true, filt: ['lowpass', [180, [1.0, 950]], 3], am: [[4.5, [1.0, 7]], 0.6] });
      tone(v, { f: [45, [1.0, 72]], a: 0.9, d: 0.4, peak: 0.4, expAtk: true });
      noise(v, { kind: 'white', d: 0.3, peak: 0.28, filt: ['bandpass', 650, 2] });
      thump(v, 70, 35, 0.2, 0.3, 0.5, 0.0);
    } },

    hurt: { room: 0.3, hall: 0.12, max: 2, pri: 4, fn: (v) => {
      thump(v, 135, 46, 0.12, 0.24, 1);
      noise(v, { kind: 'pink', a: 0.002, d: rnd(0.11, 0.18), peak: 0.75, filt: ['lowpass', [rnd(1100, 1900), [0.12, 300]], 1] });
      noise(v, { kind: 'white', d: 0.012, peak: 0.4, filt: ['bandpass', rnd(1800, 3400), 1.5] });
      partials(v, { f: rnd(2500, 2800), r: [1, 1.36, 1.87], amp: [1, 0.6, 0.4], dec: [0.18, 0.14, 0.1], peak: 0.05 });  // armour rattle
      const hb = rnd(0.13, 0.2);
      thump(v, 62, 40, 0.05, 0.14, 0.5, hb);                                                               // lub
      thump(v, 55, 38, 0.05, 0.16, 0.35, hb + rnd(0.15, 0.2));                                                            // dub
      tone(v, { f: 3150, a: 0.04, d: 0.9, peak: 0.007 });
      v.o._duck = [0.25, 0.35];
    } },

    death: { hall: 0.6, room: 0.2, max: 1, pri: 5, fn: (v) => {
      thump(v, 120, 40, 0.15, 0.4, 1, 0, BUF.soft);
      noise(v, { kind: 'pink', d: 0.25, peak: 0.7, filt: ['lowpass', [1400, [0.2, 250]], 1] });
      grains(v, 7, (i, u) => partials(v, { f: rnd(1500, 3000), r: [1, 1.37, 2.1], amp: [1, 0.5, 0.3], dec: [0.12, 0.09, 0.06], at: 0.18 + u * 0.7 + rnd(0, 0.05), peak: 0.07 * (1 - u * 0.5) }));
      thump(v, 90, 34, 0.2, 0.45, 0.8, 0.6);
      noise(v, { kind: 'pink', at: 0.6, d: 0.45, peak: 0.45, filt: ['lowpass', [900, [0.4, 180]], 1] });
      tone(v, { type: 'sawtooth', f: [110, [3, 52]], at: 0.3, a: 0.4, d: 3, peak: 0.12, filt: ['lowpass', [600, [3, 200]], 2] });
      [[1.2, 0.6], [2.3, 0.4], [3.7, 0.22]].forEach(([at, k]) => { thump(v, 60, 40, 0.05, 0.15, k, at); thump(v, 54, 37, 0.05, 0.18, k * 0.7, at + 0.2); });
      v.o._duck = [0.5, 1.5];
    } },

    boon: { hall: 0.55, room: 0.05, max: 2, pri: 2, fn: (v) => {
      [587.3, 740, 880, 1174.7, 1480].forEach((f, i) => bell(v, { f, at: i * 0.06, d: 1.3 - i * 0.1, peak: 0.11, ratio: 2.0 + i * 0.003, index: 1.4 }));
      noise(v, { kind: 'white', a: 0.05, d: 0.9, peak: 0.05, filt: ['highpass', 6000, 0] });
      [293.7, 440].forEach((f) => tone(v, { f, a: 0.2, d: 0.9, peak: 0.05 }));
      grains(v, 8, (i, u) => tone(v, { f: rnd(2500, 5200), at: 0.08 + u * 0.6, d: 0.06, peak: 0.03 }));
    } },

    door: { hall: 0.45, room: 0.2, max: 1, pri: 3, fn: (v) => {
      const D = 2.2;
      noise(v, { kind: 'brown', a: 0.3, hold: 1.4, d: 0.5, peak: 0.6, filt: ['lowpass', rnd(420, 650), 3], am: [[rnd(8, 12), [D, rnd(5, 9)]], 0.4, 'square'] });
      noise(v, { kind: 'white', a: 0.3, hold: 1.3, d: 0.5, peak: 0.12, filt: ['bandpass', 900, 3], am: [3.1, 0.6] });
      tone(v, { f: 42, a: 0.3, hold: 1.4, d: 0.5, peak: 0.35 });
      grains(v, 12, (i, u) => noise(v, { kind: 'white', at: 0.2 + u * 1.8 + rnd(0, 0.05), d: rnd(0.01, 0.03), peak: rnd(0.06, 0.15), filt: ['bandpass', rnd(500, 1800), 5] }));
      thump(v, 72, 28, 0.25, 0.7, 0.85, D, BUF.soft);
      noise(v, { kind: 'pink', at: D, d: 0.6, peak: 0.55, filt: ['lowpass', [900, [0.5, 150]], 1] });
    } },

    uiClick: { room: 0.06, max: 2, pri: 0, gain: 0.7, jit: 0.02, fn: (v) => {
      tone(v, { f: [1500, [0.03, 950]], d: 0.035, peak: 0.25 });
      noise(v, { kind: 'white', d: 0.004, peak: 0.25, filt: ['highpass', 4000, 0] });
      tone(v, { f: 420, d: 0.05, peak: 0.14 });
    } },
    uiHover: { max: 2, pri: 0, gain: 1.0, jit: 0.03, fn: (v) => {
      tone(v, { f: [2300, [0.025, 2550]], d: 0.03, peak: 0.07 });
      tone(v, { type: 'triangle', f: 1180, d: 0.035, peak: 0.05 });
    } },

    victory: { hall: 0.6, room: 0.05, max: 1, pri: 5, fn: (v) => {
      const chords = [[46, 50, 53, 58], [48, 52, 55, 60], [50, 54, 57, 62, 66]];   // Bb  C  D (bVI bVII I)
      const sp = rnd(0.27, 0.33);
      chords.forEach((ch, k) => {
        const at = k * sp + rnd(0, 0.012), last = k === 2, d = last ? 2.2 : 0.4;
        ch.forEach((m) => brassNote({ t: v.t + at, dest: v.out, track: (s, t1) => track(v, s, t1) }, m, last ? 1.6 : 0.26, 0.55, last));
        timpaniHit({ t: v.t + at, dest: v.out, track: (s, t1) => track(v, s, t1) }, ch[0] - 12, last ? 0.9 : 0.55, d);
      });
      noise(v, { kind: 'white', a: 0.6, d: 0.04, peak: 0.12, expAtk: true, filt: ['highpass', 4500, 0] });        // cymbal swell
      noise(v, { kind: 'white', at: 0.6, d: 2.0, peak: 0.14, filt: ['highpass', 5000, 0] });                      // crash
      bell(v, { f: 1174.7, at: 0.6, d: 2.4, peak: 0.08, ratio: 3.0, index: 1.0, fixed: true });
      v.o._duck = [0.75, 2.6];
    } },
  };

  // formant growl voice (brute / boss roar)
  function voiceGrowl(v, o) {
    const t0 = v.t, D = o.D, p = v.p;
    const mix = G(1);
    const drv = shaper(BUF.drive, mix);
    const out = G(1, v.out);
    o.form.forEach(([fp, q], i) => {
      const b = ctx.createBiquadFilter(); b.type = 'bandpass'; b.Q.value = [4, 5, 7][i];
      auto(b.frequency, t0, fp, p); drv.connect(b);
      b.connect(G([1, 0.6, 0.3][i], out));
    });
    drv.connect(F('lowpass', 260, 0, G(0.5, out)));                     // chest weight
    const g = ctx.createGain(); g.connect(mix);
    const t1 = env(g.gain, t0, o.big ? 0.25 : 0.08, D * 0.55, D * 0.4, o.peak);
    const jit1 = ctx.createOscillator(); jit1.frequency.value = rnd(5, 6.5);
    const jit2 = ctx.createOscillator(); jit2.frequency.value = rnd(11, 13.5);
    const j1 = G(32), j2 = G(20); jit1.connect(j1); jit2.connect(j2);
    [[1, 'sawtooth', 1], [1.007, 'sawtooth', 0.8], [0.5, 'square', o.sub]].forEach(([m, type, a]) => {
      const osc = ctx.createOscillator(); osc.type = type;
      const pts = [o.f0[0] * m, ...o.f0.slice(1).map(([dt, f]) => [dt, f * m])];
      auto(osc.frequency, t0, pts, p, false, 1);
      j1.connect(osc.detune); j2.connect(osc.detune);
      const og = G(a, g); osc.connect(og);
      osc.start(t0); osc.stop(t1 + 0.02); track(v, osc, t1);
    });
    jit1.start(t0); jit2.start(t0); jit1.stop(t1); jit2.stop(t1); track(v, jit1, t1); track(v, jit2, t1);
    // noisy rasp through the same formants, amplitude-rattled like a throat
    noise(v, { kind: 'pink', a: o.big ? 0.25 : 0.08, hold: D * 0.5, d: D * 0.4, peak: o.rasp, filt: ['bandpass', [600, [D, 450]], 1.4], am: [o.big ? 42 : 36, 0.75, 'square'], to: mix });
  }

  // ================================================================ public SFX entry
  function heartBeat(t, k) {
    const mk = (at, f0, f1, d, pk) => {
      const o = ctx.createOscillator(); o.frequency.setValueAtTime(f0, t + at); o.frequency.exponentialRampToValueAtTime(f1, t + at + 0.06);
      const g = ctx.createGain(); o.connect(g); g.connect(B.heartOut);
      const t1 = env(g.gain, t + at, 0.004, 0, d, pk * k); o.start(t + at); o.stop(t1 + 0.02);
    };
    mk(0, 64, 40, 0.13, 0.75); mk(0.2, 56, 37, 0.16, 0.5);
  }

  function play(name, o = {}) {
    if (!ok) return;
    if (typeof name !== 'string') return;
    if (o == null || typeof o !== 'object') o = {};
    if (name === 'lowHp') { setLowHp(o.on !== false && o.off !== true); return; }
    const spec = SFX[name];
    if (!spec) return;
    // per-frame budget: a burst of plays in one frame would build hundreds of nodes only to
    // steal them again. Keep ≤2 of a name and ≤6 total per 30 ms (big moments always pass).
    const now = ctx.currentTime;
    burst = burst.filter((b) => now - b.t < 0.03);
    if ((spec.pri || 1) < 4 && (burst.length >= 6 || burst.filter((b) => b.n === name).length >= 2)) return;
    burst.push({ t: now, n: name });
    if (ctx.state === 'suspended') { try { ctx.resume(); } catch (e) { /* ignore */ } }
    const v = makeVoice(name, o, spec);
    spec.fn(v, o);
    if (o._duck && o.duck !== false) duck(o._duck[0], o._duck[1]);
    delete o._duck;
  }

  function setLowHp(on) {
    if (on === heart.on) return;
    heart.on = on;
    const t = ctx.currentTime;
    if (on) heart.next = t + 0.05;
    B.musicLP.frequency.cancelScheduledValues(t);
    B.musicLP.frequency.setValueAtTime(B.musicLP.frequency.value, t);
    B.musicLP.frequency.exponentialRampToValueAtTime(on ? 1300 : 20000, t + (on ? 0.6 : 1.2));
  }

  // ================================================================ music instruments
  // n = { t, dest, track(src, t1) }  (dest is a cue channel)
  function stringsNote(n, midi, dur, vel, o = {}) {
    const t = n.t, f = mtof(midi), att = o.att == null ? 0.35 : o.att, rel = o.rel == null ? 0.6 : o.rel;
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.Q.value = 0.5;
    const cut = (o.bright || 1) * (700 + 1500 * vel) + f * 2;
    if (o.stac) { lp.frequency.setValueAtTime(fq(cut * 1.8), t); lp.frequency.exponentialRampToValueAtTime(fq(cut * 0.6), t + 0.12); }
    else { lp.frequency.setValueAtTime(fq(cut * 0.5), t); lp.frequency.exponentialRampToValueAtTime(fq(cut), t + att + 0.01); }
    const g = ctx.createGain(); lp.connect(g); g.connect(n.dest);
    const hold = Math.max(0, dur - att);
    const t1 = o.stac ? env(g.gain, t, 0.008, 0, Math.max(0.12, dur * 1.2), vel * 0.21) : env(g.gain, t, att, hold, rel, vel * 0.075);
    const dets = o.stac ? [-7, 7] : [-9, 0, 9];
    for (const dt of dets) {
      const osc = ctx.createOscillator(); osc.type = 'sawtooth'; osc.frequency.value = f; osc.detune.value = dt + (rand() - 0.5) * 3;
      if (n.vib) n.vib.connect(osc.detune);
      osc.connect(lp); osc.start(t); osc.stop(t1 + 0.02); n.track(osc, t1);
    }
  }
  const VOWELS = {
    ah: [[800, 1, 6], [1150, 0.55, 7], [2900, 0.22, 10]],
    oh: [[450, 1, 6], [800, 0.45, 7], [2830, 0.12, 10]],
    oo: [[340, 1, 6], [620, 0.28, 7], [2700, 0.07, 10]],
  };
  const VGAIN = { ah: 1.8, oh: 1, oo: 1.25 };
  function choirChord(n, notes, dur, vel, vowel = 'ah', att = 0.6) {
    const t = n.t, out = ctx.createGain(); out.connect(n.dest);
    const mix = G(1);
    for (const [fr, a, q] of VOWELS[vowel] || VOWELS.ah) { const b = F('bandpass', fr * rnd(0.98, 1.02), q, G(a, out)); mix.connect(b); }
    const t1 = env(out.gain, t, att, Math.max(0, dur - att), 1.1, vel * 0.55 * (VGAIN[vowel] || 1));
    for (const m of notes) {
      const f = mtof(m);
      for (const dt of [-11, 4, 13]) {
        const osc = ctx.createOscillator(); osc.type = 'sawtooth'; osc.frequency.value = f; osc.detune.value = dt;
        if (n.vib) n.vib.connect(osc.detune);
        osc.connect(G(0.33, mix)); osc.start(t); osc.stop(t1 + 0.02); n.track(osc, t1);
      }
    }
    const br = ctx.createBufferSource(); br.buffer = BUF.white; br.loop = true;      // breath
    br.connect(G(0.04 * notes.length, mix)); br.start(t, rnd(0, 2)); br.stop(t1 + 0.02); n.track(br, t1);
  }
  function harpNote(n, midi, vel) {
    const s = ctx.createBufferSource(); s.buffer = harpBuf(midi);
    const g = G(vel * 0.7, n.dest); s.connect(g);
    s.start(n.t); n.track(s, n.t + s.buffer.duration);
  }
  // additive church/tubular bell: hum, prime, minor-third tierce, quint, nominal, upper partials
  const BELL = [[0.5, 0.35, 1.0], [1, 1, 0.8], [1.19, 0.45, 0.6], [1.5, 0.3, 0.5], [2, 0.5, 0.45], [2.52, 0.2, 0.3], [3.01, 0.16, 0.22], [4.1, 0.08, 0.14]];
  function bellNote(n, midi, vel, d = 3) {
    const f = mtof(midi), t = n.t;
    for (const [r, a, dd] of BELL) {
      if (f * r > NYQ) continue;
      const o = ctx.createOscillator(); o.frequency.value = f * r + (r === 1 ? 0 : rnd(-0.6, 0.6));
      const g = ctx.createGain(); o.connect(g); g.connect(n.dest);
      const t1 = env(g.gain, t, 0.002, 0, d * dd, vel * a * 0.22);
      o.start(t); o.stop(t1 + 0.02); n.track(o, t1);
    }
  }
  function brassNote(n, midi, dur, vel, swell) {
    const t = n.t, f = mtof(midi);
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.Q.value = 2;
    const top = fq(500 + 2400 * vel + f);
    lp.frequency.setValueAtTime(fq(f * 1.2 + 120), t);
    if (swell) lp.frequency.exponentialRampToValueAtTime(top, t + Math.max(0.3, dur * 0.7));
    else { lp.frequency.exponentialRampToValueAtTime(top, t + 0.09); lp.frequency.exponentialRampToValueAtTime(fq(top * 0.45), t + 0.09 + Math.min(0.5, dur)); }
    const sh = shaper(BUF.soft, lp);
    const g = ctx.createGain(); sh.connect(g); g.connect(n.dest);
    const t1 = swell ? env(g.gain, t, Math.max(0.2, dur * 0.6), dur * 0.3, 0.5, vel * 0.16, true) : env(g.gain, t, 0.03, Math.max(0, dur - 0.1), 0.35, vel * 0.16);
    for (const dt of [-6, 6]) {
      const osc = ctx.createOscillator(); osc.type = 'sawtooth'; osc.frequency.value = f; osc.detune.value = dt;
      osc.connect(lp); osc.start(t); osc.stop(t1 + 0.02); n.track(osc, t1);
    }
  }
  function taikoHit(n, vel, pitch = 1, big = false) {
    const t = n.t;
    const mk = (f0, f1, gd, d, pk) => {
      const o = ctx.createOscillator(); o.frequency.setValueAtTime(f0 * pitch, t); o.frequency.exponentialRampToValueAtTime(f1 * pitch, t + gd);
      const g = ctx.createGain(); o.connect(g); g.connect(n.dest);
      const t1 = env(g.gain, t, 0.0015, 0, d, pk); o.start(t); o.stop(t1 + 0.02); n.track(o, t1);
    };
    mk(110, 55, 0.045, big ? 0.85 : 0.55, vel * 0.9);          // A2 -> A1
    mk(147, 73.4, 0.03, 0.22, vel * 0.3);                      // D3 -> D2
    if (big) mk(55, 36.7, 0.3, 1.1, vel * 0.6);                // A1 -> D1
    const s = ctx.createBufferSource(); s.buffer = BUF.white; s.loop = true;
    const lp = F('lowpass', 1600, 0.7); s.connect(lp);
    lp.frequency.setValueAtTime(1600, t); lp.frequency.exponentialRampToValueAtTime(350, t + 0.06);
    const g = ctx.createGain(); lp.connect(g); g.connect(n.dest);
    const t1 = env(g.gain, t, 0.001, 0, 0.07, vel * 0.5); s.start(t, rnd(0, 2)); s.stop(t1 + 0.02); n.track(s, t1);
  }
  function frameHit(n, vel, f = 1) {
    const t = n.t;
    const o = ctx.createOscillator(); o.frequency.setValueAtTime(220 * f, t); o.frequency.exponentialRampToValueAtTime(146.8 * f, t + 0.018);
    const g = ctx.createGain(); o.connect(g); g.connect(n.dest);
    const t1 = env(g.gain, t, 0.001, 0, 0.07, vel * 0.32); o.start(t); o.stop(t1 + 0.02); n.track(o, t1);
    const s = ctx.createBufferSource(); s.buffer = BUF.white; s.loop = true;
    const bp = F('bandpass', 2300 * f, 0.8); s.connect(bp);
    const g2 = ctx.createGain(); bp.connect(g2); g2.connect(n.dest);
    const t2 = env(g2.gain, t, 0.001, 0, 0.07, vel * 0.55); s.start(t, rnd(0, 2)); s.stop(t2 + 0.02); n.track(s, t2);
  }
  function tomHit(n, vel, f) {
    const t = n.t;
    const o = ctx.createOscillator(); o.frequency.setValueAtTime(f * 1.6, t); o.frequency.exponentialRampToValueAtTime(f, t + 0.06);
    const g = ctx.createGain(); o.connect(g); g.connect(n.dest);
    const t1 = env(g.gain, t, 0.0015, 0, 0.3, vel * 0.7); o.start(t); o.stop(t1 + 0.02); n.track(o, t1);
    const s = ctx.createBufferSource(); s.buffer = BUF.white; s.loop = true;
    const lp = F('lowpass', 1200, 0.5); s.connect(lp);
    const g2 = ctx.createGain(); lp.connect(g2); g2.connect(n.dest);
    const t2 = env(g2.gain, t, 0.001, 0, 0.05, vel * 0.4); s.start(t, rnd(0, 2)); s.stop(t2 + 0.02); n.track(s, t2);
  }
  function timpaniHit(n, midi, vel, d = 1.6) {
    const t = n.t, f = mtof(midi);
    [[1, 1, 1], [1.5, 0.5, 0.65], [1.98, 0.35, 0.45], [2.44, 0.2, 0.3]].forEach(([r, a, dd]) => {
      const o = ctx.createOscillator(); o.frequency.setValueAtTime(f * r * 1.03, t); o.frequency.exponentialRampToValueAtTime(f * r, t + 0.05);
      const g = ctx.createGain(); o.connect(g); g.connect(n.dest);
      const t1 = env(g.gain, t, 0.002, 0, d * dd, vel * a * 0.55); o.start(t); o.stop(t1 + 0.02); n.track(o, t1);
    });
    const s = ctx.createBufferSource(); s.buffer = BUF.white; s.loop = true;
    const lp = F('lowpass', 900, 0.5); s.connect(lp);
    const g = ctx.createGain(); lp.connect(g); g.connect(n.dest);
    const t1 = env(g.gain, t, 0.001, 0, 0.035, vel * 0.3); s.start(t, rnd(0, 2)); s.stop(t1 + 0.02); n.track(s, t1);
  }
  // timpani roll as one voice: partials whose level is pulsed by fast mallet strokes, crescendo
  function timpaniRoll(n, midi, dur, v0, v1) {
    const t = n.t, f = mtof(midi);
    const out = ctx.createGain(); out.connect(n.dest);
    out.gain.setValueAtTime(Math.max(1e-4, v0 * 0.4), t); out.gain.exponentialRampToValueAtTime(Math.max(1e-4, v1 * 0.5), t + dur);
    out.gain.setTargetAtTime(0, t + dur, 0.25);
    const am = G(0.55, out);
    const lfo = ctx.createOscillator(); lfo.type = 'triangle'; lfo.frequency.setValueAtTime(13, t); lfo.frequency.linearRampToValueAtTime(19, t + dur);
    lfo.connect(G(0.45, am.gain));
    const end = t + dur + 1.2;
    [[1, 1], [1.5, 0.45], [1.98, 0.3]].forEach(([r, a]) => {
      const o = ctx.createOscillator(); o.frequency.value = f * r; o.connect(G(a, am)); o.start(t); o.stop(end); n.track(o, end);
    });
    const s = ctx.createBufferSource(); s.buffer = BUF.white; s.loop = true;
    s.connect(F('bandpass', 420, 0.8, G(0.25, am))); s.start(t, rnd(0, 2)); s.stop(end); n.track(s, end);
    lfo.start(t); lfo.stop(end); n.track(lfo, end);
  }
  function boomHit(n, vel) {
    const t = n.t;
    const o = ctx.createOscillator(); o.frequency.setValueAtTime(55, t); o.frequency.exponentialRampToValueAtTime(27.5, t + 0.6);
    const g = ctx.createGain(); o.connect(g); g.connect(n.dest);
    const t1 = env(g.gain, t, 0.003, 0, 2.0, vel * 0.7); o.start(t); o.stop(t1 + 0.02); n.track(o, t1);
    const s = ctx.createBufferSource(); s.buffer = BUF.brown; s.loop = true;
    const lp = F('lowpass', 260, 0.8); s.connect(lp);
    const g2 = ctx.createGain(); lp.connect(g2); g2.connect(n.dest);
    const t2 = env(g2.gain, t, 0.002, 0, 1.4, vel * 0.5); s.start(t, rnd(0, 2)); s.stop(t2 + 0.02); n.track(s, t2);
  }
  function swellHit(n, dur, vel) {   // reverse cymbal into the downbeat
    const t = n.t;
    const s = ctx.createBufferSource(); s.buffer = BUF.white; s.loop = true;
    const hp = F('highpass', 3000, 0.5); s.connect(hp);
    hp.frequency.setValueAtTime(2500, t); hp.frequency.exponentialRampToValueAtTime(7000, t + dur);
    const g = ctx.createGain(); hp.connect(g); g.connect(n.dest);
    g.gain.setValueAtTime(1e-4, t); g.gain.exponentialRampToValueAtTime(vel * 0.1, t + dur); g.gain.setValueAtTime(0, t + dur + 0.01);
    s.start(t, rnd(0, 2)); s.stop(t + dur + 0.03); n.track(s, t + dur + 0.03);
  }

  // ================================================================ harmony & cues
  const CH = {
    Dm: { r: 38, t: [50, 53, 57, 62] }, Eb: { r: 39, t: [51, 55, 58, 63] }, F: { r: 41, t: [48, 53, 57, 60] },
    G: { r: 43, t: [50, 55, 59, 62] }, Gm: { r: 43, t: [50, 55, 58, 62] }, A: { r: 33, t: [49, 52, 57, 61] },
    Am: { r: 33, t: [48, 52, 57, 60] }, Bb: { r: 34, t: [50, 53, 58, 62] }, C: { r: 36, t: [48, 52, 55, 60] },
    D: { r: 38, t: [50, 54, 57, 62] },
  };
  const DORIAN = [62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84];
  const AEOLIAN = [62, 64, 65, 67, 69, 70, 72, 74, 76, 77, 79, 81, 82, 84];
  const nearest = (scale, m) => scale.reduce((b, x) => (Math.abs(x - m) < Math.abs(b - m) ? x : b), scale[0]);

  // ostinato figure: R=root F=fifth O=octave T=third
  const OST = 'RRFROFRFRRFROFTF';
  const ostNote = (ch, k) => {
    const r = ch.r + 12 + (ch.r < 36 ? 12 : 0), th = ch.t.find((m) => ((m - ch.r) % 12 + 12) % 12 === 3 || ((m - ch.r) % 12 + 12) % 12 === 4) || r + 3;
    const c = OST[k % 16];
    return c === 'R' ? r : c === 'F' ? r + 7 : c === 'O' ? r + 12 : r + (((th - ch.r) % 12) + 12) % 12;
  };
  const ACC = new Set([0, 3, 6, 8, 11, 14]);

  function newMotif(c, scale) {
    const slots = [0, 3, 6, 8, 11, 14, 16, 19, 22, 24, 27, 30];
    const n = 4 + Math.floor(c.rng() * 3), pickd = [];
    while (pickd.length < n) { const s = slots[Math.floor(c.rng() * slots.length)]; if (!pickd.includes(s)) pickd.push(s); }
    pickd.sort((a, b) => a - b);
    let deg = 4 + Math.floor(c.rng() * 3);
    c.motif = pickd.map((s) => { deg = clamp(deg + Math.floor(c.rng() * 5) - 2, 0, scale.length - 1); return { s, deg }; });
  }

  const CUES = {
    title: {
      bpm: 60, bars: 8, chords: ['Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'Gm', 'A'], level: 1.1,
      step(c, s, st, bar, ch, n) {
        if (st === 0) {
          n.strings(ch.r, c.bar * 1.05, 0.42, { att: 1.0, rel: 1.2 });
          n.choir(ch.t.slice(1).map((m) => m + 12), c.bar * 1.05, 0.38, 'ah', 0.9);
          if (bar % 4 === 0) n.bell(74, 0.35, 5);
        }
        if (st % 2 === 0) { const arp = [0, 1, 2, 3, 2, 1, 2, 3]; n.harp(ch.t[arp[(st / 2) % 8]] + 12, 0.26 + (st === 0 ? 0.08 : 0), true); }
      },
    },
    explore: {
      bpm: 66, bars: 8, chords: ['Dm', 'Dm', 'G', 'Dm', 'Bb', 'C', 'Dm', 'Am'], level: 1.25,
      step(c, s, st, bar, ch, n) {
        if (s % (c.def.bars * 16) === 0) newMotif(c, DORIAN);
        if (st === 0 && c.runStart) {
          const L = c.bar * c.runLen;
          n.strings(ch.r, L * 1.02, 0.5, { att: 1.4, rel: 1.4, bright: 0.7 });
          n.strings(ch.r + 7, L * 1.02, 0.32, { att: 1.8, rel: 1.4, bright: 0.6 });
          n.choir(ch.t.slice(1, 4), L * 1.0, 0.3, 'oo', 1.2);
        }
        const k = s % 32, m = c.motif && c.motif.find((x) => x.s === k);
        if (m) { const nt = nearest(ch.t.map((x) => x + 12).concat(DORIAN), DORIAN[m.deg]); n.harp(rand() < 0.15 ? nt + 12 : nt, 0.5 + c.rng() * 0.15, true); }
        if (st === 0 && (bar === 0 || bar === 4)) n.bell(bar === 0 ? 81 : 76, 0.28, 5);
        if (st === 8 && bar % 2 === 1) n.harp(ch.r + 24, 0.22, true);
      },
    },
    combat: {
      bpm: 132, bars: 8, chords: ['Dm', 'Dm', 'Bb', 'Bb', 'Gm', 'Eb', 'A', 'A'], level: 0.8,
      step(c, s, st, bar, ch, n) {
        n.strings(ostNote(ch, st), c.sd * 0.9, ACC.has(st) ? 0.85 : 0.5, { stac: true });
        if (st === 0 && c.runStart) n.strings(ch.r, c.bar * c.runLen, 0.6, { att: 0.25, rel: 0.5, bright: 0.8 });
        if ([0, 6, 8].includes(st)) n.taiko(st === 0 ? 0.95 : 0.7, 1, st === 0 && bar % 4 === 0);
        if (st === 11) n.taiko(0.45, 1.335);
        if (st === 4 || st === 12) n.frame(0.75);
        else if (st % 2 === 1 && c.rng() < 0.6) n.frame(0.2, 1.5, true);
        if (bar === 7 && st >= 12) n.tom(0.4 + (st - 12) * 0.12, [220, 174.6, 146.8, 110][st - 12]);
        if (st === 0 && (bar === 0 || bar === 4)) [0, 7, 12].forEach((iv) => n.brass(ch.r + 12 + iv, c.bar * 1.6, 0.6, true));
        if (bar === 6 && (st === 0 || st === 6 || st === 8)) [0, 4, 7].forEach((iv) => n.brass(ch.r + 24 + iv, c.sd * 3, 0.75, false));
        if (st % 4 === 2 && c.rng() < 0.7) n.harp(ch.t[(st >> 2) % 4] + 24, 0.18, true);
        if (st === 0 && bar >= 4 && c.runStart) n.choir(ch.t.slice(1).map((m) => m + 12), c.bar * c.runLen, 0.3, 'ah', 0.5);
        if (bar === 7 && st === 8) n.swell(c.sd * 8, 0.9);
      },
    },
    boss: {
      bpm: 100, bars: 8, chords: ['Dm', 'Eb', 'Dm', 'Eb', 'Bb', 'C', 'Eb', 'A'], level: 0.72,
      step(c, s, st, bar, ch, n) {
        if (st === 0 && bar % 4 === 0) n.boom(0.9);
        const TK = { 0: 1, 3: 0.55, 6: 0.8, 8: 0.95, 10: 0.45, 12: 0.85, 14: 0.6, 15: 0.7 };
        if (TK[st]) n.taiko(TK[st], st === 3 || st === 15 ? 1.335 : 1, st === 0 || st === 8);
        if (st === 4 || st === 12) n.frame(0.7);
        else if (c.rng() < 0.35) n.frame(0.18, 1.5, true);
        if (st % 2 === 0) n.strings(ch.r + 12, c.sd * 1.6, st % 8 === 0 ? 0.8 : 0.5, { stac: true });
        if (st === 0) {
          n.brass(ch.r + 12, c.bar * 0.95, 0.75, true); n.brass(ch.r + 19, c.bar * 0.95, 0.6, true);
          n.choir(ch.t.map((m) => m + 12), c.bar * 1.02, 0.42, 'ah', 0.4);
          n.strings(ch.r, c.bar, 0.55, { att: 0.2, rel: 0.5 });
          if (bar % 2 === 0) n.bell(50, 0.42, 6);
        }
        if ((bar === 1 || bar === 5) && st === 8) n.brass(63, c.bar * 0.45, 0.7, false);
        if ((bar === 1 || bar === 5) && st === 12) n.brass(62, c.bar * 0.3, 0.6, false);
        if (bar === 7 && st === 0) n.roll(ch.r + 12, c.bar, 0.25, 1.0);
      },
    },
    boss2: {
      bpm: 120, bars: 8, chords: ['Dm', 'Eb', 'Bb', 'A', 'Dm', 'Eb', 'C', 'A'], level: 0.68,
      step(c, s, st, bar, ch, n) {
        if (st === 0 && bar % 4 === 0) n.boom(1);
        if (st % 2 === 0) n.taiko([0, 6, 8, 12].includes(st) ? 0.95 : 0.5, st % 4 === 2 ? 1.335 : 1, st === 0 || st === 8);
        if (st === 4 || st === 12) n.frame(0.8); else n.frame(0.22 + (st % 2 ? 0 : 0.08), 1.5, true);
        if (bar % 4 === 3 && st >= 8) n.tom(0.45 + (st - 8) * 0.06, [293.7, 261.6, 220, 196, 174.6, 146.8, 130.8, 110][st - 8]);
        n.strings(ostNote(ch, st), c.sd * 0.9, ACC.has(st) ? 0.9 : 0.55, { stac: true });
        if (st === 0) {
          n.brass(ch.r + 12, c.bar, 0.8, true); n.brass(ch.r + 19, c.bar, 0.65, true);
          n.choir(ch.t.map((m) => m + 12).concat([ch.t[0] + 24]), c.bar * 1.02, 0.48, 'ah', 0.3);
          n.strings(ch.r, c.bar, 0.6, { att: 0.15, rel: 0.4 });
        }
        if (st === 8 && bar % 2 === 1) [0, 7, 12].forEach((iv) => n.brass(ch.r + 24 + iv, c.sd * 2.5, 0.75, false));
        if ((bar === 3 || bar === 7) && st === 0) n.roll(ch.r + 12, c.bar, 0.3, 1.0);
        if (st === 0 && bar % 2 === 0) n.bell(62, 0.3, 4);
      },
    },
    victory: {
      bpm: 84, bars: 4, chords: ['D', 'Bb', 'C', 'D'], level: 0.95,
      step(c, s, st, bar, ch, n) {
        if (st === 0) {
          n.choir(ch.t.map((m) => m + 12), c.bar * 1.05, 0.38, 'ah', 0.5);
          ch.t.slice(0, 3).forEach((m) => n.brass(m, c.bar * 0.9, 0.42, true));
          n.timp(ch.r, 0.5, 1.6);
          n.strings(ch.r, c.bar, 0.45, { att: 0.5 });
          if (bar === 0) n.bell(74, 0.3, 4);
        }
        if (st % 2 === 0) n.harp(ch.t[[0, 1, 2, 3, 2, 1, 2, 3][(st / 2) % 8]] + 12, 0.24, true);
      },
    },
    death: {
      bpm: 50, bars: 4, chords: ['Dm', 'Bb', 'Gm', 'A'], level: 1.7,
      step(c, s, st, bar, ch, n) {
        if (st === 0) {
          n.strings(ch.r, c.bar * 1.1, 0.45, { att: 2.0, rel: 2.0, bright: 0.5 });
          n.choir(ch.t.slice(0, 3), c.bar * 1.05, 0.26, 'oo', 1.6);
          if (bar % 2 === 0) n.bell(50, 0.25, 6);
        }
        if (st % 3 === 0 && st < 15) n.harp(AEOLIAN[clamp(10 - Math.floor(st / 3) * 2 + (bar % 2), 0, 13)], 0.2, true);
      },
    },
  };

  function noteCtx(c, t, chName) {
    const busy = () => { const now = ctx.currentTime; musActive = musActive.filter((e) => e > now); return musActive.length; };
    const trk = (src, t1) => { musActive.push(t1); c.srcs.push([src, t1]); };
    const mk = (dest, low) => (low && busy() > MUS_MAX ? null : { t, dest, vib: c.vib, track: trk });
    const C = c.ch;
    return {
      strings: (m, d, v, o) => { const n = mk(C.strings, o && o.stac && v < 0.6); if (n) stringsNote(n, m, d, v, o); },
      choir: (ns, d, v, vw, a) => { const n = mk(C.choir); if (n) choirChord(n, ns, d, v, vw, a); },
      harp: (m, v, low) => { const n = mk(C.harp, low); if (n) harpNote(n, m, v); },
      bell: (m, v, d) => { const n = mk(C.bell); if (n) bellNote(n, m, v, d); },
      brass: (m, d, v, sw) => { const n = mk(C.brass); if (n) brassNote(n, m, d, v, sw); },
      taiko: (v, p, big) => { const n = mk(C.drums); if (n) taikoHit(n, v, p, big); },
      frame: (v, f, low) => { const n = mk(C.drums, low); if (n) frameHit(n, v, f); },
      tom: (v, f) => { const n = mk(C.drums); if (n) tomHit(n, v, f); },
      timp: (m, v, d) => { const n = mk(C.drums); if (n) timpaniHit(n, m, v, d); },
      roll: (m, d, v0, v1) => { const n = mk(C.drums); if (n) timpaniRoll(n, m, d, v0, v1); },
      boom: (v) => { const n = mk(C.drums); if (n) boomHit(n, v); },
      swell: (d, v) => { const n = mk(C.fx); if (n) swellHit(n, d, v); },
    };
  }

  // channel mix per instrument: [dry level, reverb send]
  const CHMIX = { strings: [1, 0.35], choir: [1, 0.6], harp: [0.9, 0.75], bell: [0.8, 0.9], brass: [0.9, 0.4], drums: [0.82, 0.2], fx: [0.8, 0.6] };

  // equal-power fade (no level dip mid-crossfade)
  function powerFade(param, t, from, to, dur) {
    const n = 8;
    param.cancelScheduledValues(t);
    param.setValueAtTime(from, t);
    for (let k = 1; k <= n; k++) {
      const x = (k / n) * Math.PI / 2;
      param.linearRampToValueAtTime(from > to ? to + (from - to) * Math.cos(x) : from + (to - from) * Math.sin(x), t + dur * k / n);
    }
  }
  function startCue(name, t) {
    const def = CUES[name];
    const dry = G(0, B.musicIn), wet = G(0, B.musicWetIn);
    const L = def.level;
    powerFade(dry.gain, t, 0, L, FADE); powerFade(wet.gain, t, 0, L, FADE);
    const ch = {};
    for (const k in CHMIX) { const g = G(CHMIX[k][0], dry); g.connect(G(CHMIX[k][1], wet)); ch[k] = g; }
    const vib = ctx.createOscillator(); vib.frequency.value = 4.7; const vibG = G(7); vib.connect(vibG); vib.start(t);
    const c = { name, def, step: 0, next: t, sd: 60 / def.bpm / 4, bar: 60 / def.bpm * 4, dry, wet, ch, vib: vibG, vibOsc: vib, killAt: Infinity, rng: mulberry(name.length * 977 + 13), motif: null, srcs: [] };
    cues.push(c);
    return c;
  }
  function fadeCue(c, t) {
    if (c.killAt !== Infinity) return;
    for (const g of [c.dry, c.wet]) powerFade(g.gain, t, Math.max(1e-4, g.gain.value), 0, FADE);
    c.killAt = t + FADE + 0.1;
  }
  function setMusic(state) {
    if (!MUSIC_STATES.includes(state)) return;
    if (curCue && curCue.name === state && curCue.killAt === Infinity) return;
    let t = ctx.currentTime + 0.06;
    if (curCue && curCue.killAt === Infinity && state !== 'off') {
      // land the new cue on the old cue's next beat so the pulse never stumbles
      let nb = curCue.next + ((4 - (curCue.step % 4)) % 4) * curCue.sd;
      if (nb < t) nb += curCue.sd * 4;
      if (nb - t < 0.7) t = nb;
    }
    if (curCue) fadeCue(curCue, t);
    curCue = state === 'off' ? null : startCue(state, t);
    // rapid switching: keep at most one fading cue alive besides the current one
    const fading = cues.filter((c) => c !== curCue && c.killAt > t + 0.2).sort((x, y) => x.killAt - y.killAt);
    while (fading.length > 1) {
      const c = fading.shift();
      for (const g of [c.dry, c.wet]) { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(0, t + 0.12); }
      c.killAt = t + 0.15;
    }
  }
  function scheduleCues(now, until) {
    for (let i = cues.length - 1; i >= 0; i--) {
      const c = cues[i];
      if (now > c.killAt) {
        try { c.dry.disconnect(); c.wet.disconnect(); c.vibOsc.stop(); } catch (e) { /* gone */ }
        for (const [src, t1] of c.srcs) if (t1 > now) { try { src.stop(now); } catch (e) { /* */ } }
        musActive = [].concat(...cues.filter((x) => x !== c).map((x) => x.srcs.map((y) => y[1])));
        cues.splice(i, 1); continue;
      }
      if (c.srcs.length > 160) c.srcs = c.srcs.filter((x) => x[1] > now);
      if (c.next < now - 0.5) { const skip = Math.ceil((now - c.next) / c.sd); c.next += skip * c.sd; c.step += skip; }  // after a stall: resync, don't burst
      while (c.next < until && c.next < c.killAt) {
        const s = c.step, st = s % 16, bar = Math.floor(s / 16) % c.def.bars;
        const chName = c.def.chords[bar], chs = c.def.chords;
        c.runStart = bar === 0 || chs[bar - 1] !== chName;
        let len = 1; while (len < chs.length && bar + len < chs.length && chs[bar + len] === chName) len++;
        c.runLen = len;
        try { c.def.step(c, s, st, bar, CH[chName], noteCtx(c, c.next, chName)); } catch (e) { report(e); }
        c.step++; c.next += c.sd;
      }
    }
  }

  // ================================================================ ambience
  function startAmb(theme) {
    const t = ctx.currentTime;
    const out = G(0, B.ambIn), wet = G(0, B.ambWet);
    out.gain.setValueAtTime(0, t); out.gain.linearRampToValueAtTime(1, t + 2.5);
    wet.gain.setValueAtTime(0, t); wet.gain.linearRampToValueAtTime(0.5, t + 2.5);
    const a = { theme, out, wet, srcs: [], next: {}, killAt: Infinity, rng: mulberry(theme.length * 131) };
    const loopNoise = (kind, filt, level, lfo) => {
      const s = ctx.createBufferSource(); s.buffer = BUF[kind]; s.loop = true;
      let n = s; const fs = [];
      for (const [type, f, q] of filt) { const b = F(type, f, q); n.connect(b); n = b; fs.push(b); }
      const g = G(level, out); n.connect(g);
      if (lfo) for (const [target, rate, depth] of lfo) {
        const l = ctx.createOscillator(); l.frequency.value = rate;
        const lg = G(depth, target === 'gain' ? g.gain : fs[target].frequency); l.connect(lg); l.start(t); a.srcs.push(l);
      }
      s.start(t, rnd(0, 2)); a.srcs.push(s);
      return { s, g, fs };
    };
    const tone2 = (type, f, level, lfo) => {
      const o = ctx.createOscillator(); o.type = type; o.frequency.value = f;
      const g = G(level, out); o.connect(g); o.start(t); a.srcs.push(o);
      if (lfo) { const l = ctx.createOscillator(); l.frequency.value = lfo[0]; l.connect(G(lfo[1], g.gain)); l.start(t); a.srcs.push(l); }
    };
    if (theme === 'crypt') {
      loopNoise('pink', [['bandpass', 380, 0.7]], 0.16, [[0, 0.07, 160], ['gain', 0.05, 0.07]]);           // wind through halls
      loopNoise('pink', [['bandpass', 950, 3]], 0.05, [[0, 0.11, 260], ['gain', 0.083, 0.035]]);          // whistle
      loopNoise('brown', [['lowpass', 120, 0.7]], 0.22);                                                   // room tone
      a.next = { drip: t + 0.5, creak: t + 6 };
    } else if (theme === 'garden') {
      loopNoise('white', [['bandpass', 7200, 7]], 0.045, [['gain', 0.13, 0.02]]);                          // insect bed
      loopNoise('white', [['bandpass', 1300, 0.6], ['lowpass', 3500, 0]], 0.1, [[0, 3.1, 300], ['gain', 0.7, 0.03]]); // stream
      loopNoise('brown', [['lowpass', 500, 0.5]], 0.14);                                                    // water body
      loopNoise('pink', [['bandpass', 600, 0.8]], 0.05, [['gain', 0.06, 0.04]]);                           // leaves / wind
      a.next = { cricket: t + 0.3, moan: t + 8 };
    } else if (theme === 'forge') {
      loopNoise('brown', [['lowpass', 110, 2]], 0.17, [['gain', 0.3, 0.06]]);                                // lava rumble
      tone2('sine', 34, 0.07, [0.21, 0.035]);
      loopNoise('pink', [['bandpass', 320, 0.5]], 0.06, [[0, 0.09, 120], ['gain', 0.17, 0.025]]);           // furnace roar
      a.next = { bubble: t + 0.2, crackle: t + 0.5, hiss: t + 5 };
    }
    return a;
  }
  function ambEvent(a, t, type) {
    const r = a.rng, out = a.out;
    const send = (node, k) => { const s = G(k, a.wet); node.connect(s); };
    const vv = { t, p: 1, out, srcs: [], end: 0, o: {} };
    const mk = (fnc) => fnc(vv);
    if (type === 'drip') {
      const f = 900 + r() * 1100, pn = panner(r() * 1.6 - 0.8, out), g0 = G(1, pn); send(g0, 1.4);
      mk((x) => tone({ ...x, out: g0 }, { f: [f, [0.025, f * 1.9]], d: 0.07, peak: 0.07 + r() * 0.05, fixed: true }));
      return 0.6 + r() * 2.8;
    }
    if (type === 'creak') {
      const g0 = G(1, panner(r() * 1.4 - 0.7, out)); send(g0, 1.2);
      for (let i = 0; i < 5; i++) mk((x) => noise({ ...x, out: g0, t: t + i * 0.05 + r() * 0.04 }, { kind: 'white', d: 0.03, peak: 0.04, filt: ['bandpass', 300 + r() * 600, 4], fixed: true }));
      return 7 + r() * 9;
    }
    if (type === 'cricket') {
      const f = 4300 + r() * 500, g0 = G(1, panner(r() * 1.8 - 0.9, out)), n = 3 + Math.floor(r() * 3);
      for (let i = 0; i < n; i++) mk((x) => tone({ ...x, out: g0, t: t + i * 0.042 }, { f, d: 0.016, a: 0.003, peak: 0.07, fixed: true }));
      return 0.35 + r() * 1.3;
    }
    if (type === 'moan') {
      const g0 = G(1, out); send(g0, 1.5);
      mk((x) => tone({ ...x, out: g0 }, { type: 'triangle', f: [200 + r() * 60, [2.5, 160]], a: 1.2, d: 1.8, peak: 0.02, filt: ['bandpass', 400, 2], fixed: true }));
      return 12 + r() * 10;
    }
    if (type === 'bubble') {
      const f = 110 + r() * 200, g0 = G(1, panner(r() * 1.4 - 0.7, out));
      mk((x) => tone({ ...x, out: g0 }, { f: [f, [0.06, f * 2.3]], d: 0.09, a: 0.004, peak: 0.07, fixed: true }));
      mk((x) => noise({ ...x, out: g0, t: t + 0.06 }, { kind: 'white', d: 0.012, peak: 0.03, filt: ['bandpass', 1500, 2], fixed: true }));
      return 0.12 + r() * 0.8;
    }
    if (type === 'crackle') {
      const g0 = G(1, panner(r() * 1.2 - 0.6, out)), n = 2 + Math.floor(r() * 6);
      for (let i = 0; i < n; i++) mk((x) => noise({ ...x, out: g0, t: t + r() * 0.25 }, { kind: 'white', d: 0.004, peak: 0.04 + r() * 0.07, filt: ['highpass', 2000, 0], fixed: true }));
      return 0.2 + r() * 1.1;
    }
    if (type === 'hiss') {
      const g0 = G(1, out); send(g0, 0.8);
      mk((x) => noise({ ...x, out: g0 }, { kind: 'white', a: 0.4, d: 1.2, peak: 0.035, expAtk: true, filt: ['highpass', 3000, 0], fixed: true }));
      return 6 + r() * 7;
    }
    return 5;
  }
  function setAmbience(theme) {
    if (!AMBIENCES.includes(theme)) return;
    if (amb && amb.theme === theme) return;
    const t = ctx.currentTime;
    if (amb) {
      for (const g of [amb.out, amb.wet]) { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(0, t + 2); }
      amb.killAt = t + 2.1; ambDying.push(amb);
    }
    amb = theme === 'off' ? null : startAmb(theme);
  }
  function scheduleAmb(now, until) {
    for (let i = ambDying.length - 1; i >= 0; i--) {
      const a = ambDying[i];
      if (now > a.killAt) { for (const s of a.srcs) { try { s.stop(); } catch (e) { /* */ } } try { a.out.disconnect(); a.wet.disconnect(); } catch (e) { /* */ } ambDying.splice(i, 1); }
    }
    if (!amb) return;
    for (const k in amb.next) {
      if (amb.next[k] < now - 1) amb.next[k] = now + 0.05;
      while (amb.next[k] < until) { const gap = ambEvent(amb, amb.next[k], k); amb.next[k] += gap; }
    }
  }

  // ================================================================ timing
  function pump() {
    if (!ok) return;
    const now = ctx.currentTime, until = now + lookahead;
    try { scheduleCues(now, until); } catch (e) { report(e); }
    try { scheduleAmb(now, until); } catch (e) { report(e); }
    if (heart.on) {
      if (heart.next < now) heart.next = now + 0.02;
      while (heart.next < until) { heartBeat(heart.next, 1); heart.next += 0.86; }
    }
    prune(now);
  }
  function startTimer() {
    if (opts.manualPump || timer) return;
    const loop = () => { pump(); timer = setTimeout(loop, TICK_MS); };
    timer = setTimeout(loop, TICK_MS);
    if (typeof document !== 'undefined' && document.addEventListener) {
      document.addEventListener('visibilitychange', () => {
        lookahead = document.hidden ? 1.5 : 0.16;   // background tabs throttle timers to ~1 s
        if (!document.hidden && ctx && ctx.state === 'suspended') ctx.resume().catch(() => {});
      });
    }
  }

  function unlock() {
    try {
      if (!ctx) {
        ctx = opts.context || new AC({ latencyHint: 'interactive' });
        build();
        B.heartOut = G(0.7, B.sfx);
        ok = true;
        startTimer();
        if (wantMusic !== 'off') setMusic(wantMusic);
        if (wantAmb !== 'off') setAmbience(wantAmb);
      }
      if (ctx.state === 'suspended' && ctx.resume) { const p = ctx.resume(); if (p && p.catch) p.catch(() => {}); }
    } catch (e) { ok = false; errors.push(e); }
  }

  function duck(amount, seconds) {
    if (!ok) return;
    const a = clamp(num(amount, 0.5), 0, 1), s = clamp(num(seconds, 0.5), 0.05, 10), t = ctx.currentTime;
    for (const [g, k] of [[B.musicDuck, 1], [B.musicWetDuck, 1], [B.ambDuck, 0.5]]) {
      const p = g.gain, cur = p.value, tgt = Math.min(cur, 1 - a * k);
      p.cancelScheduledValues(t); p.setValueAtTime(cur, t);
      p.linearRampToValueAtTime(Math.max(0.001, tgt), t + 0.04);
      p.setValueAtTime(Math.max(0.001, tgt), t + 0.04 + s * 0.6);
      p.linearRampToValueAtTime(1, t + 0.04 + s);
    }
  }

  function setVolume(o = {}) {
    if (o == null || typeof o !== 'object') return;
    for (const k of ['master', 'sfx', 'music', 'ambience']) if (Number.isFinite(o[k])) vol[k] = clamp(o[k], 0, 1);
    if (!ok) return;
    const t = ctx.currentTime;
    const set = (p, v) => { p.cancelScheduledValues(t); p.setValueAtTime(p.value, t); p.linearRampToValueAtTime(v, t + 0.08); };
    set(B.master.gain, vol.master);
    set(B.sfx.gain, vol.sfx); set(B.sfxHall.gain, vol.sfx); set(B.sfxRoom.gain, vol.sfx);
    set(B.musicVol.gain, vol.music); set(B.musicWetVol.gain, vol.music);
    set(B.ambVol.gain, vol.ambience * 0.9); set(B.ambWet.gain, vol.ambience);
  }

  const errors = [];
  const report = (e) => { if (errors.length < 50) errors.push(e); if (opts.debug) throw e; };
  const safe = (f) => (...a) => { try { return f(...a); } catch (e) { try { report(e); } catch (x) { if (opts.debug === 'throw') throw x; } return undefined; } };
  const api = {
    available: true,
    unlock: safe(unlock),
    play: safe(play),
    setListener: safe((x, z, yaw) => { listener.x = num(x, listener.x); listener.z = num(z, listener.z); listener.yaw = num(yaw, listener.yaw); }),
    music: safe((state) => { if (!MUSIC_STATES.includes(state)) return; wantMusic = state; if (ok) setMusic(state); }),
    ambience: safe((theme) => { if (theme == null) theme = 'off'; if (!AMBIENCES.includes(theme)) return; wantAmb = theme; if (ok) setAmbience(theme); }),
    setVolume: safe(setVolume),
    duck: safe(duck),
    stopAll: safe(() => { if (!ok) return; const t = ctx.currentTime; for (const v of voices) kill(v, t); setLowHp(false); }),
    state: () => ({ available: true, ready: ok, music: curCue ? curCue.name : 'off', ambience: amb ? amb.theme : 'off', voices: voices.filter((v) => !v.killed).length, cues: cues.length, musicNotes: musActive.length, lowHp: heart.on }),
  };
  Object.defineProperty(api, '_test', { enumerable: false, value: { errors, pump: () => pump(),
    inst: (kind, ...args) => {
      const n = { t: ctx.currentTime + 0.02, dest: B.musicIn, vib: null, track() {} };
      const f = { harp: harpNote, choir: choirChord, strings: stringsNote, brass: brassNote, bell: bellNote, taiko: taikoHit, frame: frameHit, tom: tomHit, timp: timpaniHit, roll: timpaniRoll, boom: boomHit }[kind];
      f(n, ...args);
    }, ctx: () => ctx, voices: () => voices, cues: () => cues } });
  return api;
}

export default createAudio;
