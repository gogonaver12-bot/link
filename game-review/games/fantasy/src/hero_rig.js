// 카엘(Kael) — 주인공 리그 + 전 동작 (three r188, 렌더러 불필요, Node OK)
// createHero() → { root, clips, play, setLocomotion, update, state, swordTip, swordBase, onEvent, ... }
// 좌표: 원점 발바닥, 정면 +Z, 캐릭터 오른쪽 = -X. 단위 m.
import * as THREE from 'three';
import { toon, glow, outline, PAL } from './toon.js';

const D = Math.PI / 180;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (e0, e1, x) => { const t = clamp((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t); };
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const Q = () => new THREE.Quaternion();
export const EASE = {
  l: t => t, i: t => t * t, o: t => 1 - (1 - t) * (1 - t),
  io: t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2,
  s: t => t * t * (3 - 2 * t),
  i15: t => Math.pow(t, 1.5), i3: t => t * t * t, o3: t => 1 - Math.pow(1 - t, 3), o5: t => 1 - Math.pow(1 - t, 5),
  ob: t => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
};

// ───────────────────────── 치수 ─────────────────────────
const DIM = {
  hipY: 0.93, spine: 0.11, chest: 0.17, neck: 0.245, head: 0.06,
  clavX: 0.07, clavY: 0.20, clavZ: -0.01, uaX: 0.11, ua: 0.28, fa: 0.25,
  thX: 0.10, thY: -0.04, th: 0.42, sh: 0.39, ankle: 0.08,
};
const FIST = new THREE.Vector3(0, -0.06, 0.005);      // 손 뼈 기준 주먹 중심 (칼자루 축 = 손 +Z)
const BLADE0 = 0.10, BLADE1 = 0.95;                  // 칼날 시작·끝 (주먹 기준 +Z)
const BALL = new THREE.Vector3(0, -0.08, 0.115);     // 발목 기준 앞꿈치(굴림축)
const HEEL = new THREE.Vector3(0, -0.08, -0.065);

const tmpM = new THREE.Matrix4();
function qBasis(x, y, z, out = Q()) { tmpM.makeBasis(x, y, z); return out.setFromRotationMatrix(tmpM); }
const eT = a => Q().setFromEuler(new THREE.Euler(a[0] * D, a[1] * D, a[2] * D, 'YXZ'));            // 몸통: [숙임, 돌림, 기울임]
const eL = (a, mir) => Q().setFromEuler(new THREE.Euler(a[0] * D, (mir ? -1 : 1) * a[1] * D, (mir ? -1 : 1) * a[2] * D, 'XZY')); // 팔: [앞뒤(-앞), 비틀림, 벌림(+바깥)]
function footQ(yaw, pitch, roll = 0) { return Q().setFromEuler(new THREE.Euler(pitch * D, yaw * D, roll * D, 'YXZ')); }

// 2관절 IK (상완/전완 또는 허벅지/정강이). 뼈는 -Y로 뻗음. 반환: 관절 위치·기저
function twoBone(S, W, a, b, pole) {
  const to = W.clone().sub(S); let d = to.length();
  const dir = d > 1e-6 ? to.clone().divideScalar(d) : V(0, -1, 0);
  d = clamp(d, Math.abs(a - b) + 0.02, a + b - 1e-4);
  const cosA = clamp((a * a + d * d - b * b) / (2 * a * d), -1, 1), sinA = Math.sqrt(1 - cosA * cosA);
  let n = pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir)));
  if (n.lengthSq() < 1e-8) n = Math.abs(dir.y) < 0.9 ? V(0, 1, 0).cross(dir) : V(1, 0, 0).cross(dir);
  n.normalize();
  const E = S.clone().addScaledVector(dir, a * cosA).addScaledVector(n, a * sinA);
  const Wr = S.clone().addScaledVector(dir, d);
  return { E, W: Wr, n, dir, reach: to.length() / (a + b) };
}
// 팔: 팔꿈치 반대쪽(-n)으로 전완이 접힘 → 상완 +Z = -n
function armBases(S, E, W, n) {
  const Yu = S.clone().sub(E).normalize();
  let Zu = n.clone().negate(); Zu.addScaledVector(Yu, -Zu.dot(Yu)).normalize();
  const Xu = Yu.clone().cross(Zu);
  const Yf = E.clone().sub(W).normalize();
  const Zf = Xu.clone().cross(Yf).normalize();
  return { qU: qBasis(Xu, Yu, Zu), qF: qBasis(Xu, Yf, Zf), Yf };
}
// 다리: 무릎이 pole(+n) 쪽으로 → 허벅지 +Z = n
function legBases(S, E, W, n) {
  const Yu = S.clone().sub(E).normalize();
  let Zu = n.clone(); Zu.addScaledVector(Yu, -Zu.dot(Yu)).normalize();
  const Xu = Yu.clone().cross(Zu);
  const Yf = E.clone().sub(W).normalize();
  const Zf = Xu.clone().cross(Yf).normalize();
  return { qU: qBasis(Xu, Yu, Zu), qF: qBasis(Xu, Yf, Zf) };
}
// 손 방향: 칼날(+Z)=dir, 손 +Y는 전완 축에 최대한 가깝게(자연스러운 손목), roll로 미세 조정
function handBasis(dir, Yf, roll = 0, Zf = null) {
  const Zh = dir.clone().normalize();
  const Yr = Zf ? Yf.clone().addScaledVector(Zf, 0.4).normalize() : Yf; // 칼이 전완과 일직선일 때 손 +Y → 전완 +Z(척측 굽힘), 뒤집힘 방지
  let Yh = Yr.clone().addScaledVector(Zh, -Yr.dot(Zh));
  if (Yh.lengthSq() < 1e-6) Yh = V(0, 1, 0).addScaledVector(Zh, -Zh.y);
  Yh.normalize();
  if (roll) Yh.applyAxisAngle(Zh, roll * D);
  const Xh = Yh.clone().cross(Zh);
  return qBasis(Xh, Yh, Zh);
}

// 가슴 공간에서 팔 IK를 미리 풀어 FK 쿼터니언으로 (키 사이 slerp → 호를 그림)
function solveArmChest(side, sw, clavQ) {
  const sx = side === 'R' ? -1 : 1;
  const clav = V(sx * DIM.clavX, DIM.clavY, DIM.clavZ);
  const S = clav.clone().add(V(sx * DIM.uaX, 0, 0).applyQuaternion(clavQ));
  const W = V(...sw.p);
  const pole = sw.pole ? V(...sw.pole) : V(sx * 0.55, -0.45, -0.7);
  const r = twoBone(S, W, DIM.ua, DIM.fa, pole.normalize());
  const { qU, qF, Yf } = armBases(S, r.E, r.W, r.n);
  // 손: 칼날(+Z)=목표 방향, 손 +Y는 전완 축에 가깝게(회내/회외는 자유, 손목 꺾임은 전완 평면 안에서)
  let qH;
  if (sw.hq) { // 보간된 손 방향 힌트: 칼 방향만 최소 회전으로 맞춤 (연속)
    const z = V(0, 0, 1).applyQuaternion(sw.hq); qH = Q().setFromUnitVectors(z, V(...sw.d).normalize()).multiply(sw.hq);
  } else qH = sw.d ? handBasis(V(...sw.d), Yf, sw.roll || 0, V(0, 0, 1).applyQuaternion(qF)) : qF.clone();
  const inv = clavQ.clone().invert();
  const u = inv.multiply(qU);
  const f = qU.clone().invert().multiply(qF);
  const h = qF.clone().invert().multiply(qH);
  // 손목 꺾임(디버그): 칼날과 전완 수직면 사이 각
  const wristBend = sw.d ? Math.acos(clamp(V(...sw.d).normalize().dot(Yf.clone().negate()), -1, 1)) / D : 90; // 전완이 가리키는 방향과 칼의 각(자연 40~140)
  return { u, f, h, reach: r.reach, wristBend, E: r.E, W: r.W, qH };
}

// ───────────────────────── 기본 자세 ─────────────────────────
const LIMB = ['sL', 'uL', 'fL', 'hL', 'sR', 'uR', 'fR', 'hR'];
const TORSO = ['hr', 'sp', 'ch', 'nk', 'hd'];
const BASE = {
  hp: [0, 0.885, 0], hr: [3, -12, 0], sp: [4, 5, 0], ch: [5, 6, 0], nk: [-3, 0, 0], hd: [-5, 1, 0],
  sL: [0, 0, 0], uL: [-12, -8, 13], fL: [-34, 0, 0], hL: [0, 0, -8],
  sR: [0, 0, 0], uR: null, fR: null, hR: null, swR: { p: [-0.25, -0.2, 0.21], d: [-0.18, -0.55, 0.8] },
  grip: 0, glow: 1, sq: 1,
};
const STANCE = { L: { x: 0.12, z: 0.07, yaw: 8 }, R: { x: -0.13, z: -0.09, yaw: -22 } };

