// ARCA — audio.js
// Everything is synthesized with the Web Audio API: oscillators, noise buffers,
// filters, envelopes and a convolver fed by a generated impulse. No audio files.
//
// Engine usage:
//   SFX.init()                    -> call from the first pointerdown / keydown / touchend (safe to call again)
//   SFX.play('hit', {vol, pitch, pan})
//   SFX.wind(speed01, air01)      -> every frame (internally throttled)
//   SFX.tether(on, tension01)     -> every frame while swinging, tether(false) on release
//   SFX.music('roam')             -> 'title' | 'roam' | 'combat' | 'boss' | 'off'
//   SFX.setVolume(master, music, sfx), SFX.suspend(), SFX.resume()

const MAX_VOICES = 24;
const BPM = 128;
const STEP = 60 / BPM / 4;          // one 16th note
const LOOKAHEAD = 0.1;              // seconds scheduled ahead
const TICK_MS = 25;
const FADE = 1.5;                   // music crossfade seconds

let ctx = null;
let ok = false;
let userSuspended = false;
let N = null;                       // shared nodes
let noiseBuf = null, pinkBuf = null, driveCurve = null, softCurve = null;
const voices = [];
const dying = [];
const lastPlay = Object.create(null);
const vol = { master: 0.9, music: 0.6, sfx: 0.9 };

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const num = (x, d) => (typeof x === 'number' && Number.isFinite(x) ? x : d);
const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
const rnd = (a, b) => a + Math.random() * (b - a);
let NYQ = 20000;
const fq = (f) => clamp(f, 10, NYQ);

// ---------------------------------------------------------------- buffers

function makeNoise(seconds, pink) {
  const len = Math.floor(ctx.sampleRate * seconds);
  const b = ctx.createBuffer(1, len, ctx.sampleRate);
  const d = b.getChannelData(0);
  if (!pink) {
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
  } else {
    // Paul Kellet's pink-noise filter, normalized
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    for (let i = 0; i < len; i++) {
      const w = Math.random() * 2 - 1;
      b0 = 0.99886 * b0 + w * 0.0555179; b1 = 0.99332 * b1 + w * 0.0750759;
      b2 = 0.969 * b2 + w * 0.153852;    b3 = 0.8665 * b3 + w * 0.3104856;
      b4 = 0.55 * b4 + w * 0.5329522;    b5 = -0.7616 * b5 - w * 0.016898;
      d[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11;
      b6 = w * 0.115926;
    }
  }
  return b;
}

function makeIR(seconds, decay) {
  const rate = ctx.sampleRate;
  const len = Math.floor(rate * seconds);
  const pre = Math.floor(rate * 0.012);
  const b = ctx.createBuffer(2, len, rate);
  for (let ch = 0; ch < 2; ch++) {
    const d = b.getChannelData(ch);
    let y = 0;
    for (let i = 0; i < len; i++) {
      if (i < pre) { d[i] = 0; continue; }
      const k = (i - pre) / (len - pre);
      const x = (Math.random() * 2 - 1) * Math.pow(1 - k, decay);
      const a = 0.85 - 0.7 * k;               // tail gets darker over time
      y += a * (x - y);
      d[i] = y * (k < 0.02 ? k / 0.02 : 1);   // soft onset
    }
  }
  return b;
}

function makeCurve(k) {
  const n = 1024, c = new Float32Array(n), norm = Math.tanh(k);
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1;
    c[i] = Math.tanh(k * x) / norm;
  }
  return c;
}

// ---------------------------------------------------------------- graph

function G(v, to) { const g = ctx.createGain(); g.gain.value = v; if (to) g.connect(to); return g; }
function F(type, f, q, to) {
  const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = fq(f);
  if (q != null) b.Q.value = q; if (to) b.connect(to); return b;
}

function build() {
  NYQ = ctx.sampleRate * 0.45;
  noiseBuf = makeNoise(2, false);
  pinkBuf = makeNoise(4, true);
  driveCurve = makeCurve(5);
  softCurve = makeCurve(2.2);

  const comp = ctx.createDynamicsCompressor();
  comp.threshold.value = -16; comp.knee.value = 10; comp.ratio.value = 5;
  comp.attack.value = 0.002; comp.release.value = 0.16;
  const master = G(vol.master, ctx.destination);
  comp.connect(master);
  const pre = G(0.8, comp);

  // reverb send: highpassed so the tail stays clear of the low end
  const conv = ctx.createConvolver();
  conv.buffer = makeIR(2.4, 2.6);
  const revOut = G(0.32, pre);
  conv.connect(revOut);
  const revIn = F('highpass', 260, 0.5, conv);

  const musicBus = G(vol.music, pre);
  const musicRev = G(vol.music * 0.2, revIn);
  const sfxBus = G(vol.sfx, pre);
  const sfxRev = G(vol.sfx, revIn);

  N = { comp, master, pre, conv, revIn, musicBus, musicRev, sfxBus, sfxRev, musicLayers: null };
  buildMusic();
}

// ---------------------------------------------------------------- voices

function prune(t) {
  for (let i = voices.length - 1; i >= 0; i--) {
    if (voices[i].end < t) { release(voices[i]); voices.splice(i, 1); }
  }
  for (let i = dying.length - 1; i >= 0; i--) {
    if (dying[i].end < t) { release(dying[i]); dying.splice(i, 1); }
  }
}

function release(v) {
  for (const n of v.tail) { try { n.disconnect(); } catch (e) { /* already gone */ } }
}

function kill(v, t) {
  try {
    const g = v.out.gain;
    g.cancelScheduledValues(t);
    g.setValueAtTime(num(g.value, v.level), t);
    g.setTargetAtTime(0, t, 0.008);
  } catch (e) { /* ignore */ }
  for (const s of v.srcs) { try { s.stop(t + 0.06); } catch (e) { /* not started */ } }
  v.end = t + 0.1;
  dying.push(v);
}

