// 애니메이터 리그에서 시간표(타격 구간·캔슬·루트모션 곡선)를 뽑아 논리에서 그대로 사용.
// 엔진 논리와 화면 리그가 같은 숫자를 쓰므로 시뮬레이션 = 실제 게임.
import * as HR from '../hero_rig.js';
import * as ER from '../enemy_rigs.js';
// 애니메이터 파일이 바뀌어도 죽지 않게: 내부 표가 없으면 공개 메타 + 직선 루트모션으로 대체
const EASE = HR.EASE || { io: t => t, l: t => t };
const sampleKeys = ER.sampleKeys;
let HC = HR._internal && HR._internal.CLIPS;
if (!HC) { const h = HR.createHero({ rootMotion: false }); HC = {}; for (const [n, m] of Object.entries(h.clips)) if (m.dur) HC[n] = { ...m, rm: m.move ? [[0, 0, 'l'], [m.hit ? m.hit[1] : m.dur * 0.8, m.move, 'io']] : null }; }
export const HERO_META = {};
for (const [n, d] of Object.entries(HC)) {
  HERO_META[n] = { dur: d.dur, hit: d.hit || null, cancel: d.cancel ?? d.dur, iframes: d.iframes || null, parry: d.parry || null, release: d.release, impact: d.impact, charge: d.charge || null, radial: !!d.radial, end: !!d.end, move: d.move || 0, rm: d.rm || null };
}
function curve(track, t) {
  if (!track || !track.length) return 0;
  if (t <= track[0][0]) return track[0][1];
  for (let i = 1; i < track.length; i++) {
    if (t <= track[i][0]) { const a = track[i - 1], b = track[i]; const u = (t - a[0]) / Math.max(1e-6, b[0] - a[0]); return a[1] + (b[1] - a[1]) * (EASE[b[2] || 'io'] || EASE.io)(u); }
  }
  return track[track.length - 1][1];
}
export function heroRM(name, t) { const m = HERO_META[name]; return m ? curve(m.rm, t) : 0; }

// 적: 동작 메타 + 루트모션 표(1/120초 간격)
export const ENEMY_META = {};
const STEP = 1 / 120;
export const ENEMY_RIG_INFO = {};
for (const type of ['skeleton', 'brute', 'wraith', 'golem']) {
  const e = ER.createEnemy(type); const r = e._rig || {};
  ENEMY_RIG_INFO[type] = { height: e.height, radius: e.radius };
  const out = {};
  const defs = r.defs || Object.fromEntries(Object.entries(e.clips).map(([n, m]) => [n, { dur: m.dur, loop: m.loop }]));
  for (const [n, d] of Object.entries(defs)) {
    const m = { ...e.clips[n] };
    if (d.K && !d.loop && sampleKeys) {
      const N = Math.ceil(d.dur / STEP) + 1; const tab = new Float32Array(N);
      for (let i = 0; i < N; i++) tab[i] = sampleKeys(d.K, Math.min(d.dur, i * STEP)).mv || 0;
      m.mv = tab;
    } else if (!d.loop && m.move) { // 대체: 판정 구간에 걸쳐 직선
      const N = Math.ceil(d.dur / STEP) + 1; const tab = new Float32Array(N); const a = m.windup ? m.windup[1] * 0.6 : 0, b = m.hit ? m.hit[1] : d.dur;
      for (let i = 0; i < N; i++) { const t = i * STEP; tab[i] = m.move * Math.min(1, Math.max(0, (t - a) / Math.max(1e-3, b - a))); }
      m.mv = tab;
    }
    out[n] = m;
  }
  ENEMY_META[type] = out;
}
export function enemyMV(type, clip, t) {
  const m = ENEMY_META[type][clip]; if (!m || !m.mv) return 0;
  const f = Math.max(0, t) / STEP; const i = Math.floor(f); const tab = m.mv;
  if (i >= tab.length - 1) return tab[tab.length - 1];
  return tab[i] + (tab[i + 1] - tab[i]) * (f - i);
}