// ───────────────────────── 동작 정의 ─────────────────────────
// 키: {t, e(이 키로 들어오는 이징), hp[x,y,z](클립 공간), hr/sp/ch/nk/hd[숙임,돌림,기울임], 팔 오일러 or swR{p,d,pole,roll}(가슴 공간 손목 목표·칼 방향), grip, glow, sq}
// 발: 구간 목록 {t:[t0,t1], p:[x,z]|'cur', yaw, h(이 구간으로 오는 스윙 높이), lift:[t,deg](뒤꿈치 듦)} | {t, rel:[x,y,z](골반 기준 공중)} | {t, raw:[x,y,z], q:[pitch,yaw,roll]}
// move: [[t, m, ease]] 루트모션(앞 m), spin: [[t, deg, ease]] 몸 전체 회전
const S = STANCE;
const CLIPS = {
  idle: {
    dur: 2.4, loop: true,
    keys: [
      { t: 0 },
      { t: 1.15, e: 'io', hp: [0, 0.876, 0], ch: [2, 6, 0], sp: [3, 5, 0], hd: [-3, 2, 0], uL: [-10, -8, 15], fL: [-38, 0, 0], sL: [0, 0, 3], sR: [0, 0, 3], swR: { p: [-0.255, -0.19, 0.215], d: [-0.17, -0.52, 0.82] } },
      { t: 2.4, e: 'io' },
    ],
  },
  attack1: { // 오른쪽→왼쪽 빠른 수평 베기
    dur: 0.38, hit: [0.105, 0.20], cancel: 0.24, move: 0.32,
    keys: [
      { t: 0 },
      { t: 0.075, e: 'o', hp: [0, 0.85, -0.03], hr: [6, -32, 0], sp: [6, -14, 0], ch: [8, -26, -6], nk: [-3, 20, 0], hd: [-6, 40, 0],
        uL: [-40, -10, 10], fL: [-60, 0, 0], swR: { p: [-0.38, 0.12, -0.12], d: [-0.7, 0.14, -0.7], pole: [-0.3, -0.5, -0.8] }, sq: 0.97 },
      { t: 0.105, e: 'i', hp: [0, 0.83, 0.05], hr: [6, -22, 0], sp: [6, -8, 0], ch: [7, -12, -3], hd: [-6, 28, 0],
        swR: { p: [-0.42, 0.02, 0.2], d: [-0.9, -0.05, 0.42], pole: [-0.4, -0.6, -0.6] } },
      { t: 0.15, e: 'l', hp: [0, 0.81, 0.17], hr: [7, -2, 0], sp: [6, 6, 0], ch: [7, 12, 3], hd: [-6, -8, 0], nk: [-3, -4, 0],
        uL: [-10, -10, 35], fL: [-50, 0, 0], swR: { p: [-0.05, -0.04, 0.52], d: [0.15, -0.1, 1], pole: [-0.5, -0.7, -0.3] }, sq: 1.02 },
      { t: 0.20, e: 'o', hp: [0, 0.80, 0.27], hr: [7, 16, 0], sp: [6, 12, 0], ch: [7, 24, 5], hd: [-6, -30, 0], nk: [-3, -10, 0],
        uL: [10, -10, 40], fL: [-40, 0, 0], swR: { p: [0.3, -0.06, 0.38], d: [0.88, -0.12, 0.45], pole: [-0.3, -0.8, -0.4] } },
      { t: 0.27, e: 'o', hp: [0, 0.81, 0.31], hr: [6, 20, 0], sp: [6, 14, 0], ch: [7, 28, 5], hd: [-6, -36, 0],
        swR: { p: [0.34, -0.14, 0.18], d: [0.95, -0.25, -0.15], pole: [-0.3, -0.85, -0.3] }, sq: 0.99 },
      { t: 0.38, e: 'io', hp: [0, 0.84, 0.32], hr: [5, 14, 0], sp: [5, 10, 0], ch: [6, 18, 2], hd: [-6, -24, 0], nk: [-3, -6, 0],
        uL: [-14, -8, 22], fL: [-40, 0, 0], swR: { p: [0.22, -0.22, 0.24], d: [0.75, -0.45, 0.48], pole: [-0.3, -0.85, -0.4] }, sq: 1 },
    ],
    feet: {
      L: [{ t: [0, 0.05], p: 'cur' }, { t: [0.15, 0.38], p: [0.12, 0.42], yaw: 10, h: 0.07 }],
      R: [{ t: [0, 0.24], p: 'cur', lift: [0.12, 18] }, { t: [0.33, 0.38], p: [-0.14, 0.18], yaw: -20, h: 0.05 }],
    },
    rm: [[0.03, 0, 'l'], [0.2, 0.3, 'io'], [0.36, 0.32, 'o']],
  },
  attack2: { // 왼쪽→오른쪽 역베기 (살짝 올려 벰)
    dur: 0.40, hit: [0.12, 0.215], cancel: 0.26, move: 0.34,
    keys: [
      { t: 0 },
      { t: 0.085, e: 'o', hp: [0, 0.84, 0.0], hr: [6, 28, 0], sp: [6, 16, 0], ch: [8, 30, 4], nk: [-3, -18, 0], hd: [-6, -42, 0],
        uL: [-20, -8, 25], fL: [-70, 0, 0], swR: { p: [0.2, 0.08, 0.12], d: [0.65, 0.25, -0.7], pole: [-0.6, -0.5, -0.6] }, sq: 0.97 },
      { t: 0.12, e: 'i', hp: [0, 0.82, 0.08], hr: [6, 18, 0], sp: [6, 10, 0], ch: [7, 16, 2], hd: [-6, -30, 0],
        swR: { p: [0.28, 0.0, 0.3], d: [0.88, -0.02, 0.45], pole: [-0.6, -0.7, -0.4] } },
      { t: 0.165, e: 'l', hp: [0, 0.81, 0.2], hr: [7, -2, 0], sp: [6, -6, 0], ch: [7, -12, -3], hd: [-6, 12, 0], nk: [-3, 4, 0],
        uL: [-2, -8, 40], fL: [-40, 0, 0], swR: { p: [0.0, 0.03, 0.52], d: [-0.1, 0.08, 1], pole: [-0.7, -0.6, -0.3] }, sq: 1.02 },
      { t: 0.215, e: 'o', hp: [0, 0.81, 0.3], hr: [7, -18, 0], sp: [6, -12, 0], ch: [7, -26, -5], hd: [-6, 30, 0], nk: [-3, 8, 0],
        uL: [10, -8, 45], fL: [-34, 0, 0], swR: { p: [-0.36, 0.1, 0.36], d: [-0.88, 0.18, 0.42], pole: [-0.4, -0.8, -0.4] } },
      { t: 0.28, e: 'o', hp: [0, 0.82, 0.33], hr: [6, -22, 0], sp: [6, -14, 0], ch: [7, -30, -5], hd: [-6, 36, 0],
        swR: { p: [-0.44, 0.14, 0.12], d: [-0.92, 0.3, -0.2], pole: [-0.3, -0.85, -0.4] }, sq: 0.99 },
      { t: 0.40, e: 'io', hp: [0, 0.85, 0.34], hr: [5, -16, 0], sp: [5, -6, 0], ch: [6, -12, -2], hd: [-6, 22, 0], nk: [-3, 6, 0],
        uL: [-14, -8, 18], fL: [-42, 0, 0], swR: { p: [-0.34, 0.04, 0.2], d: [-0.6, 0.55, 0.55], pole: [-0.4, -0.8, -0.45] }, sq: 1 },
    ],
    feet: {
      R: [{ t: [0, 0.06], p: 'cur' }, { t: [0.16, 0.40], p: [-0.14, 0.42], yaw: -14, h: 0.07 }],
      L: [{ t: [0, 0.25], p: 'cur', lift: [0.14, 15] }, { t: [0.34, 0.40], p: [0.13, 0.30], yaw: 8, h: 0.05 }],
    },
    rm: [[0.03, 0, 'l'], [0.2, 0.32, 'io'], [0.36, 0.34, 'o']],
  },
  attack3: { // 도약 내려찍기 (두손)
    dur: 0.68, hit: [0.405, 0.48], impact: 0.45, cancel: 0.58, move: 1.15,
    keys: [
      { t: 0 },
      { t: 0.07, e: 'io', hp: [0, 0.8, -0.03], hr: [12, -14, 0], sp: [2, 0, 0], ch: [-2, -6, 0], hd: [-8, 10, 0],
        swR: { p: [-0.3, 0.28, 0.12], d: [-0.25, 0.92, 0.3], pole: [-0.9, -0.3, -0.3] }, grip: 0.6, sq: 0.96 },
      { t: 0.16, e: 'o', hp: [0, 0.70, -0.06], hr: [22, -8, 0], sp: [-2, 4, 0], ch: [-12, 4, 0], nk: [-6, 0, 0], hd: [-14, 0, 0],
        swR: { p: [-0.06, 0.52, -0.04], d: [0.05, 0.35, -0.94], pole: [-0.9, 0.1, -0.3] }, grip: 1, sq: 0.93 },
      { t: 0.30, e: 'o', hp: [0, 1.22, 0.45], hr: [-6, 0, 0], sp: [-6, 0, 0], ch: [-18, 0, 0], nk: [-4, 0, 0], hd: [-4, 0, 0],
        swR: { p: [-0.04, 0.56, -0.08], d: [0.02, -0.45, -0.9], pole: [-0.95, 0.1, -0.2] }, grip: 1, sq: 1.06 },
      { t: 0.385, e: 'i', hp: [0, 1.15, 0.82], hr: [4, 0, 0], sp: [2, 0, 0], ch: [-4, 0, 0], hd: [-8, 0, 0],
        swR: { p: [-0.03, 0.56, 0.14], d: [0.0, 0.95, 0.3], pole: [-0.95, -0.1, -0.2] }, sq: 1.02 },
      { t: 0.45, e: 'i15', hp: [0, 0.60, 1.08], hr: [30, 0, 0], sp: [14, 0, 0], ch: [22, 0, 0], nk: [-10, 0, 0], hd: [-22, 0, 0],
        swR: { p: [-0.04, -0.2, 0.5], d: [0.0, -0.62, 0.78], pole: [-0.9, -0.3, -0.2] }, sq: 0.88 },
      { t: 0.51, e: 'o', hp: [0, 0.62, 1.12], hr: [28, 0, 0], sp: [13, 0, 0], ch: [20, 0, 0], hd: [-20, 0, 0], sq: 0.93,
        swR: { p: [-0.04, -0.18, 0.49], d: [0.0, -0.6, 0.8], pole: [-0.9, -0.3, -0.2] } },
      { t: 0.68, e: 'io', hp: [0, 0.86, 1.15], hr: [6, -10, 0], sp: [5, 4, 0], ch: [6, 4, 0], nk: [-3, 0, 0], hd: [-6, 1, 0],
        uL: [-14, -8, 14], fL: [-36, 0, 0], swR: { p: [-0.24, -0.22, 0.22], d: [-0.2, -0.62, 0.76] }, grip: 0, sq: 1 },
    ],
    feet: {
      L: [{ t: [0, 0.185], p: 'cur', lift: [0.12, 25] }, { t: [0.3, 0.37], rel: [0.13, -0.5, 0.2], yaw: 6 }, { t: [0.43, 0.68], p: [0.15, 1.30], yaw: 6, h: 0.1 }],
      R: [{ t: [0, 0.19], p: 'cur', lift: [0.13, 28] }, { t: [0.31, 0.38], rel: [-0.14, -0.56, -0.24], yaw: -15 }, { t: [0.46, 0.68], p: [-0.15, 0.94], yaw: -22, h: 0.1 }],
    },
    rm: [[0.17, 0, 'l'], [0.45, 1.1, 'io'], [0.6, 1.15, 'o']],
  },
  heavy: { // 충전 찌르기 → 돌진 3m
    dur: 1.0, hit: [0.54, 0.7], charge: [0.3, 0.5], cancel: 0.8, move: 3.0,
    keys: [
      { t: 0 },
      { t: 0.3, e: 'o', hp: [0, 0.76, -0.1], hr: [12, -38, 0], sp: [6, -14, 0], ch: [6, -22, 0], nk: [-4, 20, 0], hd: [-8, 48, 0],
        uL: [-75, -10, 10], fL: [-18, 0, 0], hL: [0, 0, 0],
        swR: { p: [-0.3, -0.22, -0.18], d: [0.06, 0.04, 1], pole: [-0.6, -0.3, -0.7] }, glow: 2.6, sq: 0.95 },
      { t: 0.5, e: 'io', hp: [0, 0.74, -0.13], hr: [13, -40, 0], ch: [6, -24, 0], glow: 4.2, sq: 0.94,
        swR: { p: [-0.31, -0.22, -0.21], d: [0.06, 0.05, 1], pole: [-0.6, -0.3, -0.7] } },
      { t: 0.6, e: 'o3', hp: [0, 0.72, 2.6], hr: [16, -8, 0], sp: [5, 2, 0], ch: [8, 10, 0], nk: [-4, 0, 0], hd: [-14, -2, 0],
        uL: [40, -10, 40], fL: [-25, 0, 0], swR: { p: [-0.08, 0.0, 0.52], d: [0.05, -0.02, 1], pole: [-0.8, -0.5, -0.2] }, glow: 3.6, sq: 1.07 },
      { t: 0.7, e: 'o', hp: [0, 0.74, 2.95], hr: [15, -6, 0], ch: [7, 8, 0], sq: 1.0,
        swR: { p: [-0.08, -0.02, 0.5], d: [0.05, -0.05, 1], pole: [-0.8, -0.5, -0.2] } },
      { t: 1.0, e: 'io', hp: [0, 0.875, 3.0], hr: [4, -12, 0], sp: [4, 5, 0], ch: [5, 6, 0], nk: [-3, 0, 0], hd: [-5, 1, 0],
        uL: [-12, -8, 13], fL: [-34, 0, 0], hL: [0, 0, -8], swR: BASE.swR, glow: 1, sq: 1 },
    ],
    feet: {
      L: [{ t: [0, 0.1], p: 'cur' }, { t: [0.22, 0.5], p: [0.14, 0.26], yaw: 12, h: 0.06 }, { t: [0.6, 1.0], p: [0.15, 3.27], yaw: 10, h: 0.16 }],
      R: [{ t: [0, 0.12], p: 'cur' }, { t: [0.26, 0.52], p: [-0.1, -0.34], yaw: -62, h: 0.05, lift: [0.46, 12] }, { t: [0.72, 1.0], p: [-0.13, 2.9], yaw: -24, h: 0.1 }],
    },
    rm: [[0.5, 0, 'l'], [0.6, 2.55, 'o3'], [0.7, 2.92, 'o'], [0.8, 3.0, 'o']],
  },
  skill: { // 룬 회오리: 낮은 도약 회전베기 (칼끝 약 1.5바퀴)
    dur: 0.8, hit: [0.16, 0.63], radial: true, cancel: 0.68, move: 0.2,
    keys: [
      { t: 0 },
      { t: 0.15, e: 'o', hp: [0, 0.74, 0], hr: [10, -20, 0], sp: [4, -10, 0], ch: [4, -30, 0], nk: [-3, 15, 0], hd: [-6, 30, 0],
        uL: [-20, -10, 60], fL: [-30, 0, 0], swR: { p: [-0.44, 0.0, -0.06], d: [-0.72, 0.06, -0.69], pole: [-0.2, -0.6, -0.8] }, glow: 3.5, sq: 0.94 },
      { t: 0.24, e: 'o', hp: [0, 0.9, 0.08], hr: [14, 0, 6], sp: [8, 4, 0], ch: [6, 14, -8], nk: [-3, 0, 0], hd: [-18, -6, 0],
        uL: [10, -10, 50], fL: [-75, 0, 0], swR: { p: [-0.5, -0.12, 0.12], d: [-0.84, -0.1, 0.54], pole: [-0.1, -0.7, -0.7] }, glow: 5, sq: 1.03 },
      { t: 0.52, e: 'l', hp: [0, 0.88, 0.14], ch: [6, 16, -8], glow: 5,
        swR: { p: [-0.5, -0.13, 0.12], d: [-0.84, -0.1, 0.54], pole: [-0.1, -0.7, -0.7] } },
      { t: 0.63, e: 'i', hp: [0, 0.74, 0.2], hr: [12, 14, 0], sp: [6, 10, 0], ch: [6, 20, 0], hd: [-10, -30, 0], glow: 4, sq: 0.92,
        swR: { p: [0.26, -0.14, 0.3], d: [0.9, -0.22, 0.38], pole: [-0.3, -0.8, -0.5] } },
      { t: 0.8, e: 'io', hp: [0, 0.88, 0.2], hr: [3, -12, 0], sp: [4, 5, 0], ch: [5, 6, 0], nk: [-3, 0, 0], hd: [-5, 1, 0],
        uL: [-12, -8, 13], fL: [-34, 0, 0], swR: BASE.swR, glow: 1, sq: 1 },
    ],
    feet: {
      L: [{ t: [0, 0.14], p: 'cur' }, { t: [0.24, 0.54], rel: [0.17, -0.58, 0.16], yaw: 8 }, { t: [0.62, 0.8], p: [0.13, 0.28], yaw: 8 }],
      R: [{ t: [0, 0.17], p: 'cur' }, { t: [0.26, 0.56], rel: [-0.16, -0.5, -0.24], yaw: -18 }, { t: [0.64, 0.8], p: [-0.13, 0.1], yaw: -22 }],
    },
    spin: [[0, 0, 'l'], [0.15, -60, 'o'], [0.62, 360, 's'], [0.8, 360, 'l']],
    rm: [[0.15, 0, 'l'], [0.62, 0.2, 'io']],
  },
  cast: { // 왼손 룬탄
    dur: 0.5, release: 0.2, cancel: 0.32, move: 0.12,
    keys: [
      { t: 0 },
      { t: 0.13, e: 'o', hp: [0, 0.85, -0.02], hr: [4, 14, 0], sp: [4, 10, 0], ch: [3, 26, 0], nk: [-3, -16, 0], hd: [-5, -30, 0],
        sL: [0, 0, -4], uL: [30, -20, 30], fL: [-115, 0, 0], hL: [-40, 0, -10],
        swR: { p: [-0.36, -0.24, -0.02], d: [-0.85, -0.38, -0.38] }, glow: 1.6, sq: 0.97 },
      { t: 0.2, e: 'o5', hp: [0, 0.81, 0.12], hr: [10, -14, 0], sp: [6, -8, 0], ch: [8, -22, 0], nk: [-3, 14, 0], hd: [-6, 26, 0],
        sL: [-10, 0, 0], uL: [-88, -20, -8], fL: [-6, 0, 0], hL: [-75, 0, 0],
        swR: { p: [-0.36, -0.26, -0.08], d: [-0.6, -0.4, -0.7] }, glow: 2.2, sq: 1.03 },
      { t: 0.3, e: 'o', hp: [0, 0.84, 0.12], hr: [6, -12, 0], ch: [6, -18, 0], uL: [-82, -20, -6], fL: [-10, 0, 0], sq: 1 },
      { t: 0.5, e: 'io', hp: [0, 0.88, 0.12], hr: [3, -12, 0], sp: [4, 5, 0], ch: [5, 6, 0], nk: [-3, 0, 0], hd: [-5, 1, 0],
        sL: [0, 0, 0], uL: [-12, -8, 13], fL: [-34, 0, 0], hL: [0, 0, -8], swR: BASE.swR, glow: 1 },
    ],
    feet: {
      L: [{ t: [0, 0.09], p: 'cur' }, { t: [0.19, 0.5], p: [0.13, 0.3], yaw: 6, h: 0.05 }],
      R: [{ t: [0, 0.5], p: 'cur' }],
    },
    rm: [[0.08, 0, 'l'], [0.22, 0.12, 'o']],
  },
  parry: { // 빠른 칼 들어 막기
    dur: 0.35, parry: [0.03, 0.19], cancel: 0.2, move: -0.06,
    keys: [
      { t: 0 },
      { t: 0.055, e: 'o5', hp: [0, 0.83, -0.05], hr: [-2, -18, 0], sp: [-2, -4, 0], ch: [-6, -10, 0], nk: [-3, 10, 0], hd: [-4, 20, 0],
        uL: [-55, -15, 5], fL: [-70, 0, 0], hL: [0, 0, 0],
        swR: { p: [-0.2, 0.17, 0.33], d: [0.84, 0.48, 0.24], pole: [-0.8, -0.5, -0.3] }, grip: 0.9, sq: 0.95 },
      { t: 0.09, e: 'o', hp: [0, 0.82, -0.07], hr: [-4, -14, 0], ch: [-8, -6, 0], sq: 0.94,
        swR: { p: [-0.21, 0.19, 0.3], d: [0.86, 0.46, 0.2], pole: [-0.8, -0.5, -0.3] } },
      { t: 0.19, e: 'io', hp: [0, 0.83, -0.06], hr: [-2, -16, 0], ch: [-5, -8, 0], grip: 0.9,
        swR: { p: [-0.2, 0.17, 0.33], d: [0.84, 0.48, 0.24], pole: [-0.8, -0.5, -0.3] }, sq: 0.98 },
      { t: 0.35, e: 'io', hp: [0, 0.875, -0.06], hr: [3, -12, 0], sp: [4, 5, 0], ch: [5, 6, 0], nk: [-3, 0, 0], hd: [-5, 1, 0],
        uL: [-12, -8, 13], fL: [-34, 0, 0], hL: [0, 0, -8], swR: BASE.swR, grip: 0, sq: 1 },
    ],
    feet: {
      L: [{ t: [0, 0.35], p: 'cur' }],
      R: [{ t: [0, 0.01], p: 'cur' }, { t: [0.07, 0.35], p: [-0.14, -0.2], yaw: -26, h: 0.04 }],
    },
    rm: [[0, 0, 'l'], [0.08, -0.06, 'o']],
  },
  dodge: { // 낮은 돌진 대시 4.5m
    dur: 0.45, iframes: [0.05, 0.35], cancel: 0.36, move: 4.5,
    keys: [
      { t: 0 },
      { t: 0.05, e: 'o', hp: [0, 0.78, 0.04], hr: [16, 0, 0], sp: [8, 0, 0], ch: [8, 0, 0], hd: [-14, 0, 0],
        uL: [20, -10, 20], fL: [-50, 0, 0], swR: { p: [-0.3, -0.26, -0.12], d: [-0.2, -0.4, -0.9] }, sq: 0.92 },
      { t: 0.12, e: 'o', hp: [0, 0.70, 1.1], hr: [32, 0, 0], sp: [10, 0, 0], ch: [8, 0, 0], nk: [-10, 0, 0], hd: [-26, 0, 0],
        uL: [55, -10, 22], fL: [-35, 0, 0], swR: { p: [-0.28, -0.3, -0.26], d: [-0.15, -0.28, -0.95] }, sq: 1.06 },
      { t: 0.28, e: 'l', hp: [0, 0.72, 4.0], hr: [30, 0, 0], sp: [10, 0, 0], ch: [8, 0, 0], sq: 1.04 },
      { t: 0.36, e: 'o', hp: [0, 0.79, 4.45], hr: [-6, -6, 0], sp: [-2, 2, 0], ch: [-6, 4, 0], nk: [-3, 0, 0], hd: [-2, 0, 0],
        uL: [-40, -10, 30], fL: [-40, 0, 0], swR: { p: [-0.3, -0.18, 0.12], d: [-0.4, -0.5, 0.75] }, sq: 0.95 },
      { t: 0.45, e: 'io', hp: [0, 0.88, 4.5], hr: [3, -12, 0], sp: [4, 5, 0], ch: [5, 6, 0], hd: [-5, 1, 0],
        uL: [-12, -8, 13], fL: [-34, 0, 0], swR: BASE.swR, sq: 1 },
    ],
    feet: {
      L: [{ t: [0, 0.04], p: 'cur' }, { t: [0.12, 0.26], rel: [0.12, -0.52, 0.42], yaw: 5 }, { t: [0.33, 0.45], p: [0.13, 4.58], yaw: 8 }],
      R: [{ t: [0, 0.06], p: 'cur' }, { t: [0.13, 0.25], rel: [-0.12, -0.6, -0.5], yaw: -10 }, { t: [0.29, 0.45], p: [-0.13, 4.38], yaw: -22 }],
    },
    rm: [[0.03, 0, 'l'], [0.1, 0.5, 'i'], [0.28, 4.0, 'l'], [0.42, 4.5, 'o']],
  },
  hit: { // 피격 움찔
    dur: 0.3, cancel: 0.22, move: -0.2,
    keys: [
      { t: 0 },
      { t: 0.06, e: 'o5', hp: [0, 0.85, -0.1], hr: [-12, 12, 6], sp: [-8, 4, 0], ch: [-16, 10, -6], nk: [-6, 0, 0], hd: [-22, -12, 10],
        uL: [-30, -10, 45], fL: [-50, 0, 0], swR: { p: [-0.42, -0.12, 0.06], d: [-0.6, -0.2, 0.76] }, sq: 0.96 },
      { t: 0.3, e: 'io', hp: [0, 0.875, -0.2], hr: [3, -12, 0], sp: [4, 5, 0], ch: [5, 6, 0], nk: [-3, 0, 0], hd: [-5, 1, 0],
        uL: [-12, -8, 13], fL: [-34, 0, 0], swR: BASE.swR, sq: 1 },
    ],
    feet: {
      L: [{ t: [0, 0.12], p: 'cur' }, { t: [0.22, 0.3], p: [0.12, -0.12], yaw: 8, h: 0.04 }],
      R: [{ t: [0, 0.03], p: 'cur' }, { t: [0.13, 0.3], p: [-0.14, -0.36], yaw: -22, h: 0.05 }],
    },
    rm: [[0, 0, 'l'], [0.16, -0.2, 'o']],
  },
  death: {
    dur: 1.4, end: true, move: -0.25,
    keys: [
      { t: 0 },
      { t: 0.08, e: 'o5', hp: [0, 0.85, -0.12], hr: [-14, 14, 6], sp: [-10, 4, 0], ch: [-18, 10, -6], nk: [-6, 0, 0], hd: [-26, -12, 10],
        uL: [-30, -10, 50], fL: [-50, 0, 0], swR: { p: [-0.44, -0.1, 0.04], d: [-0.6, -0.2, 0.76] }, sq: 0.95 },
      { t: 0.34, e: 'io', hp: [0, 0.82, -0.26], hr: [6, 6, -4], sp: [8, 2, 0], ch: [10, 2, 4], nk: [6, 0, 0], hd: [18, -6, -6],
        uL: [5, -10, 18], fL: [-20, 0, 0], swR: { p: [-0.3, -0.36, 0.1], d: [-0.3, -0.72, 0.62] }, sq: 1 },
      { t: 0.62, e: 'i', hp: [0, 0.55, -0.22], hr: [8, 4, -6], sp: [12, 0, 0], ch: [14, 0, 6], nk: [10, 0, 0], hd: [24, -10, -8],
        uL: [8, -10, 15], fL: [-15, 0, 0], swR: { p: [-0.3, -0.3, 0.28], d: [-0.2, -0.55, 0.81] } },
      { t: 0.76, e: 'o', hp: [0, 0.56, -0.22], hr: [10, 4, -8], sp: [14, 0, 0], ch: [16, 0, 8], hd: [30, -10, -10] },
      { t: 1.1, e: 'i3', hp: [0, 0.2, 0.02], hr: [84, 6, 8], sp: [4, 0, 0], ch: [2, 0, 4], nk: [-10, 0, 0], hd: [-25, 50, 0],
        uL: [-150, -10, 30], fL: [-20, 0, 0], hL: [0, 0, 0], swR: { p: [-0.36, -0.08, 0.36], d: [-0.55, 0.02, 0.83], pole: [-0.6, 0.6, 0] } },
      { t: 1.2, e: 'o', hp: [0, 0.235, 0.05], hr: [80, 6, 8], ch: [4, 0, 4], hd: [-30, 50, 0] },
      { t: 1.4, e: 'io', hp: [0, 0.2, 0.06], hr: [84, 6, 8], ch: [2, 0, 4], hd: [-25, 50, 0] },
    ],
    feet: {
      L: [{ t: [0, 0.3], p: 'cur' }, { t: [0.62, 0.78], raw: [0.13, 0.085, -0.62], q: [158, 4, 0] }, { t: [1.1, 1.4], raw: [0.16, 0.09, -0.86], q: [165, 6, 0] }],
      R: [{ t: [0, 0.06], p: 'cur' }, { t: [0.18, 0.34], p: [-0.14, -0.34], yaw: -22, h: 0.05 }, { t: [0.62, 0.78], raw: [-0.13, 0.085, -0.66], q: [158, -4, 0] }, { t: [1.1, 1.4], raw: [-0.12, 0.09, -0.88], q: [165, -4, 0] }],
    },
    rm: [[0, 0, 'l'], [0.3, -0.25, 'o']],
  },
  victory: {
    dur: 1.6, cancel: 1.0, move: 0,
    keys: [
      { t: 0 },
      { t: 0.28, e: 'io', hp: [0, 0.86, 0], hr: [6, 0, 0], sp: [8, 0, 0], ch: [8, 0, 0], nk: [6, 0, 0], hd: [16, 0, 0],
        uL: [-5, -10, 10], fL: [-30, 0, 0], swR: { p: [-0.24, -0.36, 0.1], d: [-0.25, -0.72, 0.65] }, glow: 1.4, sq: 0.97 },
      { t: 0.52, e: 'o3', hp: [0, 0.905, 0], hr: [-4, 0, 0], sp: [-6, 4, 0], ch: [-10, 6, 0], nk: [-6, 0, 0], hd: [-22, 0, 0],
        uL: [-25, -15, 28], fL: [-120, 0, 0], hL: [0, 0, -10],
        swR: { p: [-0.1, 0.7, 0.12], d: [0.06, 1, 0.12], pole: [-1, -0.1, 0.0] }, glow: 4.5, sq: 1.04 },
      { t: 0.7, e: 'io', hp: [0.02, 0.89, 0], hr: [-4, 4, 5], ch: [-8, 6, -5], hd: [-18, 0, 3], glow: 3.6, sq: 1.0,
        swR: { p: [-0.11, 0.69, 0.12], d: [0.06, 1, 0.14], pole: [-1, -0.1, 0.0] } },
      { t: 1.6, e: 'io', hp: [0.025, 0.885, 0], hr: [-4, 4, 6], ch: [-7, 6, -6], hd: [-16, 0, 4], glow: 3.2,
        swR: { p: [-0.11, 0.685, 0.12], d: [0.06, 1, 0.14], pole: [-1, -0.1, 0.0] } },
    ],
    feet: {
      L: [{ t: [0, 0.1], p: 'cur' }, { t: [0.3, 1.6], p: [0.17, 0.08], yaw: 14, h: 0.05 }],
      R: [{ t: [0, 0.2], p: 'cur' }, { t: [0.42, 1.6], p: [-0.16, -0.06], yaw: -18, h: 0.05 }],
    },
  },
};
// 이동 동작(메타만; 실제는 절차 보행)
const LOCO_META = {
  idle: { dur: 2.4, loop: true, move: 0 },
  walk: { dur: null, loop: true, speed: 2.2 },
  run: { dur: null, loop: true, speed: 6.0 },
};