function voice(name, o, send) {
  const t = ctx.currentTime;
  prune(t);
  while (voices.length >= MAX_VOICES) kill(voices.shift(), t);
  const level = clamp(num(o.vol, 1), 0, 4);
  const out = G(level);
  const tail = [out];
  let last = out;
  const pan = clamp(num(o.pan, 0), -1, 1);
  if (pan !== 0 && ctx.createStereoPanner) {
    const p = ctx.createStereoPanner(); p.pan.value = pan;
    out.connect(p); last = p; tail.push(p);
  }
  last.connect(N.sfxBus);
  if (send > 0) { const s = G(send, N.sfxRev); last.connect(s); tail.push(s); }
  const v = { name, out, tail, level, srcs: [], t: t + 0.005, end: t + 0.05, p: clamp(num(o.pitch, 1), 0.25, 4) };
  voices.push(v);
  return v;
}

// envelope: attack -> optional hold -> exponential decay
function env(param, t0, a, d, peak, hold) {
  param.setValueAtTime(0, t0);
  param.linearRampToValueAtTime(peak, t0 + a);
  if (hold > 0) param.setValueAtTime(peak, t0 + a + hold);
  param.exponentialRampToValueAtTime(0.0001, t0 + a + (hold || 0) + d);
}

function applyFilter(src, o, t0, gd, p) {
  if (!o.filt) return src;
  const [type, f, f1, q] = o.filt;
  const b = F(type, f * p, q == null ? 0.8 : q);
  b.frequency.setValueAtTime(fq(f * p), t0);
  if (f1) b.frequency.exponentialRampToValueAtTime(fq(f1 * p), t0 + gd);
  src.connect(b);
  return b;
}

// Oscillator note. v can be a voice or a lightweight {t,p,out} for music.
// o: {type,f,f1,at,a,d,hold,peak,det,lin,gd,filt:[type,f,f1,q],to}
function tone(v, o) {
  const t0 = v.t + (o.at || 0), p = v.p;
  const a = o.a == null ? 0.003 : o.a, d = o.d == null ? 0.2 : o.d, hold = o.hold || 0;
  const len = a + hold + d;
  const gd = o.gd || len;
  const osc = ctx.createOscillator();
  osc.type = o.type || 'sine';
  osc.frequency.setValueAtTime(fq(o.f * p), t0);
  if (o.f1) {
    if (o.lin) osc.frequency.linearRampToValueAtTime(fq(o.f1 * p), t0 + gd);
    else osc.frequency.exponentialRampToValueAtTime(fq(o.f1 * p), t0 + gd);
  }
  if (o.det) osc.detune.value = o.det;
  const g = ctx.createGain();
  env(g.gain, t0, a, d, o.peak == null ? 0.5 : o.peak, hold);
  applyFilter(osc, o, t0, gd, o.fp == null ? p : o.fp).connect(g);
  g.connect(o.to || v.out);
  const end = t0 + len + 0.03;
  osc.start(t0); osc.stop(end);
  if (v.srcs) v.srcs.push(osc);
  if (end > v.end) v.end = end;
  return osc;
}

// Filtered noise burst. o: {at,a,d,hold,peak,filt:[type,f,f1,q],mid,to}
// mid: [freq, fraction] -> filter sweeps f -> mid -> f1 (for whooshes)
function noise(v, o) {
  const t0 = v.t + (o.at || 0), p = v.p;
  const a = o.a == null ? 0.002 : o.a, d = o.d == null ? 0.15 : o.d, hold = o.hold || 0;
  const len = a + hold + d;
  const src = ctx.createBufferSource();
  src.buffer = o.buf || noiseBuf; src.loop = true;
  const [type, f, f1, q] = o.filt || ['bandpass', 1500, null, 0.8];
  const b = F(type, f * p, q == null ? 0.8 : q);
  b.frequency.setValueAtTime(fq(f * p), t0);
  if (o.mid) {
    b.frequency.exponentialRampToValueAtTime(fq(o.mid[0] * p), t0 + len * o.mid[1]);
    if (f1) b.frequency.exponentialRampToValueAtTime(fq(f1 * p), t0 + len);
  } else if (f1) b.frequency.exponentialRampToValueAtTime(fq(f1 * p), t0 + len);
  const g = ctx.createGain();
  env(g.gain, t0, a, d, o.peak == null ? 0.5 : o.peak, hold);
  src.connect(b); b.connect(g); g.connect(o.to || v.out);
  const end = t0 + len + 0.03;
  src.start(t0, Math.random() * 1.5); src.stop(end);
  if (v.srcs) v.srcs.push(src);
  if (end > v.end) v.end = end;
  return src;
}

function shaper(curve, to) {
  const s = ctx.createWaveShaper(); s.curve = curve; s.oversample = '2x';
  if (to) s.connect(to); return s;
}

// ---------------------------------------------------------------- sound bank
// Each entry: [reverbSend, builder(v)]

function boom(v, f, f1, d, peak, at) { tone(v, { type: 'sine', f, f1, d, peak, at, a: 0.002, gd: d * 0.6 }); }
function crackle(v, n, from, to, peak) {
  for (let i = 0; i < n; i++) {
    noise(v, { at: rnd(from, to), d: rnd(0.015, 0.05), peak: peak * rnd(0.5, 1), filt: ['bandpass', rnd(1500, 5000), null, 2.5] });
  }
}
function chimeNotes(v, freqs, gap, d, peak, type) {
  freqs.forEach((f, i) => {
    tone(v, { type: type || 'sine', f, at: i * gap, d, peak });
    tone(v, { type: 'sine', f: f * 2.01, at: i * gap, d: d * 0.5, peak: peak * 0.25 });
  });
}

const BANK = {
  tether_fire: [0.12, (v) => {
    tone(v, { type: 'square', f: 2600, f1: 320, d: 0.12, peak: 0.22, filt: ['lowpass', 5000, 1200, 2] });
    tone(v, { type: 'sine', f: 1800, f1: 3400, d: 0.07, peak: 0.12 });
    noise(v, { at: 0.02, a: 0.01, d: 0.18, peak: 0.35, filt: ['bandpass', 6500, 700, 1.4] });   // rope whip
  }],
  tether_attach: [0.15, (v) => {
    tone(v, { type: 'sine', f: 2093, d: 0.28, peak: 0.25 });
    tone(v, { type: 'sine', f: 3141, d: 0.18, peak: 0.16 });
    tone(v, { type: 'triangle', f: 5230, d: 0.06, peak: 0.12 });
    noise(v, { d: 0.035, peak: 0.45, filt: ['highpass', 3000, null, 0.7] });                     // snap
    tone(v, { type: 'square', f: 82, f1: 60, d: 0.07, peak: 0.18, filt: ['lowpass', 1400, null, 1] }); // electric buzz
  }],
  release: [0.1, (v) => {
    const bright = v.p > 1.01;
    noise(v, { a: 0.03, d: 0.32, peak: 0.75, filt: ['bandpass', 420, 2400, bright ? 1.6 : 0.9], mid: [1600, 0.4] });
    if (bright) noise(v, { at: 0.04, a: 0.02, d: 0.25, peak: 0.18, filt: ['highpass', 5000, 9000, 0.7] });
  }],
  perfect: [0.4, (v) => {
    chimeNotes(v, [1174.66, 1760, 2349.3, 2960], 0.045, 0.6, 0.16);
    noise(v, { at: 0.05, a: 0.05, d: 0.5, peak: 0.08, filt: ['highpass', 8000, null, 0.7] });
  }],
  jump: [0.05, (v) => {
    tone(v, { type: 'triangle', f: 210, f1: 470, d: 0.11, peak: 0.28 });
    noise(v, { d: 0.09, peak: 0.2, filt: ['bandpass', 900, 2200, 0.8] });
  }],
  land: [0.04, (v) => {
    boom(v, 130, 48, 0.14, 0.55);
    noise(v, { d: 0.09, peak: 0.28, filt: ['lowpass', 600, 200, 0.7] });
  }],
  land_hard: [0.15, (v) => {
    boom(v, 95, 28, 0.42, 0.95);
    tone(v, { type: 'triangle', f: 60, f1: 35, d: 0.3, peak: 0.4 });
    noise(v, { d: 0.3, peak: 0.6, filt: ['lowpass', 1400, 180, 0.8] });
    crackle(v, 5, 0.04, 0.4, 0.22);                                                                 // debris
  }],
  dash: [0.1, (v) => {
    noise(v, { a: 0.008, d: 0.26, peak: 0.6, filt: ['bandpass', 300, 900, 1.1], mid: [3500, 0.3] });
    tone(v, { type: 'sine', f: 90, f1: 40, d: 0.18, peak: 0.35 });
  }],
  wallrun_step: [0.03, (v) => {
    noise(v, { d: 0.04, peak: 0.28, filt: ['bandpass', rnd(1300, 1900), null, 1.4] });
    tone(v, { type: 'sine', f: rnd(170, 200), f1: 90, d: 0.05, peak: 0.25 });
  }],
  kick_whoosh: [0.06, (v) => {
    noise(v, { a: 0.02, d: 0.18, peak: 0.85, filt: ['bandpass', 700, 2800, 1.3] });
  }],
  hit: [0.08, (v) => {
    boom(v, 170, 48, 0.2, 0.95);
    noise(v, { d: 0.06, peak: 0.6, filt: ['bandpass', 2200, 900, 1] });
    tone(v, { type: 'square', f: 95, d: 0.025, peak: 0.3, filt: ['lowpass', 2500, null, 1] });
  }],
  hit_crit: [0.25, (v) => {
    boom(v, 180, 45, 0.18, 1);
    noise(v, { d: 0.07, peak: 0.6, filt: ['bandpass', 2400, 900, 1] });
    [3200, 4730, 6110, 7650].forEach((f, i) => tone(v, { type: 'sine', f, at: 0.012 + i * 0.006, d: 0.16, peak: 0.1 })); // glass
    noise(v, { at: 0.01, d: 0.14, peak: 0.3, filt: ['highpass', 6000, null, 1.5] });
    boom(v, 62, 26, 0.65, 0.8, 0.02);                                                                 // low boom
  }],
  enemy_shot: [0.1, (v) => {
    tone(v, { type: 'square', f: 1500, f1: 190, d: 0.16, peak: 0.18, filt: ['lowpass', 4000, 900, 3] });
    tone(v, { type: 'sine', f: 900, f1: 300, d: 0.12, peak: 0.15 });
  }],
  enemy_charge: [0.1, (v) => {
    tone(v, { type: 'sawtooth', f: 180, f1: 1500, a: 0.9, d: 0.12, peak: 0.13, gd: 1.0, filt: ['lowpass', 600, 4500, 4] });
    tone(v, { type: 'sine', f: 360, f1: 3000, a: 0.9, d: 0.1, peak: 0.1, gd: 1.0 });
    const lfo = ctx.createOscillator(); lfo.frequency.setValueAtTime(7, v.t); lfo.frequency.linearRampToValueAtTime(22, v.t + 1);
    const depth = G(0.35 * v.level); lfo.connect(depth); depth.connect(v.out.gain);  // tremolo
    lfo.start(v.t); lfo.stop(v.t + 1.1); v.srcs.push(lfo);
  }],
  beam: [0.2, (v) => {
    tone(v, { type: 'sawtooth', f: 110, a: 0.06, hold: 1.7, d: 0.25, peak: 0.16, filt: ['lowpass', 900, 2600, 2] });
    tone(v, { type: 'sawtooth', f: 111.7, a: 0.06, hold: 1.7, d: 0.25, peak: 0.16, filt: ['lowpass', 900, 2600, 2] });
    tone(v, { type: 'square', f: 220.6, a: 0.06, hold: 1.7, d: 0.25, peak: 0.07, filt: ['bandpass', 1800, null, 3] });
    noise(v, { a: 0.05, hold: 1.7, d: 0.25, peak: 0.16, filt: ['bandpass', 3200, 2400, 1.5] });
    boom(v, 120, 40, 0.3, 0.6);
  }],
  player_hurt: [0.1, (v) => {
    tone(v, { type: 'square', f: 320, f1: 110, d: 0.22, peak: 0.2, filt: ['lowpass', 1800, 500, 2] });
    noise(v, { d: 0.1, peak: 0.35, filt: ['bandpass', 1200, 500, 1] });
    boom(v, 90, 45, 0.2, 0.5);
  }],
  explode: [0.25, (v) => {
    noise(v, { d: 0.6, peak: 0.85, filt: ['lowpass', 3500, 250, 0.9] });
    boom(v, 120, 28, 0.55, 0.9);
    crackle(v, 6, 0.15, 0.85, 0.2);
  }],
  explode_big: [0.4, (v) => {
    noise(v, { a: 0.005, d: 1.4, peak: 0.8, filt: ['lowpass', 4500, 160, 0.9] });
    boom(v, 85, 20, 1.2, 0.85);
    tone(v, { type: 'sawtooth', f: 48, f1: 30, a: 0.01, d: 1.0, peak: 0.25, filt: ['lowpass', 300, 120, 1] });
    crackle(v, 10, 0.2, 1.5, 0.22);
  }],
  ring: [0.35, (v) => {
    tone(v, { type: 'sine', f: 880, d: 0.5, peak: 0.22 });
    tone(v, { type: 'sine', f: 1320, at: 0.03, d: 0.45, peak: 0.16 });
    tone(v, { type: 'triangle', f: 1760, at: 0.05, d: 0.35, peak: 0.08 });
  }],
  shard: [0.3, (v) => {
    chimeNotes(v, [1568, 2093, 2637], 0.025, 0.22, 0.13);
  }],
  combo: [0.15, (v) => {
    tone(v, { type: 'square', f: 660, d: 0.06, peak: 0.2, filt: ['lowpass', 3000, null, 1] });
    tone(v, { type: 'square', f: 990, at: 0.06, d: 0.12, peak: 0.2, filt: ['lowpass', 3500, null, 1] });
  }],
  ui_click: [0, (v) => {
    tone(v, { type: 'sine', f: 1250, d: 0.035, peak: 0.35 });
  }],
  ui_confirm: [0.15, (v) => {
    tone(v, { type: 'triangle', f: 880, d: 0.08, peak: 0.22 });
    tone(v, { type: 'triangle', f: 1320, at: 0.07, d: 0.16, peak: 0.22 });
  }],
  skill: [0.3, (v) => {
    boom(v, 220, 38, 0.5, 0.85);
    noise(v, { a: 0.005, d: 0.6, peak: 0.6, filt: ['lowpass', 5000, 200, 1.2] });
    tone(v, { type: 'sawtooth', f: 300, f1: 80, d: 0.3, peak: 0.12, filt: ['lowpass', 1500, 300, 2] });
  }],
  ult_charge: [0.3, (v) => {
    [146.83, 220, 293.66].forEach((f) => {
      tone(v, { type: 'sawtooth', f, f1: f * 2, a: 1.3, d: 0.25, peak: 0.07, gd: 1.5, filt: ['lowpass', 400, 5000, 2] });
    });
    noise(v, { a: 1.3, d: 0.2, peak: 0.15, filt: ['bandpass', 800, 7000, 1.5] });
  }],
  ult: [0.5, (v) => {
    noise(v, { a: 0.03, d: 1.2, peak: 0.6, filt: ['bandpass', 200, 600, 1], mid: [4000, 0.25] }); // whoosh
    const formant = G(1.8, v.out);
    const fin = G(1);
    [[800, 6], [1150, 7], [2900, 9]].forEach(([f, q]) => fin.connect(F('bandpass', f, q, formant)));
    // choir stab: D minor chord of detuned saws through vowel formants
    [146.83, 174.61, 220, 293.66].forEach((f, i) => {
      tone(v, { type: 'sawtooth', f, at: 0.08, a: 0.02, hold: 0.2, d: 0.6, peak: 0.5, det: i % 2 ? 9 : -9, to: fin });
    });
    boom(v, 72, 24, 1.5, 0.85, 0.08);
  }],
  boss_roar: [0.35, (v) => {
    const t = v.t;
    const vf = G(1);
    const dist = shaper(driveCurve);
    const sum = G(0.0001, v.out);
    sum.gain.setValueAtTime(0, t); sum.gain.linearRampToValueAtTime(0.5, t + 0.12);
    sum.gain.setValueAtTime(0.5, t + 1.0); sum.gain.exponentialRampToValueAtTime(0.0001, t + 1.7);
    vf.connect(dist);
    [[700, 400, 5], [1150, 800, 6], [2500, 2100, 8]].forEach(([f, f1, q]) => {
      const b = F('bandpass', f, q); b.frequency.setValueAtTime(f, t); b.frequency.exponentialRampToValueAtTime(f1, t + 1.6);
      dist.connect(b); b.connect(sum);
    });
    [55, 55.9, 82.4, 110.7].forEach((f) => {
      const o = ctx.createOscillator(); o.type = 'sawtooth';
      o.frequency.setValueAtTime(f * v.p, t);
      o.frequency.exponentialRampToValueAtTime(f * v.p * 1.25, t + 0.3);
      o.frequency.exponentialRampToValueAtTime(f * v.p * 0.78, t + 1.7);
      o.connect(vf); o.start(t); o.stop(t + 1.75); v.srcs.push(o);
    });
    noise(v, { a: 0.1, hold: 0.8, d: 0.7, peak: 0.25, filt: ['bandpass', 500, 300, 1.2] });
    v.end = Math.max(v.end, t + 1.8);
  }],
  boss_step: [0.25, (v) => {
    boom(v, 60, 24, 0.55, 1);
    noise(v, { d: 0.3, peak: 0.5, filt: ['lowpass', 260, 90, 0.8] });
    tone(v, { type: 'triangle', f: 420, d: 0.12, peak: 0.1 });
    tone(v, { type: 'triangle', f: 613, d: 0.1, peak: 0.07 });
  }],
  mission_complete: [0.3, (v) => {
    const lead = [[587.33, 0], [739.99, 0.11], [880, 0.22], [1174.66, 0.33]];
    lead.forEach(([f, at], i) => {
      const last = i === lead.length - 1;
      tone(v, { type: 'square', f, at, a: 0.005, hold: last ? 0.5 : 0.06, d: last ? 0.5 : 0.08, peak: 0.1, filt: ['lowpass', 4000, null, 0.8] });
      tone(v, { type: 'triangle', f: f * 0.5, at, hold: last ? 0.5 : 0.06, d: last ? 0.5 : 0.08, peak: 0.12 });
    });
    [293.66, 369.99, 440].forEach((f) => tone(v, { type: 'sawtooth', f, at: 0.33, a: 0.03, hold: 0.45, d: 0.5, peak: 0.05, filt: ['lowpass', 2500, null, 0.7] }));
    tone(v, { type: 'sine', f: 73.42, at: 0.33, a: 0.01, hold: 0.4, d: 0.5, peak: 0.35 });
    noise(v, { at: 0.33, d: 0.9, peak: 0.12, filt: ['highpass', 6000, null, 0.7] });
  }],
  fail: [0.25, (v) => {
    [440, 415.3, 392, 349.23].forEach((f, i) => {
      const last = i === 3;
      tone(v, { type: 'triangle', f, f1: last ? f * 0.94 : null, at: i * 0.22, hold: last ? 0.3 : 0.1, d: last ? 0.6 : 0.1, peak: 0.2 });
    });
    tone(v, { type: 'sine', f: 73.42, f1: 55, at: 0.66, hold: 0.3, d: 0.6, peak: 0.3 });
  }],
};