// 키 채우기 + 오일러/IK → 쿼터니언
function compileClip(name, def) {
  const keys = [];
  let prev = { ...BASE };
  for (const raw of def.keys) {
    const k = { ...prev, ...raw };
    if (('uR' in raw || 'fR' in raw || 'hR' in raw) && !('swR' in raw)) k.swR = null;
    if ('swR' in raw && raw.swR) { k.uR = null; k.fR = null; k.hR = null; }
    if (!k.swR) { k.uR = k.uR || [-10, 0, 10]; k.fR = k.fR || [-30, 0, 0]; k.hR = k.hR || [0, 0, 0]; }
    k.e = raw.e || 'io';
    const q = {};
    q.hips = eT(k.hr); q.spine = eT(k.sp); q.chest = eT(k.ch); q.neck = eT(k.nk); q.head = eT(k.hd);
    q.shoulderL = eL(k.sL, false); q.upperArmL = eL(k.uL, false); q.foreArmL = eL(k.fL, false); q.handL = eL(k.hL, false);
    q.shoulderR = eL(k.sR, true);
    if (k.swR) {
      const s = solveArmChest('R', toChestSpace(k.swR, q.hips, q.spine, q.chest, 0), q.shoulderR);
      k.hqF = q.hips.clone().multiply(q.spine).multiply(q.chest).multiply(s.qH); // 손 방향(루트 축 공간)
      q.upperArmR = s.u; q.foreArmR = s.f; q.handR = s.h; k._ik = { reach: s.reach, wristBend: s.wristBend };
    } else { q.upperArmR = eL(k.uR, true); q.foreArmR = eL(k.fR, true); q.handR = eL(k.hR, true); }
    k.q = q; k.hpV = V(...k.hp);
    keys.push(k);
    prev = k;
  }
  const meta = { dur: def.dur, loop: !!def.loop, hit: def.hit || null, cancel: def.cancel ?? def.dur, move: def.move ?? 0, iframes: def.iframes || null };
  for (const extra of ['impact', 'release', 'parry', 'charge', 'radial', 'end']) if (def[extra] !== undefined) meta[extra] = def[extra];
  return { name, def, keys, meta };
}
function curve(track, t, dflt = 0) {
  if (!track || !track.length) return dflt;
  if (t <= track[0][0]) return track[0][1];
  for (let i = 1; i < track.length; i++) {
    if (t <= track[i][0]) { const a = track[i - 1], b = track[i]; const u = (t - a[0]) / Math.max(1e-6, b[0] - a[0]); return lerp(a[1], b[1], EASE[b[2] || 'io'](u)); }
  }
  return track[track.length - 1][1];
}

// IK 목표 보간: 손목 위치는 어깨 기준 방향 slerp + 거리 lerp(호), 칼 방향 slerp, pole lerp
const SH_R = new THREE.Vector3(-(DIM.clavX + DIM.uaX), DIM.clavY, DIM.clavZ);
function slerpDir(a, b, w) {
  const A = a.clone().normalize(), Bv = b.clone().normalize();
  const d = clamp(A.dot(Bv), -1, 1); const th = Math.acos(d);
  if (th < 1e-4) return A.lerp(Bv, w).normalize();
  if (Math.PI - th < 1e-3) { const ax = Math.abs(A.y) < 0.9 ? V(0, 1, 0) : V(1, 0, 0); return A.applyAxisAngle(ax.cross(A).normalize(), th * w); }
  const s = Math.sin(th);
  return A.multiplyScalar(Math.sin((1 - w) * th) / s).addScaledVector(Bv, Math.sin(w * th) / s);
}
// swR 목표 공간: 원점 = 가슴 뼈 위치, 축 = 루트 축(회전기술이면 spin만큼 돌림) → 가슴 로컬로 변환
function toChestSpace(sw, qh, qs, qc, spin) {
  const qChest = qh.clone().multiply(qs).multiply(qc);
  const inv = qChest.invert();
  const qf = Q().setFromAxisAngle(V(0, 1, 0), spin * D);
  const tf = v => V(...v).applyQuaternion(qf).applyQuaternion(inv).toArray();
  return { p: tf(sw.p), d: tf(sw.d), pole: tf(sw.pole || [-0.55, -0.45, -0.7]), roll: sw.roll || 0 };
}
function lerpSw(a, b, w) {
  const va = V(...a.p).sub(SH_R), vb = V(...b.p).sub(SH_R);
  const dir = slerpDir(va, vb, w); const len = lerp(va.length(), vb.length(), w);
  const p = SH_R.clone().addScaledVector(dir, len);
  const d = slerpDir(V(...a.d), V(...b.d), w);
  const pa = V(...(a.pole || [-0.55, -0.45, -0.7])).normalize(), pb = V(...(b.pole || [-0.55, -0.45, -0.7])).normalize();
  const pole = pa.lerp(pb, w);
  return { p: p.toArray(), d: d.toArray(), pole: pole.toArray(), roll: lerp(a.roll || 0, b.roll || 0, w) };
}

// ───────────────────────── 포즈 컨테이너 ─────────────────────────
const BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'shoulderL', 'upperArmL', 'foreArmL', 'handL', 'shoulderR', 'upperArmR', 'foreArmR', 'handR'];
function newPose() {
  const p = { hp: V(0, 0.885, 0), q: {}, feet: { L: { p: V(), q: Q(), toe: 0 }, R: { p: V(), q: Q(), toe: 0 } }, grip: 0, glow: 1, sq: 1, spin: 0, footW: null };
  for (const b of BONES) p.q[b] = Q();
  return p;
}
function copyPose(dst, src) {
  dst.hp.copy(src.hp); for (const b of BONES) dst.q[b].copy(src.q[b]);
  for (const s of ['L', 'R']) { dst.feet[s].p.copy(src.feet[s].p); dst.feet[s].q.copy(src.feet[s].q); dst.feet[s].toe = src.feet[s].toe; }
  dst.grip = src.grip; dst.glow = src.glow; dst.sq = src.sq; dst.spin = src.spin; return dst;
}
function blendPose(out, a, b, w) { // out = a→b
  out.hp.lerpVectors(a.hp, b.hp, w);
  for (const k of BONES) out.q[k].slerpQuaternions(a.q[k], b.q[k], w);
  for (const s of ['L', 'R']) { out.feet[s].p.lerpVectors(a.feet[s].p, b.feet[s].p, w); out.feet[s].q.slerpQuaternions(a.feet[s].q, b.feet[s].q, w); out.feet[s].toe = lerp(a.feet[s].toe, b.feet[s].toe, w); }
  out.grip = lerp(a.grip, b.grip, w); out.glow = lerp(a.glow, b.glow, w); out.sq = lerp(a.sq, b.sq, w);
  return out;
}
// 평평한 발목 기준 위치 + 듦각(+뒤꿈치 듦: 앞꿈치 축, -: 뒤꿈치 축) → 실제 발목·발 회전
function footFromFlat(flat, yaw, pitch, outP, outQ) {
  const qy = Q().setFromAxisAngle(V(0, 1, 0), yaw * D);
  if (Math.abs(pitch) < 1e-4) { outP.copy(flat); outQ.copy(qy); return; }
  const piv = (pitch > 0 ? BALL : HEEL).clone();
  const qp = Q().setFromAxisAngle(V(1, 0, 0), pitch * D);
  const off = piv.clone().negate().applyQuaternion(qp).add(piv); // 발목 = piv + R(-piv)
  outP.copy(flat).add(off.applyQuaternion(qy));
  outQ.copy(qy).multiply(qp);
}

// 발끝 각: 뒤꿈치 든 만큼 발가락을 반대로 (바닥에 평평). raw(무릎꿇기 등)는 0
function toeOf(q, raw) {
  if (raw) return 0;
  const f = V(0, 0, 1).applyQuaternion(q); const pitch = Math.asin(clamp(-f.y, -1, 1)); // +면 발끝이 아래(뒤꿈치 듦)
  return pitch > 0 ? -Math.min(pitch, 60 * D) : 0;
}
// 발 최저점(뒤꿈치·앞꿈치·발끝)이 땅 밑이면 발목을 올림
const TOE_PIV = new THREE.Vector3(0, -0.062, 0.108), TOE_TIP = new THREE.Vector3(0, -0.016, 0.115);
function groundFoot(P, q, toe) {
  const tip = TOE_TIP.clone().applyAxisAngle(V(1, 0, 0), toe).add(TOE_PIV);
  let mn = 9;
  for (const v of [HEEL, BALL, tip, V(0.05, -0.08, 0.02), V(-0.05, -0.08, 0.02)]) mn = Math.min(mn, P.y + v.clone().applyQuaternion(q).y);
  if (mn < 0) P.y -= mn;
  return toe;
}

// ───────────────────────── 모델 (캐릭터 아트 패스) ─────────────────────────
// 지오메트리 도우미: 인덱스 공유 꼭짓점(외곽선 헐이 갈라지지 않게), 삼각형 방향은 바깥 기준 자동 정렬
const _ga = new THREE.Vector3(), _gb = new THREE.Vector3(), _gc = new THREE.Vector3();
function pushTri(P, idx, a, b, c, dir) { // dir: 바깥 방향(Vector3) — 삼각형 법선이 같은 쪽을 보게
  _ga.set(P[b * 3] - P[a * 3], P[b * 3 + 1] - P[a * 3 + 1], P[b * 3 + 2] - P[a * 3 + 2]);
  _gb.set(P[c * 3] - P[a * 3], P[c * 3 + 1] - P[a * 3 + 1], P[c * 3 + 2] - P[a * 3 + 2]);
  _gc.crossVectors(_ga, _gb);
  if (_gc.dot(dir) >= 0) idx.push(a, b, c); else idx.push(a, c, b);
}
function mkGeo(P, idx) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(idx); g.computeVertexNormals(); return g; }
// 로프트: 단면(초타원)을 축 따라 이어 닫힌 입체. secs: [a, r1, r2, o1, o2, p]
//  axis 'y': 단면 XZ (x=o1+r1·c, z=o2+r2·s) / axis 'z': 단면 XY (x=o1+r1·c, y=o2+r2·s)
function loft(secs, seg = 8, opts = {}) {
  const { axis = 'y', deform = null, cap = [true, true] } = opts;
  const P = [], idx = [], C = [];
  const se = (t, p) => Math.sign(t) * Math.pow(Math.abs(t), 2 / p);
  secs.forEach((s, k) => {
    const [a, r1, r2, o1 = 0, o2 = 0, p = 2] = s;
    for (let i = 0; i < seg; i++) {
      const th = i / seg * Math.PI * 2; const c = se(Math.cos(th), p), sn = se(Math.sin(th), p);
      const v = axis === 'y' ? V(o1 + r1 * c, a, o2 + r2 * sn) : V(o1 + r1 * c, o2 + r2 * sn, a);
      if (deform) deform(v, th, k / (secs.length - 1));
      P.push(v.x, v.y, v.z);
    }
    C.push(axis === 'y' ? V(o1, a, o2) : V(o1, o2, a));
  });
  const n = secs.length, dir = V();
  const vtx = i => V(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]);
  for (let k = 0; k < n - 1; k++) for (let i = 0; i < seg; i++) {
    const a = k * seg + i, b = k * seg + (i + 1) % seg, c = (k + 1) * seg + i, d = (k + 1) * seg + (i + 1) % seg;
    dir.copy(vtx(a)).sub(C[k]); pushTri(P, idx, a, b, c, dir);
    dir.copy(vtx(d)).sub(C[k + 1]); pushTri(P, idx, b, d, c, dir);
  }
  const ax = axis === 'y' ? V(0, 1, 0) : V(0, 0, 1);
  const sgn = secs[n - 1][0] > secs[0][0] ? 1 : -1;
  if (cap[0]) { const pc = P.length / 3; P.push(C[0].x, C[0].y, C[0].z); for (let i = 0; i < seg; i++) pushTri(P, idx, pc, i, (i + 1) % seg, ax.clone().multiplyScalar(-sgn)); }
  if (cap[1]) { const pc = P.length / 3; const L = C[n - 1]; P.push(L.x, L.y, L.z); const o = (n - 1) * seg; for (let i = 0; i < seg; i++) pushTri(P, idx, pc, o + i, o + (i + 1) % seg, ax.clone().multiplyScalar(sgn)); }
  const g = mkGeo(P, idx);
  if (!opts.noLo && seg > 6) g.userData.lo = loft(secs, Math.max(6, Math.round(seg * 0.62)), { ...opts, noLo: true }); // 외곽선 헐용 저해상도
  return g;
}
// 두께 있는 판 껍질: fn(u,v,out) 표면, center 기준 바깥 = 겉면. 판금·천 조각용
function shell(nu, nv, fn, thick, center, noLo = false, topEdge = true) {
  const P = [], idx = [], N = [], S = [];
  const e = 1e-3, p0 = V(), pu = V(), pv = V(), pm = V();
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
    const u = i / nu, v = j / nv; fn(u, v, p0);
    fn(Math.min(1, u + e), v, pu); fn(Math.max(0, u - e), v, pm); const du = pu.clone().sub(pm);
    fn(u, Math.min(1, v + e), pv); fn(u, Math.max(0, v - e), pm); const dv = pv.clone().sub(pm);
    const n = du.cross(dv).normalize(); if (n.dot(p0.clone().sub(center)) < 0) n.negate();
    S.push(p0.clone()); N.push(n);
  }
  const W = (nu + 1) * (nv + 1);
  for (let k = 0; k < W; k++) P.push(S[k].x, S[k].y, S[k].z);
  for (let k = 0; k < W; k++) P.push(S[k].x - N[k].x * thick, S[k].y - N[k].y * thick, S[k].z - N[k].z * thick);
  const id = (i, j) => j * (nu + 1) + i;
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
    const a = id(i, j), b = id(i + 1, j), c = id(i, j + 1), d = id(i + 1, j + 1);
    pushTri(P, idx, a, b, c, N[a]); pushTri(P, idx, b, d, c, N[d]);
    pushTri(P, idx, W + a, W + b, W + c, N[a].clone().negate()); pushTri(P, idx, W + b, W + d, W + c, N[d].clone().negate());
  }
  const edge = (a, b, inA) => { const out = S[a].clone().sub(S[inA]); pushTri(P, idx, a, b, W + a, out); pushTri(P, idx, b, W + b, W + a, out); };
  for (let i = 0; i < nu; i++) { if (topEdge) edge(id(i, 0), id(i + 1, 0), id(i, 1)); edge(id(i, nv), id(i + 1, nv), id(i, nv - 1)); }
  for (let j = 0; j < nv; j++) { edge(id(0, j), id(0, j + 1), id(1, j)); edge(id(nu, j), id(nu, j + 1), id(nu - 1, j)); }
  const g = mkGeo(P, idx);
  if (!noLo && (nu > 5 || nv > 1)) g.userData.lo = shell(Math.max(4, Math.round(nu * 0.6)), Math.max(1, Math.round(nv * 0.5)), fn, thick, center, true, topEdge);
  return g;
}
// 타원 원통 띠 껍질(축 Y): 각 th0..th1(0=+X, 90°=+Z), 위 y0 r0 → 아래 y1 r1. rz 비율 kz
function band(th0, th1, y0, y1, r0, r1, thick, { nu = 8, nv = 2, kz = 1, cx = 0, cz = 0, flare = 0, deform = null, top = false } = {}) {
  return shell(nu, nv, (u, v, o) => {
    const th = (th0 + (th1 - th0) * u) * D; const r = r0 + (r1 - r0) * v + flare * v * v;
    o.set(cx + r * Math.cos(th), y0 + (y1 - y0) * v, cz + r * kz * Math.sin(th)); if (deform) deform(o, u, v);
  }, thick, V(cx, (y0 + y1) / 2, cz), false, top);
}
// 한 겹 띠(안쪽이 안 보이는 몸에 붙은 테·장식용): 겉면만
function strip(nu, nv, fn, center) {
  const P = [], idx = [], S = [];
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const o = V(); fn(i / nu, j / nv, o); S.push(o); P.push(o.x, o.y, o.z); }
  const id = (i, j) => j * (nu + 1) + i;
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
    const a = id(i, j), b = id(i + 1, j), c = id(i, j + 1), d = id(i + 1, j + 1);
    pushTri(P, idx, a, b, c, S[a].clone().sub(center)); pushTri(P, idx, b, d, c, S[d].clone().sub(center));
  }
  return mkGeo(P, idx);
}
function bandS(th0, th1, y0, y1, r0, r1, { nu = 8, kz = 1, cx = 0, cz = 0, deform = null } = {}) {
  return strip(nu, 1, (u, v, o) => { const th = (th0 + (th1 - th0) * u) * D; const r = r0 + (r1 - r0) * v; o.set(cx + r * Math.cos(th), y0 + (y1 - y0) * v, cz + r * kz * Math.sin(th)); if (deform) deform(o, u, v); }, V(cx, (y0 + y1) / 2, cz));
}
// 돔 껍질(정점 +Y): 극각 0..pol1, 아래로 갈수록 flare 만큼 벌어짐
function dome(rx, ry, rz, pol1, thick, { nu = 10, nv = 4, flare = 0, az0 = 0, az1 = 360 } = {}) {
  return shell(nu, nv, (u, v, o) => {
    const th = (az0 + (az1 - az0) * u) * D;
    const pol = 0.06 + (pol1 * D - 0.06) * v; const k = 1 + flare * v * v;
    o.set(rx * k * Math.sin(pol) * Math.cos(th), ry * Math.cos(pol) - flare * 0.3 * ry * v * v, rz * k * Math.sin(pol) * Math.sin(th));
  }, thick, V(0, 0, 0));
}
// 2D 다각형 바깥 오프셋(마이터)
function offsetPoly(pts, d) {
  const n = pts.length; let area = 0; for (let i = 0; i < n; i++) { const a = pts[i], b = pts[(i + 1) % n]; area += a[0] * b[1] - b[0] * a[1]; }
  const s = area > 0 ? 1 : -1;
  return pts.map((p, i) => {
    const a = pts[(i - 1 + n) % n], b = pts[(i + 1) % n];
    const n1 = [(p[1] - a[1]), -(p[0] - a[0])], n2 = [(b[1] - p[1]), -(b[0] - p[0])];
    const l1 = Math.hypot(...n1) || 1, l2 = Math.hypot(...n2) || 1;
    let nx = n1[0] / l1 + n2[0] / l2, ny = n1[1] / l1 + n2[1] / l2; const nl = Math.hypot(nx, ny) || 1; nx /= nl; ny /= nl;
    const cos = (n1[0] / l1) * nx + (n1[1] / l1) * ny; const m = d / Math.max(0.75, cos);
    return [p[0] + s * nx * m, p[1] + s * ny * m];
  });
}
function polyShape(pts) { const s = new THREE.Shape(); s.moveTo(...pts[0]); for (let i = 1; i < pts.length; i++) s.lineTo(...pts[i]); s.closePath(); return s; }
// 위치 같은 꼭짓점 합치기(외곽선 헐용, 위치만)
function weld(g) {
  const p = g.attributes.position; const idx = g.index ? g.index.array : null; const n = idx ? idx.length : p.count;
  const map = new Map(), P = [], I = [];
  for (let t = 0; t < n; t++) {
    const i = idx ? idx[t] : t; const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const k = `${Math.round(x * 1e4)},${Math.round(y * 1e4)},${Math.round(z * 1e4)}`;
    let j = map.get(k); if (j === undefined) { j = P.length / 3; P.push(x, y, z); map.set(k, j); } I.push(j);
  }
  const out = []; for (let t = 0; t < I.length; t += 3) if (I[t] !== I[t + 1] && I[t + 1] !== I[t + 2] && I[t] !== I[t + 2]) out.push(I[t], I[t + 1], I[t + 2]);
  return mkGeo(P, out);
}
// 같은 재질 자식 메시를 뼈마다 하나로 합침(드로콜 절약). 노멀 유지.
function bakeMerge(list) {
  const P = [], Nn = [], I = []; const nm = new THREE.Matrix3();
  for (const { g, m } of list) {
    const base = P.length / 3; const p = g.attributes.position, nr = g.attributes.normal; nm.getNormalMatrix(m);
    for (let i = 0; i < p.count; i++) {
      const v = V(p.getX(i), p.getY(i), p.getZ(i)).applyMatrix4(m); P.push(v.x, v.y, v.z);
      const w = nr ? V(nr.getX(i), nr.getY(i), nr.getZ(i)).applyMatrix3(nm).normalize() : V(0, 1, 0); Nn.push(w.x, w.y, w.z);
    }
    if (g.index) for (const x of g.index.array) I.push(base + x); else for (let i = 0; i < p.count; i++) I.push(base + i);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(Nn, 3)); g.setIndex(I);
  g.computeBoundingSphere(); return g;
}
function mergeGroup(grp) {
  const byMat = new Map(); const ols = []; let olMat = null;
  for (const m of [...grp.children]) {
    if (!m.isMesh || m.userData.keep) continue;
    m.updateMatrix();
    for (const o of m.children) if (o.isMesh && o.name === 'outline') { o.updateMatrix(); olMat = o.material; ols.push({ g: o.geometry, m: m.matrix.clone().multiply(o.matrix) }); }
    if (!byMat.has(m.material)) byMat.set(m.material, []);
    byMat.get(m.material).push({ g: m.geometry, m: m.matrix.clone() });
    grp.remove(m);
  }
  for (const [mat, list] of byMat) { const mm = new THREE.Mesh(bakeMerge(list), mat); mm.castShadow = true; grp.add(mm); }
  if (ols.length) { const o = new THREE.Mesh(bakeMerge(ols), olMat); o.name = 'outline'; o.castShadow = false; o.raycast = () => { }; grp.add(o); }
}