// minimum gap between repeats of the same sound (avoids phasing stacks)
const MIN_GAP = { wallrun_step: 0.06, shard: 0.03, hit: 0.025, enemy_shot: 0.03, ring: 0.04, ui_click: 0.03 };

// ---------------------------------------------------------------- wind & tether

let W = null;
function windBuild() {
  const t = ctx.currentTime;
  const out = G(1, N.sfxBus);
  const src = ctx.createBufferSource(); src.buffer = pinkBuf; src.loop = true;
  const rumbleF = F('lowpass', 150, 0.6); const rumbleG = G(0, out);
  const hissF = F('bandpass', 600, 0.6); const hissG = G(0, out);
  src.connect(rumbleF); rumbleF.connect(rumbleG);
  src.connect(hissF); hissF.connect(hissG);
  const wh = ctx.createOscillator(); wh.type = 'sine'; wh.frequency.value = 900;
  const whF = F('bandpass', 1200, 2); const whG = G(0, out);
  wh.connect(whF); whF.connect(whG);
  const wob = ctx.createOscillator(); wob.frequency.value = 0.37;
  const wobD = G(35, wh.frequency); wob.connect(wobD);
  const gust = ctx.createOscillator(); gust.frequency.value = 0.21;
  const gustD = G(0, hissG.gain); gust.connect(gustD);
  src.start(t); wh.start(t); wob.start(t); gust.start(t);
  W = { out, src, rumbleF, rumbleG, hissF, hissG, wh, whF, whG, gustD, last: 0, lastT: t, dvs: 0, upd: 0 };
}

let T = null;
function tetherBuild() {
  const t = ctx.currentTime;
  const out = G(0, N.sfxBus);
  const am = G(0.75, out);
  const lp = F('lowpass', 800, 3, am);
  const o1 = ctx.createOscillator(); o1.type = 'sawtooth'; o1.frequency.value = 80;
  const o2 = ctx.createOscillator(); o2.type = 'square'; o2.frequency.value = 160.6;
  const o2g = G(0.35, lp);
  o1.connect(lp); o2.connect(o2g);
  const buzz = ctx.createOscillator(); buzz.type = 'square'; buzz.frequency.value = 31;
  const buzzD = G(0.25, am.gain); buzz.connect(buzzD);              // electric flutter
  const cr = ctx.createBufferSource(); cr.buffer = noiseBuf; cr.loop = true;
  const crF = F('highpass', 4500, 0.7); const crG = G(0, out);
  cr.connect(crF); crF.connect(crG);
  o1.start(t); o2.start(t); buzz.start(t); cr.start(t);
  T = { out, lp, o1, o2, crG, srcs: [o1, o2, buzz, cr], on: false, offAt: 0 };
}
function tetherStop() {
  if (!T) return;
  const t = ctx.currentTime;
  for (const s of T.srcs) { try { s.stop(t + 0.05); } catch (e) { /* */ } }
  const out = T.out;
  setTimeout(() => { try { out.disconnect(); } catch (e) { /* */ } }, 200);
  T = null;
}

// ---------------------------------------------------------------- music