const ART = { // 아트 패스 추가 색 (toon 재질로만)
  steel: 0xc9d7e4, armorEdge: 0x45546a, goldDark: 0x9a6f2e, leatherL: 0x6e4c38, leatherD: 0x2e211b,
  fur: 0x6b5a52, furL: 0xa3917f, sclera: 0xf6f2ea, iris: 0x2b8aa6, pupil: 0x121820, brow: 0x1c1724, hairL: 0x3d3452,
  lip: 0xc98a7e, talisman: 0x4c5560, capeTrim: 0xd6a648,
};

function buildModel(B) {
  const M = {
    armor: toon(PAL.armor), armorD: toon(PAL.armorDark), leather: toon(PAL.leather), skin: toon(PAL.skin), hair: toon(PAL.hair),
    cape: toon(PAL.cape), capeD: toon(PAL.capeDark), gold: toon(PAL.gold),
    steel: toon(ART.steel), edge: toon(ART.armorEdge), goldD: toon(ART.goldDark), leatherL: toon(ART.leatherL), leatherD: toon(ART.leatherD),
    fur: toon(ART.fur), furL: toon(ART.furL), sclera: toon(ART.sclera), iris: toon(ART.iris), pupil: toon(ART.pupil), brow: toon(ART.brow), hairL: toon(ART.hairL),
    lip: toon(ART.lip), talisman: toon(ART.talisman),
  };
  const runeMats = []; const runeCache = new Map();
  const runeMat = (k = 2.4) => { if (runeCache.has(k)) return runeCache.get(k); const m = glow(PAL.rune, k); m.userData.k = k; runeMats.push(m); runeCache.set(k, m); return m; };
  const hiMat = glow(0xffffff, 0.95);
  const OL = 0.02;
  const add = (parent, geo, mat, pos = [0, 0, 0], rot = [0, 0, 0], scl = [1, 1, 1], ol = OL) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(...pos); m.rotation.set(rot[0] * D, rot[1] * D, rot[2] * D); m.scale.set(...scl);
    m.castShadow = true; parent.add(m);
    if (ol) {
      const pr = geo.parameters || {}; let lo = null;
      if (geo.userData.lo) lo = geo.userData.lo;
      else if (geo.type === 'SphereGeometry') lo = new THREE.SphereGeometry(pr.radius, Math.max(6, pr.widthSegments - 3), Math.max(4, pr.heightSegments - 2));
      else if (geo.type === 'CylinderGeometry') lo = weld(new THREE.CylinderGeometry(pr.radiusTop, pr.radiusBottom, pr.height, Math.max(5, pr.radialSegments - 2), 1, pr.openEnded));
      else if (geo.type !== 'BufferGeometry' || !geo.index) lo = weld(geo);
      const k = ol / Math.max(...scl.map(Math.abs));
      if (lo) { const tmp = new THREE.Mesh(lo, mat); const o = outline(tmp, k); m.add(o); } else outline(m, k);
    }
    return m;
  };
  const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
  const sph = (w = 9, h = 6) => new THREE.SphereGeometry(1, w, h);
  const cyl = (rt, rb, h, s = 10, open = false) => new THREE.CylinderGeometry(rt, rb, h, s, 1, open);
  const oct = () => new THREE.OctahedronGeometry(1, 0);
  const rbox = (w, h, d, r = 0.015) => {
    const sh = new THREE.Shape(); const x = w / 2 - r, y = h / 2 - r;
    sh.moveTo(-x, -y); sh.lineTo(x, -y); sh.lineTo(x, y); sh.lineTo(-x, y); sh.lineTo(-x, -y);
    const g = new THREE.ExtrudeGeometry(sh, { depth: Math.max(0.001, d - 2 * r), bevelEnabled: true, bevelThickness: r, bevelSize: r, bevelSegments: 1, curveSegments: 1 });
    g.translate(0, 0, -(d - 2 * r) / 2); return g;
  };
  const torus = (R, r, rs, ts, arc = Math.PI * 2) => new THREE.TorusGeometry(R, r, rs, ts, arc);
  const keep = [];

  // ════════ 머리 (애니풍: 1.1배, 각진 턱, 큰 눈) ════════
  const hg = new THREE.Group(); hg.position.set(0, -0.012, 0); hg.scale.setScalar(1.1); B.head.add(hg);
  const skull = loft([
    [0.248, 0.0, 0.0, 0, 0.012], [0.238, 0.05, 0.054, 0, 0.012], [0.218, 0.084, 0.09, 0, 0.012], [0.183, 0.1, 0.104, 0, 0.012],
    [0.142, 0.1, 0.104, 0, 0.013], [0.108, 0.09, 0.099, 0, 0.014], [0.08, 0.073, 0.088, 0, 0.022], [0.054, 0.048, 0.068, 0, 0.032],
    [0.033, 0.021, 0.036, 0, 0.046], [0.024, 0.0, 0.0, 0, 0.05],
  ], 12, { deform: (v) => { if (v.z > 0.04 && v.y < 0.13) { v.x *= 1 - 0.06 * (0.13 - v.y) / 0.1; } } });
  add(hg, skull, M.skin, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.017);
  for (const s of [-1, 1]) add(hg, sph(6, 4), M.skin, [s * 0.097, 0.112, 0.004], [0, 0, s * -10], [0.016, 0.028, 0.02], 0); // 귀
  add(hg, new THREE.ConeGeometry(0.011, 0.03, 4), M.skin, [0, 0.093, 0.114], [-70, 45, 0], [1, 1, 0.8], 0);              // 코
  add(hg, box(0.026, 0.0045, 0.006), M.lip, [0, 0.066, 0.105], [0, 0, 0], [1, 1, 1], 0);                                  // 입
  // 눈: 흰자 + 홍채 + 동공 + 반짝임 + 윗눈꺼풀 선 + 눈썹
  for (const s of [-1, 1]) {
    const eg = new THREE.Group(); eg.position.set(s * 0.04, 0.113, 0.098); eg.rotation.set(-6 * D, s * 24 * D, 0); hg.add(eg);
    add(eg, sph(7, 5), M.sclera, [0, 0, 0], [0, 0, 0], [0.024, 0.028, 0.009], 0);
    add(eg, sph(7, 5), M.iris, [-s * 0.002, -0.002, 0.006], [0, 0, 0], [0.0155, 0.021, 0.006], 0);
    add(eg, sph(6, 4), M.pupil, [-s * 0.002, -0.003, 0.0105], [0, 0, 0], [0.0085, 0.012, 0.003], 0);
    add(eg, sph(6, 4), hiMat, [s * 0.003 - 0.002, 0.007, 0.0135], [0, 0, 0], [0.0048, 0.0055, 0.002], 0);
    add(eg, box(0.056, 0.0085, 0.012), M.brow, [s * 0.003, 0.025, 0.004], [0, 0, s * 5], [1, 1, 1], 0);             // 속눈썹 선
    add(eg, box(0.012, 0.006, 0.01), M.brow, [s * 0.029, 0.026, 0.003], [0, 0, s * 25], [1, 1, 1], 0);               // 눈꼬리
    add(eg, box(0.05, 0.0095, 0.012), M.brow, [s * 0.002, 0.05, 0.004], [0, 0, s * -14], [1, 1, 1], 0);               // 눈썹(결연)
  }
  // 머리카락: 캡 + 뾰족 다발(스프링)
  add(hg, sph(10, 7), M.hair, [0, 0.172, -0.004], [-16, 0, 0], [0.112, 0.1, 0.12], 0.017);
  add(hg, sph(9, 6), M.hair, [0, 0.11, -0.055], [0, 0, 0], [0.094, 0.1, 0.075], 0.017);
  for (const s of [-1, 1]) add(hg, sph(6, 4), M.hair, [s * 0.084, 0.146, -0.01], [0, s * 10, 0], [0.034, 0.062, 0.08], 0.014); // 옆머리 덩어리
  const locks = [];
  const clump = (len, w, t, bend) => loft([
    [0, w, t, 0, 0], [len * 0.4, w * 0.8, t * 0.85, 0, bend * 0.16 * len], [len * 0.75, w * 0.42, t * 0.55, 0, bend * 0.56 * len], [len, 0, 0, 0, bend * len],
  ], 4, { cap: [true, false] });
  const lockDefs = [ // [pos, rot(deg XYZ), len, w(x), t(z), bend(+ = 로컬 +Z쪽), mat]
    // 정수리 → 뒤로 넘긴 큰 다발
    [[0.0, 0.252, 0.045], [-62, 0, 0], 0.14, 0.044, 0.03, -0.25, 'hairL'],
    [[0.05, 0.246, 0.025], [-58, 0, -30], 0.125, 0.038, 0.026, -0.2, 'hair'],
    [[-0.05, 0.246, 0.025], [-58, 0, 30], 0.125, 0.038, 0.026, -0.2, 'hair'],
    [[0.088, 0.215, -0.005], [-75, 0, -62], 0.105, 0.034, 0.024, -0.15, 'hair'],
    [[-0.088, 0.215, -0.005], [-75, 0, 62], 0.105, 0.034, 0.024, -0.15, 'hair'],
    // 뒤통수 → 뒤·아래로 뻗는 뾰족
    [[0.0, 0.19, -0.1], [-112, 0, 0], 0.12, 0.04, 0.028, 0.2, 'hair'],
    [[0.06, 0.15, -0.085], [-125, 0, -32], 0.1, 0.036, 0.024, 0.2, 'hair'],
    [[-0.06, 0.15, -0.085], [-125, 0, 32], 0.1, 0.036, 0.024, 0.2, 'hair'],
    [[0.0, 0.12, -0.105], [-150, 0, 0], 0.09, 0.034, 0.024, 0.25, 'hair'],
    // 앞머리: 이마를 따라 내려오는 가는 가닥(눈썹 위에서 끝)
    [[0.004, 0.236, 0.104], [163, 0, 4], 0.08, 0.026, 0.013, 0.28, 'hair'],
    [[-0.032, 0.232, 0.1], [160, 0, 22], 0.075, 0.025, 0.013, 0.25, 'hair'],
    [[0.036, 0.23, 0.098], [161, 0, -18], 0.07, 0.025, 0.013, 0.25, 'hair'],
    // 옆머리(귀 앞으로 내려오는 납작한 가닥: 넓은 면이 바깥)
    [[0.092, 0.18, 0.04], [180, 0, -4], 0.115, 0.014, 0.038, 0.15, 'hair'],
    [[-0.092, 0.18, 0.04], [180, 0, 4], 0.115, 0.014, 0.038, 0.15, 'hair'],
  ];
  for (const [pos, rot, len, w, t, bend, mat] of lockDefs) {
    const piv = new THREE.Group(); piv.position.set(...pos); piv.rotation.set(rot[0] * D, rot[1] * D, rot[2] * D); hg.add(piv);
    add(piv, clump(len, w, t, bend), M[mat], [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.011);
    locks.push({ piv, base: piv.quaternion.clone(), ax: 0, az: 0, vx: 0, vz: 0, k: 1 / len });
  }
  // ════════ 목·털 망토깃 ════════
  add(B.neck, cyl(0.044, 0.05, 0.12, 8), M.skin, [0, 0.04, 0], [0, 0, 0], [1, 1, 1], 0);
  add(B.chest, loft([[0.268, 0.062, 0.058, 0, -0.008], [0.255, 0.085, 0.078, 0, -0.008], [0.225, 0.118, 0.1, 0, -0.01], [0.2, 0.12, 0.1, 0, -0.01]], 10), M.edge, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.016); // 목가리개
  // 털 깃(어깨·등): 두툼한 고리 + 바깥으로 삐죽한 털뭉치 2줄
  add(B.chest, loft([[0.268, 0.0, 0.0, 0, -0.04], [0.264, 0.12, 0.1, 0, -0.04], [0.24, 0.185, 0.155, 0, -0.045], [0.205, 0.2, 0.165, 0, -0.05], [0.172, 0.165, 0.14, 0, -0.05], [0.16, 0.0, 0.0, 0, -0.05]], 10,
    { deform: (v, th) => { const f = Math.sin(th); if (f > 0) v.z = -0.045 + (v.z + 0.045) * (1 - 0.5 * f); } }), M.fur, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.02);
  for (let row = 0; row < 2; row++) for (let i = 0; i < (row ? 6 : 7); i++) {
    const a = (row ? 205 + i * 26 : 192 + i * 26) * D; // 뒤·옆 반원
    const R = row ? 0.17 : 0.2, x = Math.cos(a) * R, z = -0.05 + Math.sin(a) * R * 0.85;
    const tm = add(B.chest, new THREE.ConeGeometry(row ? 0.036 : 0.042, row ? 0.09 : 0.115, 4), (i + row) % 2 ? M.furL : M.fur, [x, row ? 0.235 : 0.195, z], [0, 0, 0], [1, 1, 0.55], 0);
    tm.quaternion.setFromUnitVectors(V(0, 1, 0), V(Math.cos(a) * 0.85, row ? -0.25 : -0.6, Math.sin(a) * 0.85).normalize());
  }
  // 목도리(진홍) + 매듭 꼬리
  add(B.neck, loft([[-0.035, 0.078, 0.074, 0, 0.004], [0.0, 0.074, 0.07, 0, 0.006], [0.04, 0.062, 0.06, 0, 0.008], [0.058, 0.054, 0.052, 0, 0.008]], 10, { cap: [false, false], deform: (v, th) => { v.y += 0.006 * Math.sin(th * 3); } }), M.cape, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.014);
  add(B.neck, sph(6, 4), M.capeD, [-0.038, 0.0, 0.062], [0, 0, 0], [0.024, 0.02, 0.016], 0.01);
  add(B.chest, rbox(0.03, 0.09, 0.01, 0.004), M.cape, [-0.05, 0.215, 0.105], [-28, 0, 14], [1, 1, 1], 0.01);
  add(B.chest, rbox(0.026, 0.075, 0.01, 0.004), M.capeD, [-0.072, 0.222, 0.098], [-30, 0, 34], [1, 1, 1], 0.01);
  // ════════ 몸통 ════════
  const ridge = (v) => { if (v.z > 0.02) { const k = Math.max(0, 1 - Math.abs(v.x) / 0.05); v.z += 0.016 * k * k; } };
  add(B.chest, loft([
    [0.238, 0.06, 0.05, 0, 0.0], [0.218, 0.118, 0.088, 0, 0.006], [0.192, 0.162, 0.108, 0, 0.016], [0.145, 0.174, 0.12, 0, 0.024],
    [0.095, 0.163, 0.116, 0, 0.025], [0.045, 0.146, 0.106, 0, 0.019], [0.005, 0.136, 0.099, 0, 0.013], [-0.012, 0.0, 0.0, 0, 0.012],
  ], 12, { deform: ridge }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], OL);                                                 // 흉갑
  add(B.chest, bandS(-100, 260, 0.045, -0.005, 0.15, 0.141, { nu: 12, kz: 0.73, cz: 0.019 }), M.edge, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0); // 아랫판(겹)
  add(B.chest, bandS(-100, 260, 0.004, -0.014, 0.142, 0.14, { nu: 12, kz: 0.72, cz: 0.013 }), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);   // 금 테
  add(B.chest, bandS(25, 155, 0.21, 0.19, 0.128, 0.166, { nu: 8, kz: 0.66, cz: 0.012 }), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);         // 목둘레 금선
  const gem = add(B.chest, oct(), runeMat(2.2), [0, 0.118, 0.156], [0, 0, 0], [0.018, 0.026, 0.012], 0); gem.userData.keep = true;      // 가슴 룬 보석
  add(B.chest, rbox(0.05, 0.05, 0.014, 0.004), M.gold, [0, 0.118, 0.147], [0, 0, 45], [1, 1, 1], 0);
  for (const s of [-1, 1]) add(B.chest, box(0.04, 0.005, 0.006), runeMat(2.6), [s * 0.04, 0.09, 0.143], [0, s * 30, s * -28], [1, 1, 1], 0); // 룬 갈래
  add(B.chest, box(0.005, 0.045, 0.006), runeMat(2.6), [0, 0.072, 0.148], [-14, 0, 0], [1, 1, 1], 0);
  add(B.chest, sph(8, 6), M.leather, [0, 0.07, -0.04], [0, 0, 0], [0.15, 0.14, 0.1], 0);                                    // 등 안감
  // 허리 갑판(폴드) 2겹 + 벨트
  add(B.spine, sph(8, 5), M.leatherL, [0, 0.06, 0.0], [0, 0, 0], [0.13, 0.13, 0.095], 0);                                  // 복부(가죽)
  add(B.spine, band(-80, 260, 0.125, 0.085, 0.137, 0.146, 0.01, { nu: 10, nv: 1, kz: 0.74, cz: 0.012 }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.014);
  add(B.spine, band(-80, 260, 0.088, 0.045, 0.142, 0.152, 0.01, { nu: 10, nv: 1, kz: 0.74, cz: 0.012 }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.014);
  add(B.spine, loft([[0.028, 0.15, 0.118, 0, 0.004], [0.02, 0.155, 0.122, 0, 0.004], [-0.03, 0.148, 0.116, 0, 0.004]], 12, { cap: [false, false] }), M.leatherD, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.015); // 벨트
  add(B.spine, rbox(0.066, 0.058, 0.016, 0.006), M.gold, [0, 0.0, 0.124], [0, 0, 0], [1, 1, 1], 0);                       // 버클 틀
  add(B.spine, rbox(0.036, 0.03, 0.01, 0.004), M.leatherD, [0, 0.0, 0.131], [0, 0, 0], [1, 1, 1], 0);
  add(B.spine, box(0.006, 0.032, 0.008), M.goldD, [0, 0.0, 0.135], [0, 0, 0], [1, 1, 1], 0);
  for (const [x, z, ry] of [[-0.13, 0.05, -60], [-0.1, -0.09, -140], [0.135, -0.03, 100]]) {                               // 주머니
    add(B.spine, rbox(0.06, 0.066, 0.036, 0.01), M.leatherL, [x, -0.035, z], [0, ry, 0], [1, 1, 1], 0);
    add(B.spine, box(0.064, 0.026, 0.04), M.leather, [x, -0.008, z], [0, ry, 0], [1, 1, 1], 0);
    add(B.spine, sph(5, 3), M.gold, [x + Math.sin(ry * D) * 0.022, -0.016, z + Math.cos(ry * D) * 0.022], [0, 0, 0], [0.006, 0.006, 0.006], 0);
  }
  // 룬 부적(왼쪽 허리, 끈에 매달림)
  add(B.spine, cyl(0.0025, 0.0025, 0.06, 4), M.leatherD, [0.1, -0.055, 0.085], [0, 0, 8], [1, 1, 1], 0);
  add(B.spine, oct(), M.talisman, [0.104, -0.095, 0.088], [0, 30, 0], [0.018, 0.03, 0.012], 0.008);
  add(B.spine, box(0.004, 0.026, 0.004), runeMat(3.0), [0.104, -0.095, 0.1], [0, 30, 0], [1, 1, 1], 0);
  add(B.spine, box(0.014, 0.004, 0.004), runeMat(3.0), [0.104, -0.09, 0.1], [0, 30, 0], [1, 1, 1], 0);
  add(B.hips, sph(9, 6), M.leather, [0, -0.025, 0], [0, 0, 0], [0.15, 0.1, 0.108], OL);                                    // 골반
  // 앞자락(타바드): 제비꼬리 밑단 + 금 테두리 + 문장, 골반 곡면 따라 휨
  const tabard = new THREE.Group(); tabard.position.set(0, -0.035, 0.1); B.hips.add(tabard);
  const tabPts = [[-0.078, 0.02], [0.078, 0.02], [0.088, -0.12], [0.098, -0.3], [0.062, -0.37], [0.0, -0.3], [-0.062, -0.37], [-0.098, -0.3], [-0.088, -0.12]];
  const tabGeo = (pts, depth) => { const g = new THREE.ExtrudeGeometry(polyShape(pts), { depth, bevelEnabled: false, curveSegments: 1, steps: 1 }); const g2 = weld(g); const p = g2.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, p.getZ(i) - p.getX(i) * p.getX(i) * 3.2); g2.computeVertexNormals(); return g2; };
  add(tabard, tabGeo(offsetPoly(tabPts, 0.011), 0.01), M.gold, [0, 0, 0.001], [0, 0, 0], [1, 1, 1], 0.015);
  add(tabard, tabGeo(tabPts, 0.012), M.cape, [0, 0, 0.0], [0, 0, 0], [1, 1, 1], 0);
  add(tabard, rbox(0.04, 0.05, 0.008, 0.003), M.gold, [0, -0.13, 0.012], [0, 0, 45], [1, 1, 1], 0);
  add(tabard, box(0.005, 0.03, 0.005), runeMat(2.6), [0, -0.13, 0.018], [0, 0, 0], [1, 1, 1], 0);
  add(tabard, box(0.02, 0.005, 0.005), runeMat(2.6), [0, -0.135, 0.018], [0, 0, 0], [1, 1, 1], 0);
  // 태싯(허리 갑판) 2겹
  const tassets = [];
  for (const s of [-1, 1]) {
    const piv = new THREE.Group(); piv.position.set(s * 0.12, -0.02, 0.03); piv.rotation.set(0, 0, s * 12 * D); B.hips.add(piv);
    const a0 = s > 0 ? -35 : 95, a1 = s > 0 ? 85 : 215;
    add(piv, band(a0, a1, 0.0, -0.11, 0.07, 0.088, 0.01, { nu: 7, nv: 1, cx: -s * 0.03, cz: -0.01 }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.015);
    add(piv, band(a0 + (s > 0 ? 5 : 0), a1 - (s > 0 ? 0 : 5), -0.085, -0.19, 0.084, 0.1, 0.01, { nu: 7, nv: 1, cx: -s * 0.03, cz: -0.01 }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.015);
    add(piv, bandS(a0 + (s > 0 ? 5 : 0), a1 - (s > 0 ? 0 : 5), -0.183, -0.198, 0.103, 0.106, { nu: 7, cx: -s * 0.03, cz: -0.01 }), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    tassets.push({ piv, side: s });
  }
  // ════════ 팔 ════════
  for (const s of ['L', 'R']) {
    const sx = s === 'L' ? 1 : -1;
    // 어깨 갑옷: 금 밑판 + 돔 + 겹판 2장 (쇄골 뼈: 팔 들어도 머리 안 뚫음)
    const sh = B['shoulder' + s];
    const pg = new THREE.Group(); pg.position.set(sx * 0.118, 0.035, -0.008); pg.rotation.set(0, 0, sx * -24 * D); sh.add(pg);
    add(pg, dome(0.112, 0.07, 0.118, 82, 0.012, { nu: 9, nv: 2, flare: 0.16 }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], OL);
    add(pg, strip(10, 1, (u, v, o) => { const th = u * Math.PI * 2, pol = (70 + 18 * v) * D, k = 1.2 + 0.04 * v; o.set(0.118 * k * Math.sin(pol) * Math.cos(th), 0.07 * Math.cos(pol) - 0.012 - 0.01 * v, 0.124 * k * Math.sin(pol) * Math.sin(th)); }, V(0, 0, 0)), M.gold, [0, -0.008, 0], [0, 0, 0], [1, 1, 1], 0);
    add(pg, band(-80, 80, -0.035, -0.07, 0.118, 0.128, 0.01, { nu: 8, nv: 1, kz: 1.02 }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.016);
    add(pg, band(-70, 70, -0.068, -0.1, 0.122, 0.128, 0.01, { nu: 8, nv: 1, kz: 1.0 }), M.edge, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.016);
    add(pg, strip(1, 10, (u, v, o) => { const t = (v * 2 - 1) * 1.25, w = (u - 0.5) * 0.016; o.set(w + 0, 0.077 * Math.cos(t), 0.128 * Math.sin(t)); o.x += 0.112 * Math.sin(Math.abs(t)) * 0; }, V(0, -0.05, 0)), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0); // 등줄(돔 따라)
    add(sh, sph(6, 4), M.gold, [sx * 0.035, 0.07, 0.07], [0, 0, 0], [0.02, 0.02, 0.014], 0);                                // 망토 걸쇠
    const ua = B['upperArm' + s];
    add(ua, loft([[0.03, 0.0, 0.0], [0.015, 0.046, 0.046], [-0.08, 0.056, 0.055, 0, 0.004], [-0.2, 0.048, 0.046], [-0.27, 0.042, 0.042], [-0.29, 0.0, 0.0]], 8), M.leather, [0, 0, 0], [0, 0, 0], [1, 1, 1], OL);
    add(ua, band(-95, 95, -0.07, -0.2, 0.066, 0.06, 0.009, { nu: 7, nv: 1, cx: 0, kz: 1, deform: (o) => { o.x *= sx; } }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.016); // 상완 판
    add(ua, bandS(-95, 95, -0.195, -0.212, 0.067, 0.067, { nu: 7, deform: (o) => { o.x *= sx; } }), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    const fa = B['foreArm' + s];
    add(fa, dome(0.052, 0.05, 0.05, 80, 0.01, { nu: 7, nv: 2, flare: 0.1 }), M.armorD, [0, 0, -0.006], [-90, 0, 0], [1, 1, 1], 0.016); // 팔꿈치(쿠터)
    add(fa, sph(6, 4), M.armorD, [sx * 0.046, 0, -0.012], [0, 0, 0], [0.012, 0.05, 0.042], 0);                             // 쿠터 날개
    add(fa, new THREE.ConeGeometry(0.016, 0.04, 4), M.edge, [0, 0, -0.058], [-90, 0, 0], [1, 1, 1], 0);
    add(fa, loft([[0.02, 0.0, 0.0], [0.01, 0.042, 0.042], [-0.05, 0.048, 0.046], [-0.25, 0.034, 0.032], [-0.26, 0, 0]], 6), M.leather, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    const vRidge = (v, th) => { const c = Math.cos(th) * sx; if (c > 0) { const k = Math.pow(c, 10) * 0.008; v.x += sx * k; } };
    add(fa, loft([[-0.06, 0.05, 0.048], [-0.1, 0.054, 0.051], [-0.19, 0.046, 0.043], [-0.218, 0.056, 0.053], [-0.236, 0.055, 0.052]], 8, { deform: vRidge }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], OL); // 팔뚝 갑
    add(fa, loft([[-0.2, 0.0505, 0.0475], [-0.214, 0.0565, 0.0535]], 8, { cap: [false, false] }), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    if (s === 'L') add(fa, box(0.004, 0.1, 0.006), runeMat(2.4), [0.052, -0.14, 0.0], [0, 0, 4], [1, 1, 1], 0);
    const hn = B['hand' + s];
    if (s === 'R') { // 칼 쥔 건틀릿 주먹: 손가락 판 4장이 자루를 감쌈
      add(hn, rbox(0.06, 0.066, 0.078, 0.014), M.leatherD, [0.004, -0.055, 0.005], [0, 0, 0], [1, 1, 1], 0.014);
      add(hn, rbox(0.022, 0.064, 0.082, 0.009), M.armorD, [-0.034, -0.046, 0.005], [0, 0, 6], [1, 1, 1], 0.014);       // 손등 판
      for (let i = 0; i < 4; i++) add(hn, torus(0.025, 0.0105, 3, 6, Math.PI * 1.2), i % 2 ? M.armor : M.armorD, [0.002, -0.06, 0.03 - i * 0.02], [0, 0, 0.92 * 180], [1, 1, 0.95], 0);
      add(hn, rbox(0.022, 0.048, 0.024, 0.008), M.armorD, [0.034, -0.038, 0.034], [10, 0, -12], [1, 1, 1], 0.012);       // 엄지
      add(hn, loft([[0.012, 0.042, 0.04], [-0.022, 0.05, 0.047]], 9, { cap: [false, false] }), M.edge, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0); // 커프
    } else { // 왼손: 펼친 손바닥(시전) — 마디 나뉜 손가락 판
      add(hn, rbox(0.08, 0.072, 0.034, 0.012), M.leatherD, [0, -0.048, -0.002], [0, 0, 0], [1, 1, 1], 0.014);
      add(hn, rbox(0.078, 0.062, 0.012, 0.005), M.armorD, [0, -0.046, 0.017], [0, 0, 0], [1, 1, 1], 0.012);           // 손등 판
      for (let i = 0; i < 4; i++) {
        const x = -0.029 + i * 0.0195, ln = i === 0 || i === 3 ? 0.85 : 1;
        add(hn, box(0.017, 0.034 * ln, 0.02), M.armor, [x, -0.098, 0.0], [10, 0, 0], [1, 1, 1], 0);
        add(hn, box(0.0155, 0.03 * ln, 0.018), M.armorD, [x, -0.128 + (1 - ln) * 0.01, -0.01], [26, 0, 0], [1, 1, 1], 0);
      }
      add(hn, rbox(0.02, 0.04, 0.022, 0.006), M.armor, [-0.05, -0.04, -0.01], [0, 0, 38], [1, 1, 1], 0);
      add(hn, rbox(0.018, 0.03, 0.02, 0.006), M.armorD, [-0.064, -0.068, -0.016], [12, 0, 22], [1, 1, 1], 0);
      add(hn, oct(), runeMat(2.0), [0, -0.048, 0.025], [0, 0, 0], [0.014, 0.02, 0.004], 0);                                // 손등 룬
      add(hn, loft([[0.012, 0.042, 0.04], [-0.022, 0.05, 0.047]], 9, { cap: [false, false] }), M.edge, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    }
  }
  // ════════ 다리 ════════
  for (const s of ['L', 'R']) {
    const sx = s === 'L' ? 1 : -1;
    const th = B['thigh' + s];
    add(th, loft([[0.04, 0.0, 0.0], [0.03, 0.062, 0.062], [-0.08, 0.077, 0.075, 0, 0.004], [-0.3, 0.06, 0.06], [-0.42, 0.05, 0.052], [-0.44, 0, 0]], 7), M.leather, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    add(th, band(35, 145, -0.09, -0.3, 0.087, 0.071, 0.01, { nu: 8, nv: 1, cz: 0.006, deform: (o) => { if (o.z > 0.03) o.z += 0.006 * Math.max(0, 1 - Math.abs(o.x) / 0.03); } }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.016); // 허벅지 판(퀴스)
    add(th, bandS(38, 142, -0.295, -0.312, 0.082, 0.08, { nu: 6, cz: 0.006 }), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    const sn = B['shin' + s];
    add(sn, dome(0.06, 0.05, 0.066, 80, 0.012, { nu: 7, nv: 2, flare: 0.12 }), M.armor, [0, 0.0, 0.026], [90, 0, 0], [1, 1, 1], 0.016); // 무릎(폴레인)
    for (const q of [-1, 1]) add(sn, sph(5, 3), M.armorD, [q * 0.058, 0.0, 0.01], [0, 0, 0], [0.012, 0.048, 0.04], 0);
    add(sn, sph(5, 3), M.gold, [0, 0, 0.078], [0, 0, 0], [0.012, 0.012, 0.008], 0);
    add(sn, loft([[0.02, 0.0, 0.0], [0.01, 0.052, 0.052], [-0.08, 0.054, 0.055, 0, -0.004], [-0.36, 0.042, 0.044], [-0.39, 0, 0]], 6), M.leather, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    const gRidge = (v) => { if (v.z > 0.03) v.z += 0.012 * Math.max(0, 1 - Math.abs(v.x) / 0.032); };
    add(sn, loft([[-0.05, 0.0, 0.0, 0, 0.004], [-0.055, 0.06, 0.064, 0, 0.004], [-0.13, 0.066, 0.072, 0, 0.0], [-0.27, 0.057, 0.06], [-0.318, 0.066, 0.072, 0, 0.004], [-0.325, 0.0, 0.0, 0, 0.004]], 8, { deform: gRidge }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], OL); // 정강이 갑
    add(sn, loft([[-0.052, 0.062, 0.066, 0, 0.004], [-0.066, 0.064, 0.068, 0, 0.004]], 8, { cap: [false, false] }), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    const ft = B['foot' + s];
    add(ft, loft([[0.045, 0.06, 0.062, 0, -0.004], [0.0, 0.065, 0.068, 0, -0.004], [-0.035, 0.062, 0.07, 0, 0.0]], 9, { cap: [true, false] }), M.leather, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0); // 부츠목
    add(ft, loft([[0.048, 0.064, 0.066, 0, -0.004], [0.034, 0.068, 0.07, 0, -0.004]], 9, { cap: [false, false] }), M.leatherL, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0); // 접힌 커프
    add(ft, loft([[-0.088, 0.0, 0.0, 0, -0.05], [-0.084, 0.034, 0.024, 0, -0.051, 2.6], [-0.068, 0.052, 0.04, 0, -0.035, 2.6], [0.0, 0.06, 0.044, 0, -0.031, 2.6], [0.1, 0.056, 0.027, 0, -0.048, 2.6], [0.104, 0.0, 0.0, 0, -0.05]], 8, { axis: 'z' }), M.leather, [0, 0, 0], [0, 0, 0], [1, 1, 1], OL); // 발등
    add(ft, rbox(0.126, 0.013, 0.198, 0.005), M.leatherD, [0, -0.0735, 0.012], [0, 0, 0], [1, 1, 1], 0);                  // 밑창
    for (let i = 0; i < 3; i++) { // 사바톤 겹판
      const z0 = -0.01 + i * 0.037;
      add(ft, strip(6, 1, (u, v, o) => { const a = (8 + 164 * u) * D; const k = 1 - i * 0.07; o.set(0.066 * k * Math.cos(a), -0.036 - i * 0.007 + 0.052 * k * Math.sin(a) + (1 - v) * 0.004, z0 + v * 0.042); }, V(0, -0.05, z0 + 0.02)), i === 2 ? M.armorD : M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    }
    const toe = B['toe' + s];
    add(toe, loft([[-0.012, 0.0, 0.0, 0, 0.012], [-0.008, 0.055, 0.028, 0, 0.012, 2.4], [0.035, 0.05, 0.025, 0, 0.009, 2.4], [0.075, 0.034, 0.018, 0, 0.002, 2.2], [0.1, 0.014, 0.011, 0, -0.004], [0.112, 0.0, 0.0, 0, -0.006]], 8, { axis: 'z' }), M.armor, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.016); // 발끝 갑
    add(toe, rbox(0.11, 0.011, 0.105, 0.004), M.leatherD, [0, -0.0105, 0.042], [0, 0, 0], [1, 1, 1], 0);
  }
  // ════════ 룬 장검 ════════
  const sword = new THREE.Group(); sword.position.copy(FIST); B.handR.add(sword);
  {
    const L = BLADE1 - BLADE0;
    const bladePts = [[-0.034, 0], [0.034, 0], [0.031, L * 0.55], [0.026, L * 0.84], [0, L], [-0.026, L * 0.84], [-0.031, L * 0.55]];
    const toBlade = g => { g.rotateY(Math.PI / 2); g.rotateX(Math.PI / 2); g.translate(0, 0, BLADE0); return g; }; // 길이 → +Z, 너비 → Y, 두께 → X
    const bg = new THREE.ExtrudeGeometry(polyShape(bladePts), { depth: 0.004, bevelEnabled: true, bevelThickness: 0.0055, bevelSize: 0.007, bevelSegments: 1, curveSegments: 1 });
    bg.translate(0, 0, -0.002); toBlade(bg);
    add(sword, bg, M.steel, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.012);
    // 발광 날 테두리
    const eo = offsetPoly(bladePts, 0.0085), ei = offsetPoly(bladePts, 0.0025);
    const es = polyShape(eo); es.holes.push(new THREE.Path([...ei].reverse().map(p => new THREE.Vector2(...p))));
    const eg = new THREE.ExtrudeGeometry(es, { depth: 0.005, bevelEnabled: false }); eg.translate(0, 0, -0.0025); toBlade(eg);
    add(sword, eg, runeMat(2.4), [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    // 풀러(홈) + 룬 글자 띠 (양면)
    for (const q of [-1, 1]) {
      add(sword, box(0.0015, 0.015, L * 0.7), M.edge, [q * 0.0083, 0, BLADE0 + 0.025 + L * 0.35], [0, 0, 0], [1, 1, 1], 0);
      for (let i = 0; i < 5; i++) {
        const z = BLADE0 + 0.08 + i * 0.12, x = q * 0.0093, kind = i % 3;
        if (kind === 0) { add(sword, box(0.0012, 0.0035, 0.034), runeMat(3.2), [x, 0, z], [0, 0, 0], [1, 1, 1], 0); add(sword, box(0.0012, 0.011, 0.003), runeMat(3.2), [x, 0, z + 0.012], [0, 0, 0], [1, 1, 1], 0); }
        else if (kind === 1) { for (const k of [-1, 1]) add(sword, box(0.0012, 0.0032, 0.022), runeMat(3.2), [x, k * 0.0035, z], [k * 28, 0, 0], [1, 1, 1], 0); }
        else add(sword, box(0.0012, 0.009, 0.009), runeMat(3.2), [x, 0, z], [45, 0, 0], [1, 1, 1], 0);
      }
    }
    // 코등이: 가운데 블록 + 날 쪽으로 말린 양 끝 (튜브)
    add(sword, rbox(0.034, 0.056, 0.032, 0.008), M.gold, [0, 0, BLADE0 - 0.016], [0, 0, 0], [1, 1, 1], 0.012);
    for (const q of [-1, 1]) {
      const c = new THREE.CatmullRomCurve3([V(0, q * 0.02, BLADE0 - 0.02), V(0, q * 0.07, BLADE0 - 0.022), V(0, q * 0.115, BLADE0 - 0.008), V(0, q * 0.135, BLADE0 + 0.02), V(0, q * 0.122, BLADE0 + 0.042), V(0, q * 0.104, BLADE0 + 0.032)]);
      add(sword, new THREE.TubeGeometry(c, 9, 0.0085, 4, false), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.01);
      add(sword, sph(6, 4), M.gold, [0, q * 0.104, BLADE0 + 0.032], [0, 0, 0], [0.011, 0.011, 0.011], 0);
    }
    for (const q of [-1, 1]) add(sword, oct(), runeMat(2.6), [q * 0.017, 0, BLADE0 - 0.016], [0, 0, 0], [0.006, 0.014, 0.014], 0);
    // 감은 손잡이(골)
    const gs = []; for (let i = 0; i <= 6; i++) gs.push([0.068 - i * 0.0325, i % 2 ? 0.0165 : 0.0195, i % 2 ? 0.0165 : 0.0195]);
    add(sword, loft(gs, 6, { axis: 'z', cap: [false, false] }), M.leatherD, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0);
    add(sword, loft([[-0.128, 0.0, 0.0], [-0.13, 0.022, 0.022], [-0.15, 0.03, 0.03], [-0.168, 0.022, 0.022], [-0.175, 0.0, 0.0]], 6, { axis: 'z' }), M.gold, [0, 0, 0], [0, 0, 0], [1, 1, 1], 0.01); // 폼멜
    add(sword, oct(), runeMat(2.6), [0, 0, -0.18], [0, 0, 0], [0.014, 0.014, 0.018], 0);
  }
  // ── 뼈마다 같은 재질 합치기 ──
  for (const g of [hg, B.neck, B.chest, B.spine, B.hips, tabard, sword, ...['L', 'R'].flatMap(s => [B['shoulder' + s], B['upperArm' + s], B['foreArm' + s], B['hand' + s], B['thigh' + s], B['shin' + s], B['foot' + s], B['toe' + s]]), ...tassets.map(t => t.piv), ...locks.map(l => l.piv)]) mergeGroup(g);
  B.head.traverse(o => { if (o !== B.head && o.isGroup && o.children.length && o.parent === hg && !locks.some(l => l.piv === o)) mergeGroup(o); });
  B.shoulderL.children.concat(B.shoulderR.children).forEach(o => { if (o.isGroup) mergeGroup(o); });
  // ── 망토(버렛 띠) ──
  const cape = buildCape(M);
  return { M, runeMats, locks, tassets, tabard, sword, cape, gem };
}

// 망토: 위 줄은 가슴에 고정, 나머지는 버렛 입자. 두께 있는 닫힌 껍질(외곽선 동작)
const CAPE_C = 5, CAPE_R = 7, CAPE_SEG = 0.135;
const CAPE_HEM = [0.0, 0.3, 0.62, 0.3, 0.0], CAPE_PLEAT = [0.4, -1, 1, -1, 0.4]; // 아트: 밑단 모양·주름
function buildCape(M) {
  const N = CAPE_C * CAPE_R;
  // 꼭짓점: 바깥(N) + 안(N)
  const pos = new Float32Array(N * 2 * 3);
  const idxOuter = [], idxInner = [];
  const id = (c, r) => r * CAPE_C + c;
  for (let r = 0; r < CAPE_R - 1; r++) for (let c = 0; c < CAPE_C - 1; c++) {
    const a = id(c, r), b = id(c + 1, r), d = id(c, r + 1), e = id(c + 1, r + 1);
    idxOuter.push(a, b, d, b, e, d);
    idxInner.push(N + a, N + d, N + b, N + b, N + d, N + e);
  }
  // 테두리 띠
  const border = [];
  const ring = [];
  for (let c = 0; c < CAPE_C; c++) ring.push(id(c, 0));
  for (let r = 1; r < CAPE_R; r++) ring.push(id(CAPE_C - 1, r));
  for (let c = CAPE_C - 2; c >= 0; c--) ring.push(id(c, CAPE_R - 1));
  for (let r = CAPE_R - 2; r >= 1; r--) ring.push(id(0, r));
  for (let i = 0; i < ring.length; i++) { const a = ring[i], b = ring[(i + 1) % ring.length]; border.push(a, N + a, b, b, N + a, N + b); }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setIndex([...idxOuter, ...border, ...idxInner]);
  geo.addGroup(0, idxOuter.length + border.length, 0);
  geo.addGroup(idxOuter.length + border.length, idxInner.length, 1);
  const mesh = new THREE.Mesh(geo, [M.cape, M.capeD]);
  mesh.frustumCulled = false; mesh.castShadow = true; mesh.name = 'cape';
  geo.computeVertexNormals();
  const ol = outline(mesh, 0.018); ol.frustumCulled = false;
  const P = [], O = [];
  for (let i = 0; i < N; i++) { P.push(V()); O.push(V()); }
  // 아트: 망토 가장자리 금테(양면) — 옆·밑단 둘레 띠, writeCape가 매 프레임 갱신
  const perim = [];
  for (let r = 1; r < CAPE_R; r++) perim.push([0, r, r === CAPE_R - 1 ? id(1, r - 1) : id(1, r)]);
  for (let c = 1; c < CAPE_C - 1; c++) perim.push([c, CAPE_R - 1, id(c, CAPE_R - 2)]);
  for (let r = CAPE_R - 1; r >= 1; r--) perim.push([CAPE_C - 1, r, r === CAPE_R - 1 ? id(CAPE_C - 2, r - 1) : id(CAPE_C - 2, r)]);
  const K = perim.length; const tIdx = [];
  for (let f = 0; f < 2; f++) for (let k = 0; k < K - 1; k++) { const o = f * K * 2; const a = o + 2 * k, b = a + 2, c = a + 1, d = a + 3; if (f === 0) tIdx.push(a, b, c, b, d, c); else tIdx.push(a, c, b, b, c, d); }
  const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(K * 4 * 3), 3)); tg.setIndex(tIdx);
  const trim = new THREE.Mesh(tg, toon(ART.capeTrim)); trim.name = 'capeTrim'; trim.frustumCulled = false; mesh.add(trim);
  return { mesh, ol, P, O, N, id, init: false, acc: 0, trim, perim, trimFixed: false };
}

// ───────────────────────── createHero ─────────────────────────
export function createHero(opts = {}) {
  const rootMotion = opts.rootMotion !== false;
  const root = new THREE.Group(); root.name = 'hero';
  const body = new THREE.Group(); body.name = 'body'; root.add(body);
  const B = {};
  const bone = (n, p, x, y, z) => { const g = new THREE.Group(); g.name = n; g.position.set(x, y, z); p.add(g); B[n] = g; return g; };
  bone('hips', body, 0, DIM.hipY, 0);
  bone('spine', B.hips, 0, DIM.spine, 0); bone('chest', B.spine, 0, DIM.chest, 0);
  bone('neck', B.chest, 0, DIM.neck, -0.01); bone('head', B.neck, 0, DIM.head, 0.005);
  for (const s of ['L', 'R']) {
    const sx = s === 'L' ? 1 : -1;
    bone('shoulder' + s, B.chest, sx * DIM.clavX, DIM.clavY, DIM.clavZ);
    bone('upperArm' + s, B['shoulder' + s], sx * DIM.uaX, 0, 0);
    bone('foreArm' + s, B['upperArm' + s], 0, -DIM.ua, 0);
    bone('hand' + s, B['foreArm' + s], 0, -DIM.fa, 0);
    bone('thigh' + s, B.hips, sx * DIM.thX, DIM.thY, 0);
    bone('shin' + s, B['thigh' + s], 0, -DIM.th, 0);
    bone('foot' + s, B['shin' + s], 0, -DIM.sh, 0);
    bone('toe' + s, B['foot' + s], 0, -0.062, 0.108);
  }
  const model = buildModel(B);
  root.add(model.cape.mesh);

  const clips = {}; const compiled = {};
  for (const [n, d] of Object.entries(CLIPS)) { compiled[n] = compileClip(n, d); clips[n] = compiled[n].meta; }
  for (const [n, m] of Object.entries(LOCO_META)) clips[n] = { ...m, hit: null, cancel: 0, iframes: null, move: 0 };

  const listeners = [];
  const emit = (type, clip, extra = {}) => { for (const cb of listeners) cb({ type, clip, ...extra }); };

  // 상태
  let speedT = 0, speed = 0, gaitPhase = 0, idleT = 0;
  let action = null;            // {name, c, t, cur:{L,R}, done}
  let fade = null;              // {from:pose(feetW), dur, t}
  const finalPose = newPose(), workA = newPose(), workB = newPose();
  let hasFinal = false;
  // 보행 발 상태 (월드 고정)
  const gf = {
    L: { side: 'L', st: 'plant', w: V(), yaw: 0, liftP: V(), liftYaw: 0, u: 0, pitch: 0, settle: false, wy: 0 },
    R: { side: 'R', st: 'plant', w: V(), yaw: 0, liftP: V(), liftYaw: 0, u: 0, pitch: 0, settle: false, wy: 0 },
  };
  let gaitInit = false;
  let lastMove = 0;
  const rootQW = () => root.getWorldQuaternion(Q());
  const rootYaw = () => { const e = new THREE.Euler().setFromQuaternion(root.quaternion, 'YXZ'); return e.y; };

  // 월드 ↔ 루트 로컬 (루트 수평 회전만 가정)
  const toLocal = (w, out = V()) => { root.updateWorldMatrix(true, false); return out.copy(w).applyMatrix4(tmpInv.copy(root.matrixWorld).invert()); };
  const toWorld = (l, out = V()) => { root.updateWorldMatrix(true, false); return out.copy(l).applyMatrix4(root.matrixWorld); };
  const tmpInv = new THREE.Matrix4();

  function evalClip(c, t, cur, out) {
    const keys = c.keys; const def = c.def;
    let i = 1; while (i < keys.length - 1 && t > keys[i].t) i++;
    const a = keys[i - 1], b = keys[i];
    const u = clamp((t - a.t) / Math.max(1e-6, b.t - a.t), 0, 1);
    const w = EASE[b.e](u);
    const m = curve(def.rm, t, 0);
    out.hp.lerpVectors(a.hpV, b.hpV, w); out.hp.z -= m;
    for (const k of BONES) out.q[k].slerpQuaternions(a.q[k], b.q[k], w);
    // 칼 팔: 두 키 모두 IK 목표면 목표를 보간(손목은 어깨 중심 구면 호, 칼 방향은 대원 호)해서 매 프레임 풀기
    if (a.swR && b.swR) {
      const sw = toChestSpace(lerpSw(a.swR, b.swR, w), out.q.hips, out.q.spine, out.q.chest, 0);
      sw.hq = out.q.hips.clone().multiply(out.q.spine).multiply(out.q.chest).invert().multiply(Q().slerpQuaternions(a.hqF, b.hqF, w));
      const r = solveArmChest('R', sw, out.q.shoulderR);
      out.q.upperArmR.copy(r.u); out.q.foreArmR.copy(r.f); out.q.handR.copy(r.h);
    }
    const spin = curve(def.spin, t, 0);
    out.spin = spin;
    if (spin) out.q.hips.premultiply(Q().setFromAxisAngle(V(0, 1, 0), spin * D));
    out.grip = lerp(a.grip, b.grip, w); out.glow = lerp(a.glow, b.glow, w); out.sq = lerp(a.sq, b.sq, w);
    // 충전 떨림
    if (def.charge && t > def.charge[0] && t < def.charge[1] + 0.02) {
      const k = smooth(def.charge[0], def.charge[1], t) * 1.4;
      out.q.chest.multiply(Q().setFromEuler(new THREE.Euler(Math.sin(t * 97) * k * D, Math.sin(t * 131) * k * D, 0)));
      out.glow += Math.sin(t * 40) * 0.4 * k;
    }
    // 발
    if (def.feet) for (const s of ['L', 'R']) {
      const fp = evalFoot(c, def.feet[s], t, cur[s], out.hp, spin, m, s);
      out.feet[s].p.copy(fp.p); out.feet[s].q.copy(fp.q); out.feet[s].toe = fp.toe; out._contact = out._contact || {}; out._contact[s] = fp.contact;
    }
    return out;
  }
  // 발 구간 평가 → 루트 로컬
  function segPos(sg, t, cur, hpClip, spin, s) { // 클립 공간 평평 기준 위치·yaw·pitch
    if (sg.p) {
      const p = sg.p === 'cur' ? cur.p : sg.p; const yaw = sg.p === 'cur' ? cur.yaw : (sg.yaw ?? STANCE[s].yaw);
      const y = sg.p === 'cur' ? cur.y : DIM.ankle;
      let pitch = 0;
      if (sg.lift && t > sg.lift[0]) pitch = sg.lift[1] * smooth(sg.lift[0], sg.t[1], t);
      return { flat: V(p[0], y, p[1]), yaw, pitch, raw: false, ground: true };
    }
    if (sg.rel) {
      const r = V(...sg.rel).applyAxisAngle(V(0, 1, 0), spin * D);
      return { flat: hpClip.clone().add(r), yaw: (sg.yaw ?? 0) + spin, pitch: 0, raw: false, ground: false };
    }
    return { flat: V(...sg.raw), q: footQ(sg.q[1], sg.q[0], sg.q[2]), raw: true, ground: false };
  }
  function evalFoot(c, segs, t, cur, hpLocal, spin, m, s) {
    const hpClip = hpLocal.clone(); hpClip.z += m;
    let A = null, Bs = null, inside = null;
    for (let i = 0; i < segs.length; i++) {
      const sg = segs[i];
      if (t >= sg.t[0] && t <= sg.t[1]) { inside = sg; break; }
      if (t < sg.t[0]) { A = segs[i - 1] || null; Bs = sg; break; }
    }
    if (!inside && !Bs) inside = segs[segs.length - 1];
    if (!inside && !A) inside = Bs;
    let flat, q = Q(), contact = false, P = V();
    if (inside) {
      const e = segPos(inside, t, cur, hpClip, spin, s);
      if (e.raw) { P.copy(e.flat); q.copy(e.q); contact = false; }
      else { footFromFlat(e.flat, e.yaw, e.pitch, P, q); contact = e.ground; }
    } else {
      const ea = segPos(A, A.t[1], cur, hpClip, spin, s), eb = segPos(Bs, Bs.t[0], cur, hpClip, spin, s);
      // rel 구간은 현재 골반 기준으로 다시 계산(공중에서 몸 따라감)
      const ea2 = A.rel ? segPos(A, t, cur, hpClip, spin, s) : ea, eb2 = Bs.rel ? segPos(Bs, t, cur, hpClip, spin, s) : eb;
      const u = clamp((t - A.t[1]) / Math.max(1e-6, Bs.t[0] - A.t[1]), 0, 1);
      const w = (A.p && Bs.rel) ? EASE.o(u) : (A.rel && Bs.p) ? EASE.s(u) : EASE.io(u); // 이륙은 빠르게 몸을 따라감
      if (ea2.raw || eb2.raw) {
        const pa = V(), qa = Q(), pb = V(), qb = Q();
        if (ea2.raw) { pa.copy(ea2.flat); qa.copy(ea2.q); } else footFromFlat(ea2.flat, ea2.yaw, ea2.pitch, pa, qa);
        if (eb2.raw) { pb.copy(eb2.flat); qb.copy(eb2.q); } else footFromFlat(eb2.flat, eb2.yaw, eb2.pitch, pb, qb);
        P.lerpVectors(pa, pb, w); q.slerpQuaternions(qa, qb, w);
      } else {
        flat = ea2.flat.clone().lerp(eb2.flat, w);
        const h = Bs.h ?? 0.06;
        if (ea2.ground && eb2.ground) flat.y += h * Math.sin(Math.PI * u);
        else if (ea2.ground || eb2.ground) flat.y += h * 0.5 * Math.sin(Math.PI * u);
        const yaw = lerp(ea2.yaw, eb2.yaw, w);
        // 스윙 중 발끝: 떼는 각에서 → 착지 직전 살짝 들림
        const pitch = lerp(ea2.pitch, -6, EASE.o(u)) * (1 - smooth(0.8, 1, u)) + (ea2.ground && eb2.ground ? 0 : 10 * Math.sin(Math.PI * u));
        footFromFlat(flat, yaw, pitch, P, q);
        if (P.y < DIM.ankle) P.y = DIM.ankle; // 땅 안 뚫게
      }
    }
    const toe = groundFoot(P, q, toeOf(q, inside && inside.raw || (A && (A.raw || Bs.raw))));
    P.z -= m;
    return { p: P, q, contact, toe };
  }

  // ── 절차 보행 ──
  const GAIT = (v) => {
    const r = smooth(2.6, 4.6, v);               // 걷기→달리기 성격
    const T = v < 2.2 ? lerp(1.15, 0.84, clamp(v / 2.2, 0, 1)) : lerp(0.84, 0.6, smooth(2.2, 6, v)) - 0.02 * Math.max(0, v - 6);
    const duty = lerp(0.6, 0.3, r);
    return { r, T, duty, stance: v * T * duty, h: lerp(0.07, 0.2, r) };
  };
  function idleTarget(s) { const st = STANCE[s]; return { p: V(st.x, DIM.ankle, st.z), yaw: st.yaw }; }
  function initGaitFeet() {
    for (const s of ['L', 'R']) {
      const f = gf[s]; const fp = finalPose.feet[s];
      // 현재 발(로컬)에서 평평 기준 추정: 회전에서 yaw만
      const e = new THREE.Euler().setFromQuaternion(fp.q, 'YXZ');
      f.yaw = e.y / D; f.st = 'plant';
      const flat = fp.p.clone(); flat.y = Math.max(DIM.ankle, Math.min(flat.y, DIM.ankle));
      f.w.copy(toWorld(flat)); f.pitch = 0; f.settle = false;
    }
    gaitInit = true;
  }
  function gaitFeet(dt, v, out) {
    if (!gaitInit) initGaitFeet();
    const G = GAIT(Math.max(v, 0.6));
    const moving = v > 0.12;
    if (moving) gaitPhase = (gaitPhase + dt / G.T) % 1;
    for (const s of ['L', 'R']) {
      const f = gf[s]; const off = s === 'R' ? 0 : 0.5; const sx = s === 'L' ? 1 : -1;
      const tgtIdle = idleTarget(s);
      const land = moving ? V(sx * lerp(0.11, 0.085, G.r), DIM.ankle, G.stance * 0.5 + 0.02 + 0.03 * G.r) : tgtIdle.p;
      const landYaw = moving ? sx * lerp(6, 2, G.r) : tgtIdle.yaw;
      let flatLocal = V(), yaw = f.yaw, pitch = 0;
      if (moving) {
        const psi = ((gaitPhase - off) % 1 + 1) % 1;
        const inStance = psi < G.duty;
        if (inStance && f.st === 'swing') { // 착지
          f.st = 'plant'; f.w.copy(toWorld(V(f.cur.x, DIM.ankle, f.cur.z))); f.yaw = landYaw; emit('footstep', v > 4 ? 'run' : 'walk', { side: s });
        } else if (!inStance && f.st === 'plant') { // 떼기
          f.st = 'swing'; f.liftP.copy(toLocal(f.w)); f.liftP.y = DIM.ankle; f.liftYaw = f.yaw; f.liftPitch = f.pitch || 0; f.cur = f.liftP.clone(); f.u = 0;
        }
        if (f.st === 'plant') {
          flatLocal.copy(toLocal(f.w)); flatLocal.y = DIM.ankle; yaw = f.yaw;
          const hl = inStance ? smooth(G.duty * lerp(0.55, 0.35, G.r), G.duty, psi) : 0;
          pitch = hl * lerp(22, 38, G.r);
        } else {
          const u = clamp((psi - G.duty) / (1 - G.duty), 0, 1);
          const we = EASE.s(u);
          flatLocal.lerpVectors(f.liftP, land, we);
          // 달리기: 뒤꿈치를 엉덩이 쪽으로 차올림(초반 높이 + 뒤로 처짐)
          const kick = G.r * Math.sin(Math.PI * Math.pow(u, 0.6));
          flatLocal.y = DIM.ankle + G.h * Math.sin(Math.PI * Math.pow(u, 0.75)) + 0.06 * kick;
          flatLocal.z -= 0.18 * G.r * Math.sin(Math.PI * u) * (1 - u);
          yaw = lerp(f.liftYaw, landYaw, we);
          pitch = lerp(f.liftPitch || lerp(22, 38, G.r), -8 * (1 - G.r), EASE.o(u)) + 25 * G.r * Math.sin(Math.PI * u);
          f.cur = flatLocal.clone();
        }
      } else {
        // 정지: 스윙 중이던 발은 제자리 표준 위치로 내려놓기, 그 뒤 필요하면 한 발씩 정리 스텝
        if (f.st === 'swing' && !f.stopping) { f.stopping = true; f.liftP.copy(f.cur || toLocal(f.w)); f.liftP.y = DIM.ankle; f.liftYaw = yaw; f.u = 0; }
        if (f.st === 'swing' || f.st === 'settle') {
          f.u = Math.min(1, (f.u || 0) + dt / 0.26);
          const we = EASE.s(f.u);
          flatLocal.lerpVectors(f.liftP, tgtIdle.p, we); flatLocal.y = DIM.ankle + 0.07 * Math.sin(Math.PI * f.u);
          yaw = lerp(f.liftYaw, tgtIdle.yaw, we); pitch = lerp(f.liftPitch || 0, 0, we);
          if (f.u >= 1) { f.stopping = false; f.st = 'plant'; f.w.copy(toWorld(tgtIdle.p)); f.yaw = tgtIdle.yaw; f.pitch = 0; emit('footstep', 'idle', { side: s }); }
        } else {
          flatLocal.copy(toLocal(f.w)); flatLocal.y = DIM.ankle; yaw = f.yaw;
        }
      }
      if (f.st !== 'swing' && f.st !== 'settle' || moving) f.pitch = pitch;
      const P = V(), q = Q(); footFromFlat(flatLocal, yaw, pitch, P, q);
      out.feet[s].toe = groundFoot(P, q, toeOf(q, false));
      out.feet[s].p.copy(P); out.feet[s].q.copy(q);
      out._contact = out._contact || {}; out._contact[s] = (f.st === 'plant');
    }
    if (!moving) { // 정리 스텝: 한 번에 한 발
      const busy = gf.L.st !== 'plant' || gf.R.st !== 'plant';
      if (!busy) {
        let worst = null, wd = 0.1;
        for (const s of ['L', 'R']) {
          const lp = toLocal(gf[s].w); const t = idleTarget(s);
          const d = Math.hypot(lp.x - t.p.x, lp.z - t.p.z) + Math.abs(gf[s].yaw - t.yaw) * 0.004;
          if (d > wd) { wd = d; worst = s; }
        }
        if (worst) { const f = gf[worst]; f.st = 'settle'; f.u = 0; f.liftP.copy(toLocal(f.w)); f.liftP.y = DIM.ankle; f.liftYaw = f.yaw; f.liftPitch = 0; }
      }
    }
  }
  // 보행 상체
  const gaitBody = (v, ph, out) => {
    const G = GAIT(Math.max(v, 0.6)); const r = G.r; const vv = clamp(v / 6, 0, 1.3);
    const c = Math.cos(2 * Math.PI * ph), s2 = Math.sin(2 * Math.PI * ph);
    const bobW = -Math.cos(4 * Math.PI * ph), bobR = -Math.cos(4 * Math.PI * (ph - G.duty * 0.5));
    const y = lerp(0.875 + 0.022 * bobW, 0.815 + 0.045 * -bobR, r) - 0.02 * vv;
    out.hp.set(lerp(0.018, 0.008, r) * Math.sin(2 * Math.PI * ph + 0.6), y, 0.03 * vv);
    const lean = lerp(5, 17, r) + 4 * vv;
    const yawA = lerp(7, 11, r);
    const hr = [lean * 0.55, -yawA * c, lerp(3.5, 2, r) * s2];
    const sp = [lean * 0.25, yawA * 0.5 * c, -hr[2] * 0.5];
    const ch = [lean * 0.25 - 2 * r * bobR, yawA * 0.9 * c, -hr[2] * 0.4];
    const hd = [-lean * 0.75, -yawA * 0.35 * c, 0];
    out.q.hips.copy(eT(hr)); out.q.spine.copy(eT(sp)); out.q.chest.copy(eT(ch)); out.q.neck.copy(eT([-3, 0, 0])); out.q.head.copy(eT(hd));
    // 왼팔: 크게 흔듦(R발 앞 = φ0 → 왼팔 앞)
    const A = lerp(26, 62, r), elbow = lerp(30, 88, r);
    out.q.shoulderL.copy(eL([-4 * c * r, 0, 2], false));
    out.q.upperArmL.copy(eL([-A * c - 4, -10, lerp(10, 16, r)], false));
    out.q.foreArmL.copy(eL([-elbow - 18 * Math.max(0, c) * (1 + r), 0, 0], false));
    out.q.handL.copy(eL([0, 0, -8], false));
    // 오른팔: 걷기=칼 앞 아래, 달리기=칼을 뒤로 끌기
    out.q.shoulderR.copy(eL([3 * c * r, 0, 2], true));
    const swW = { p: [-0.25 + 0.01 * c, -0.2, 0.2 - 0.06 * c], d: [-0.22, -0.4, 0.89] };
    const swR = { p: [-0.3, -0.28 + 0.03 * c, -0.2 + 0.05 * c], d: [-0.22, -0.32, -0.92], pole: [-0.6, -0.2, -0.75] };
    const sa = solveArmChest('R', swW, out.q.shoulderR), sb = solveArmChest('R', swR, out.q.shoulderR);
    out.q.upperArmR.slerpQuaternions(sa.u, sb.u, r); out.q.foreArmR.slerpQuaternions(sa.f, sb.f, r); out.q.handR.slerpQuaternions(sa.h, sb.h, r);
    out.grip = 0; out.glow = 1; out.sq = 1 - 0.025 * r * Math.max(0, bobR);
  };

  // 최종 포즈 → 뼈 + IK
  const qInvTmp = Q(), wq = Q(), tmpV = V(), tmpV2 = V();
  const headLag = { q: Q(), init: false };
  function applyPose(p, dt) {
    B.hips.position.copy(p.hp);
    for (const k of BONES) B[k].quaternion.copy(p.q[k]);
    // 머리 따라오기(살짝 늦게)
    if (!headLag.init || dt <= 0) { headLag.q.copy(p.q.head); headLag.init = true; }
    else { headLag.q.slerp(p.q.head, 1 - Math.exp(-dt * 26)); B.head.quaternion.copy(headLag.q); }
    body.scale.set(1, 1, 1);
    root.updateWorldMatrix(true, true);
    const rq = root.getWorldQuaternion(Q());
    const sxz = 1 / Math.sqrt(p.sq), sy = p.sq;
    const hipsQW = B.hips.getWorldQuaternion(Q());
    for (const s of ['L', 'R']) {
      const fp = p.feet[s];
      const tgtL = V(fp.p.x / sxz, fp.p.y / sy, fp.p.z / sxz);
      const T = root.localToWorld(tgtL.clone());
      const H = B['thigh' + s].getWorldPosition(V());
      // 공중 발: 다리 길이 넘으면 엉덩이 쪽으로 당김(몸을 따라 뜸). 디딘 발은 그대로
      if (!(p._contact && p._contact[s])) { const dd = T.distanceTo(H), mx = (DIM.th + DIM.sh) * 0.985; if (dd > mx) T.sub(H).multiplyScalar(mx / dd).add(H); }
      const fq = rq.clone().multiply(fp.q);
      const fwd = V(0, 0, 1).applyQuaternion(fq); fwd.y = 0;
      const pel = V(0, 0, 1).applyQuaternion(hipsQW);
      const pole = fwd.lengthSq() > 1e-4 ? fwd.normalize().multiplyScalar(0.6).add(pel.multiplyScalar(0.5)) : pel;
      pole.add(V(s === 'L' ? 0.12 : -0.12, 0, 0).applyQuaternion(rq)).normalize();
      const r = twoBone(H, T, DIM.th, DIM.sh, pole);
      const { qU, qF } = legBases(H, r.E, r.W, r.n);
      B['thigh' + s].quaternion.copy(hipsQW.clone().invert().multiply(qU));
      B['shin' + s].quaternion.copy(qU.clone().invert().multiply(qF));
      B['foot' + s].quaternion.copy(qF.clone().invert().multiply(fq));
      // 발끝: 뒤꿈치 들면 발가락은 바닥에 평평하게
      B['toe' + s].rotation.set(fp.toe || 0, 0, 0);
      p._reach = p._reach || {}; p._reach[s] = r.reach;
    }
    root.updateWorldMatrix(true, true);
    // 칼끝이 땅을 뚫으면 손목에서 칼을 들어올림 (블렌딩 중에도 안전)
    {
      const hw = B.handR.getWorldPosition(V()); const hq = B.handR.getWorldQuaternion(Q());
      const base = FIST.clone().applyQuaternion(hq).add(hw);
      const dir = V(0, 0, 1).applyQuaternion(hq); const L = BLADE1 + 0.012;
      const tipY = base.y + dir.y * L, floor = root.getWorldPosition(V()).y + 0.012; // 땅 = 루트 높이
      if (tipY < floor) {
        const want = clamp((floor - base.y) / L, -1, 1);
        const horiz = V(dir.x, 0, dir.z); if (horiz.lengthSq() < 1e-6) horiz.set(0, 0, 1).applyQuaternion(rootQW());
        horiz.normalize();
        const nd = horiz.multiplyScalar(Math.sqrt(1 - want * want)).add(V(0, want, 0));
        const fix = Q().setFromUnitVectors(dir, nd);
        const pq = B.foreArmR.getWorldQuaternion(Q());
        B.handR.quaternion.copy(pq.invert().multiply(fix.multiply(hq)));
        root.updateWorldMatrix(true, true);
      }
    }
    // 왼손 두손 쥐기 IK
    if (p.grip > 0.01) {
      const hq = B.handR.getWorldQuaternion(Q());
      const gripW = FIST.clone().add(V(0, 0, -0.095)).applyQuaternion(hq).add(B.handR.getWorldPosition(V()));
      const hqL = hq.clone(); // 손 방향 같게 (주먹 대칭)
      const wristW = gripW.clone().sub(FIST.clone().applyQuaternion(hqL));
      const Sw = B.upperArmL.getWorldPosition(V());
      const chq = B.chest.getWorldQuaternion(Q());
      const pole = V(0.8, -0.5, -0.4).applyQuaternion(chq).normalize();
      const r = twoBone(Sw, wristW, DIM.ua, DIM.fa, pole);
      const { qU, qF } = armBases(Sw, r.E, r.W, r.n);
      const shq = B.shoulderL.getWorldQuaternion(Q());
      const uL = shq.clone().invert().multiply(qU), fL = qU.clone().invert().multiply(qF), hL = qF.clone().invert().multiply(hqL);
      B.upperArmL.quaternion.slerp(uL, p.grip); B.foreArmL.quaternion.slerp(fL, p.grip); B.handL.quaternion.slerp(hL, p.grip);
    }
    // 앞치마·태싯: 허벅지 따라
    const flex = s => { const e = new THREE.Euler().setFromQuaternion(B['thigh' + s].quaternion, 'XZY'); return e.x; };
    const fl = flex('L'), fr = flex('R');
    model.tabard.rotation.x = clamp(Math.min(fl, fr), -1.6, 0.4) * 0.85;
    for (const t of model.tassets) { const f = t.side > 0 ? fl : fr; t.piv.rotation.x = clamp(f, -1.7, 0.6) * 0.7; }
    body.scale.set(sxz, sy, sxz);
    root.updateWorldMatrix(true, true);
    for (const m of model.runeMats) m.color.setHex(PAL.rune).multiplyScalar(m.userData.k * (0.55 + 0.45 * p.glow));
  }

  // ── 2차 움직임: 망토 ──
  const capeTmp = { anchorsL: [] };
  function capeAnchors() { // 가슴 로컬 고정점 → 월드
    const out = [];
    for (let c = 0; c < CAPE_C; c++) { const u = c / (CAPE_C - 1) - 0.5; out.push(B.chest.localToWorld(V(u * 0.40, 0.2 - Math.abs(u) * 0.04, -0.125 - (0.25 - u * u) * 0.08))); }
    return out;
  }
  function capeRest(c, r, anc) { const u = c / (CAPE_C - 1) - 0.5; const a = anc[c]; return a.clone().add(toWorldDir(V(u * 0.24 * r / (CAPE_R - 1) * 2, -r * CAPE_SEG, -0.02 * r))); }
  const toWorldDir = v => v.applyQuaternion(root.getWorldQuaternion(Q()));
  function capeStep(dt) {
    const C = model.cape; const anc = capeAnchors();
    if (!C.init || dt <= 0 || dt > 0.5) {
      for (let r = 0; r < CAPE_R; r++) for (let c = 0; c < CAPE_C; c++) { const i = C.id(c, r); C.P[i].copy(r === 0 ? anc[c] : capeRest(c, r, anc)); C.O[i].copy(C.P[i]); }
      C.init = true; C.prevAnc = anc.map(a => a.clone());
      writeCape(); return;
    }
    const h = 1 / 120; C.acc += dt; let n = 0;
    const prev = C.prevAnc;
    while (C.acc >= h && n < 12) {
      C.acc -= h; n++;
      const f = Math.min(1, (n * h) / Math.max(dt, h));
      // 몸 충돌용 구
      const sph = [
        [B.chest.localToWorld(V(0, 0.08, -0.01)), 0.15], [B.spine.localToWorld(V(0, 0.04, 0)), 0.14], [B.hips.localToWorld(V(0, -0.03, 0)), 0.15],
        [B.thighL.localToWorld(V(0, -0.16, 0)), 0.1], [B.thighR.localToWorld(V(0, -0.16, 0)), 0.1],
        [B.shinL.localToWorld(V(0, -0.1, 0)), 0.08], [B.shinR.localToWorld(V(0, -0.1, 0)), 0.08],
        [B.head.localToWorld(V(0, 0.12, 0)), 0.13],
      ];
      const chInv = B.chest.matrixWorld.clone().invert();
      const ancTop = Math.max(...anc.map(a => a.y));
      const hpos = B.hips.getWorldPosition(V()); const hfwd = V(0, 0, 1).applyQuaternion(B.hips.getWorldQuaternion(Q()));
      const t = performanceT + n * h;
      for (let r = 0; r < CAPE_R; r++) for (let c = 0; c < CAPE_C; c++) {
        const i = C.id(c, r); const P = C.P[i], O = C.O[i];
        if (r === 0) { O.copy(P); P.lerpVectors(prev[c], anc[c], f); continue; }
        let vx = (P.x - O.x), vy = (P.y - O.y), vz = (P.z - O.z);
        const vl = Math.hypot(vx, vy, vz), vmax = 0.12; if (vl > vmax) { vx *= vmax / vl; vy *= vmax / vl; vz *= vmax / vl; } // 14m/s 상한
        const damp = 0.98;
        const wind = 0.25 * Math.sin(t * 1.7 + c * 0.7 + r * 0.4) + 0.12 * Math.sin(t * 3.1 + r);
        O.copy(P);
        P.x += vx * damp + wind * h * h * 2.0;
        P.y += vy * damp - 9.8 * h * h;
        P.z += vz * damp + wind * h * h * -3.0;
      }
      for (let it = 0; it < 4; it++) {
        for (let r = 0; r < CAPE_R; r++) for (let c = 0; c < CAPE_C; c++) {
          const i = C.id(c, r);
          if (c < CAPE_C - 1) constrain(C, i, C.id(c + 1, r), restW(r), r === 0);
          if (r < CAPE_R - 1) constrain(C, i, C.id(c, r + 1), CAPE_SEG, r === 0);
          if (r < CAPE_R - 1 && c < CAPE_C - 1) { constrain(C, i, C.id(c + 1, r + 1), Math.hypot(CAPE_SEG, restW(r)), r === 0); constrain(C, C.id(c + 1, r), C.id(c, r + 1), Math.hypot(CAPE_SEG, restW(r)), r === 0); }
          if (r < CAPE_R - 2) constrain(C, i, C.id(c, r + 2), CAPE_SEG * 2 * 0.97, r === 0, 0.55);
          if (c < CAPE_C - 2) constrain(C, i, C.id(c + 2, r), restW(r) * 2 * 0.97, r === 0, 0.4);
        }
        for (let r = 1; r < CAPE_R; r++) for (let c = 0; c < CAPE_C; c++) {
          const P = C.P[C.id(c, r)];
          for (const [cs, rad] of sph) { tmpV.subVectors(P, cs); const d = tmpV.length(); if (d < rad) P.addScaledVector(tmpV, (rad - d) / Math.max(d, 1e-5)); }
          // 가슴 로컬에서: 어깨선 위로 못 올라가고, 위쪽 줄은 등 뒤에 머묾
          tmpV.copy(P).applyMatrix4(chInv);
          let moved = false;
          const ymax = 0.17 - r * 0.015; if (tmpV.y > ymax) { tmpV.y = ymax; moved = true; }
          if (r <= 3) { const lim = -0.1 + r * 0.02; if (tmpV.z > lim) { tmpV.z = lim; moved = true; } }
          if (moved) P.copy(tmpV.applyMatrix4(B.chest.matrixWorld));
          const yCap = ancTop + 0.05 - r * 0.035; if (P.y > yCap) P.y = yCap; // 월드에서도 어깨 위로 크게 솟지 않게
          tmpV.subVectors(P, hpos); const dzh = tmpV.dot(hfwd); if (r >= 2 && dzh > -0.04 && P.y > hpos.y - 0.25) P.addScaledVector(hfwd, -0.04 - dzh);
          if (P.y < 0.025) P.y = 0.025;
        }
      }
    }
    C.prevAnc = anc.map(a => a.clone());
    writeCape();
  }
  const restW = r => 0.40 / (CAPE_C - 1) * (1 + 0.6 * r / (CAPE_R - 1));
  function constrain(C, i, j, rest, pinI, k = 1) {
    const a = C.P[i], b = C.P[j]; tmpV2.subVectors(b, a); const d = tmpV2.length(); if (d < 1e-6) return;
    const diff = (d - rest) / d * k;
    if (pinI) { b.addScaledVector(tmpV2, -diff); }
    else { a.addScaledVector(tmpV2, diff * 0.5); b.addScaledVector(tmpV2, -diff * 0.5); }
  }
  function writeCape() {
    const C = model.cape; const g = C.mesh.geometry; const pos = g.attributes.position;
    root.updateWorldMatrix(true, false); tmpInv.copy(root.matrixWorld).invert();
    const L = C.P.map(p => p.clone().applyMatrix4(tmpInv));
    const chestL = B.chest.getWorldPosition(V()).applyMatrix4(tmpInv);
    const th = 0.011;
    const NS = []; let sgn = 0;
    for (let r = 0; r < CAPE_R; r++) for (let c = 0; c < CAPE_C; c++) {
      const i = C.id(c, r);
      const pc = L[C.id(Math.min(c + 1, CAPE_C - 1), r)].clone().sub(L[C.id(Math.max(c - 1, 0), r)]);
      const pr = L[C.id(c, Math.min(r + 1, CAPE_R - 1))].clone().sub(L[C.id(c, Math.max(r - 1, 0))]);
      const n = pc.cross(pr).normalize(); NS[i] = n;
      const away = L[i].clone().sub(chestL); away.y = 0; sgn += n.dot(away);
    }
    for (let r = 0; r < CAPE_R; r++) for (let c = 0; c < CAPE_C; c++) {
      const i = C.id(c, r); const n = NS[i]; // 위상 기준 법선(뒤집지 않음: 겉=진홍, 안=어두운 안감)
      if (!C.F) C.F = []; if (!C.F[i]) C.F[i] = V();
      // 아트: 주름(열마다 앞뒤로) + 제비꼬리 밑단(마지막 줄 가운데를 끌어올림)
      const P0 = L[i].clone();
      if (r === CAPE_R - 1) P0.lerp(L[C.id(c, r - 1)], CAPE_HEM[c]);
      const pl = CAPE_PLEAT[c] * 0.028 * Math.pow(r / (CAPE_R - 1), 0.7);
      P0.addScaledVector(n, pl);
      C.F[i].copy(P0);
      pos.setXYZ(i, P0.x + n.x * th, P0.y + n.y * th, P0.z + n.z * th);
      pos.setXYZ(C.N + i, P0.x - n.x * th, P0.y - n.y * th, P0.z - n.z * th);
    }
    pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    const og = C.ol.geometry; const op = og.attributes.position; const nn = g.attributes.normal;
    for (let i = 0; i < pos.count; i++) op.setXYZ(i, pos.getX(i) + nn.getX(i) * 0.018, pos.getY(i) + nn.getY(i) * 0.018, pos.getZ(i) + nn.getZ(i) * 0.018);
    op.needsUpdate = true; og.computeBoundingSphere();
    { // 금테 띠
      const tp = C.trim.geometry.attributes.position; const K = C.perim.length; const e = th + 0.0018, w = 0.024; const q = V(), m = V();
      C.perim.forEach(([c, r, inn], k) => {
        const i = C.id(c, r); const P0 = C.F[i]; const n = NS[i]; q.copy(C.F[inn]).sub(P0); q.multiplyScalar(Math.min(0.9, w / Math.max(q.length(), 1e-4))).add(P0);
        for (let f = 0; f < 2; f++) { const sg = f ? -e : e; const o = f * K * 2;
          tp.setXYZ(o + 2 * k, P0.x + n.x * sg, P0.y + n.y * sg, P0.z + n.z * sg); tp.setXYZ(o + 2 * k + 1, q.x + n.x * sg, q.y + n.y * sg, q.z + n.z * sg); }
      });
      tp.needsUpdate = true;
      if (!C.trimFixed) { // 겉면 띠가 법선(+n) 쪽을 보게 감기 방향 한 번 맞춤
        const ix = C.trim.geometry.index; const a = V().fromBufferAttribute(tp, ix.getX(0)), b = V().fromBufferAttribute(tp, ix.getX(1)), c = V().fromBufferAttribute(tp, ix.getX(2));
        const nn = b.clone().sub(a).cross(c.clone().sub(a)); const i0 = C.id(C.perim[0][0], C.perim[0][1]);
        if (nn.dot(NS[i0]) < 0) { for (let t = 0; t < ix.count; t += 3) { const x = ix.getX(t + 1); ix.setX(t + 1, ix.getX(t + 2)); ix.setX(t + 2, x); } ix.needsUpdate = true; }
        C.trimFixed = true;
      }
      C.trim.geometry.computeVertexNormals(); C.trim.geometry.computeBoundingSphere();
    }
  }
  // ── 2차 움직임: 머리카락 스프링 ──
  const hairS = { prevP: null, prevV: V() };
  function hairStep(dt) {
    const hp = B.head.getWorldPosition(V());
    if (!hairS.prevP || dt <= 0) { hairS.prevP = hp.clone(); hairS.prevV.set(0, 0, 0); return; }
    const vel = hp.clone().sub(hairS.prevP).divideScalar(dt);
    const acc = vel.clone().sub(hairS.prevV).divideScalar(dt);
    hairS.prevP.copy(hp); hairS.prevV.copy(vel);
    const hq = B.head.getWorldQuaternion(Q()).invert();
    const aL = acc.applyQuaternion(hq); aL.clampLength(0, 60);
    const vL = vel.clone().applyQuaternion(hq);
    for (const L of model.locks) {
      const K = 260, Cd = 14, G = 0.0028 * L.k * 10;
      const fx = -K * L.ax - Cd * L.vx + aL.z * G * 6 + vL.z * 0.4 * G * 6;   // 앞뒤 가속 → x축 회전
      const fz = -K * L.az - Cd * L.vz - aL.x * G * 6 - vL.x * 0.4 * G * 6;
      L.vx += fx * dt; L.vz += fz * dt; L.ax += L.vx * dt; L.az += L.vz * dt;
      L.ax = clamp(L.ax, -0.5, 0.5); L.az = clamp(L.az, -0.5, 0.5);
      L.piv.quaternion.copy(Q().setFromEuler(new THREE.Euler(L.ax, 0, L.az))).multiply(L.base);
    }
  }

  let performanceT = 0;
  const hero = {
    root, body, bones: B, clips, model,
    get rootMotion() { return rootMotion; },
    onEvent(cb) { listeners.push(cb); return () => { const i = listeners.indexOf(cb); if (i >= 0) listeners.splice(i, 1); }; },
    setLocomotion(v) { speedT = Math.max(0, v); },
    play(name, o = {}) {
      if (LOCO_META[name]) { hero.setLocomotion(LOCO_META[name].speed || 0); if (action && !(action.c.meta.end && action.done)) endAction(o.fade ?? 0.12); return; }
      const c = compiled[name]; if (!c) throw new Error('unknown clip ' + name);
      if (action && action.c.meta.end && action.done && name !== 'victory') { /* 죽은 뒤: 다시 살리기만 허용 */ }
      freeze(o.fade ?? 0.08);
      const cur = {};
      for (const s of ['L', 'R']) {
        const fp = finalPose.feet[s]; const e = new THREE.Euler().setFromQuaternion(fp.q, 'YXZ');
        // 듦각 제거한 평평 기준으로 되돌림
        const flat = fp.p.clone(); const pitch = e.x / D;
        if (Math.abs(pitch) > 0.5 && Math.abs(pitch) < 80) { const piv = (pitch > 0 ? BALL : HEEL).clone(); const off = piv.clone().negate().applyQuaternion(Q().setFromAxisAngle(V(1, 0, 0), pitch * D)).add(piv); flat.sub(off.applyQuaternion(Q().setFromAxisAngle(V(0, 1, 0), e.y))); }
        cur[s] = { p: [flat.x, flat.z], y: clamp(flat.y, DIM.ankle, DIM.ankle), yaw: e.y / D };
      }
      action = { name, c, t: 0, cur, done: false, hitOn: false, charge: o.charge || 0, held: 0 };
      gaitInit = false;
    },
    update(dt) {
      performanceT += dt;
      speed += (speedT - speed) * (1 - Math.exp(-dt * 9));
      if (Math.abs(speedT - speed) < 0.01) speed = speedT;
      let pose = workA;
      if (action) {
        const c = action.c; const m = c.meta; const t0 = action.t;
        let t1 = t0 + dt;
        if (m.charge && action.held < action.charge && t1 > m.charge[1]) { action.held += t1 - m.charge[1]; t1 = m.charge[1]; if (action.held >= action.charge) { t1 = m.charge[1] + (action.held - action.charge); } }
        if (t1 > m.dur) t1 = m.dur;
        // 루트 모션
        const dm = curve(c.def.rm, t1, 0) - curve(c.def.rm, t0, 0);
        lastMove = dm;
        if (rootMotion && dm) root.translateZ(dm);
        action.t = t1;
        // 이벤트
        if (m.hit) { if (t0 < m.hit[0] && t1 >= m.hit[0] || (t0 === 0 && m.hit[0] === 0)) emit('hit-start', action.name); if (t0 < m.hit[1] && t1 >= m.hit[1]) emit('hit-end', action.name); }
        if (m.impact !== undefined && t0 < m.impact && t1 >= m.impact) emit('impact', action.name);
        if (m.release !== undefined && t0 < m.release && t1 >= m.release) emit('release', action.name);
        for (const s of ['L', 'R']) for (const sg of c.def.feet[s]) if (sg.p && sg.p !== 'cur' && t0 < sg.t[0] && t1 >= sg.t[0]) emit('footstep', action.name, { side: s });
        evalClip(c, action.t, action.cur, pose);
        if (action.t >= m.dur) {
          if (m.end) { action.done = true; }
          else if (!m.loop) { copyPose(finalPose, pose); finalPose._contact = pose._contact; endAction(0.16); pose = locoPose(dt); }
        }
      } else pose = locoPose(dt);
      // 페이드
      if (fade) {
        fade.t += dt; const w = EASE.s(clamp(fade.t / fade.dur, 0, 1));
        const from = fade.from;
        for (const s of ['L', 'R']) from.feet[s].p.copy(toLocal(fade.fw[s]));
        blendPose(workB, from, pose, w); workB._contact = pose._contact; pose = workB;
        if (fade.t >= fade.dur) fade = null;
      }
      copyPose(finalPose, pose); finalPose._contact = pose._contact; hasFinal = true;
      applyPose(finalPose, dt);
      capeStep(dt); hairStep(dt);
      return hero;
    },
    state() {
      if (!action) {
        const name = speed < 0.15 ? 'idle' : speed < 4 ? 'walk' : 'run';
        return { clip: name, t: name === 'idle' ? idleT : gaitPhase, phase: 'recover', done: false, canCancel: true, iframes: false, speed };
      }
      const m = action.c.meta; const t = action.t;
      let phase = 'recover';
      const win = m.hit || m.iframes || m.parry || (m.release !== undefined ? [m.release - 0.03, m.release + 0.05] : null);
      if (win) phase = t < win[0] ? 'windup' : t <= win[1] ? 'active' : 'recover';
      return { clip: action.name, t, phase, done: action.done || t >= m.dur, canCancel: t >= m.cancel, iframes: !!(m.iframes && t >= m.iframes[0] && t <= m.iframes[1]), parrying: !!(m.parry && t >= m.parry[0] && t <= m.parry[1]), move: lastMove };
    },
    swordTip(v = V()) { return B.handR.localToWorld(v.copy(FIST).add(V(0, 0, BLADE1))); },
    swordBase(v = V()) { return B.handR.localToWorld(v.copy(FIST).add(V(0, 0, BLADE0))); },
    // 디버그·검사용
    _debug: () => ({ pose: finalPose, gaitFeet: gf, action, speed, contact: finalPose._contact, compiled }),
  };
  function freeze(dur) {
    if (!hasFinal) { fade = null; return; }
    const from = copyPose(newPose(), finalPose);
    fade = { from, fw: { L: toWorld(finalPose.feet.L.p), R: toWorld(finalPose.feet.R.p) }, dur, t: 0 };
  }
  function endAction(fd) {
    if (action && action.hitOn) { }
    freeze(fd);
    action = null; gaitInit = false;
  }
  function locoPose(dt) {
    idleT = (idleT + dt) % CLIPS.idle.dur;
    const out = workA;
    evalClip(compiled.idle, idleT, { L: { p: [0, 0], y: DIM.ankle, yaw: 0 }, R: { p: [0, 0], y: DIM.ankle, yaw: 0 } }, out);
    const wv = smooth(0.05, 0.9, speed);
    if (wv > 0) { const g = workB; gaitBody(Math.max(speed, 0.3), gaitPhase, g); blendPose(out, out, g, wv); }
    gaitFeet(dt, speed, out);
    return out;
  }
  // 초기 포즈
  {
    const p = workA; evalClip(compiled.idle, 0, { L: { p: [STANCE.L.x, STANCE.L.z], y: DIM.ankle, yaw: STANCE.L.yaw }, R: { p: [STANCE.R.x, STANCE.R.z], y: DIM.ankle, yaw: STANCE.R.yaw } }, p);
    for (const s of ['L', 'R']) { const t = idleTarget(s); footFromFlat(t.p, t.yaw, 0, p.feet[s].p, p.feet[s].q); }
    copyPose(finalPose, p); hasFinal = true; applyPose(finalPose, 0); initGaitFeet(); capeStep(0); hairStep(0);
  }
  return hero;
}
export const HERO_CLIPS = Object.keys(CLIPS).concat(Object.keys(LOCO_META));
export const _internal = { CLIPS, BASE, DIM, solveArmChest, eL, eT };