const CH = {
  Dm: [50, [0, 3, 7]], Bb: [46, [0, 4, 7]], F: [53, [0, 4, 7]], C: [48, [0, 4, 7]],
  Gm: [55, [0, 3, 7]], A: [57, [0, 4, 7]], Am: [57, [0, 3, 7]], Bbadd9: [46, [0, 4, 7, 14]],
};
const PROGS = [
  ['Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'F', 'C'],
  ['Dm', 'Bb', 'F', 'C', 'Gm', 'Bb', 'C', 'A'],
  ['Bb', 'C', 'Dm', 'Dm', 'Bbadd9', 'C', 'F', 'A'],
  ['Dm', 'F', 'Bb', 'C', 'Dm', 'F', 'Gm', 'A'],
  ['Gm', 'Dm', 'Bb', 'C', 'Gm', 'Dm', 'A', 'A'],
  ['Bb', 'F', 'C', 'Dm', 'Bb', 'F', 'Gm', 'A'],
];
const LAYERS = ['pad', 'arp', 'bass', 'lead', 'drumsL', 'drumsF', 'heavy', 'choir'];
const MIX = {
  off:    { pad: 0, arp: 0, bass: 0, lead: 0, drumsL: 0, drumsF: 0, heavy: 0, choir: 0 },
  title:  { pad: 1.5, arp: 1.0, bass: 0, lead: 0, drumsL: 0, drumsF: 0, heavy: 0, choir: 0 },
  roam:   { pad: 0.7, arp: 0.8, bass: 0.75, lead: 0.5, drumsL: 0.75, drumsF: 0, heavy: 0, choir: 0 },
  combat: { pad: 0.55, arp: 0.75, bass: 0.85, lead: 0.55, drumsL: 1, drumsF: 1, heavy: 0, choir: 0 },
  boss:   { pad: 0.45, arp: 0.6, bass: 0.85, lead: 0.5, drumsL: 1, drumsF: 1, heavy: 0.9, choir: 0.8 },
};
const BASS_PAT = {
  roam:   [0, null, 0, null, 12, null, 0, null, 0, null, 0, null, 12, null, 7, null],
  roamB:  [0, null, 0, 0, null, 0, 12, null, 0, null, 0, 0, null, 12, 7, null],
  combat: [0, 0, 12, 0, 0, 0, 12, 0, 0, 0, 12, 0, 0, 12, 7, 12],
  combatB:[0, 12, 0, 0, 12, 0, 0, 12, 0, 0, 12, 0, 7, 0, 12, 7],
  boss:   [0, 0, 0, 12, 0, 0, 0, 12, 0, 0, 0, 12, 0, 12, 0, 7],
};
const RHYTHMS = [
  [[0, 3], [3, 3], [6, 2], [8, 4], [12, 2], [14, 2]],
  [[0, 2], [2, 2], [4, 4], [10, 2], [12, 4]],
  [[0, 6], [6, 2], [8, 2], [10, 2], [12, 4]],
  [[2, 2], [4, 2], [6, 2], [8, 6], [14, 2]],
];

const M = {
  mode: 'off', targets: MIX.off, fadeEnd: 0, timer: null,
  step: 0, nextTime: 0, prog: PROGS[0], progIdx: 0, arpVar: 0, motif: [], rng: mulberry(0xA7CA),
};

function mulberry(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function buildMusic() {
  const L = {};
  for (const k of LAYERS) {
    const out = G(0, N.musicBus); out.connect(N.musicRev);
    L[k] = { out, in: out };
  }
  // pad: soft lowpass
  L.pad.in = F('lowpass', 1900, 0.5, L.pad.out);
  // arp: lowpass + dotted-8th feedback delay
  const delay = ctx.createDelay(1.0); delay.delayTime.value = STEP * 3;
  const fb = G(0.32); const dlp = F('lowpass', 2600, 0.5);
  delay.connect(dlp); dlp.connect(fb); fb.connect(delay);
  const arpWet = G(0.28, L.arp.out); dlp.connect(arpWet);
  L.arp.in = F('lowpass', 4200, 0.7, L.arp.out); L.arp.in.connect(delay);
  // lead: lowpass, a touch of the arp delay
  L.lead.in = F('lowpass', 3200, 0.6, L.lead.out);
  const leadSend = G(0.25, delay); L.lead.in.connect(leadSend);
  // heavy: distortion -> lowpass
  const hlp = F('lowpass', 1100, 1, G(0.2, L.heavy.out));
  L.heavy.in = shaper(driveCurve, hlp);
  // choir: parallel vowel formants ("ah")
  const csum = G(1.0, L.choir.out);
  const cin = G(1);
  [[750, 5], [1150, 6], [2800, 8]].forEach(([f, q]) => cin.connect(F('bandpass', f, q, csum)));
  L.choir.in = cin;
  const choirRev = G(1.2, N.musicRev); L.choir.out.connect(choirRev);
  // drums: gentle glue saturation
  L.drumsF.in = shaper(softCurve, L.drumsF.out);
  N.musicLayers = L;
}

function chordTones(name, lo, hi, maxN) {
  const [root, iv] = CH[name];
  const pcs = iv.map((x) => (root + x) % 12);
  const out = [];
  for (let m = lo; m <= hi && out.length < maxN; m++) if (pcs.includes(m % 12)) out.push(m);
  return out;
}
function bassRoot(name) { return 36 + (CH[name][0] % 12); }   // C2..B2

function newSection(section) {
  const r = M.rng;
  let idx = 0;
  if (section > 0) { do idx = Math.floor(r() * PROGS.length); while (idx === M.progIdx); }
  M.progIdx = idx; M.prog = PROGS[idx];
  M.arpVar = section === 0 ? 0 : Math.floor(r() * 4);
  M.arpLow = r() < 0.5 ? 57 : 62;
  // lead motif across 2 bars, as chord-tone degrees so it follows the harmony
  const motif = [];
  for (let b = 0; b < 2; b++) {
    const rh = RHYTHMS[Math.floor(r() * RHYTHMS.length)];
    let deg = 2 + Math.floor(r() * 3);
    rh.forEach(([pos, len], i) => {
      deg = clamp(deg + Math.floor(r() * 5) - 2, 0, 6);
      if (b === 1 && i === rh.length - 1) deg = 2;      // resolve onto the chord
      motif.push({ pos: b * 16 + pos, len, deg });
    });
  }
  M.motif = motif;
}

function layerOn(k, now) { return M.targets[k] > 0.001 || now < M.fadeEnd; }

function mv(t, to) { return { t, p: 1, out: to, srcs: null, end: 0 }; }

function kick(to, t, vel) {
  const v = mv(t, to);
  tone(v, { type: 'sine', f: 165, f1: 45, d: 0.34, peak: 0.7 * vel, gd: 0.1 });
  tone(v, { type: 'square', f: 1200, f1: 300, d: 0.012, peak: 0.12 * vel, filt: ['lowpass', 3000, null, 0.7] });
}
function snare(to, t, vel) {
  const v = mv(t, to);
  noise(v, { d: 0.17, peak: 0.34 * vel, filt: ['bandpass', 1900, 1500, 0.7] });
  noise(v, { d: 0.08, peak: 0.18 * vel, filt: ['highpass', 5000, null, 0.7] });
  tone(v, { type: 'triangle', f: 200, f1: 165, d: 0.09, peak: 0.3 * vel });
}
function hat(to, t, vel, open) {
  noise(mv(t, to), { d: open ? 0.22 : 0.035, peak: (open ? 0.12 : 0.13) * vel, filt: ['highpass', 7600, null, 0.8] });
}
function crash(to, t) { noise(mv(t, to), { d: 1.5, peak: 0.13, filt: ['highpass', 4800, 3500, 0.6] }); }

function scheduleStep(s, t) {
  const L = N.musicLayers;
  const now = ctx.currentTime;
  const bar = s >> 4, st = s & 15, section = bar >> 3, bis = bar & 7;
  if (st === 0 && bis === 0) newSection(section);
  const name = M.prog[bis];
  const mode = M.mode === 'off' ? 'roam' : M.mode;
  const r = M.rng;
  const barLen = STEP * 16;

  // pad: one chord per bar
  if (st === 0 && layerOn('pad', now)) {
    const tones = chordTones(name, 57, 74, CH[name][1].length >= 4 ? 4 : 3);
    tones.forEach((m) => {
      [-8, 8].forEach((det) => tone(mv(t, L.pad.in), { type: 'sawtooth', f: mtof(m), det, a: 0.35, hold: barLen - 0.3, d: 0.5, peak: 0.045 }));
    });
  }
  // choir (boss)
  if (st === 0 && layerOn('choir', now)) {
    chordTones(name, 50, 66, 3).forEach((m) => {
      [-11, 11].forEach((det) => tone(mv(t, L.choir.in), { type: 'sawtooth', f: mtof(m), det, a: 0.25, hold: barLen - 0.2, d: 0.45, peak: 0.07 }));
    });
  }
  // arpeggio
  if (layerOn('arp', now) && (mode !== 'title' || st % 2 === 0)) {
    const T = chordTones(name, M.arpLow || 62, 88, 7), n = T.length;
    const i = mode === 'title' ? st >> 1 : st;
    let m;
    switch (M.arpVar) {
      case 1: { const seq = T.concat(T.slice(1, n - 1).reverse()); m = seq[i % seq.length]; break; }
      case 2: { const pat = [0, 2, 1, 3, 2, 4, 3, 5]; m = T[pat[i % 8] % n]; break; }
      case 3: m = i % 2 === 0 ? T[0] : T[1 + ((i >> 1) % (n - 1))]; break;
      default: m = T[i % n];
    }
    const accent = st % 4 === 0 ? 1 : 0.75;
    tone(mv(t, L.arp.in), {
      type: mode === 'title' ? 'triangle' : 'square', f: mtof(m), a: 0.004,
      d: mode === 'title' ? 0.35 : 0.13, peak: (mode === 'title' ? 0.11 : 0.06) * accent,
    });
  }
  // bass
  if (layerOn('bass', now)) {
    const key = mode === 'boss' ? 'boss' : mode === 'combat' ? (section % 2 ? 'combatB' : 'combat') : (section % 2 ? 'roamB' : 'roam');
    const iv = BASS_PAT[key][st];
    if (iv != null) {
      const f = mtof(bassRoot(name) + iv);
      const v = mv(t, L.bass.in);
      const len = mode === 'roam' || mode === 'title' ? STEP * 1.7 : STEP * 0.85;
      tone(v, { type: 'sawtooth', f, a: 0.003, hold: len * 0.5, d: len * 0.6, peak: 0.2, fp: 1, filt: ['lowpass', 2400, 260, 6], gd: 0.11 });
      if (iv === 0) tone(v, { type: 'sine', f: f * 0.5, a: 0.003, hold: len * 0.5, d: len * 0.6, peak: 0.28 });
    }
  }
  // heavy distorted bass (boss)
  if (layerOn('heavy', now) && st % 2 === 0) {
    const f = mtof(bassRoot(name) + (st % 8 === 6 ? 12 : 0));
    [-12, 12].forEach((det) => tone(mv(t, L.heavy.in), { type: 'sawtooth', f, det, a: 0.004, hold: STEP * 1.2, d: 0.08, peak: 0.35 }));
  }
  // lead motif on odd sections
  if (layerOn('lead', now) && mode !== 'title' && section % 2 === 1) {
    const pos = s % 32;
    const ev = M.motif.find((e) => e.pos === pos);
    if (ev) {
      const T = chordTones(name, 69, 93, 7);
      const f = mtof(T[Math.min(ev.deg, T.length - 1)]);
      const v = mv(t, L.lead.in);
      const len = ev.len * STEP;
      tone(v, { type: 'sawtooth', f, a: 0.01, hold: len * 0.7, d: 0.12, peak: 0.07 });
      tone(v, { type: 'square', f, det: 7, a: 0.01, hold: len * 0.7, d: 0.12, peak: 0.04 });
    }
  }
  // light drums: kick on 1 & 3, 8th hats
  if (layerOn('drumsL', now)) {
    const to = L.drumsL.in;
    if (st === 0 || st === 8) kick(to, t, 1);
    if (st === 10 && bis % 2 === 1) kick(to, t, 0.7);
    if (st % 2 === 0) hat(to, t, st % 4 === 2 ? 1 : 0.6, false);
  }
  // full drums: four-on-floor, snare on 2 & 4, 16th hats, open hat, fills, crash
  if (layerOn('drumsF', now)) {
    const to = L.drumsF.in;
    if (st === 4 || st === 12) { kick(to, t, 1); if (!(bis === 7 && st === 12)) snare(to, t, 1); }
    if (st % 2 === 1) hat(to, t, 0.45 + r() * 0.2, false);
    if (st === 14 && bis !== 7) hat(to, t, 1, true);
    if (bis === 7 && st >= 8) snare(to, t, 0.35 + (st - 8) * 0.09);
    if (bis === 0 && st === 0) crash(to, t);
    if (mode === 'boss' && (st === 3 || st === 11) && r() < 0.5) kick(to, t, 0.6);
  }
}

function tick() {
  if (!ctx || ctx.state !== 'running') return;
  const now = ctx.currentTime;
  if (T && !T.on && now - T.offAt > 3) tetherStop();
  if (M.mode === 'off' && now >= M.fadeEnd) return;
  if (M.nextTime < now - 0.2) M.nextTime = now + 0.05;      // tab was throttled; skip ahead
  let guard = 0;
  while (M.nextTime < now + LOOKAHEAD && guard++ < 64) {
    try { scheduleStep(M.step, M.nextTime); } catch (e) { /* never break the loop */ }
    M.nextTime += STEP;
    M.step++;
  }
}

function setMusic(mode) {
  if (!MIX[mode]) mode = 'off';
  const now = ctx.currentTime;
  const wasSilent = M.mode === 'off' && now >= M.fadeEnd;
  M.mode = mode; M.targets = MIX[mode]; M.fadeEnd = now + FADE + 0.1;
  for (const k of LAYERS) {
    const g = N.musicLayers[k].out.gain;
    g.cancelScheduledValues(now);
    g.setValueAtTime(num(g.value, 0), now);
    g.linearRampToValueAtTime(M.targets[k], now + FADE);
  }
  if (mode !== 'off' && wasSilent) { M.step = 0; M.nextTime = now + 0.05; }
  if (mode !== 'off' && !M.timer) M.timer = setInterval(tick, TICK_MS);
}

// ---------------------------------------------------------------- public API

function unlock() {
  try {
    const b = ctx.createBuffer(1, 1, ctx.sampleRate);
    const s = ctx.createBufferSource(); s.buffer = b; s.connect(ctx.destination); s.start(0);
  } catch (e) { /* ignore */ }
}

function onVisibility() {
  if (!ctx) return;
  try {
    const p = document.hidden ? ctx.suspend() : (!userSuspended ? ctx.resume() : null);
    if (p && p.catch) p.catch(() => {});
  } catch (e) { /* ignore */ }
}

export const SFX = {
  init() {
    if (ctx) {
      if (ctx.state === 'suspended' && !userSuspended) { try { const p = ctx.resume(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* */ } }
      return ok;
    }
    try {
      const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
      if (!AC) return false;
      try { ctx = new AC({ latencyHint: 'interactive' }); } catch (e) { ctx = new AC(); }
      build();
      ok = true;
      unlock();
      if (ctx.state === 'suspended') { try { const p = ctx.resume(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* */ } }
      if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('visibilitychange', onVisibility);
      if (!M.timer) M.timer = setInterval(tick, TICK_MS);
      return true;
    } catch (e) {
      ok = false; ctx = null; N = null;
      return false;
    }
  },

  play(name, opts = {}) {
    if (!ok) return;
    const def = BANK[name];
    if (!def) return;
    try {
      const now = ctx.currentTime;
      const gap = MIN_GAP[name] || 0.012;
      if (lastPlay[name] != null && now - lastPlay[name] < gap) return;
      lastPlay[name] = now;
      const o = opts || {};
      const v = voice(name, o, def[0]);
      def[1](v);
    } catch (e) { /* fire-and-forget: never throw into the game loop */ }
  },

  wind(speed01, air01) {
    if (!ok) return;
    try {
      const s = clamp(num(speed01, 0), 0, 1), a = clamp(num(air01, 0), 0, 1);
      if (!W) { if (s < 0.01) return; windBuild(); }
      const t = ctx.currentTime;
      const dt = t - W.lastT;
      if (dt < 0.03 && Math.abs(s - W.last) < 0.02) return;   // throttle automation events
      const dv = (s - W.last) / Math.max(0.016, dt);
      W.dvs = W.dvs * 0.8 + clamp(dv, -3, 3) * 0.2;
      W.last = s; W.lastT = t;
      const loud = s * s, tc = 0.12;
      W.rumbleG.gain.setTargetAtTime(loud * (0.3 + 0.25 * a) * 0.55, t, tc);
      W.rumbleF.frequency.setTargetAtTime(110 + 520 * s, t, tc);
      W.hissG.gain.setTargetAtTime(loud * (0.12 + 0.4 * a) * 0.5, t, tc);
      W.hissF.frequency.setTargetAtTime(450 + 3800 * Math.pow(s, 1.3), t, tc);
      W.hissF.Q.setTargetAtTime(0.5 + 0.9 * s, t, tc);
      W.gustD.gain.setTargetAtTime(loud * 0.06, t, 0.3);
      const w = Math.max(0, (s - 0.55) / 0.45);
      const dop = 1 + clamp(W.dvs * 0.5, -0.15, 0.25);       // pitch leans up while accelerating
      const wf = (700 + 1000 * s) * dop;
      W.whG.gain.setTargetAtTime(w * w * 0.05 * (0.4 + 0.6 * a), t, 0.2);
      W.wh.frequency.setTargetAtTime(wf, t, 0.15);
      W.whF.frequency.setTargetAtTime(wf, t, 0.15);
    } catch (e) { /* */ }
  },

  tether(on, tension01) {
    if (!ok) return;
    try {
      const t = ctx.currentTime;
      const k = clamp(num(tension01, 0), 0, 1);
      if (!T) { if (!on) return; tetherBuild(); }
      if (on) {
        T.on = true;
        const f = 70 + 95 * k;
        T.o1.frequency.setTargetAtTime(f, t, 0.06);
        T.o2.frequency.setTargetAtTime(f * 2.008, t, 0.06);
        T.lp.frequency.setTargetAtTime(600 + 2600 * k, t, 0.06);
        T.out.gain.setTargetAtTime(0.05 + 0.03 * k, t, 0.04);
        T.crG.gain.setTargetAtTime(0.008 + 0.025 * k, t, 0.05);
      } else if (T.on) {
        T.on = false; T.offAt = t;
        T.out.gain.setTargetAtTime(0, t, 0.08);
        T.crG.gain.setTargetAtTime(0, t, 0.05);
      }
    } catch (e) { /* */ }
  },

  music(mode) {
    if (!ok) return;
    try { setMusic(mode); } catch (e) { /* */ }
  },

  setVolume(master, musicVol, sfxVol) {
    vol.master = clamp(num(master, vol.master), 0, 1);
    vol.music = clamp(num(musicVol, vol.music), 0, 1);
    vol.sfx = clamp(num(sfxVol, vol.sfx), 0, 1);
    if (!ok) return;
    try {
      const t = ctx.currentTime;
      N.master.gain.setTargetAtTime(vol.master, t, 0.05);
      N.musicBus.gain.setTargetAtTime(vol.music, t, 0.05);
      N.musicRev.gain.setTargetAtTime(vol.music * 0.2, t, 0.05);
      N.sfxBus.gain.setTargetAtTime(vol.sfx, t, 0.05);
      N.sfxRev.gain.setTargetAtTime(vol.sfx, t, 0.05);
    } catch (e) { /* */ }
  },

  suspend() {
    userSuspended = true;
    if (!ctx) return;
    try { const p = ctx.suspend(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* */ }
  },

  resume() {
    userSuspended = false;
    if (!ctx) return;
    try { const p = ctx.resume(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* */ }
  },
};

// test/debug hook (non-enumerable, not part of the game API)
Object.defineProperty(SFX, '_debug', {
  enumerable: false,
  value: {
    activeVoices: () => voices.length,
    sounds: () => Object.keys(BANK),
    music: () => ({ mode: M.mode, step: M.step, prog: M.progIdx, running: !!M.timer }),
    tick,
  },
});

export default SFX;
