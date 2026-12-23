// 적·보스 리그와 모든 동작 (크리처 애니메이터 소유 파일)
// createEnemy(type) — type: 'skeleton' | 'brute' | 'wraith' | 'golem'
// 원점=발바닥, 정면 +Z, 렌더러 없이 Node에서도 동작. 재질은 toon()/glow()/outline()/PAL 만 사용.
//
// 동작 메타데이터(clips[name]):
//   dur 초, loop, windup:[t0,t1] 예고 자세 구간, hit:[t0,t1] 판정 구간, recover 판정 뒤 회복 초,
//   move 루트 이동(m, 정면 방향; 엔진이 consumeRootMotion()으로 받아 적용), shape 판정 모양
//   {type:'arc',range,angle(도)} | {type:'circle',r,offset} | {type:'line',len,width} | {type:'projectile',speed}
//   offset = 판정 중심이 정면으로 떨어진 거리(m). impact/release = 해당 이벤트 시각.
// 이벤트: windup-start, hit-start, hit-end, impact, release, footstep, dead
import * as THREE from 'three';
import { toon, glow, outline, PAL } from './toon.js';

const D2R = Math.PI / 180;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, u) => a + (b - a) * u;
const smooth = u => u * u * (3 - 2 * u);
function rng(seed) { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
// 팔레트 파생 색(어둡게/밝게/섞기)
export function shade(hex, k) { return new THREE.Color(hex).multiplyScalar(k).getHex(); }
export function mix(a, b, u) { return new THREE.Color(a).lerp(new THREE.Color(b), u).getHex(); }
const OUT_COL = 0x0d0a14;

// ───────────────────────── 기하 도우미 ─────────────────────────
const V2 = (r, y) => new THREE.Vector2(Math.max(r, 1e-4), y);
export function latheG(pts, seg = 8, phi0 = 0, phiLen = Math.PI * 2) { return new THREE.LatheGeometry(pts.map(([r, y]) => V2(r, y)), seg, phi0, phiLen); }
// 둥근(모깎은) 상자: seg=2 → 모서리 깎인 베벨 상자 48 tris
export function rbox(w, h, d, r = 0.02, seg = 2) {
  const g = new THREE.BoxGeometry(w, h, d, seg, seg, seg);
  const p = g.attributes.position, v = new THREE.Vector3(), c = new THREE.Vector3();
  const hw = Math.max(w / 2 - r, 0), hh = Math.max(h / 2 - r, 0), hd = Math.max(d / 2 - r, 0);
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i); c.set(clamp(v.x, -hw, hw), clamp(v.y, -hh, hh), clamp(v.z, -hd, hd));
    const n = v.clone().sub(c); if (n.lengthSq() > 1e-12) { n.setLength(r); v.copy(c).add(n); }
    p.setXYZ(i, v.x, v.y, v.z);
  }
  g.computeVertexNormals(); return g;
}
// 마디 있는 뼈(길이 방향 -Y, 원점=위 관절)
export function boneG(len, r = 0.03, seg = 6) {
  const k = r * 1.55;
  return latheG([[0, 0.01], [k, -len * 0.05], [r * 0.8, -len * 0.25], [r * 0.75, -len * 0.7], [k, -len * 0.95], [0, -len - 0.01]], seg);
}
// 바위: 이십면체 지터(같은 꼭짓점은 같은 변위 → 틈 없음), 각진 면
export function rockG(r, detail, seed, sx = 1, sy = 1, sz = 1, amt = 0.22) {
  const g = new THREE.IcosahedronGeometry(r, detail);
  const p = g.attributes.position, R = rng(seed * 7919 + 17), map = new Map();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i), key = `${Math.round(x * 1e4)},${Math.round(y * 1e4)},${Math.round(z * 1e4)}`;
    let k = map.get(key); if (k === undefined) { k = 1 + (R() * 2 - 1) * amt; map.set(key, k); }
    p.setXYZ(i, x * k * sx, y * k * sy, z * k * sz);
  }
  g.computeVertexNormals(); return g;
}
// 2D 외곽선 압출(칼날 등): pts [[x,y]], XY 평면, 두께 z
export function extrudeG(pts, depth, bevel = 0.006) {
  const s = new THREE.Shape(); s.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) s.lineTo(pts[i][0], pts[i][1]); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 1, curveSegments: 2 });
  g.translate(0, 0, -depth / 2); g.computeVertexNormals(); return g;
}
const capG = (r, len, cap = 2, rad = 6) => new THREE.CapsuleGeometry(r, len, cap, rad, 1);
const cylG = (rt, rb, h, rad = 6) => new THREE.CylinderGeometry(rt, rb, h, rad, 1);
const sphG = (r, w = 8, h = 6) => new THREE.SphereGeometry(r, w, h);
// 외곽선 헐용 용접(같은 위치 꼭짓점 합치기) → 부드러운 법선
function weld(g) {
  const p = g.attributes.position, idx = g.index ? g.index.array : null, n = idx ? idx.length : p.count;
  const map = new Map(), pos = [], ind = [];
  for (let k = 0; k < n; k++) {
    const i = idx ? idx[k] : k, x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const key = `${Math.round(x * 2e3)},${Math.round(y * 2e3)},${Math.round(z * 2e3)}`;
    let j = map.get(key); if (j === undefined) { j = pos.length / 3; pos.push(x, y, z); map.set(key, j); } ind.push(j);
  }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); o.setIndex(ind); return o;
}
function mergeG(list, withNormals = true) { // list: [{g, m:Matrix4}]
  const P = [], N = [], nm = new THREE.Matrix3(), v = new THREE.Vector3();
  for (const { g, m } of list) {
    const gg = g.index ? g.toNonIndexed() : g; if (withNormals && !gg.attributes.normal) gg.computeVertexNormals();
    const p = gg.attributes.position, nn = gg.attributes.normal; nm.getNormalMatrix(m);
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(m); P.push(v.x, v.y, v.z);
      if (withNormals) { v.fromBufferAttribute(nn, i).applyMatrix3(nm).normalize(); N.push(v.x, v.y, v.z); }
    }
  }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  if (withNormals) o.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  return o;
}
const M4 = (p = [0, 0, 0], r = [0, 0, 0], s = 1) => new THREE.Matrix4().compose(new THREE.Vector3(...p), new THREE.Quaternion().setFromEuler(new THREE.Euler(r[0] * D2R, r[1] * D2R, r[2] * D2R, 'XYZ')), Array.isArray(s) ? new THREE.Vector3(...s) : new THREE.Vector3(s, s, s));

// ───────────────────────── 이징 ─────────────────────────
const EASE = {
  l: u => u, s: smooth, i: u => u * u * u, o: u => 1 - (1 - u) ** 3, i2: u => u * u, o2: u => 1 - (1 - u) ** 2,
  h: u => (u < 1 ? 0 : 1), b: u => { const c = 1.9; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2; }, // 과하게 넘었다 돌아옴
};
const DEF = { ik: 1, scale: 1 }; // 기본값이 0이 아닌 채널

// 채널 사전: 관절이름 → [rx,ry,rz] 도, hipsP [x,y,z] m, fL/fR [x,y,z] (지면 공간, mv 보정), fLa/fRa 발 앞뒤 기울기(도), mv 루트 이동(m), 그 밖 숫자 채널
function lerpCh(a, b, u, name) {
  if (a === undefined && b === undefined) return undefined;
  if (Array.isArray(a) || Array.isArray(b)) {
    const A = a || [0, 0, 0], B = b || [0, 0, 0]; return [lerp(A[0], B[0], u), lerp(A[1], B[1], u), lerp(A[2], B[2], u)];
  }
  const d = DEF[name] ?? 0; return lerp(a ?? d, b ?? d, u);
}
function blendPose(A, B, u) { const o = {}; for (const k of new Set([...Object.keys(A), ...Object.keys(B)])) o[k] = lerpCh(A[k], B[k], u, k); return o; }
function addCh(P, k, v) { // 가산
  if (Array.isArray(v)) { const a = P[k] || [0, 0, 0]; P[k] = [a[0] + v[0], a[1] + (v[1] || 0), a[2] + (v[2] || 0)]; }
  else P[k] = (P[k] ?? (DEF[k] ?? 0)) + v;
}

// 키 목록: [[t, {채널}, ease]] — 채널마다 자기 키들 사이만 보간(언급 안 한 키는 건너뜀). t=0 에 없으면 base 값에서 출발.
function compileKeys(base, keys) {
  const tr = {};
  for (const [t, pose, e] of keys) for (const k in pose) (tr[k] || (tr[k] = [])).push({ t, v: pose[k], e: e || 's' });
  for (const k in base) if (!tr[k]) tr[k] = [{ t: 0, v: base[k], e: 's' }];
  for (const k in tr) { const L = tr[k]; L.sort((x, y) => x.t - y.t); if (L[0].t > 0) L.unshift({ t: 0, v: base[k] !== undefined ? base[k] : (Array.isArray(L[0].v) ? [0, 0, 0] : (DEF[k] ?? 0)), e: 's' }); }
  return tr;
}
function sampleKeys(K, t) {
  const o = {};
  for (const k in K) {
    const L = K[k];
    if (t <= L[0].t) { o[k] = L[0].v; continue; }
    let done = false;
    for (let i = 1; i < L.length; i++) if (t <= L[i].t) { const a = L[i - 1], b = L[i]; o[k] = lerpCh(a.v, b.v, (EASE[b.e] || EASE.s)((t - a.t) / Math.max(b.t - a.t, 1e-6)), k); done = true; break; }
    if (!done) o[k] = L[L.length - 1].v;
  }
  return o;
}

// ───────────────────────── 리그 ─────────────────────────
class Rig {
  constructor(type, o = {}) {
    this.type = type; this.root = new THREE.Group(); this.root.name = 'enemy_' + type;
    this.J = {}; this.restRot = {}; this.specs = []; this.glows = []; this.pieces = []; this.legs = []; this.dangles = [];
    this.ol = o.ol ?? 0.022; this.clips = {}; this.defs = {}; this.base = {}; this.sockets = {};
    this.listeners = []; this.speed = 0; this.glowK = 1; this.time = 0; this.rootMotionAcc = 0;
    this.cur = null; this.t = 0; this.prevT = 0; this.fade = 0; this.fadeDur = 0; this.snapPose = null; this.lastPose = {};
    this.R = rng(o.seed || 1234); this.debris = null; this.dangleGroup = new THREE.Group(); this.dangleGroup.name = 'dangles'; this.root.add(this.dangleGroup);
    this.locoPhase = 0;
  }
  j(name, parent, p, order = 'YXZ', rest = [0, 0, 0]) {
    const g = new THREE.Group(); g.name = name; g.position.set(...p); g.rotation.order = order;
    (parent ? this.J[parent] : this.root).add(g); this.J[name] = g; this.restRot[name] = rest.map(a => a * D2R); g.userData.restPos = g.position.clone(); return g;
  }
  // 부품: joint 에 강체로 붙음. o: {p, r(도), s, ol(외곽선 두께, 0=없음), g(조각 그룹 id: 파편 단위), hull}
  add(joint, geom, mat, o = {}) { this.specs.push({ joint, geom, mat, m: M4(o.p, o.r, o.s ?? 1), ol: o.ol ?? this.ol, g: o.g || 'main', hull: o.hull }); }
  gl(color, k = 2.5, ch = 'glow', opt = {}) { const m = glow(color, k, opt); this.glows.push({ m, base: new THREE.Color(color), k, ch }); return m; }
  build() {
    const groups = new Map();
    for (const s of this.specs) { const key = s.joint + '|' + s.g; if (!groups.has(key)) groups.set(key, []); groups.get(key).push(s); }
    this.tris = 0;
    for (const [key, list] of groups) {
      const [jn, gid] = key.split('|'); const piece = new THREE.Group(); piece.name = 'piece_' + jn + '_' + gid; this.J[jn].add(piece);
      const byMat = new Map();
      for (const s of list) { const k2 = s.mat.uuid + '|' + s.ol; if (!byMat.has(k2)) byMat.set(k2, []); byMat.get(k2).push(s); }
      for (const [, ls] of byMat) {
        const geo = mergeG(ls.map(s => ({ g: s.geom, m: s.m })));
        const mesh = new THREE.Mesh(geo, ls[0].mat); mesh.name = jn + '_' + gid; mesh.castShadow = true; mesh.frustumCulled = false;
        piece.add(mesh); this.tris += geo.attributes.position.count / 3;
        if (ls[0].ol > 0) {
          const hg = weld(mergeG(ls.map(s => ({ g: s.hull || s.geom, m: s.m })), false));
          const tmp = new THREE.Mesh(hg, ls[0].mat); const hull = outline(tmp, ls[0].ol); tmp.remove(hull); hull.frustumCulled = false; mesh.add(hull);
          this.hullTris = (this.hullTris || 0) + hg.index.count / 3;
        }
      }
      this.pieces.push(piece);
      { const samp = []; for (const mm of piece.children) { const pp = mm.geometry.attributes.position, st = Math.max(1, Math.floor(pp.count / 90)); for (let i = 0; i < pp.count; i += st) samp.push(new THREE.Vector3().fromBufferAttribute(pp, i)); } piece.userData.samp = samp; piece.userData.joint = jn; }
      piece.userData.home = { parent: piece.parent, p: piece.position.clone(), q: piece.quaternion.clone(), s: piece.scale.clone() };
    }
    for (const d of this.dangles) this.tris += d.tris || 0;
    this.specs = null;
    // 다리 길이·쉼 자세 발 위치
    this.applyRaw({});
    this.root.updateMatrixWorld(true);
    for (const L of this.legs) {
      L.L1 = this.J[L.knee].position.length(); L.L2 = this.J[L.foot].position.length();
      const w = new THREE.Vector3(); this.J[L.foot].getWorldPosition(w); this.root.worldToLocal(w); L.rest = w.clone();
    }
  }
  // 다리 등록: thigh/knee/foot 관절 이름
  leg(side, thigh, knee, foot) { this.legs.push({ side, thigh, knee, foot }); }

  // ── 포즈 적용 ──
  applyRaw(P) {
    for (const n in this.J) {
      const j = this.J[n], r = P[n], rr = this.restRot[n];
      if (r && r.length) j.rotation.set(rr[0] + r[0] * D2R, rr[1] + r[1] * D2R, rr[2] + r[2] * D2R); else j.rotation.set(rr[0], rr[1], rr[2]);
      j.position.copy(j.userData.restPos);
    }
    const hp = P.hipsP; if (hp && this.J.hips) this.J.hips.position.add(new THREE.Vector3(hp[0], hp[1], hp[2]));
  }
  applyPose(P) {
    this.applyRaw(P);
    if (this.custom) this.custom(P, this);
    this.root.updateMatrixWorld(true);
    const ik = P.ik ?? 1;
    if (ik > 0.001 && this.legs.length) for (const L of this.legs) this.solveLeg(L, P, ik);
    if (!this.debris) this.bodyLift(P, ik);
    if (this.guards && !this.debris) for (const g of this.guards) this.guard(g);
    if (ik < 0.999 && !this.debris) for (const L of this.legs) this.guard(L.fg || (L.fg = { joint: L.foot, chain: [L.foot, L.knee], margin: 0.003 }));
  }
  // 무기·손이 땅을 뚫지 않게: 관절 사슬을 가장 작은 각도로 들어 올림(닿으면 멈춘 듯 보임)
  guard(g) {
    const gy = this.root.matrixWorld.elements[13], v = new THREE.Vector3(), tip = this.J[g.joint], margin = g.margin ?? 0.015;
    if (!g.all) { g.all = [...(g.pts || [])]; for (const pc of this.pieces) if (pc.userData.joint === g.joint && pc.parent === tip) for (const mm of pc.children) { const pp = mm.geometry.attributes.position, st = Math.max(1, Math.floor(pp.count / 300)); for (let i = 0; i < pp.count; i += st) g.all.push(new THREE.Vector3().fromBufferAttribute(pp, i).applyMatrix4(pc.matrix)); } }
    const minY = () => { tip.updateMatrixWorld(true); let m = Infinity; for (const p of g.all) { v.copy(p).applyMatrix4(tip.matrixWorld); if (v.y < m) m = v.y; } return m - gy; };
    if (minY() >= margin) return;
    for (const jn of g.chain || [g.joint]) {
      const j = this.J[jn], q0 = j.quaternion.clone(); let best = null;
      for (const ax of g.axes || [[1, 0, 0]]) for (const sg of [1, -1]) {
        const qa = a => q0.clone().multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(...ax), sg * a));
        let hi = (g.max ?? 110) * D2R; j.quaternion.copy(qa(hi)); j.updateMatrixWorld(true); if (minY() < margin) continue;
        let lo = 0; for (let it = 0; it < 12; it++) { const mid = (lo + hi) / 2; j.quaternion.copy(qa(mid)); j.updateMatrixWorld(true); if (minY() >= margin) hi = mid; else lo = mid; }
        if (!best || hi < best.a) best = { a: hi, q: qa(hi) };
      }
      j.quaternion.copy(best ? best.q : q0); j.updateMatrixWorld(true);
      if (best) return;
    }
  }
  // 땅에 닿은 몸(무릎·엉덩이·배)은 땅 위로: 엉덩이를 올리고 다리 IK 다시(발은 제자리) → 무릎 꿇기·엎어짐이 땅에 '얹힘'
  pieceMin(pc, v) { const mw = pc.matrixWorld; let m = Infinity; for (const q of pc.userData.samp) { v.copy(q).applyMatrix4(mw); if (v.y < m) m = v.y; } return m; }
  bodyLift(P, ik) {
    if (!this.J.hips) return;
    if (!this._bodyPieces) {
      const skip = new Set([...this.legs.map(L => L.foot), ...(this.guards || []).map(g => g.joint)]);
      this._bodyPieces = this.pieces.filter(pc => !skip.has(pc.userData.joint) && pc.userData.joint !== 'rock');
    }
    const gy = this.root.matrixWorld.elements[13], v = new THREE.Vector3();
    for (let it = 0; it < 5; it++) {
      this.root.updateMatrixWorld(true);
      let m = Infinity; for (const pc of this._bodyPieces) { if (!pc.visible || pc.parent?.visible === false) continue; const k = this.pieceMin(pc, v); if (k < m) m = k; }
      const def = gy + 0.004 - m; if (!(def > 0)) break;
      this.J.hips.position.y += def / Math.max(this.root.scale.y, 1e-6);
      this.root.updateMatrixWorld(true);
      if (ik > 0.001) for (const L of this.legs) this.solveLeg(L, P, ik);
    }
  }
  solveLeg(L, P, w, lift = 0) {
    const th = this.J[L.thigh], kn = this.J[L.knee], ft = this.J[L.foot];
    const off = P['f' + L.side] || [0, 0, 0];
    const tgt = new THREE.Vector3(L.rest.x + off[0], L.rest.y + off[1], L.rest.z + off[2]);
    const tw = this.root.localToWorld(tgt.clone());
    const v = th.parent.worldToLocal(tw.clone()).sub(th.position);
    const fk = { th: th.quaternion.clone(), kn: kn.quaternion.clone(), ft: ft.quaternion.clone() };
    // 롤(옆) → 시상면 IK
    const c = Math.atan2(v.x, -v.y);
    const ty = -Math.hypot(v.x, v.y), tz = v.z;
    let d = Math.hypot(ty, tz); const maxd = (L.L1 + L.L2) * 0.9995; d = clamp(d, Math.abs(L.L1 - L.L2) + 1e-3, maxd);
    const phi = Math.atan2(tz, -ty);
    const alpha = Math.acos(clamp((L.L1 * L.L1 + d * d - L.L2 * L.L2) / (2 * L.L1 * d), -1, 1));
    const beta = Math.PI - Math.acos(clamp((L.L1 * L.L1 + L.L2 * L.L2 - d * d) / (2 * L.L1 * L.L2), -1, 1));
    const kneeOut = L.kneeOut || 0;
    th.rotation.order = 'ZXY'; th.rotation.set(-(phi + alpha), kneeOut, c);
    kn.rotation.set(beta, 0, 0); th.updateMatrixWorld(true);
    // 발: 루트 기준 평평 + 기울기
    const qR = new THREE.Quaternion(); this.root.getWorldQuaternion(qR);
    const qD = qR.clone().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler((P['f' + L.side + 'a'] || 0) * D2R, (P['f' + L.side + 'y'] || 0) * D2R, 0, 'YXZ')));
    const qP = new THREE.Quaternion(); kn.getWorldQuaternion(qP);
    ft.quaternion.copy(qP.invert().multiply(qD));
    if (w < 0.999) { th.quaternion.slerpQuaternions(fk.th, th.quaternion, w); kn.quaternion.slerpQuaternions(fk.kn, kn.quaternion, w); ft.quaternion.slerpQuaternions(fk.ft, ft.quaternion, w); }
    th.updateMatrixWorld(true);
    // 발바닥(뒤꿈치·발끝)이 땅 아래면 그만큼 발목 목표를 올려 다시 풂
    if (!L.pcs) L.pcs = this.pieces.filter(pc => pc.userData.joint === L.foot);
    if (lift < 2 && L.pcs.length) {
      const v = new THREE.Vector3(); let m = Infinity; for (const pc of L.pcs) m = Math.min(m, this.pieceMin(pc, v));
      const def = this.root.matrixWorld.elements[13] + 0.002 - m;
      if (def > 0.0005) { const f = P['f' + L.side] || [0, 0, 0]; const P2 = { ...P, ['f' + L.side]: [f[0], f[1] + def, f[2]] }; for (const k of ['th', 'kn', 'ft']) { } th.quaternion.copy(fk.th); kn.quaternion.copy(fk.kn); ft.quaternion.copy(fk.ft); this.solveLeg(L, P2, w, lift + 1); }
    }
  }

  // ── 재생 ──
  def(name, d) { // d: {dur, loop, keys, windup, hit, recover, move, shape, ev:[[t,type]], proc, impact, release}
    const meta = { name, dur: d.dur, loop: !!d.loop };
    for (const k of ['windup', 'hit', 'move', 'shape', 'impact', 'release', 'note', 'speed', 'teleport']) if (d[k] !== undefined) meta[k] = d[k];
    if (d.hit) meta.recover = +(d.dur - d.hit[1]).toFixed(3);
    if (d.keys) d.K = compileKeys({ ...this.base, ...(d.base || {}) }, d.keys);
    if (d.K?.mv && meta.move === undefined) { const L = d.K.mv; const v = L[L.length - 1].v; if (Math.abs(v) > 1e-3) meta.move = +v.toFixed(3); }
    const ev = [...(d.ev || [])];
    if (d.windup) ev.push([d.windup[0], 'windup-start']);
    if (d.hit) { ev.push([d.hit[0], 'hit-start']); ev.push([d.hit[1], 'hit-end']); }
    if (d.impact !== undefined) for (const t of [].concat(d.impact)) ev.push([t, 'impact']);
    if (d.release !== undefined) ev.push([d.release, 'release']);
    ev.sort((a, b) => a[0] - b[0]); d.evs = ev;
    this.defs[name] = d; this.clips[name] = meta;
  }
  play(name, o = {}) {
    if (name === 'move') name = 'walk';
    const d = this.defs[name]; if (!d) throw new Error(`${this.type}: no clip ${name}`);
    if (this.debris && name !== 'death') this.restoreDebris();
    if (this.onPlay) this.onPlay(name);
    const fade = o.fade ?? (d.fadeIn ?? 0.12);
    this.snapPose = this.cur ? { ...this.lastPose } : null; this.fade = this.snapPose ? fade : 0; this.fadeDur = this.fade;
    this.cur = name; this.t = 0; this.prevT = -1e-6; this.done = false; this.lastMv = 0; this.firedDead = false;
    if (d.loop && name !== 'walk') this.t = o.phase ?? 0;
    this.update(0);
  }
  setLocomotion(speed) {
    this.speed = Math.max(0, speed);
    if (this.cur === 'idle' && this.speed > 0.05) this.play('walk', { fade: 0.2 });
    else if (this.cur === 'walk' && this.speed <= 0.05) this.play('idle', { fade: 0.25 });
  }
  onEvent(cb) { this.listeners.push(cb); return () => { this.listeners = this.listeners.filter(f => f !== cb); }; }
  emit(type, extra) { const e = { type, clip: this.cur, ...(extra || {}) }; for (const f of this.listeners) f(e); }
  consumeRootMotion() { const v = this.rootMotionAcc; this.rootMotionAcc = 0; return v; }
  setGlow(k) { this.glowK = k; }
  update(dt) {
    const d = this.defs[this.cur]; if (!d) return;
    this.time += dt; const prev = this.t; let t = this.t + dt;
    if (d.loop) { if (t >= d.dur) t -= d.dur * Math.floor(t / d.dur); }
    else if (t >= d.dur) { t = d.dur; this.done = true; }
    // 이벤트
    if (!d.loop) { for (const [te, ty] of d.evs) if (te > this.prevT && te <= t) this.handleEv(ty); }
    else if (dt > 0) { for (const [te, ty] of d.evs) if ((t >= prev ? te > prev && te <= t : te > prev || te <= t)) this.handleEv(ty); }
    this.prevT = t; this.t = t;
    // 포즈
    let P = d.proc ? d.proc(this, t, dt) : sampleKeys(d.K, t);
    P = { ...P };
    // 루트 이동(지면 공간 발 → 루트 공간)
    const mv = P.mv || 0;
    if (!d.loop && dt > 0) { this.rootMotionAcc += mv - this.lastMv; }
    this.lastMv = mv;
    for (const L of this.legs) { const k = 'f' + L.side, f = P[k] || [0, 0, 0]; P[k] = [f[0], f[1], f[2] - mv]; }
    if (this.overlay) this.overlay(P, this, t, d);
    if (this.fade > 0 && this.snapPose) { this.fade = Math.max(0, this.fade - dt); const u = smooth(1 - this.fade / Math.max(this.fadeDur, 1e-6)); P = blendPose(this.snapPose, P, u); }
    this.lastPose = P;
    this.applyPose(P);
    this.updateGlow(P);
    this.stepDangles(dt);
    if (this.debris) this.stepDebris(dt);
    if (this.post) this.post(P, this, dt);
    if (this.cur === 'death' && this.done && !this.firedDead) { this.firedDead = true; this.emit('dead'); }
  }
  handleEv(ty) {
    if (ty === 'break') return this.breakApart();
    if (ty.startsWith('_')) return this.internal && this.internal(ty);
    this.emit(ty);
  }
  updateGlow(P) {
    for (const g of this.glows) {
      const k = g.k * this.glowK * Math.max(0, 1 + (P[g.ch] || 0)) * (g.ch === 'glow' ? 1 : Math.max(0, 1 + (P.glow || 0)));
      g.m.color.copy(g.base).multiplyScalar(k);
    }
  }
  state() {
    const m = this.clips[this.cur]; const t = this.t;
    let phase = 'recover', tele = 0;
    if (m.windup && t < m.windup[1]) { phase = 'windup'; tele = clamp((t - m.windup[0]) / Math.max(m.windup[1] - m.windup[0], 1e-6), 0, 1); }
    else if (m.hit && t < m.hit[0]) { phase = 'windup'; tele = 1; }
    else if (m.hit && t <= m.hit[1]) { phase = 'active'; tele = 1; }
    return { clip: this.cur, t, phase, done: !!this.done && !m.loop, telegraph: tele };
  }

  // ── 흔들리는 사슬/천 (월드 공간 베를레) ──
  // o: {anchor: Object3D, local:[x,y,z] 시작점(앵커 기준), n, len, dir:[x,y,z] 앵커 기준 쉼 방향, make(i)→Mesh, grav, damp, stiff, flat}
  dangle(o) {
    const segs = []; let tris = 0;
    for (let i = 0; i < o.n; i++) { const m = o.make(i); m.frustumCulled = false; this.dangleGroup.add(m); segs.push(m); tris += (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3; }
    const D = { ...o, segs, pts: null, prev: null, tris, grav: o.grav ?? -9.8, damp: o.damp ?? 0.9, stiff: o.stiff ?? 0.15 };
    this.dangles.push(D); return D;
  }
  stepDangles(dt) {
    if (!this.dangles.length) return;
    this.root.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(this.root.matrixWorld).invert();
    const gy = this.root.getWorldPosition(new THREE.Vector3()).y;
    const h = Math.min(dt, 1 / 30);
    for (const D of this.dangles) {
      const a = D.anchor; const p0 = a.localToWorld(new THREE.Vector3(...(D.local || [0, 0, 0])));
      const dirW = new THREE.Vector3(...(D.dir || [0, -1, 0])).transformDirection(a.matrixWorld).normalize();
      if (D.pts && D.pts[0].distanceToSquared(p0) > 4) D.pts = null; // 순간이동 → 재설정
      if (!D.pts) { D.pts = []; D.prev = []; for (let i = 0; i <= D.n; i++) { const q = p0.clone().addScaledVector(dirW, D.len * i); D.pts.push(q); D.prev.push(q.clone()); } }
      D.pts[0].copy(p0); D.prev[0].copy(p0);
      if (h > 0) {
        const g = (typeof D.grav === 'function' ? D.grav(this) : D.grav);
        for (let i = 1; i <= D.n; i++) {
          const p = D.pts[i], q = D.prev[i]; const vel = p.clone().sub(q).multiplyScalar(D.damp);
          q.copy(p); p.add(vel); p.y += g * h * h;
          if (D.flutter) { const f = D.flutter * Math.sin(this.time * 7 + i * 1.3 + (D.phase || 0)); p.x += f * h; p.z += f * 0.6 * h; }
        }
        for (let it = 0; it < 4; it++) {
          for (let i = 1; i <= D.n; i++) {
            const A = D.pts[i - 1], B = D.pts[i];
            // 쉼 방향으로 살짝 당김(형태 유지)
            const want = A.clone().addScaledVector(i === 1 ? dirW : D.pts[i - 1].clone().sub(D.pts[Math.max(i - 2, 0)]).normalize().lerp(dirW, 0.5).normalize(), D.len);
            B.lerp(want, this.debris ? 0.01 : D.stiff);
            const dv = B.clone().sub(A); const L = dv.length() || 1e-6; B.copy(A).addScaledVector(dv, D.len / L);
            if (B.y < gy + (D.floor ?? 0.04)) B.y = gy + (D.floor ?? 0.04);
          }
        }
      }
      // 조각 배치(루트 로컬)
      for (let i = 0; i < D.n; i++) {
        const A = D.pts[i].clone().applyMatrix4(inv), B = D.pts[i + 1].clone().applyMatrix4(inv);
        const m = D.segs[i]; const dir = B.clone().sub(A); const L = dir.length() || 1e-6; dir.divideScalar(L);
        m.position.copy(A);
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir);
        if (D.face) { // 납작한 천: 앵커 정면을 향하게 비틀기
          const fw = new THREE.Vector3(...D.face).transformDirection(a.matrixWorld).transformDirection(inv);
          const cur = new THREE.Vector3(0, 0, 1).applyQuaternion(q); const proj = fw.clone().addScaledVector(dir, -fw.dot(dir)).normalize();
          const ang = Math.atan2(cur.clone().cross(proj).dot(dir), cur.dot(proj)); q.premultiply(new THREE.Quaternion().setFromAxisAngle(dir, ang));
        }
        m.quaternion.copy(q); m.scale.set(1, L / D.len, 1);
      }
    }
  }
  resetDangles() { for (const D of this.dangles) D.pts = null; }

  // ── 파편(부서짐) ──
  breakApart() {
    if (this.debris) return;
    const cfg = this.debrisCfg || {}; const R = rng(cfg.seed || 99);
    this.root.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(this.root.matrixWorld).invert();
    const center = new THREE.Vector3(); this.root.getWorldPosition(center); center.y += cfg.centerY ?? 1;
    const list = [];
    for (const pc of this.pieces) {
      if (cfg.keep && cfg.keep(pc)) continue;
      const wm = pc.matrixWorld.clone(); const lm = inv.clone().multiply(wm);
      this.root.add(pc); lm.decompose(pc.position, pc.quaternion, pc.scale);
      // 낮은 점 검사용 꼭짓점 샘플(조각 로컬)
      const verts = []; pc.traverse(o => { if (o.isMesh && o.name !== 'outline') { const p = o.geometry.attributes.position, st = Math.max(1, Math.floor(p.count / 400)); for (let i = 0; i < p.count; i += st) verts.push(new THREE.Vector3().fromBufferAttribute(p, i).applyMatrix4(o.matrix)); } });
      const wp = new THREE.Vector3(); pc.getWorldPosition(wp);
      const out = wp.clone().sub(center); out.y = 0; if (out.lengthSq() < 1e-6) out.set(R() - 0.5, 0, R() - 0.5); out.normalize();
      const sp = (cfg.spread ?? 1) * (0.5 + R());
      const v = new THREE.Vector3(out.x * sp + (cfg.push?.[0] || 0), (cfg.up ?? 1) * (0.3 + R() * 0.7), out.z * sp + (cfg.push?.[2] || 0));
      const w = new THREE.Vector3((R() - 0.5), (R() - 0.5), (R() - 0.5)).multiplyScalar((cfg.spin ?? 8));
      list.push({ pc, v, w, verts, sleep: false, delay: cfg.delay ? cfg.delay(pc, R) : 0 });
    }
    this.debris = list;
  }
  stepDebris(dt) {
    const h = Math.min(dt, 1 / 30); if (h <= 0) return;
    const gy = 0, q = new THREE.Quaternion(), tmp = new THREE.Vector3(), g = this.debrisCfg?.grav ?? -9.8;
    for (const D of this.debris) {
      if (D.sleep) continue;
      if (D.delay > 0) { D.delay -= h; continue; }
      D.v.y += g * h; D.pc.position.addScaledVector(D.v, h);
      const wl = D.w.length(); if (wl > 1e-5) { q.setFromAxisAngle(tmp.copy(D.w).divideScalar(wl), wl * h); D.pc.quaternion.premultiply(q); }
      // 가장 낮은 점(루트 로컬, 지면 y=0)
      D.pc.updateMatrix(); let low = Infinity; const W = D.wv || (D.wv = D.verts.map(() => new THREE.Vector3()));
      const com = new THREE.Vector3();
      for (let i = 0; i < D.verts.length; i++) { W[i].copy(D.verts[i]).applyMatrix4(D.pc.matrix); com.add(W[i]); if (W[i].y < low) low = W[i].y; }
      com.divideScalar(Math.max(1, W.length));
      if (low < gy + 0.004) {
        D.pc.position.y += gy - low; for (const p of W) p.y += gy - low;
        if (D.v.y < 0) D.v.y = -D.v.y * 0.25;
        D.v.x *= 0.82; D.v.z *= 0.82; D.w.multiplyScalar(0.8);
        // 넘어짐: 무게중심이 닿은 점들 밖이면 가장 낮은 점을 축으로 기울임
        let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity, cx = 0, cz = 0, n = 0;
        for (const p of W) if (p.y < gy + 0.02) { x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); z0 = Math.min(z0, p.z); z1 = Math.max(z1, p.z); cx += p.x; cz += p.z; n++; }
        const inside = n >= 3 && com.x > x0 - 0.01 && com.x < x1 + 0.01 && com.z > z0 - 0.01 && com.z < z1 + 0.01 && (x1 - x0) > 0.03 && (z1 - z0) > 0.03;
        if (!inside && n) { const rr = new THREE.Vector3(com.x - cx / n, 0, com.z - cz / n); const L2 = rr.lengthSq() + 0.002; D.w.add(new THREE.Vector3(rr.z, 0, -rr.x).multiplyScalar(9.8 * h * 6 / Math.sqrt(L2) * Math.min(1, Math.sqrt(L2) * 4))); D.rest = 0; }
        else { D.rest = (D.rest || 0) + h; }
        if (D.v.length() < 0.2 && (D.w.length() < 0.5 || D.rest > 0.25) && inside) { D.sleep = true; }
        if ((D.t = (D.t || 0) + h) > 4) D.sleep = true;
      }
    }
  }
  restoreDebris() {
    for (const D of this.debris) { const h = D.pc.userData.home; h.parent.add(D.pc); D.pc.position.copy(h.p); D.pc.quaternion.copy(h.q); D.pc.scale.copy(h.s); }
    this.debris = null; this.resetDangles();
  }
  api() {
    const r = this;
    return {
      type: r.type, root: r.root, height: r.height, radius: r.radius, clips: r.clips, sockets: r.sockets, weakPoint: r.weakPoint || null,
      tris: r.tris, joints: r.J, resetSecondary: () => r.resetDangles(),
      play: (n, o) => r.play(n, o), setLocomotion: s => r.setLocomotion(s), update: dt => r.update(dt), state: () => r.state(),
      onEvent: cb => r.onEvent(cb), setGlow: k => r.setGlow(k), consumeRootMotion: () => r.consumeRootMotion(), _rig: r,
    };
  }
}

// ───────────────────────── 공용 보행(절차) ─────────────────────────
// cfg: {stepLen(speed), stance, lift, bob, sway, twist, lean(speed), arms(P,ph,amp), extra(P,ph,speed,r), limp}
function walker(cfg) {
  return (r, t, dt) => {
    const sp = r.speed;
    const stride = cfg.stepLen(Math.max(sp, 0.05)) * 2; // 한 주기(두 걸음) 거리
    const T = stride / Math.max(sp, 0.05);
    r.locoPhase = (r.locoPhase + dt / T) % 1;
    const ph = r.locoPhase; const st = cfg.stance;
    const P = { ...r.base, ...(cfg.base || {}) };
    const amp = clamp(sp / (cfg.refSpeed || 1.5), 0, 1.6);
    const foot = (off) => {
      let u = (ph + off) % 1; // 0..st 디딤, st..1 흔듦
      const d = sp * st * T; // 디딤 동안 뒤로 가는 거리
      if (u < st) { const k = u / st; return [0, 0, d / 2 - d * k, 0]; }
      const k = (u - st) / (1 - st); const e = smooth(k);
      return [0, Math.sin(Math.PI * k) * cfg.lift * Math.min(1, amp * 1.4), -d / 2 + d * e, k];
    };
    const L = foot(0), Rr = foot(0.5 + (cfg.limp || 0));
    const bl = cfg.baseF || {}; const fl = bl.fL || [0, 0, 0], fr = bl.fR || [0, 0, 0];
    P.fL = [fl[0], L[1] + fl[1], L[2] + fl[2]]; P.fR = [fr[0], Rr[1] + fr[1], Rr[2] + fr[2]];
    // 발끝: 흔들 때 들었다가 놓기 전 뒤꿈치 착지
    P.fLa = L[3] ? Math.sin(Math.PI * L[3]) * 25 * amp - 10 * amp * smooth(clamp((L[3] - 0.7) / 0.3, 0, 1)) : 0;
    P.fRa = Rr[3] ? Math.sin(Math.PI * Rr[3]) * 25 * amp - 10 * amp * smooth(clamp((Rr[3] - 0.7) / 0.3, 0, 1)) : 0;
    // 엉덩이 상하(디딤 중간에 가장 낮음 대신 → 무게 실린 걸음: 착지 직후 가장 낮음)
    const w2 = ph * 2 * Math.PI * 2;
    const hp = P.hipsP || [0, 0, 0];
    P.hipsP = [hp[0] + Math.sin(ph * Math.PI * 2) * (cfg.sway || 0.02) * amp, hp[1] - (cfg.bob || 0.03) * amp * (0.5 + 0.5 * Math.cos(w2 - 0.6)) - (cfg.crouch || 0) * amp, hp[2]];
    const lean = cfg.lean ? cfg.lean(sp) : 4 * amp;
    const hr = P.hips || [0, 0, 0]; P.hips = [hr[0] + lean * 0.4, hr[1] + Math.sin(ph * Math.PI * 2) * (cfg.twist || 6) * amp, hr[2] + Math.sin(ph * Math.PI * 2) * (cfg.roll || 3) * amp];
    if (cfg.arms) cfg.arms(P, ph, amp, sp);
    if (cfg.extra) cfg.extra(P, ph, amp, r, sp);
    // 발소리
    const prevPh = r._lastPh ?? ph;
    for (const off of [0, 0.5 + (cfg.limp || 0)]) { const u0 = (prevPh + off) % 1, u1 = (ph + off) % 1; if (u1 < u0 && dt > 0) r.emit('footstep', { side: off ? 'R' : 'L' }); }
    r._lastPh = ph;
    return P;
  };
}
// 채널 가산 도우미
const A = (P, k, v) => addCh(P, k, v);

export { Rig, walker, A, D2R, EASE, compileKeys, sampleKeys, rng };

// ───────────────────────── 공용: 떨림(샘플앤홀드 잡음) ─────────────────────────
function twitch(r, key, period, amp, seedOff = 0) { // 주기마다 새 목표, 빠르게 튐
  const k = Math.floor(r.time / period + seedOff), u = (r.time / period + seedOff) - k;
  const h = (n) => { const x = Math.sin(n * 127.1 + seedOff * 311.7) * 43758.5453; return (x - Math.floor(x)) * 2 - 1; };
  const a = h(k), b = h(k + 1); const e = clamp(u * 4, 0, 1); return lerp(a, b, smooth(e)) * amp;
}
const permute = (g, M) => g.applyMatrix4(new THREE.Matrix4().set(...M, 0, 0, 0, 1));
const P_YZ_X = [0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0]; // (x,y,z)→(z,x,y): 2D 길이(y)→+Z, 폭(x)→Y, 두께(z)→X

// ═════════════════════════ 1. 해골 병사 ═════════════════════════
function buildSkeleton() {
  const r = new Rig('skeleton', { ol: 0.018, seed: 11 });
  const BONE = toon(PAL.bone), BONE_D = toon(shade(PAL.bone, 0.7)), RUST = toon(PAL.rust), RUST_D = toon(shade(PAL.rust, 0.62)), RUST_L = toon(mix(PAL.rust, PAL.torch, 0.25));
  const SOCK = toon(shade(PAL.curse, 0.09)), CLOTH = toon(shade(mix(PAL.curse, PAL.rust, 0.62), 0.5), { side: THREE.DoubleSide }), LEATHER = toon(PAL.leather);
  const BLADE = toon(mix(PAL.rust, PAL.bone, 0.38)), RUST2 = toon(PAL.rust, { side: THREE.DoubleSide });
  const EYE = r.gl(PAL.curse, 3.2, 'eye'), RUNE = r.gl(PAL.curse, 1.6, 'blade');
  r.j('hips', null, [0, 0.97, 0]);
  r.j('spine', 'hips', [0, 0.1, -0.01]); r.j('chest', 'spine', [0, 0.2, -0.01]); r.j('neck', 'chest', [0, 0.25, 0.0]); r.j('head', 'neck', [0, 0.07, 0.02]); r.j('jaw', 'head', [0, -0.03, 0.035], 'XYZ');
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    r.j('sh' + s, 'chest', [0.165 * x, 0.19, -0.01], 'ZXY'); r.j('el' + s, 'sh' + s, [0, -0.27, 0], 'ZXY'); r.j('ha' + s, 'el' + s, [0, -0.25, 0], 'ZXY');
    r.j('th' + s, 'hips', [0.095 * x, -0.04, 0], 'ZXY'); r.j('kn' + s, 'th' + s, [0, -0.43, 0], 'ZXY'); r.j('ft' + s, 'kn' + s, [0, -0.43, 0], 'ZXY');
    r.leg(s, 'th' + s, 'kn' + s, 'ft' + s);
  }
  // 골반·허리띠
  r.add('hips', latheG([[0, -0.08], [0.09, -0.085], [0.15, -0.035], [0.16, 0.03], [0.1, 0.07], [0, 0.07]], 7), BONE, { s: [1, 1, 0.72] });
  r.add('hips', new THREE.TorusGeometry(0.155, 0.022, 3, 10).rotateX(Math.PI / 2), RUST_D, { p: [0, 0.035, 0], s: [1, 1, 0.8], ol: 0.012 });
  r.add('hips', rbox(0.07, 0.06, 0.03, 0.01, 1), RUST_L, { p: [0, 0.035, 0.125], ol: 0.01 });
  // 척추
  for (let i = 0; i < 4; i++) r.add('spine', cylG(0.032 - i * 0.002, 0.03 - i * 0.002, 0.045, 6), i % 2 ? BONE_D : BONE, { p: [0, -0.07 + i * 0.065, -0.02], ol: 0.012 });
  // 갈비뼈(앞이 열린 고리) + 견갑골·쇄골
  const ribR = [0.115, 0.138, 0.145, 0.132, 0.11];
  ribR.forEach((rr, i) => r.add('chest', new THREE.TorusGeometry(rr, 0.015, 3, 8, Math.PI * 1.62).rotateX(Math.PI / 2).rotateY(-(90 + 0.19 * 180) * D2R), BONE, { p: [0, 0.0 + i * 0.05, 0.0], s: [1, 1, 0.78], ol: 0.012 }));
  r.add('chest', cylG(0.026, 0.03, 0.28, 6), BONE_D, { p: [0, 0.1, -0.075], ol: 0.012 });
  for (const x of [1, -1]) {
    r.add('chest', rbox(0.1, 0.12, 0.025, 0.01, 1), BONE_D, { p: [0.085 * x, 0.15, -0.1], r: [0, 0, 12 * x], ol: 0.012 });
    r.add('chest', capG(0.012, 0.13, 1, 5), BONE, { p: [0.08 * x, 0.205, 0.03], r: [0, 25 * x, 90], ol: 0.01 });
  }
  r.add('chest', rbox(0.04, 0.12, 0.02, 0.008, 1), BONE_D, { p: [0, 0.07, 0.11], r: [-8, 0, 0], ol: 0.01 }); // 흉골 조각
  for (let i = 0; i < 2; i++) r.add('neck', cylG(0.022, 0.024, 0.03, 6), BONE_D, { p: [0, 0.015 + i * 0.035, 0], ol: 0.01 });
  // 해골: 두개골 + 얼굴
  r.add('head', latheG([[0, -0.04], [0.06, -0.055], [0.093, -0.015], [0.104, 0.04], [0.095, 0.1], [0.06, 0.137], [0, 0.146]], 9), BONE, { p: [0, 0.02, -0.012], s: [1, 1, 1.16] });
  r.add('head', rbox(0.15, 0.07, 0.085, 0.025), BONE, { p: [0, -0.015, 0.06] });
  r.add('head', rbox(0.17, 0.025, 0.045, 0.012, 1), BONE_D, { p: [0, 0.065, 0.09], ol: 0.01 });
  for (const x of [1, -1]) {
    r.add('head', sphG(0.03, 6, 4), SOCK, { p: [0.043 * x, 0.03, 0.098], s: [1.05, 0.85, 0.5], ol: 0 });
    r.add('head', sphG(0.015, 5, 3), EYE, { p: [0.043 * x, 0.029, 0.108], ol: 0 });
  }
  r.add('head', new THREE.ConeGeometry(0.014, 0.028, 3).rotateX(Math.PI), SOCK, { p: [0, -0.005, 0.105], ol: 0 });
  r.add('head', rbox(0.095, 0.022, 0.03, 0.006, 1), BONE_D, { p: [0, -0.05, 0.09], ol: 0 });
  for (let i = 0; i < 2; i++) r.add('head', rbox(0.004, 0.024, 0.032, 0.001, 1), SOCK, { p: [-0.012 + i * 0.024, -0.05, 0.092], ol: 0 });
  // 턱
  r.add('jaw', rbox(0.125, 0.032, 0.075, 0.014), BONE, { p: [0, -0.03, 0.03] });
  r.add('jaw', rbox(0.085, 0.02, 0.025, 0.005, 1), BONE_D, { p: [0, -0.01, 0.052], ol: 0 });
  // 녹슨 투구: 돔 + 띠 + 코가리개 + 목가리개 + 부러진 뿔
  r.add('head', latheG([[0.123, 0.055], [0.127, 0.09], [0.106, 0.142], [0.06, 0.172], [0, 0.18]], 10), RUST, { p: [0, 0.02, -0.012], s: [1, 1, 1.14], ol: 0.016 });
  r.add('head', new THREE.TorusGeometry(0.125, 0.014, 3, 11).rotateX(Math.PI / 2), RUST_D, { p: [0, 0.077, -0.012], s: [1, 1, 1.14], ol: 0.01 });
  r.add('head', rbox(0.022, 0.085, 0.018, 0.006, 1), RUST_D, { p: [0, 0.05, 0.142], r: [-8, 0, 0], ol: 0.01 });
  r.add('head', latheG([[0.118, 0.085], [0.2, 0.06], [0.215, 0.045], [0.205, 0.035], [0.118, 0.06]], 11), RUST_D, { p: [0, 0.0, -0.012], s: [1, 1, 1.08], ol: 0.012 }); // 챙(위에서 둥근 실루엣)
  r.add('head', rbox(0.02, 0.03, 0.2, 0.008, 1), RUST_L, { p: [0, 0.2, -0.01], r: [0, 0, 0], ol: 0.01 });
  r.add('head', new THREE.ConeGeometry(0.03, 0.12, 5), BONE_D, { p: [0.12, 0.15, -0.01], r: [0, 0, -55], ol: 0.01 });
  r.add('head', new THREE.ConeGeometry(0.03, 0.05, 5), BONE_D, { p: [-0.115, 0.13, -0.01], r: [0, 0, 60], ol: 0.01 }); // 부러진 쪽
  // 팔
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    r.add('sh' + s, boneG(0.27, 0.021), BONE, { p: [0, 0, 0] });
    r.add('sh' + s, sphG(0.035, 5, 4), BONE_D, { p: [0, 0, 0], ol: 0.012 });
    r.add('el' + s, boneG(0.25, 0.013, 5), BONE, { p: [0.016, 0, 0] }); r.add('el' + s, boneG(0.24, 0.012, 5), BONE_D, { p: [-0.016, 0, 0] });
    r.add('ha' + s, rbox(0.06, 0.075, 0.06, 0.02), BONE, { p: [0, -0.045, 0] });
    r.add('ha' + s, capG(0.011, 0.04, 1, 4), BONE_D, { p: [0.03 * x, -0.04, 0.03], r: [40, 0, 0], ol: 0 });
  }
  // 오른 어깨 녹슨 견갑 + 가시
  r.add('shR', latheG([[0.11, -0.02], [0.105, 0.03], [0.07, 0.07], [0, 0.085]], 9, 0, Math.PI * 2), RUST, { p: [-0.02, 0.0, 0], r: [0, 0, 35], s: [1, 1, 1.1], ol: 0.016 });
  r.add('shR', new THREE.ConeGeometry(0.025, 0.1, 5), RUST_D, { p: [-0.075, 0.07, 0], r: [0, 0, 50], ol: 0.01 });
  r.add('shR', new THREE.TorusGeometry(0.1, 0.012, 3, 9).rotateX(Math.PI / 2), RUST_D, { p: [-0.012, -0.012, 0], r: [0, 0, 35], s: [1.05, 1, 1.15], ol: 0 });
  // 다리
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    r.add('th' + s, boneG(0.43, 0.025), BONE, { p: [0, 0, 0] });
    r.add('kn' + s, sphG(0.032, 5, 4), BONE_D, { p: [0, 0, 0.025], s: [1, 1, 0.8], ol: 0.01 });
    r.add('kn' + s, boneG(0.42, 0.019, 5), BONE, { p: [0.008 * x, 0, 0] }); r.add('kn' + s, boneG(0.4, 0.01, 4), BONE_D, { p: [-0.026 * x, -0.01, -0.01], ol: 0.01 });
    r.add('ft' + s, rbox(0.08, 0.04, 0.17, 0.016), BONE, { p: [0, -0.05, 0.045] });
    for (let i = 0; i < 3; i++) r.add('ft' + s, rbox(0.018, 0.022, 0.05, 0.006, 1), BONE_D, { p: [(-0.022 + i * 0.022), -0.059, 0.15], ol: 0 });
  }
  // 녹슨 검(오른손): 손잡이·가드·톱니 칼날·저주 룬 줄
  const gy = -0.05;
  r.add('haR', cylG(0.017, 0.017, 0.17, 6).rotateX(Math.PI / 2), LEATHER, { p: [0, gy, 0.0], ol: 0 });
  r.add('haR', sphG(0.026, 6, 4), RUST_D, { p: [0, gy, -0.095], ol: 0.008 });
  r.add('haR', rbox(0.035, 0.2, 0.035, 0.01, 1), RUST_D, { p: [0, gy, 0.095], ol: 0.01 });
  const bl = [[-0.034, 0], [0.034, 0], [0.036, 0.3], [0.028, 0.34], [0.034, 0.38], [0.03, 0.62], [0.018, 0.7], [0.0, 0.8], [-0.03, 0.66], [-0.034, 0.45], [-0.026, 0.42], [-0.034, 0.38]];
  r.add('haR', permute(extrudeG(bl, 0.012, 0.003), P_YZ_X), BLADE, { p: [0, gy, 0.11], ol: 0.008 });
  r.add('haR', rbox(0.018, 0.009, 0.5, 0.003, 1), RUNE, { p: [0, gy, 0.42], ol: 0 });
  r.sockets.weaponTip = new THREE.Object3D(); r.sockets.weaponTip.position.set(0, gy, 0.9); r.J.haR.add(r.sockets.weaponTip);
  // 금 간 둥근 방패(왼손, 가운데 손잡이): 바깥면 = 손 -Y
  const sh = latheG([[0, 0.06], [0.055, 0.058], [0.075, 0.035], [0.27, 0.03], [0.3, 0.008], [0.295, -0.018], [0, -0.022]], 12, 0.4, Math.PI * 2 - 0.55);
  r.add('haL', sh.rotateX(Math.PI), toon(PAL.rust, { side: THREE.DoubleSide }), { p: [0, -0.075, 0.0], ol: 0.016 });
  r.add('haL', new THREE.TorusGeometry(0.29, 0.016, 3, 13, Math.PI * 2 - 0.55).rotateX(Math.PI / 2).rotateY(-0.4), RUST_D, { p: [0, -0.087, 0], ol: 0 });
  r.add('haL', sphG(0.06, 7, 4), BONE, { p: [0, -0.13, 0], s: [1, 0.55, 1], ol: 0.01 });
  for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2 + 0.9; r.add('haL', sphG(0.014, 4, 2), RUST_L, { p: [Math.cos(a) * 0.2, -0.11, Math.sin(a) * 0.2], ol: 0 }); }
  r.add('haL', rbox(0.02, 0.012, 0.32, 0.004, 1), BONE_D, { p: [0.05, -0.112, 0.02], r: [0, 20, 0], ol: 0 });
  // 허리 천(흔들림)
  const clothSeg = (w, len, last) => () => { const g = last ? new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-w / 2, 0, 0), new THREE.Vector3(w / 2, 0, 0), new THREE.Vector3(w * 0.1, -len, 0), new THREE.Vector3(-w / 2, 0, 0), new THREE.Vector3(w * 0.1, -len, 0), new THREE.Vector3(-w * 0.35, -len * 0.75, 0)]) : new THREE.PlaneGeometry(w, len).translate(0, -len / 2, 0); g.computeVertexNormals(); return new THREE.Mesh(g, CLOTH); };
  for (const [z, dz, ph] of [[0.125, 0.25, 0], [-0.11, -0.25, 1.7]]) {
    const n = 3, len = 0.11;
    r.dangle({ anchor: r.J.hips, local: [0, 0.02, z], dir: [0, -1, dz], n, len, face: [0, 0, z > 0 ? 1 : -1], make: i => clothSeg(0.17 - i * 0.03, len, i === n - 1)(), damp: 0.88, stiff: 0.12, phase: ph });
  }
  r.build();
  r.guards = [{ joint: 'haR', chain: ['haR', 'elR', 'shR'], pts: [[0, gy, 0.9], [0, gy + 0.035, 0.5], [0, gy - 0.035, 0.5], [0, gy, 0.12], [0, -0.09, 0]].map(p => new THREE.Vector3(...p)) },
    { joint: 'haL', chain: ['haL', 'elL'], pts: [[0.3, -0.08, 0], [-0.3, -0.08, 0], [0, -0.08, 0.3], [0, -0.08, -0.3], [0, -0.14, 0]].map(p => new THREE.Vector3(...p)) }];
  r.height = 1.82; r.radius = 0.45; r.weakPoint = r.J.head;
  r.debrisCfg = { seed: 5, centerY: 0.7, spread: 0.7, up: 1.2, spin: 7 };

  // ── 기본 전투 자세 ──
  r.base = {
    hipsP: [0, -0.05, 0], hips: [6, 12, 0], spine: [6, -4, 0], chest: [5, -7, 0], neck: [-6, 0, 0], head: [-6, -4, 7],
    shR: [-25, 0, -14], elR: [-55, 0, 0], haR: [8, 0, 0], shL: [-38, 0, 16], elL: [-62, 0, 0], haL: [8, 0, -10],
    fL: [0.02, 0, 0.13], fR: [-0.03, 0, -0.11], fRy: 18, jaw: [5, 0, 0],
  };
  const B = r.base;
  r.overlay = (P, r, t, d) => { // 덜컥거리는 떨림 + 턱
    A(P, 'head', [twitch(r, 'h', 0.37, 5, 1), twitch(r, 'h2', 0.53, 8, 2), twitch(r, 'h3', 0.41, 4, 3)]);
    A(P, 'chest', [twitch(r, 'c', 0.61, 1.5, 4), 0, twitch(r, 'c2', 0.47, 1.5, 5)]);
    A(P, 'shL', [twitch(r, 'a', 0.29, 2, 6), 0, 0]); A(P, 'jaw', [Math.max(0, Math.sin(r.time * 9)) * 6 * (0.4 + 0.6 * Math.max(0, Math.sin(r.time * 0.9))), 0, 0]);
    const st = r.cur && r.clips[r.cur]; // 예고 자세 유지 중 부들부들 떨림
    if (st?.windup && t > st.windup[0] + (st.windup[1] - st.windup[0]) * 0.6 && t < st.windup[1]) { A(P, 'shR', [Math.sin(r.time * 61) * 2.5, 0, Math.sin(r.time * 47) * 2]); A(P, 'chest', [Math.sin(r.time * 53) * 1.2, 0, 0]); }
  };
  r.def('idle', { dur: 2.4, loop: true, keys: [
    [0, {}], [1.2, { hipsP: [0, -0.07, 0], chest: [8, -5, 0], spine: [7, -4, 0], shR: [-22, 0, -15], shL: [-34, 0, 16], head: [-3, 4, 9] }, 's'],
    [2.4, { hipsP: B.hipsP, chest: B.chest, spine: B.spine, shR: B.shR, shL: B.shL, head: B.head }, 's']] });
  r.def('walk', { dur: 0.78, loop: true, speed: 1.6, note: '속도 비례(setLocomotion m/s), 절뚝이는 걸음', proc: walker({
    refSpeed: 1.6, stepLen: s => 0.3 + 0.19 * s, stance: 0.62, lift: 0.12, bob: 0.04, sway: 0.025, twist: 7, roll: 4, limp: 0.07, crouch: 0.01,
    baseF: { fL: [0.0, 0, 0], fR: [-0.0, 0, 0] },
    arms: (P, ph, amp) => { const s = Math.sin(ph * Math.PI * 2); A(P, 'shR', [-s * 16 * amp, 0, 0]); A(P, 'elR', [-Math.abs(s) * 8 * amp, 0, 0]); A(P, 'shL', [s * 5 * amp, 0, 0]); },
    extra: (P, ph, amp) => { P.fRy = 6; A(P, 'head', [Math.sin(ph * Math.PI * 4) * 4 * amp, 0, Math.sin(ph * Math.PI * 2) * 6 * amp]); A(P, 'chest', [3 * amp, 0, 0]); },
  }) });
  // 내려찍기: 0.45s 예고(검을 머리 뒤로, 눈·룬 번쩍) → 오른발 내딛으며 찍기
  r.def('attack', { dur: 1.25, windup: [0, 0.45], hit: [0.45, 0.6], impact: 0.51, move: 0.55, shape: { type: 'arc', range: 1.7, angle: 70 }, keys: [
    [0, {}],
    [0.1, { hipsP: [0, -0.09, 0], chest: [12, -4, 0], shR: [-60, 0, -20], elR: [-95, 0, 0], eye: 0.4 }, 'o2'],
    [0.3, { hips: [-4, 22, 0], spine: [-8, 10, 0], chest: [-14, 10, 0], head: [-14, 0, 4], shR: [-160, 0, -16], elR: [-30, 0, 0], haR: [45, 0, 0], shL: [-62, 0, 30], elL: [-40, 0, 0], hipsP: [0, -0.03, -0.04], eye: 1, blade: 1.6 }, 'o'],
    [0.45, { chest: [-19, 15, 0], shR: [-172, 0, -14], elR: [-34, 0, 0], haR: [60, 0, 0], blade: 2.8, eye: 1.5 }, 'l'],
    [0.47, { fR: [-0.03, 0.1, 0.18] }, 'l'],
    [0.52, { hips: [12, -8, 0], spine: [14, -6, 0], chest: [24, -8, 0], head: [2, 0, 0], shR: [-50, 0, -6], elR: [-10, 0, 0], haR: [72, 0, 0], shL: [-58, 0, 26], elL: [-55, 0, 0], hipsP: [0, -0.15, 0], mv: 0.5, fR: [-0.03, 0, 0.42], fRy: 5, blade: 1.2 }, 'i'],
    [0.62, { chest: [30, -10, 0], shR: [-36, 0, -4], haR: [80, 0, 0], hipsP: [0, -0.18, 0.02], mv: 0.55, eye: 0.6 }, 'o'],
    [0.85, { chest: [20, -7, 0], spine: [10, -4, 0], shR: [-42, 0, -8], elR: [-25, 0, 0], haR: [40, 0, 0], hipsP: [0, -0.13, 0], blade: 0, eye: 0 }, 's'],
    [1.0, { fL: [0.02, 0.09, 0.42] }, 's'],
    [1.25, { ...B, mv: 0.55, fL: [0.02, 0, 0.68], fR: [-0.03, 0, 0.44] }, 's']] });
  r.def('shieldBash', { dur: 1.05, windup: [0, 0.35], hit: [0.35, 0.5], impact: 0.42, move: 0.75, shape: { type: 'arc', range: 1.4, angle: 70 }, keys: [
    [0, {}],
    [0.2, { hipsP: [0, -0.11, -0.05], hips: [4, -16, 0], chest: [10, -22, 0], shL: [-22, 0, 28], elL: [-112, 0, 0], shR: [-15, 0, -28], elR: [-40, 0, 0], eye: 0.6 }, 'o'],
    [0.35, { chest: [13, -27, 0], shL: [-16, 0, 32], elL: [-122, 0, 0], eye: 1.2 }, 'l'],
    [0.38, { fL: [0.02, 0.09, 0.4] }, 'l'],
    [0.43, { hips: [10, 14, 0], chest: [17, 22, 0], spine: [8, 8, 0], shL: [-86, 0, 6], elL: [-18, 0, 0], hipsP: [0, -0.12, 0.02], mv: 0.66, fL: [0.02, 0, 0.78] }, 'i'],
    [0.5, { chest: [21, 24, 0], shL: [-92, 0, 2], elL: [-8, 0, 0], mv: 0.75 }, 'o'],
    [0.72, { chest: [12, 6, 0], hips: [8, 4, 0], shL: [-55, 0, 12], elL: [-50, 0, 0], eye: 0 }, 's'],
    [0.88, { fR: [-0.03, 0.09, 0.3] }, 's'],
    [1.05, { ...B, mv: 0.75, fL: [0.02, 0, 0.78], fR: [-0.03, 0, 0.64] }, 's']] });
  r.def('block', { dur: 1.2, loop: true, keys: [
    [0, { hipsP: [0, -0.15, 0], hips: [8, -12, 0], chest: [14, -14, 0], spine: [8, -6, 0], head: [10, 0, 4], shL: [-78, 0, 22], elL: [-72, 0, 0], haL: [12, 0, -20], shR: [-42, 0, -22], elR: [-105, 0, 0], fL: [0.04, 0, 0.18], fR: [-0.05, 0, -0.16] }],
    [0.6, { hipsP: [0, -0.165, 0], chest: [16, -14, 0], shL: [-80, 0, 22] }, 's'],
    [1.2, { hipsP: [0, -0.15, 0], chest: [14, -14, 0], shL: [-78, 0, 22] }, 's']] });
  r.def('hit', { dur: 0.42, keys: [
    [0, {}], [0.06, { chest: [-16, -14, 6], spine: [-8, 0, 0], head: [-24, 10, -10], hipsP: [0, -0.07, -0.04], shR: [-5, 0, -35], shL: [-20, 0, 40], elL: [-40, 0, 0], mv: -0.12, jaw: [25, 0, 0] }, 'o'],
    [0.2, { chest: [-6, -10, 3], head: [-10, 5, -4], mv: -0.15 }, 's'], [0.42, { ...B, mv: -0.15 }, 's']] });
  r.def('stagger', { dur: 1.35, move: -0.45, keys: [
    [0, {}], [0.08, { chest: [-26, 18, -10], spine: [-12, 6, 0], head: [-30, -20, 18], hips: [-10, 10, 4], hipsP: [0, -0.06, -0.06], shR: [10, 0, -60], elR: [-20, 0, 0], shL: [-10, 0, 65], elL: [-20, 0, 0], jaw: [30, 0, 0], mv: -0.2 }, 'o'],
    [0.25, { fR: [-0.05, 0.08, -0.35] }, 's'],
    [0.42, { fR: [-0.05, 0, -0.55], mv: -0.4, hipsP: [0, -0.16, -0.02], chest: [-8, 10, -14], head: [10, -10, 25], shR: [-5, 0, -40], shL: [-20, 0, 40] }, 's'],
    [0.75, { chest: [18, 4, -10], head: [24, 0, 22], spine: [10, 0, 0], hipsP: [0, -0.2, 0], shR: [-20, 0, -18], elR: [-30, 0, 0], jaw: [18, 0, 0] }, 's'],
    [1.05, { fL: [0.02, 0.08, -0.15] }, 's'],
    [1.35, { ...B, mv: -0.45, fL: [0.02, 0, -0.32], fR: [-0.05, 0, -0.55] }, 's']] });
  r.def('death', { dur: 2.6, ev: [[0.55, 'break']], keys: [
    [0, {}], [0.08, { chest: [-25, 10, -8], head: [-35, 15, 20], shR: [0, 0, -50], shL: [-10, 0, 55], hipsP: [0, -0.05, -0.05], eye: 2.5, jaw: [35, 0, 0] }, 'o'],
    [0.3, { chest: [10, 6, -12], head: [30, 10, 30], hipsP: [0, -0.3, 0], spine: [12, 0, -6], eye: 0.5 }, 's'],
    [0.55, { hipsP: [0, -0.5, 0.02], chest: [25, 4, -18], eye: -0.2 }, 'i'],
    [1.4, { eye: -1 }, 'l'], [2.6, { eye: -1 }]] });
  r.onPlay = (n) => { };
  return r;
}


// 달리기 발걸음 키 생성: mv(t) 함수, [t0,t1] 구간, 걸음 수 n, 첫 발 side, 발 x 오프셋, 들어올림
function runKeys(mvF, t0, t1, n, first, xs, lift, lead, startF) {
  const keys = []; const cur = { L: startF.L, R: startF.R };
  for (let s = t0; s <= t1 + 1e-6; s += 0.05) keys.push([+s.toFixed(3), { mv: +mvF(s).toFixed(4) }, 'l']);
  const dt = (t1 - t0) / n;
  for (let i = 0; i < n; i++) {
    const side = (i % 2 === 0) === (first === 'L') ? 'L' : 'R'; const k = 'f' + side;
    const ta = t0 + i * dt, tb = ta + dt * 1.15, tm = (ta + tb) / 2;
    const nz = mvF(Math.min(tb, t1 + 0.2)) + lead;
    keys.push([+ta.toFixed(3), { [k]: [xs[side], 0, cur[side]] }, 'l']);
    keys.push([+tm.toFixed(3), { [k]: [xs[side], lift, (cur[side] + nz) / 2] }, 'o2']);
    keys.push([+tb.toFixed(3), { [k]: [xs[side], 0, nz] }, 'i2']);
    cur[side] = nz;
  }
  return { keys, end: cur };
}

// ═════════════════════════ 2. 고블린 도살자 ═════════════════════════
function buildBrute() {
  const r = new Rig('brute', { ol: 0.026, seed: 22 });
  const SKIN = toon(PAL.goblin), SKIN_D = toon(shade(PAL.goblin, 0.72)), SKIN_L = toon(mix(PAL.goblin, PAL.bone, 0.25));
  const RUST = toon(PAL.rust), RUST_D = toon(shade(PAL.rust, 0.6)), RUST_L = toon(mix(PAL.rust, PAL.torch, 0.22)), LEATHER = toon(PAL.leather), LEATHER_D = toon(shade(PAL.leather, 0.7), { side: THREE.DoubleSide });
  const BONE = toon(PAL.bone), BLADE = toon(mix(PAL.rust, PAL.bone, 0.32)), BLADE_D = toon(shade(mix(PAL.rust, PAL.bone, 0.32), 0.7)), MOUTH = toon(shade(PAL.capeDark, 0.6));
  const EYE = r.gl(PAL.torch, 2.6, 'eye'), EDGE = r.gl(PAL.ember, 0.9, 'edge');
  r.j('hips', null, [0, 1.0, 0]); r.j('spine', 'hips', [0, 0.15, 0]); r.j('chest', 'spine', [0, 0.36, 0.0]);
  r.j('neck', 'chest', [0, 0.3, 0.16]); r.j('head', 'neck', [0, 0.06, 0.1]); r.j('jaw', 'head', [0, -0.02, 0.05], 'XYZ');
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    r.j('sh' + s, 'chest', [0.47 * x, 0.2, 0], 'ZXY'); r.j('el' + s, 'sh' + s, [0, -0.45, 0], 'ZXY'); r.j('ha' + s, 'el' + s, [0, -0.42, 0], 'ZXY');
    r.j('th' + s, 'hips', [0.2 * x, -0.05, 0], 'ZXY'); r.j('kn' + s, 'th' + s, [0, -0.45, 0], 'ZXY'); r.j('ft' + s, 'kn' + s, [0, -0.42, 0], 'ZXY');
    r.leg(s, 'th' + s, 'kn' + s, 'ft' + s);
  }
  // 골반·배
  r.add('hips', latheG([[0, -0.16], [0.24, -0.14], [0.34, -0.02], [0.33, 0.1], [0, 0.12]], 9), SKIN_D, { s: [1, 1, 0.82] });
  r.add('hips', new THREE.TorusGeometry(0.34, 0.05, 3, 12).rotateX(Math.PI / 2), LEATHER, { p: [0, 0.02, 0.0], s: [1, 1, 0.84], ol: 0.016 });
  r.add('hips', rbox(0.16, 0.13, 0.06, 0.02, 1), RUST_L, { p: [0, 0.02, 0.29], ol: 0.012 });
  r.add('hips', sphG(0.07, 6, 4), BONE, { p: [0.28, -0.04, 0.14], s: [0.9, 1.1, 0.9], ol: 0.01 }); // 허리에 매단 해골 장식
  r.add('spine', latheG([[0, -0.2], [0.26, -0.18], [0.38, -0.04], [0.43, 0.13], [0.41, 0.3], [0.3, 0.44], [0, 0.48]], 10), SKIN, { p: [0, 0, 0.05], s: [1, 1, 0.86] });
  r.add('spine', latheG([[0, -0.2], [0.2, -0.17], [0.27, 0.05], [0.24, 0.25], [0, 0.32]], 7), SKIN_L, { p: [0, 0.02, 0.12], s: [1, 1, 0.86], ol: 0 }); // 배 밝은 면
  // 상체: 넓은 어깨·혹 등
  r.add('chest', rbox(0.98, 0.5, 0.64, 0.2), SKIN, { p: [0, 0.12, -0.05] });
  r.add('chest', sphG(0.36, 9, 6), SKIN_D, { p: [0, 0.25, -0.2], s: [1.25, 0.9, 1] });
  for (const x of [1, -1]) r.add('chest', sphG(0.2, 8, 5), SKIN_L, { p: [0.2 * x, 0.08, 0.22], s: [1.1, 0.8, 0.6], ol: 0 });
  r.add('chest', rbox(0.62, 0.36, 0.08, 0.03), RUST, { p: [0.06, 0.02, 0.29], r: [-12, 0, 6], ol: 0.016 }); // 덧댄 가슴 판
  r.add('chest', rbox(0.6, 0.06, 0.08, 0.02, 1), LEATHER, { p: [0, 0.14, 0.3], r: [-10, 0, -32], ol: 0.01 });
  for (let i = 0; i < 4; i++) r.add('chest', sphG(0.025, 4, 3), RUST_L, { p: [-0.22 + i * 0.16, -0.12 + (i % 2) * 0.24, 0.335], ol: 0 });
  r.add('chest', rbox(0.7, 0.42, 0.1, 0.04), RUST_D, { p: [0, 0.2, -0.42], r: [18, 0, 0], ol: 0.016 }); // 등판
  for (let i = 0; i < 3; i++) r.add('chest', new THREE.ConeGeometry(0.05, 0.28, 5), RUST_L, { p: [-0.2 + i * 0.2, 0.36 - Math.abs(i - 1) * 0.05, -0.48], r: [-50, 0, (i - 1) * -18], ol: 0.012 });
  // 머리: 둥근 두개·이마·매부리코·아래턱·엄니·긴 귀·쇠모자
  r.add('head', rbox(0.34, 0.27, 0.32, 0.11), SKIN, { p: [0, 0.08, 0.0] });
  r.add('head', rbox(0.36, 0.07, 0.12, 0.03), SKIN_D, { p: [0, 0.15, 0.14], r: [-8, 0, 0], ol: 0.014 });
  r.add('head', new THREE.ConeGeometry(0.055, 0.17, 6).rotateX(Math.PI / 2 + 0.6), SKIN_L, { p: [0, 0.06, 0.2], ol: 0.012 });
  for (const x of [1, -1]) {
    r.add('head', sphG(0.026, 5, 3), EYE, { p: [0.085 * x, 0.1, 0.17], s: [1.3, 0.7, 0.6], ol: 0 });
    r.add('head', new THREE.ConeGeometry(0.1, 0.46, 4).rotateZ(-90 * x * D2R), SKIN_D, { p: [0.36 * x, 0.12, -0.05], r: [0, 26 * x, -16 * x], s: [1, 1, 0.32], ol: 0.014 });
  }
  r.add('head', latheG([[0.19, 0.0], [0.19, 0.06], [0.15, 0.13], [0.07, 0.18], [0, 0.19]], 9), RUST, { p: [0, 0.16, -0.03], s: [1, 1, 1.05], ol: 0.016 });
  r.add('head', new THREE.ConeGeometry(0.035, 0.16, 5), RUST_L, { p: [0, 0.42, -0.05], r: [-15, 0, 0], ol: 0.01 });
  r.add('jaw', rbox(0.36, 0.13, 0.27, 0.05), SKIN, { p: [0, -0.06, 0.05] });
  r.add('jaw', rbox(0.26, 0.04, 0.1, 0.015, 1), MOUTH, { p: [0, 0.0, 0.12], ol: 0 });
  for (const x of [1, -1]) r.add('jaw', new THREE.ConeGeometry(0.03, 0.15, 5), BONE, { p: [0.12 * x, 0.06, 0.15], r: [-10, 0, -12 * x], ol: 0.01 });
  // 팔: 굵은 팔뚝·팔찌·주먹
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    r.add('sh' + s, sphG(0.19, 8, 6), SKIN_D, { p: [0.03 * x, 0, 0] });
    r.add('sh' + s, capG(0.12, 0.26, 2, 7), SKIN, { p: [0, -0.22, 0] });
    r.add('el' + s, latheG([[0, 0.03], [0.13, 0], [0.165, -0.15], [0.135, -0.33], [0.1, -0.42], [0, -0.44]], 8), SKIN, {});
    r.add('el' + s, cylG(0.15, 0.13, 0.14, 8), RUST_D, { p: [0, -0.28, 0], ol: 0.014 });
    r.add('ha' + s, rbox(0.19, 0.2, 0.2, 0.07), SKIN_D, { p: [0, -0.08, 0.0] });
  }
  // 왼어깨 큰 견갑 + 가시
  r.add('shL', latheG([[0.27, -0.06], [0.26, 0.05], [0.18, 0.15], [0, 0.19]], 9), RUST, { p: [0.04, 0.04, 0], r: [0, 0, -30], ol: 0.018 });
  for (let i = 0; i < 3; i++) r.add('shL', new THREE.ConeGeometry(0.045, 0.22, 5), RUST_L, { p: [0.08 + i * 0.03, 0.2 - i * 0.04, -0.12 + i * 0.12], r: [0, 0, -35 - i * 8], ol: 0.01 });
  // 다리
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    r.add('th' + s, capG(0.16, 0.24, 2, 7), SKIN_D, { p: [0, -0.2, 0] });
    r.add('kn' + s, sphG(0.12, 6, 4), SKIN, { p: [0, 0, 0.02] });
    r.add('kn' + s, latheG([[0, 0], [0.13, -0.03], [0.125, -0.2], [0.095, -0.36], [0, -0.4]], 7), SKIN, {});
    r.add('kn' + s, cylG(0.14, 0.12, 0.12, 7), LEATHER, { p: [0, -0.3, 0], ol: 0.012 });
    r.add('ft' + s, rbox(0.24, 0.13, 0.36, 0.05), SKIN_D, { p: [0, -0.015, 0.08] });
    for (let i = 0; i < 3; i++) r.add('ft' + s, new THREE.ConeGeometry(0.025, 0.07, 4).rotateX(Math.PI / 2), BONE, { p: [-0.07 + i * 0.07, -0.05, 0.28], ol: 0 });
  }
  // 거대 식칼(오른손): 손잡이 = 손 +Z, 날 = 손 -Y 쪽
  const gy = -0.08;
  r.add('haR', cylG(0.036, 0.036, 0.72, 6).rotateX(Math.PI / 2), LEATHER, { p: [0, gy, 0.12], ol: 0.012 });
  r.add('haR', new THREE.TorusGeometry(0.06, 0.02, 3, 8), RUST_D, { p: [0, gy, -0.26], ol: 0 });
  const cl = [[0.07, 0], [0.07, 0.98], [-0.02, 1.06], [-0.46, 1.0], [-0.5, 0.62], [-0.45, 0.55], [-0.49, 0.47], [-0.43, 0.08], [-0.26, 0.0]];
  r.add('haR', permute(extrudeG(cl, 0.04, 0.008), P_YZ_X), BLADE, { p: [0, gy, 0.46], ol: 0.016 });
  r.add('haR', permute(extrudeG([[0.07, 0], [0.07, 0.98], [-0.02, 1.06], [-0.02, 0.0]], 0.05, 0.004), P_YZ_X), BLADE_D, { p: [0, gy, 0.46], ol: 0 });
  r.add('haR', rbox(0.05, 0.03, 0.88, 0.006, 1), EDGE, { p: [0, gy - 0.475, 0.5 + 0.44], ol: 0 });
  r.add('haR', new THREE.TorusGeometry(0.05, 0.014, 3, 8).rotateY(Math.PI / 2), RUST_D, { p: [0, gy - 0.12, 1.3], ol: 0 });
  r.sockets.weaponTip = new THREE.Object3D(); r.sockets.weaponTip.position.set(0, gy - 0.3, 1.45); r.J.haR.add(r.sockets.weaponTip);
  // 허리 가죽 천
  for (const [z, dz, ph] of [[0.29, 0.2, 0], [-0.27, -0.2, 2.1]]) {
    const n = 3, len = 0.14;
    r.dangle({ anchor: r.J.hips, local: [0, -0.02, z], dir: [0, -1, dz], n, len, face: [0, 0, z > 0 ? 1 : -1], make: i => { const w = 0.3 - i * 0.05; const g = new THREE.PlaneGeometry(w, len).translate(0, -len / 2, 0); return new THREE.Mesh(g, LEATHER_D); }, damp: 0.86, stiff: 0.1, phase: ph });
  }
  r.build();
  r.guards = [{ joint: 'haR', chain: ['haR', 'elR', 'shR'], pts: [[0, gy + 0.07, 1.44], [0, gy - 0.02, 1.52], [0, gy - 0.46, 1.46], [0, gy - 0.5, 1.08], [0, gy - 0.43, 0.54], [0, gy - 0.26, 0.46], [0, gy, -0.25], [0, -0.18, 0]].map(p => new THREE.Vector3(...p)) },
    { joint: 'haL', chain: ['haL', 'elL'], pts: [[0, -0.18, 0], [0.09, -0.1, 0.1], [-0.09, -0.1, -0.1]].map(p => new THREE.Vector3(...p)) }];
  r.height = 2.3; r.radius = 0.8; r.weakPoint = r.J.head;
  r.debrisCfg = { seed: 7, keep: () => true };

  r.base = {
    hipsP: [0, -0.07, 0], hips: [12, 0, 0], spine: [14, 0, 0], chest: [12, 0, 0], neck: [-28, 0, 0], head: [-8, 0, 0], jaw: [4, 0, 0],
    shR: [-14, 0, -16], elR: [-30, 0, 0], haR: [62, 0, 0], shL: [-8, 0, 18], elL: [-34, 0, 0],
    fL: [0.05, 0, 0.12], fR: [-0.05, 0, -0.12], fLy: -14, fRy: 14,
  };
  const B = r.base;
  r.overlay = (P, r, t) => {
    const br = Math.sin(r.time * 2.2); A(P, 'chest', [br * 1.8, 0, 0]); A(P, 'shL', [0, 0, br * 1.5]); A(P, 'shR', [0, 0, -br * 1.5]); A(P, 'jaw', [Math.max(0, br) * 4, 0, 0]);
    const st = r.clips[r.cur]; if (st?.windup && t > st.windup[0] + (st.windup[1] - st.windup[0]) * 0.65 && t < st.windup[1]) { A(P, 'chest', [Math.sin(r.time * 44) * 1.2, Math.sin(r.time * 37) * 1, 0]); A(P, 'head', [Math.sin(r.time * 51) * 2, 0, 0]); }
  };
  r.def('idle', { dur: 2.8, loop: true, keys: [[0, {}],
    [1.4, { hipsP: [0, -0.09, 0], chest: [15, 3, 0], head: [-4, 12, 3], neck: [-30, 4, 0], shR: [-12, 0, -18], shL: [-6, 0, 20] }, 's'],
    [2.8, { hipsP: B.hipsP, chest: B.chest, head: B.head, neck: B.neck, shR: B.shR, shL: B.shL }, 's']] });
  r.def('walk', { dur: 1.1, loop: true, speed: 1.3, note: '속도 비례, 무거운 뒤뚱 걸음(발소리 이벤트)', proc: walker({
    refSpeed: 1.3, stepLen: s => 0.36 + 0.16 * s, stance: 0.66, lift: 0.13, bob: 0.07, sway: 0.06, twist: 9, roll: 7, crouch: 0.02,
    baseF: { fL: [0.03, 0, 0], fR: [-0.03, 0, 0] },
    arms: (P, ph, amp) => { const s = Math.sin(ph * Math.PI * 2); A(P, 'shR', [-s * 12 * amp, 0, 0]); A(P, 'shL', [s * 20 * amp, 0, 0]); A(P, 'elL', [-Math.abs(s) * 12 * amp, 0, 0]); },
    extra: (P, ph, amp) => { A(P, 'head', [Math.cos(ph * Math.PI * 4) * 5 * amp, 0, -Math.sin(ph * Math.PI * 2) * 5 * amp]); A(P, 'chest', [4 * amp, -Math.sin(ph * Math.PI * 2) * 6 * amp, 0]); P.fLy = -10; P.fRy = 10; },
  }) });
  // 두손 내려찍기: 0.8s 예고(식칼 머리 위, 날 붉게) → 쿵(충격파 원)
  r.def('slam', { dur: 2.3, windup: [0, 0.8], hit: [0.8, 0.95], impact: 0.86, move: 0.35, shape: { type: 'circle', r: 2.2, offset: 1.9 }, keys: [
    [0, {}],
    [0.2, { hipsP: [0, -0.16, 0], chest: [24, 0, 0], spine: [18, 0, 0], head: [-18, 0, 0], shR: [-40, 0, -6], elR: [-55, 0, 0], haR: [30, 0, 0], shL: [-45, 0, -8], elL: [-70, 0, 0], eye: 0.5 }, 'o2'],
    [0.55, { hipsP: [0, 0.02, -0.08], hips: [-4, 0, 0], spine: [-12, 0, 0], chest: [-20, 0, 0], neck: [-12, 0, 0], head: [-28, 0, 0], shR: [-135, 0, -18], elR: [-25, 0, 0], haR: [62, 0, 0], shL: [-132, 0, 26], elL: [-48, 0, 0], jaw: [32, 0, 0], edge: 2.5, eye: 1.2 }, 'o'],
    [0.7, { fL: [0.05, 0.14, 0.28] }, 'o'],
    [0.8, { spine: [-15, 0, 0], chest: [-25, 0, 0], shR: [-142, 0, -18], elR: [-20, 0, 0], haR: [72, 0, 0], shL: [-140, 0, 26], elL: [-44, 0, 0], edge: 4.5, eye: 2 }, 'l'],
    [0.86, { hipsP: [0, -0.3, 0.06], hips: [14, 0, 0], spine: [16, 0, 0], chest: [22, 0, 0], neck: [-34, 0, 0], head: [-14, 0, 0], shR: [-72, 0, -4], elR: [-14, 0, 0], haR: [50, 0, 0], shL: [-62, 0, 14], elL: [-40, 0, 0], jaw: [10, 0, 0], mv: 0.3, fL: [0.05, 0, 0.5], edge: 3 }, 'i'],
    [0.95, { hipsP: [0, -0.35, 0.06], chest: [27, 0, 0], mv: 0.35 }, 'o'],
    [1.35, { chest: [25, 0, 0], hipsP: [0, -0.33, 0.04], hips: [14, 0, 0], spine: [16, 0, 0], neck: [-30, 0, 0], head: [-6, 0, 0], shR: [-70, 0, -4], elR: [-16, 0, 0], haR: [50, 0, 0], shL: [-60, 0, 14], elL: [-42, 0, 0], edge: 0.5, eye: 0.3 }, 's'],
    [1.65, { chest: [6, 0, 0], spine: [10, 0, 0], hips: [10, 0, 0], shR: [-95, 0, -14], elR: [-60, 0, 0], haR: [20, 0, 0], shL: [-60, 0, 10], elL: [-60, 0, 0], hipsP: [0, -0.12, 0], edge: 0, eye: 0 }, 'o'],
    [2.0, { fR: [-0.05, 0.12, 0.05] }, 's'],
    [2.3, { ...B, mv: 0.35, fL: [0.05, 0, 0.5], fR: [-0.05, 0, 0.23] }, 's']] });
  // 160° 휩쓸기: 0.7s 예고(몸을 오른쪽으로 비틀고 식칼 뒤로) → 오른쪽→왼쪽
  r.def('sweep', { dur: 1.9, windup: [0, 0.7], hit: [0.7, 0.95], move: 0.25, shape: { type: 'arc', range: 3.0, angle: 160 }, keys: [
    [0, {}],
    [0.3, { hipsP: [0, -0.14, -0.02], hips: [6, -25, 0], spine: [8, -18, 0], chest: [4, -34, 0], head: [-10, 26, 0], shR: [-72, 0, -78], elR: [-28, -90, 0], haR: [70, 0, 0], shL: [-62, 0, 34], elL: [-40, 0, 0], eye: 0.6, edge: 1.5 }, 'o'],
    [0.7, { chest: [4, -46, 0], spine: [8, -24, 0], shR: [-74, 0, -86], edge: 4, eye: 1.5 }, 'l'],
    [0.82, { hips: [8, 10, 0], spine: [8, 14, 0], chest: [8, 24, 0], head: [-10, 0, 0], shR: [-86, 0, -12], elR: [-6, -90, 0], haR: [82, 0, 0], shL: [-30, 0, 40], hipsP: [0, -0.2, 0.05], mv: 0.15, fL: [0.06, 0, 0.42] }, 'i'],
    [0.76, { fL: [0.06, 0.12, 0.28] }, 'l'],
    [0.95, { hips: [8, 32, 0], spine: [8, 26, 0], chest: [8, 56, 0], head: [-10, -20, 0], shR: [-80, 0, 34], elR: [-16, -90, 0], shL: [-10, 0, 40], mv: 0.25, edge: 2 }, 'o'],
    [1.12, { chest: [8, 64, 0], shR: [-74, 0, 42], elR: [-20, -80, 0] }, 'o'],
    [1.5, { hips: [10, 10, 0], spine: [12, 6, 0], chest: [10, 14, 0], shR: [-40, 0, -10], elR: [-30, 0, 0], edge: 0, eye: 0 }, 's'],
    [1.62, { fR: [-0.05, 0.12, 0.1] }, 's'],
    [1.9, { ...B, mv: 0.25, fL: [0.06, 0, 0.42], fR: [-0.05, 0, 0.13] }, 's']] });
  // 돌진: 0.75s 예고(고개 숙이고 발 긁기) → 6.5m 직선 몸통박치기 → 미끄러지며 멈춤
  const cv = t => { if (t < 0.75) return 0; if (t < 0.9) { const u = t - 0.75; return 0.5 * 43.3 * u * u; } if (t < 1.65) return 0.4875 + 6.5 * (t - 0.9); if (t < 2.0) { const u = t - 1.65; return 5.3625 + 6.5 * u - 0.5 * 18.57 * u * u; } return 6.5; };
  const run = runKeys(cv, 0.78, 1.62, 4, 'L', { L: 0.06, R: -0.06 }, 0.22, 0.45, { L: 0.12, R: -0.3 });
  r.def('charge', { dur: 2.4, windup: [0, 0.75], hit: [0.75, 1.65], move: 6.5, shape: { type: 'line', len: 7, width: 1.6 }, ev: [[0.45, 'footstep'], [0.98, 'footstep'], [1.2, 'footstep'], [1.42, 'footstep'], [1.64, 'footstep']], keys: [
    [0, {}],
    [0.3, { hipsP: [0, -0.2, -0.06], hips: [26, 0, 0], spine: [24, 0, 0], chest: [16, 0, 0], neck: [-42, 0, 0], head: [-18, 0, 0], shR: [28, 0, -26], elR: [-45, 0, 0], haR: [70, 0, 0], shL: [30, 0, 24], elL: [-45, 0, 0], eye: 1, fR: [-0.06, 0.1, -0.18] }, 'o'],
    [0.42, { fR: [-0.06, 0, -0.32] }, 'i2'], [0.55, { fR: [-0.06, 0.09, -0.16] }, 'o2'], [0.66, { fR: [-0.06, 0, -0.3] }, 'i2'],
    [0.75, { hipsP: [0, -0.22, -0.04], hips: [30, 0, 0], eye: 2, edge: 1.5 }, 'l'],
    [0.9, { hips: [34, 0, 0], spine: [26, 0, 0], chest: [20, 0, 0], neck: [-48, 0, 0], hipsP: [0, -0.16, 0.06], shR: [-30, 0, -30], shL: [-20, 0, 30] }, 'o'],
    [1.2, { shR: [10, 0, -30], shL: [-40, 0, 30] }, 's'], [1.45, { shR: [-35, 0, -30], shL: [10, 0, 30] }, 's'],
    ...run.keys,
    [1.65, { hips: [10, 0, 0], spine: [6, 0, 0], chest: [0, 0, 0], hipsP: [0, -0.28, -0.08], shR: [-50, 0, -40], shL: [-50, 0, 40], neck: [-20, 0, 0] }, 'o'],
    [2.0, { mv: 6.5, hipsP: [0, -0.24, -0.04], eye: 0, edge: 0, fL: [run.end.L > run.end.R ? 0.06 : 0.06, 0, run.end.L], fR: [-0.06, 0, run.end.R] }, 'o'],
    [2.4, { ...B, mv: 6.5, fL: [0.05, 0, 6.5 + 0.12], fR: [-0.05, 0, 6.5 - 0.12] }, 's']] });
  r.def('hit', { dur: 0.5, keys: [[0, {}],
    [0.07, { chest: [-6, 14, 6], neck: [-46, 0, 0], head: [-22, -14, 8], hipsP: [0, -0.1, -0.03], shR: [-4, 0, -30], shL: [6, 0, 32], jaw: [26, 0, 0], mv: -0.1 }, 'o'],
    [0.25, { chest: [6, 6, 2], head: [-10, -5, 2], mv: -0.12 }, 's'], [0.5, { ...B, mv: -0.12 }, 's']] });
  r.def('stagger', { dur: 1.6, move: -0.5, keys: [[0, {}],
    [0.1, { chest: [-14, -18, -8], spine: [-6, -6, 0], neck: [-50, 0, 0], head: [-30, 20, -14], hipsP: [0, -0.08, -0.06], shR: [10, 0, -55], elR: [-15, 0, 0], shL: [0, 0, 50], jaw: [34, 0, 0], mv: -0.2 }, 'o'],
    [0.3, { fL: [0.05, 0.12, -0.15] }, 's'], [0.5, { fL: [0.05, 0, -0.38], mv: -0.38, hipsP: [0, -0.2, -0.02], chest: [10, -6, 8] }, 's'],
    [0.8, { chest: [28, 6, 6], spine: [22, 0, 0], neck: [-14, 0, 0], head: [10, 0, 14], hipsP: [0, -0.26, 0], shR: [-20, 0, -14], elR: [-20, 0, 0], haR: [80, 0, 0], shL: [-10, 0, 14] }, 's'],
    [1.05, { head: [10, -14, -14] }, 's'], [1.2, { head: [8, 12, 12], fR: [-0.05, 0.1, -0.35] }, 's'],
    [1.6, { ...B, mv: -0.5, fL: [0.05, 0, -0.38], fR: [-0.05, 0, -0.62] }, 's']] });
  // 죽음: 무릎 꿇고 → 앞으로 엎어짐(IK→FK)
  r.def('death', { dur: 2.6, keys: [[0, {}],
    [0.1, { chest: [-18, 10, -6], neck: [-50, 0, 0], head: [-34, 10, 0], shR: [0, 0, -45], shL: [0, 0, 45], jaw: [40, 0, 0], eye: 1.5 }, 'o'],
    [0.55, { hipsP: [0, -0.46, -0.05], hips: [4, 0, 0], chest: [20, 0, 6], spine: [10, 0, 0], neck: [-20, 0, 0], head: [12, 0, 10], shR: [-10, 0, -20], elR: [-10, 0, 0], shL: [-6, 0, 22], fL: [0.05, 0, 0.12], fR: [-0.05, 0, -0.12], ik: 1, eye: 0.2 }, 'i2'],
    [0.75, { ik: 0, thL: [-80, 0, 0], knL: [95, 0, 0], ftL: [20, 0, 0], thR: [-30, 0, 0], knR: [120, 0, 0], ftR: [50, 0, 0] }, 's'],
    [1.0, { hipsP: [0, -0.5, 0.0], hips: [10, 0, 0] }, 's'],
    [1.45, { hipsP: [0, -0.62, 0.55], hips: [72, 0, 6], spine: [12, 0, 0], chest: [6, 0, -4], neck: [-10, 0, 0], head: [-50, 30, 0], shR: [-150, 0, -30], elR: [-10, 0, 0], haR: [40, 0, 0], shL: [-90, 0, 50], elL: [-20, 0, 0], thL: [-10, 0, 0], knL: [30, 0, 0], ftL: [60, 0, 0], thR: [-5, 0, 0], knR: [40, 0, 0], ftR: [60, 0, 0], eye: -1, edge: -1, jaw: [20, 0, 0] }, 'i'],
    [1.6, { hipsP: [0, -0.6, 0.58], hips: [70, 0, 6] }, 'o'],
    [2.6, { hipsP: [0, -0.62, 0.58], hips: [72, 0, 6] }, 's']] });
  return r;
}


// ═════════════════════════ 3. 망령 술사 ═════════════════════════
function buildWraith() {
  const r = new Rig('wraith', { ol: 0.022, seed: 33 });
  const ROBE = toon(mix(mix(PAL.hair, PAL.curse, 0.3), PAL.stone, 0.25), { side: THREE.DoubleSide }), ROBE_D = toon(shade(mix(PAL.hair, PAL.curse, 0.12), 0.5), { side: THREE.DoubleSide });
  const TRIM = toon(shade(PAL.bone, 0.78)), BONE = toon(PAL.bone), BONE_D = toon(shade(PAL.bone, 0.7)), VOID = toon(shade(PAL.curse, 0.06)), GOLD = toon(shade(PAL.gold, 0.8));
  const RAG = toon(mix(mix(PAL.hair, PAL.curse, 0.25), PAL.stone, 0.2), { side: THREE.DoubleSide });
  const EYE = r.gl(PAL.curse, 3.4, 'eye'), CORE = r.gl(PAL.curse, 3.0, 'orbK'), HALO = r.gl(PAL.curse, 1.3, 'orbK', { transparent: true, opacity: 0.35, additive: true });
  const MOTE = r.gl(mix(PAL.curse, 0xffffff, 0.35), 3.2, 'orbK'), RING = r.gl(PAL.curse, 1.6, 'ringK', { transparent: true, opacity: 0.8, additive: true, side: THREE.DoubleSide });
  r.j('hips', null, [0, 1.15, 0]); r.j('chest', 'hips', [0, 0.36, 0]); r.j('neck', 'chest', [0, 0.3, 0.03]); r.j('head', 'neck', [0, 0.08, 0.04]);
  for (const [s, x] of [['L', 1], ['R', -1]]) { r.j('sh' + s, 'chest', [0.25 * x, 0.24, 0], 'ZXY'); r.j('el' + s, 'sh' + s, [0, -0.32, 0], 'ZXY'); r.j('ha' + s, 'el' + s, [0, -0.3, 0], 'ZXY'); }
  r.j('orb', 'chest', [0, -0.02, 0.42]); r.j('motes', 'orb', [0, 0, 0]); r.j('ring', 'hips', [0, -0.55, 0]);
  // 로브(아래 열림, 밑단은 천 조각들로)
  r.add('hips', latheG([[0.2, 0.42], [0.27, 0.2], [0.33, -0.15], [0.4, -0.5], [0.43, -0.6]], 12), ROBE, {});
  r.add('hips', latheG([[0.2, 0.4], [0.26, 0.18], [0.32, -0.15], [0.385, -0.5], [0.41, -0.58]], 10), ROBE_D, { ol: 0 });
  r.add('hips', new THREE.TorusGeometry(0.28, 0.03, 3, 12).rotateX(Math.PI / 2), TRIM, { p: [0, 0.12, 0], ol: 0.012 }); // 허리끈
  r.add('hips', new THREE.TorusGeometry(0.425, 0.018, 3, 14).rotateX(Math.PI / 2), shade(PAL.bone, 1) && toon(shade(PAL.bone, 0.55)), { p: [0, -0.56, 0], ol: 0 }); // 밑단 테
  r.add('hips', rbox(0.08, 0.3, 0.02, 0.01, 1), GOLD, { p: [0, -0.05, 0.31], r: [-10, 0, 0], ol: 0.008 });
  // 어깨 망토(케이프) + 가슴
  r.add('chest', latheG([[0, 0.34], [0.14, 0.32], [0.3, 0.2], [0.33, 0.02], [0.27, -0.14]], 11), ROBE, {});
  r.add('chest', sphG(0.07, 6, 4), BONE, { p: [0, 0.22, 0.25], s: [1, 1, 0.5], ol: 0.01 }); // 해골 브로치
  r.add('chest', sphG(0.02, 4, 3), EYE, { p: [0.022, 0.23, 0.28], ol: 0 }); r.add('chest', sphG(0.02, 4, 3), EYE, { p: [-0.022, 0.23, 0.28], ol: 0 });
  // 두건(앞 열림, 뾰족한 뒤) + 빈 얼굴 그림자 + 해골
  r.add('head', latheG([[0.0, 0.3], [0.08, 0.28], [0.17, 0.17], [0.2, 0.02], [0.19, -0.12], [0.23, -0.22]], 12, 45 * D2R, 270 * D2R), ROBE, { p: [0, 0, -0.02], s: [1, 1, 1.12], ol: 0.02 });
  r.add('head', new THREE.ConeGeometry(0.12, 0.34, 6).rotateX(-Math.PI / 2 - 0.45), ROBE, { p: [0, 0.17, -0.25] });
  r.add('head', sphG(0.17, 8, 6), VOID, { p: [0, 0.02, -0.02], s: [1, 1.15, 1], ol: 0 });
  r.add('head', latheG([[0, -0.07], [0.05, -0.08], [0.08, -0.03], [0.085, 0.03], [0.065, 0.08], [0, 0.1]], 8), BONE, { p: [0, 0.0, 0.07], s: [1, 1, 0.9], ol: 0.008 });
  r.add('head', rbox(0.1, 0.04, 0.06, 0.012, 1), BONE_D, { p: [0, -0.075, 0.1], ol: 0 });
  for (const x of [1, -1]) { r.add('head', sphG(0.024, 5, 4), VOID, { p: [0.032 * x, 0.01, 0.14], s: [1, 0.9, 0.5], ol: 0 }); r.add('head', sphG(0.016, 5, 3), EYE, { p: [0.032 * x, 0.012, 0.148], ol: 0 }); }
  r.add('head', new THREE.TorusGeometry(0.2, 0.014, 3, 12, Math.PI * 1.45).rotateY(Math.PI / 2).rotateZ(0), TRIM, { p: [0, 0.03, 0.06], r: [0, 0, 90], s: [1, 1.2, 1], ol: 0 });
  // 소매·뼈 손
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    r.add('sh' + s, latheG([[0.08, 0.02], [0.1, -0.1], [0.12, -0.3], [0.1, -0.34]], 7), ROBE, {});
    r.add('el' + s, latheG([[0.08, 0.02], [0.1, -0.12], [0.16, -0.26], [0.19, -0.3]], 8), ROBE, {});
    r.add('ha' + s, rbox(0.06, 0.07, 0.03, 0.012, 1), BONE, { p: [0, -0.04, 0] });
    for (let i = 0; i < 3; i++) r.add('ha' + s, capG(0.008, 0.07, 1, 4), BONE_D, { p: [-0.02 + i * 0.02, -0.1, 0.01], r: [-25, 0, 0], ol: 0 });
  }
  // 저주 구슬 + 도는 불티 + 허리 룬 고리
  r.add('orb', sphG(0.11, 10, 8), CORE, { ol: 0 }); r.add('orb', sphG(0.19, 10, 8), HALO, { ol: 0 });
  for (let i = 0; i < 3; i++) { const a = i / 3 * Math.PI * 2; r.add('motes', sphG(0.025, 5, 3), MOTE, { p: [Math.cos(a) * 0.27, Math.sin(a * 2) * 0.06, Math.sin(a) * 0.27], ol: 0 }); }
  r.add('ring', new THREE.TorusGeometry(0.62, 0.012, 3, 28).rotateX(Math.PI / 2), RING, { ol: 0 });
  for (let i = 0; i < 6; i++) { const a = i / 6 * Math.PI * 2; r.add('ring', rbox(0.07, 0.006, 0.03, 0.002, 1), RING, { p: [Math.cos(a) * 0.62, 0, Math.sin(a) * 0.62], r: [0, -a / D2R, 0], ol: 0 }); }
  r.sockets.orb = r.J.orb;
  // 너덜너덜 천 띠(밑단 8 + 두건 꼬리 1 + 소매 2): 늦게 따라오는 흔들림
  const rag = (w, len, last) => { const g = last ? new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-w / 2, 0, 0), new THREE.Vector3(w / 2, 0, 0), new THREE.Vector3(0, -len, 0)]) : new THREE.PlaneGeometry(w, len).translate(0, -len / 2, 0); g.computeVertexNormals(); return new THREE.Mesh(g, RAG); };
  const floaty = (r) => (r.dissolve > 0 ? 3.5 : -3.2);
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2 + 0.2, n = 4, len = 0.15 + (i % 3) * 0.03;
    r.dangle({ anchor: r.J.hips, local: [Math.sin(a) * 0.41, -0.57, Math.cos(a) * 0.41], dir: [Math.sin(a) * 0.35, -1, Math.cos(a) * 0.35], n, len, face: [Math.sin(a), 0, Math.cos(a)], make: k => rag(0.2 - k * 0.035, len, k === n - 1), grav: floaty, damp: 0.93, stiff: 0.06, flutter: 0.6, phase: i * 0.9, floor: 0.14 });
  }
  r.dangle({ anchor: r.J.head, local: [0, 0.22, -0.38], dir: [0, -0.6, -1], n: 3, len: 0.14, face: [0, 1, 0], make: k => rag(0.12 - k * 0.03, 0.14, k === 2), grav: floaty, damp: 0.92, stiff: 0.08, flutter: 0.5 });
  for (const s of ['L', 'R']) r.dangle({ anchor: r.J['el' + s], local: [0, -0.3, -0.12], dir: [0, -1, -0.4], n: 3, len: 0.13, face: [0, 0, -1], make: k => rag(0.13 - k * 0.03, 0.13, k === 2), grav: floaty, damp: 0.92, stiff: 0.07, flutter: 0.7, phase: s === 'L' ? 0 : 2 });
  r.build();
  r.height = 2.25; r.radius = 0.5; r.weakPoint = r.J.orb; r.dissolve = 0;
  r.custom = (P, r) => {
    const op = P.orbP || [0, 0, 0]; r.J.orb.position.set(op[0], -0.02 + op[1], 0.42 + op[2]);
    const os = Math.max(0.001, 1 + (P.orbS || 0)); r.J.orb.scale.setScalar(os);
    r.J.motes.rotation.set(0, r.time * 2.4, 0);
    const rs = Math.max(0.001, 1 + (P.ringS || 0)); r.J.ring.scale.set(rs, 1, rs); r.J.ring.rotation.set(0, r.time * 0.7, 0);
    // 전체 크기(순간이동) / 소멸
    const sc = P.scale ?? 1, d = clamp(P.dissolve || 0, 0, 1); r.dissolve = d;
    const sx = Math.max(0.001, sc * (1 - 0.9 * d * d)), sy = Math.max(0.001, (2 - sc) * sc * (1 - 0.85 * d));
    r.J.hips.scale.set(sx, sy, sx); r.J.hips.position.y += d * 0.9 + (1 - sy) * 0.45; if (d > 0) r.J.hips.rotation.y += d * d * 6;
    const vis = sc > 0.03 && d < 0.985; r.J.hips.visible = vis; r.dangleGroup.visible = vis;
  };
  r.base = { hipsP: [0, 0, 0], chest: [6, 0, 0], neck: [-4, 0, 0], head: [6, 0, 0], shL: [-38, 0, 14], elL: [-62, 0, 0], haL: [-10, 0, 25], shR: [-38, 0, -14], elR: [-62, 0, 0], haR: [-10, 0, -25], hips: [4, 0, 0] };
  const B = r.base;
  r.overlay = (P, r, t) => { // 떠 있는 출렁임
    const b = Math.sin(r.time * 1.9);
    A(P, 'hipsP', [0, b * 0.07, 0]); A(P, 'hips', [Math.sin(r.time * 1.9 + 0.8) * 2.5, 0, Math.sin(r.time * 1.1) * 2]); A(P, 'head', [-Math.sin(r.time * 1.9 + 1.4) * 3, Math.sin(r.time * 0.6) * 6, 0]);
    A(P, 'orbP', [0, Math.sin(r.time * 3.1) * 0.025, 0]); A(P, 'orbS', Math.sin(r.time * 5.3) * 0.05);
  };
  r.def('idle', { dur: 2.6, loop: true, keys: [[0, {}], [1.3, { shL: [-34, 0, 16], shR: [-34, 0, -16], chest: [9, 0, 0] }, 's'], [2.6, { shL: B.shL, shR: B.shR, chest: B.chest }, 's']] });
  r.def('walk', { dur: 1.6, loop: true, speed: 1.8, note: '미끄러지듯 떠서 이동(발 없음), 속도 비례 앞기울기', proc: (r, t, dt) => {
    const amp = clamp(r.speed / 1.8, 0, 1.6); r.locoPhase = (r.locoPhase + dt / 1.6) % 1; const ph = r.locoPhase;
    const P = { ...r.base };
    P.hips = [4 + 14 * amp, Math.sin(ph * Math.PI * 2) * 4, 0]; P.chest = [6 + 6 * amp, 0, 0]; P.head = [6 - 12 * amp, 0, 0];
    P.shL = [-38 + 22 * amp, 0, 14 + 8 * amp]; P.shR = [-38 + 22 * amp, 0, -14 - 8 * amp]; P.elL = [-62 + 10 * amp, 0, 0]; P.elR = [-62 + 10 * amp, 0, 0];
    P.hipsP = [0, 0.05 * amp, 0]; P.orbP = [0, -0.05 * amp, 0.05 * amp];
    return P;
  } });
  // 저주 화살: 0.6s 예고(구슬을 어깨 뒤로 당기며 부풀림) → 앞으로 쏨
  r.def('castBolt', { dur: 1.3, windup: [0, 0.6], hit: [0.62, 0.72], release: 0.62, shape: { type: 'projectile', speed: 9, len: 12, width: 0.5 }, keys: [
    [0, {}],
    [0.42, { hips: [-6, -16, 0], chest: [-12, -14, 0], head: [-6, 20, 0], shR: [-100, 0, -70], elR: [-70, 0, 0], shL: [-80, 0, -10], elL: [-70, 0, 0], orbP: [-0.58, 0.62, -0.02], orbS: 0.45, orbK: 1.2, eye: 1, hipsP: [0, 0.1, -0.05] }, 'o'],
    [0.6, { chest: [-16, -18, 0], orbP: [-0.62, 0.68, -0.06], orbS: 0.8, orbK: 2.4, eye: 1.6 }, 'l'],
    [0.65, { hips: [14, 16, 0], chest: [18, 18, 0], head: [10, -10, 0], shR: [-95, 0, -8], elR: [-8, 0, 0], shL: [-95, 0, 8], elL: [-8, 0, 0], haR: [-30, 0, 0], haL: [-30, 0, 0], orbP: [0, 0.05, 0.5], orbS: -0.7, orbK: 0.5, hipsP: [0, -0.02, 0.06] }, 'i'],
    [0.8, { chest: [22, 20, 0], orbS: -0.6, eye: 0.4 }, 'o'],
    [1.3, { ...B, orbP: [0, 0, 0], orbS: 0, orbK: 0, eye: 0, hipsP: [0, 0, 0] }, 's']] });
  // 저주 파동: 0.9s 예고(떠오르며 팔 벌리고 구슬 머리 위로, 룬 고리 확장) → 내리꽂아 주변 원
  r.def('castNova', { dur: 2.0, windup: [0, 0.9], hit: [0.9, 1.1], impact: 0.95, shape: { type: 'circle', r: 3.2 }, keys: [
    [0, {}],
    [0.2, { hipsP: [0, -0.12, 0], chest: [16, 0, 0], shL: [-20, 0, 10], shR: [-20, 0, -10] }, 'o2'],
    [0.7, { hipsP: [0, 0.55, 0], hips: [-6, 0, 0], chest: [-14, 0, 0], head: [-24, 0, 0], shL: [-150, 0, 40], elL: [-20, 0, 0], shR: [-150, 0, -40], elR: [-20, 0, 0], haL: [0, 0, 0], haR: [0, 0, 0], orbP: [0, 1.15, -0.22], orbS: 1.0, orbK: 1.5, ringS: 1.8, ringK: 2, eye: 1 }, 'o'],
    [0.9, { hipsP: [0, 0.62, 0], chest: [-18, 0, 0], shL: [-160, 0, 48], shR: [-160, 0, -48], orbS: 1.4, orbK: 3, ringS: 2.6, ringK: 3, eye: 2 }, 'l'],
    [0.96, { hipsP: [0, -0.18, 0.04], hips: [16, 0, 0], chest: [26, 0, 0], head: [12, 0, 0], shL: [-40, 0, 70], elL: [-5, 0, 0], shR: [-40, 0, -70], elR: [-5, 0, 0], orbP: [0, -0.42, 0.15], orbS: -0.6, orbK: 4, ringS: 4.2, ringK: 4 }, 'i'],
    [1.1, { hipsP: [0, -0.22, 0.04], chest: [30, 0, 0], ringS: 4.8, ringK: -1, orbK: 0.5 }, 'o'],
    [1.5, { hipsP: [0, -0.06, 0], chest: [12, 0, 0], ringS: 0, ringK: 0, orbS: -0.2, eye: 0 }, 's'],
    [2.0, { ...B, orbP: [0, 0, 0], orbS: 0, orbK: 0, ringS: 0, ringK: 0, hipsP: [0, 0, 0] }, 's']] });
  // 순간이동: 소용돌이치며 사라짐(release=위치 옮길 때) → 다시 나타남
  r.def('blink', { dur: 1.0, release: 0.42, teleport: 0.42, keys: [
    [0, {}],
    [0.12, { scale: 1.08, hipsP: [0, -0.08, 0], chest: [14, 0, 0], shL: [-20, 0, 50], shR: [-20, 0, -50], orbK: 1.5, eye: 1 }, 'o2'],
    [0.38, { scale: 0.0, hips: [0, 300, 0], hipsP: [0, 0.3, 0], orbK: 3 }, 'i'],
    [0.42, { scale: 0.0, hips: [0, 300, 0] }, 'l'],
    [0.46, { scale: 0.0, hips: [0, -200, 0], orbK: 2 }, 'h'],
    [0.72, { scale: 1.1, hips: [0, 10, 0], hipsP: [0, 0.12, 0], shL: [-60, 0, 40], shR: [-60, 0, -40] }, 'o'],
    [1.0, { ...B, scale: 1, hips: B.hips, hipsP: [0, 0, 0], orbK: 0, eye: 0 }, 's']] });
  r.def('hit', { dur: 0.45, keys: [[0, {}], [0.06, { hips: [-14, 10, 4], chest: [-16, 8, 0], head: [-26, -14, 10], shL: [-10, 0, 40], shR: [-10, 0, -40], hipsP: [0, 0.04, -0.12], orbS: -0.3, mv: -0.15, eye: 1.5 }, 'o'], [0.45, { ...B, hipsP: [0, 0, 0], orbS: 0, mv: -0.2, eye: 0 }, 's']] });
  r.def('stagger', { dur: 1.3, move: -0.6, keys: [[0, {}],
    [0.1, { hips: [-20, -14, 8], chest: [-22, -10, 6], head: [-30, 20, -12], shL: [10, 0, 60], shR: [-60, 0, -70], elR: [-10, 0, 0], hipsP: [0, 0.1, -0.1], orbP: [0.1, -0.3, -0.1], orbS: -0.4, orbK: -0.6, mv: -0.4 }, 'o'],
    [0.5, { hips: [20, 6, -6], chest: [24, 4, -8], head: [22, -10, 14], hipsP: [0, -0.35, 0], shL: [-10, 0, 30], shR: [-10, 0, -30], orbK: -0.8, mv: -0.6 }, 's'],
    [0.75, { orbK: 0.3 }, 'l'], [0.85, { orbK: -0.7 }, 'l'],
    [1.3, { ...B, hipsP: [0, 0, 0], orbP: [0, 0, 0], orbS: 0, orbK: 0, mv: -0.6 }, 's']] });
  r.def('death', { dur: 2.4, keys: [[0, {}],
    [0.1, { hips: [-20, 0, 0], chest: [-30, 0, 0], head: [-40, 0, 0], shL: [-120, 0, 70], shR: [-120, 0, -70], orbS: 0.8, orbK: 4, eye: 2, hipsP: [0, 0.1, 0] }, 'o'],
    [0.5, { chest: [-34, 14, 6], head: [-50, -20, 10], hipsP: [0, 0.2, 0], orbS: -1, orbK: 6 }, 's'],
    [0.6, { dissolve: 0 }, 'l'],
    [2.0, { dissolve: 1, eye: 3 }, 'i2'], [2.4, { dissolve: 1, eye: -1 }]] });
  return r;
}


// ═════════════════════════ 4. 보스: 잿돌 수호자 ═════════════════════════
function buildGolem() {
  const r = new Rig('golem', { ol: 0.05, seed: 44 });
  const STONE = toon(PAL.stone), STONE_D = toon(PAL.stoneDark), STONE_L = toon(mix(PAL.stone, PAL.bone, 0.22)), STONE_W = toon(mix(PAL.stoneDark, PAL.ember, 0.12));
  const MOSS = toon(PAL.moss), MOSS_L = toon(mix(PAL.moss, PAL.goblin, 0.5)), IRON = toon(shade(PAL.rust, 0.55)), IRON_L = toon(PAL.rust);
  const EMBER = r.gl(PAL.ember, 2.3, 'ember'), EMBER_HOT = r.gl(mix(PAL.ember, PAL.torch, 0.6), 4.0, 'ember'), CORE = r.gl(mix(PAL.ember, PAL.torch, 0.45), 4.5, 'core');
  const MAGMA = r.gl(PAL.ember, 1.5, 'ember'), FIST = r.gl(mix(PAL.ember, PAL.torch, 0.3), 3.2, 'fist'), EYE = r.gl(mix(PAL.ember, PAL.torch, 0.7), 5, 'eye');
  const RUNE = r.gl(PAL.curse, 2.6, 'rune');
  r.j('hips', null, [0, 2.75, 0]); r.j('spine', 'hips', [0, 0.55, 0]); r.j('chest', 'spine', [0, 1.35, -0.1]);
  r.j('neck', 'chest', [0, 1.15, 0.75]); r.j('head', 'neck', [0, 0.2, 0.3]); r.j('jaw', 'head', [0, -0.18, 0.15], 'XYZ');
  r.j('shL', 'chest', [1.55, 0.95, 0], 'ZXY'); r.j('elL', 'shL', [0, -1.45, 0], 'ZXY'); r.j('haL', 'elL', [0, -1.25, 0], 'ZXY');
  r.j('shR', 'chest', [-1.85, 1.05, 0], 'ZXY'); r.j('elR', 'shR', [0, -1.55, 0], 'ZXY'); r.j('haR', 'elR', [0, -1.35, 0], 'ZXY');
  for (const [s, x] of [['L', 1], ['R', -1]]) { r.j('th' + s, 'hips', [0.8 * x, -0.25, 0], 'ZXY'); r.j('kn' + s, 'th' + s, [0, -1.1, 0], 'ZXY'); r.j('ft' + s, 'kn' + s, [0, -1.1, 0], 'ZXY'); r.leg(s, 'th' + s, 'kn' + s, 'ft' + s); }
  r.j('core', 'chest', [0, 0.38, 0.92]); r.j('rock', 'haR', [0, -1.35, 0.85]);
  let seed = 1, gid = 0;
  const rockSurf = (g, dir) => { const p = g.attributes.position, v = new THREE.Vector3(); let m = 0; for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const l = v.length(); if (l > 0 && v.dot(dir) / l > 0.9) m = Math.max(m, v.dot(dir)); } return m; };
  // 바위 하나 = 파편 하나. cracks: [[dx,dy,dz, len, rotDeg]] 표면 위 빛나는 금
  const rock = (j, rad, p, sc = [1, 1, 1], mat = STONE, det = 1, o = {}) => {
    const g = rockG(rad, det, seed++, sc[0], sc[1], sc[2], o.amt ?? 0.17), id = 'r' + (gid++);
    r.add(j, g, mat, { p, g: id, r: o.r, ol: o.ol ?? 0.05 });
    for (const c of o.cracks || []) {
      const dir = new THREE.Vector3(c[0], c[1], c[2]).normalize(); const d = rockSurf(g, dir) * 0.97;
      const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), dir); const e = new THREE.Euler().setFromQuaternion(q);
      const pp = [p[0] + dir.x * d, p[1] + dir.y * d, p[2] + dir.z * d];
      // 지그재그 금(3마디, 얇게)
      let cx = 0, cy = -c[3] * 0.75, ang = (c[4] || 0);
      for (let k = 0; k < 3; k++) {
        const L = c[3] * (0.55 - k * 0.08), a2 = (ang + (k % 2 ? 38 : -30)) * D2R;
        const seg = rbox(0.055 - k * 0.008, L, 0.06, 0.015, 1).translate(0, L / 2, 0).rotateZ(a2).translate(cx, cy, 0); seg.applyQuaternion(q);
        r.add(j, seg, k === 0 && c[5] ? EMBER_HOT : EMBER, { p: pp, g: id, ol: 0 });
        cx += -Math.sin(a2) * L; cy += Math.cos(a2) * L;
      }
    }
    return id;
  };
  const moss = (j, rad, p, sc = [1, 0.35, 1], id) => r.add(j, rockG(rad * 0.8, 1, seed++, sc[0], sc[1], sc[2], 0.25), seed % 2 ? MOSS : MOSS_L, { p, g: id || ('m' + (gid++)), ol: 0.03 });
  // ── 골반·허리 ──
  const pel = rock('hips', 0.95, [0, -0.05, 0], [1.35, 0.72, 0.95], STONE_D, 1, { cracks: [[0, -0.2, 1, 0.6, 20]] });
  rock('hips', 0.5, [0.75, -0.1, 0.1], [1, 0.9, 1], STONE); rock('hips', 0.5, [-0.75, -0.1, 0.1], [1, 0.9, 1], STONE);
  r.add('hips', sphG(0.7, 8, 6), MAGMA, { p: [0, 0.35, 0], s: [1.3, 0.6, 1], g: pel, ol: 0 });
  rock('spine', 0.85, [0, 0.25, 0.05], [1.2, 0.85, 0.95], STONE, 1, { cracks: [[0.3, 0, 1, 0.7, -15]] });
  rock('spine', 0.45, [0.85, 0.35, -0.1], [1, 1, 1], STONE_D, 0); rock('spine', 0.45, [-0.85, 0.4, -0.05], [1, 1, 1], STONE_D, 0);
  rock('spine', 0.55, [0, 0.5, -0.7], [1.2, 1, 0.9], STONE_D);
  // ── 몸통: 거대한 바위 덩어리 + 가운데 핵 ──
  const tor = rock('chest', 1.2, [0, 0.35, -0.25], [1.3, 1.05, 0.95], STONE, 1, { cracks: [[0.5, 0.5, 0.7, 0.9, 30, 1], [-0.6, 0.2, 0.75, 0.8, -20]] });
  r.add('chest', sphG(1.05, 10, 7), MAGMA, { p: [0, 0.3, 0.05], s: [1.25, 1, 0.95], g: tor, ol: 0 }); // 바위 틈 사이로 비치는 용암 속
  for (const x of [1, -1]) rock('chest', 0.62, [0.62 * x, 0.42, 0.72], [1.05, 1.1, 0.75], STONE_L, 1, { cracks: [[0.6 * x, 0.3, 1, 0.5, 40 * x]] });
  rock('chest', 0.5, [0, 1.0, 0.65], [1.5, 0.6, 0.8], STONE_L); // 핵 위 쇄골 바위
  rock('chest', 0.55, [0, -0.3, 0.75], [1.4, 0.7, 0.8], STONE, 1, { cracks: [[0, -0.3, 1, 0.5, 80]] });
  const coreId = 'core';
  r.add('core', sphG(0.34, 10, 8), CORE, { g: coreId, ol: 0 });
  r.add('core', new THREE.TorusGeometry(0.46, 0.05, 4, 16), RUNE, { g: coreId, ol: 0 });
  for (let i = 0; i < 4; i++) { const a = i / 4 * Math.PI * 2 + 0.4; r.add('core', rbox(0.12, 0.2, 0.06, 0.02, 1), RUNE, { p: [Math.cos(a) * 0.46, Math.sin(a) * 0.46, 0.02], r: [0, 0, a / D2R], g: coreId, ol: 0 }); }
  // 등 혹·어깨 큰 바위(오른쪽 더 큼) + 이끼
  const hb1 = rock('chest', 0.9, [0.55, 1.05, -0.65], [1, 0.9, 1], STONE_D, 1, { cracks: [[0.3, 1, -0.2, 0.7, 10]] });
  const hb2 = rock('chest', 0.85, [-0.6, 1.1, -0.55], [1, 0.95, 1], STONE_D);
  rock('chest', 0.6, [0, 1.35, -0.95], [1.1, 0.8, 1], STONE); rock('chest', 0.42, [0.15, 1.75, -0.5], [1, 1.3, 1], STONE_D, 0);
  rock('chest', 0.38, [-0.5, 1.7, -0.8], [1, 1.4, 1], STONE, 0); rock('chest', 0.35, [0.7, 1.55, -1.05], [1, 1.3, 1], STONE, 0);
  moss('chest', 0.75, [0.5, 1.5, -0.65], [1.1, 0.32, 1], hb1); moss('chest', 0.7, [-0.6, 1.55, -0.5], [1.1, 0.3, 1.1], hb2);
  const shLr = rock('chest', 0.78, [1.35, 1.05, -0.05], [1.05, 0.9, 1.05], STONE, 1, { cracks: [[0.5, 0.6, 0.6, 0.55, 25]] });
  const shRr = rock('chest', 1.0, [-1.6, 1.2, -0.05], [1.05, 0.95, 1.1], STONE, 1, { cracks: [[-0.5, 0.6, 0.6, 0.7, -25, 1]] });
  moss('chest', 0.62, [1.4, 1.62, -0.05], [1.05, 0.3, 1.05], shLr); moss('chest', 0.82, [-1.62, 1.92, -0.05], [1.1, 0.3, 1.1], shRr);
  for (let i = 0; i < 3; i++) rock('chest', 0.28, [-1.9 + i * 0.32, 2.05 + (i % 2) * 0.12, -0.35 + i * 0.25], [1, 1.6, 1], STONE_D, 0); // 어깨 위 뾰족 바위
  // ── 머리: 어깨 사이 낮게, 튀어나온 이마·불타는 눈·이마의 저주 룬 ──
  const hd = rock('head', 0.52, [0, 0.05, 0], [1.15, 0.85, 1.05], STONE);
  r.add('head', sphG(0.38, 8, 6), MAGMA, { p: [0, -0.05, 0.12], s: [1, 0.7, 1], g: hd, ol: 0 });
  rock('head', 0.42, [0, 0.3, 0.22], [1.55, 0.55, 0.9], STONE_L, 1, { amt: 0.12 });
  for (const x of [1, -1]) r.add('head', rbox(0.24, 0.07, 0.1, 0.03, 1), EYE, { p: [0.19 * x, 0.12, 0.5], r: [0, 18 * x, -12 * x], g: hd, ol: 0 });
  r.add('head', rbox(0.13, 0.2, 0.06, 0.02, 1), RUNE, { p: [0, 0.38, 0.58], r: [-20, 0, 45], g: hd, ol: 0 });
  moss('head', 0.4, [0.05, 0.52, 0.0], [1.2, 0.35, 1.1], hd);
  const jw = rock('jaw', 0.4, [0, -0.08, 0.15], [1.3, 0.6, 0.9], STONE_D);
  r.add('jaw', rbox(0.42, 0.06, 0.08, 0.02, 1), EMBER_HOT, { p: [0, 0.05, 0.42], g: jw, ol: 0 });
  // ── 왼팔 ──
  rock('shL', 0.55, [0.05, -0.35, 0], [1, 1.1, 1], STONE_D); rock('shL', 0.5, [0.05, -1.0, 0.0], [1, 1.2, 1], STONE, 1, { cracks: [[1, 0, 0.6, 0.45, 70]] });
  rock('elL', 0.48, [0, 0, 0], [1, 1, 1], STONE_D, 0); rock('elL', 0.55, [0, -0.55, 0.03], [1, 1.3, 1], STONE); rock('elL', 0.45, [0, -1.0, 0.05], [1.05, 1, 1.05], STONE_L);
  rock('haL', 0.52, [0, -0.3, 0.05], [1.1, 1, 1.15], STONE); for (let i = 0; i < 3; i++) rock('haL', 0.2, [-0.25 + i * 0.25, -0.65, 0.35], [1, 1.4, 1], STONE_D, 0);
  // ── 오른팔: 비대칭 거대 주먹 ──
  rock('shR', 0.72, [-0.05, -0.45, 0], [1, 1.1, 1], STONE_D, 1, { cracks: [[-1, 0.2, 0.5, 0.6, 60]] }); rock('shR', 0.62, [-0.08, -1.15, 0.05], [1, 1.2, 1], STONE);
  rock('elR', 0.56, [0, 0, 0], [1, 1, 1], STONE_D, 0); rock('elR', 0.72, [0, -0.62, 0.02], [1.05, 1.25, 1.05], STONE, 1, { cracks: [[0, 0, 1, 0.8, 5, 1]] }); rock('elR', 0.62, [0, -1.2, 0.0], [1.15, 1, 1.15], STONE_L);
  const fst = rock('haR', 0.88, [0, -0.6, 0.05], [1.12, 1.05, 1.12], STONE, 1, { cracks: [[0, -0.2, 1, 0.8, 0, 1], [1, -0.3, 0.3, 0.6, 40], [-1, -0.2, 0.4, 0.6, -40]] });
  r.add('haR', sphG(0.75, 8, 6), FIST, { p: [0, -0.6, 0.05], g: fst, ol: 0 });
  for (let i = 0; i < 4; i++) rock('haR', 0.33, [-0.48 + i * 0.32, -0.95 - Math.abs(i - 1.5) * 0.06, 0.62], [1, 0.9, 1.1], STONE_D, 0);
  rock('haR', 0.45, [0.6, -0.45, 0.25], [1, 1.2, 1], STONE_D, 0); rock('haR', 0.5, [0, -0.1, -0.35], [1.2, 0.8, 1], STONE, 0);
  // 손목 족쇄(쇠·룬)
  for (const [j, rr, y] of [['elL', 0.52, -1.0], ['elR', 0.68, -1.2]]) {
    r.add(j, new THREE.TorusGeometry(rr, 0.1, 4, 12).rotateX(Math.PI / 2), IRON, { p: [0, y, 0.02], g: 'shackle' + j, ol: 0.04 });
    for (let i = 0; i < 4; i++) { const a = i / 4 * Math.PI * 2; r.add(j, rbox(0.14, 0.16, 0.05, 0.02, 1), RUNE, { p: [Math.cos(a) * (rr + 0.1), y, Math.sin(a) * (rr + 0.1)], r: [0, -a / D2R + 90, 0], g: 'shackle' + j, ol: 0 }); }
  }
  // ── 다리 ──
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    rock('th' + s, 0.7, [0, -0.5, 0], [1, 1.3, 1], STONE, 1, { cracks: [[x, 0, 0.6, 0.5, 60 * x]] });
    rock('kn' + s, 0.5, [0, 0.05, 0.12], [1, 1, 1], STONE_D, 0); rock('kn' + s, 0.6, [0, -0.55, 0], [1, 1.2, 1], STONE);
    r.add('ft' + s, rbox(1.05, 0.32, 1.45, 0.12), STONE_D, { p: [0, -0.14, 0.25] });
    for (let i = 0; i < 3; i++) rock('ft' + s, 0.25, [-0.33 + i * 0.33, -0.06, 0.98], [1, 0.7, 1.2], STONE, 0, { amt: 0.1 });
    rock('ft' + s, 0.45, [0, 0.05, 0.1], [1.1, 0.8, 1.1], STONE, 0);
  }
  // ── 몸을 감은 룬 사슬(왼어깨→오른허리) ──
  const linkG = () => new THREE.TorusGeometry(0.16, 0.05, 3, 6);
  const chainPts = [[1.3, 1.2, 0.55], [0.95, 0.85, 1.0], [0.45, 0.35, 1.25], [-0.15, -0.15, 1.15], [-0.75, -0.55, 0.9], [-1.15, -0.85, 0.4]];
  const curve = new THREE.CatmullRomCurve3(chainPts.map(p => new THREE.Vector3(...p)));
  const NL = 16;
  for (let i = 0; i < NL; i++) {
    const u = i / (NL - 1), p = curve.getPointAt(u), tn = curve.getTangentAt(u);
    const g = linkG(); const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(1, 0, 0), tn); if (i % 2) q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2)); g.applyQuaternion(q);
    r.add('chest', g, i % 3 === 1 ? RUNE : IRON, { p: [p.x, p.y, p.z], g: 'chain' + (i >> 2), ol: 0.03 });
  }
  r.sockets.core = r.J.core; r.sockets.fist = r.J.haR; r.sockets.handRock = r.J.rock; r.sockets.head = r.J.head;
  // 던질 바위(손에 쥠, rockThrow 때만 보임)
  r.add('rock', rockG(0.55, 1, 777, 1, 0.9, 1, 0.2), STONE_D, { g: 'thrown', ol: 0.04 });
  r.add('rock', rbox(0.06, 0.5, 0.06, 0.02, 1).rotateZ(0.6), EMBER, { p: [0.1, 0, 0.5], g: 'thrown', ol: 0 });
  // 손목에서 늘어진 끊어진 사슬(흔들림)
  for (const [s, rr, y] of [['L', 0.52, -1.05], ['R', 0.68, -1.25]]) for (const k of [0, 1]) {
    const ang = k ? 2.2 : -0.6;
    r.dangle({ anchor: r.J['el' + s], local: [Math.cos(ang) * (rr + 0.1), y, Math.sin(ang) * (rr + 0.1)], dir: [Math.cos(ang) * 0.2, -1, Math.sin(ang) * 0.2], n: k ? 4 : 6, len: 0.26, make: i => { const g = linkG().rotateY(i % 2 ? Math.PI / 2 : 0).rotateX(Math.PI / 2).translate(0, -0.13, 0); return new THREE.Mesh(g, i % 3 === 2 ? RUNE : IRON); }, damp: 0.95, stiff: 0.02, floor: 0.22 });
  }
  r.build();
  r.height = 7.0; r.radius = 2.4; r.weakPoint = r.J.core;
  r.J.rock.visible = false;
  r.guards = [{ joint: 'haR', chain: ['haR', 'elR', 'shR'], pts: [[0, -1.5, 0.05], [0, -1.15, 0.75], [0.85, -0.7, 0.3], [-0.85, -0.7, 0.3], [0, -0.6, 1.0]].map(p => new THREE.Vector3(...p)), margin: 0.0 },
    { joint: 'haL', chain: ['haL', 'elL', 'shL'], pts: [[0, -0.85, 0.35], [0, -0.75, 0.05], [0.5, -0.4, 0.1], [-0.5, -0.4, 0.1]].map(p => new THREE.Vector3(...p)), margin: 0.0 }];
  r.debrisCfg = { seed: 13, centerY: 3, spread: 1.6, up: 2.0, spin: 2.2, delay: (pc, R) => { const w = new THREE.Vector3(); pc.getWorldPosition(w); return pc.name.includes('core') ? 0.6 : Math.max(0, (w.y - 1) * 0.04) + R() * 0.15; } };
  r.custom = (P) => { r.J.rock.visible = (P.rockOn || 0) > 0.5; const fl = P.flare || 0; };
  r.base = {
    hipsP: [0, -0.12, 0], hips: [14, 0, 0], spine: [14, 0, 0], chest: [10, 0, 0], neck: [-32, 0, 0], head: [-4, 0, 0], jaw: [3, 0, 0],
    shL: [-8, 0, 12], elL: [-22, 0, 0], haL: [10, 0, 0], shR: [-6, 0, -10], elR: [-18, 0, 0], haR: [8, 0, 0],
    fL: [0.12, 0, 0.35], fR: [-0.12, 0, -0.35], fLy: -10, fRy: 10,
  };
  const B = r.base;
  r.overlay = (P, r, t) => {
    const br = Math.sin(r.time * 1.25); A(P, 'chest', [br * 2, 0, 0]); A(P, 'shL', [0, 0, br * 1.5]); A(P, 'shR', [0, 0, -br * 1.5]); A(P, 'hipsP', [0, br * 0.03, 0]);
    A(P, 'ember', Math.sin(r.time * 2.1) * 0.18); A(P, 'core', Math.sin(r.time * 3.3) * 0.15);
    const st = r.clips[r.cur]; if (st?.windup && t > st.windup[0] + (st.windup[1] - st.windup[0]) * 0.6 && t < st.windup[1]) { A(P, 'chest', [Math.sin(r.time * 31) * 0.7, Math.sin(r.time * 27) * 0.6, 0]); A(P, 'fist', 0.4 * Math.sin(r.time * 24)); }
  };
  r.def('idle', { dur: 3.2, loop: true, keys: [[0, {}],
    [1.6, { hipsP: [0, -0.16, 0], chest: [13, 3, 0], neck: [-30, 6, 0], head: [-2, 10, 3], shL: [-6, 0, 14], shR: [-4, 0, -12], elR: [-24, 0, 0], ember: 0.3 }, 's'],
    [3.2, { hipsP: B.hipsP, chest: B.chest, neck: B.neck, head: B.head, shL: B.shL, shR: B.shR, elR: B.elR, ember: 0 }, 's']] });
  r.def('walk', { dur: 2.0, loop: true, speed: 1.3, note: '속도 비례, 묵직한 걸음(발소리=땅 울림)', proc: walker({
    refSpeed: 1.3, stepLen: s => 0.85 + 0.35 * s, stance: 0.7, lift: 0.38, bob: 0.16, sway: 0.16, twist: 6, roll: 5, crouch: 0.05,
    baseF: { fL: [0.1, 0, 0], fR: [-0.1, 0, 0] },
    arms: (P, ph, amp) => { const s = Math.sin(ph * Math.PI * 2); A(P, 'shR', [-s * 9 * amp, 0, 0]); A(P, 'elR', [-Math.abs(s) * 6 * amp, 0, 0]); A(P, 'shL', [s * 12 * amp, 0, 0]); A(P, 'elL', [-Math.abs(s) * 10 * amp, 0, 0]); },
    extra: (P, ph, amp) => { A(P, 'chest', [3 * amp, -Math.sin(ph * Math.PI * 2) * 5 * amp, Math.sin(ph * Math.PI * 2) * 2 * amp]); A(P, 'head', [Math.cos(ph * Math.PI * 4) * 2 * amp, Math.sin(ph * Math.PI * 2) * 3 * amp, 0]); P.fLy = -8; P.fRy = 8; },
  }) });
  // 주먹 내려찍기: 1.0s 예고(오른 주먹 머리 위·주먹 불꽃) → 정면 3m 지점 원 r3.5
  r.def('slam', { dur: 3.0, windup: [0, 1.0], hit: [1.0, 1.15], impact: 1.04, move: 0.5, shape: { type: 'circle', r: 3.5, offset: 3.3 }, keys: [
    [0, {}],
    [0.3, { hipsP: [0, -0.4, 0], hips: [20, -6, 0], chest: [18, -10, 0], shR: [-30, 0, -14], elR: [-40, 0, 0], shL: [-30, 0, 20], elL: [-30, 0, 0], fist: 0.4 }, 'o2'],
    [0.75, { hipsP: [0, 0.05, -0.25], hips: [-2, -14, 0], spine: [-6, -8, 0], chest: [-14, -20, 0], neck: [-18, 10, 0], head: [-16, 8, 0], shR: [-168, 0, -20], elR: [-55, 0, 0], haR: [-10, 0, 0], shL: [-60, 0, 30], elL: [-40, 0, 0], jaw: [18, 0, 0], fist: 2, eye: 0.6, ember: 0.5 }, 'o'],
    [1.0, { chest: [-18, -24, 0], spine: [-9, -10, 0], shR: [-176, 0, -18], elR: [-62, 0, 0], fist: 3.2, eye: 1, ember: 0.8 }, 'l'],
    [0.85, { fL: [0.12, 0.3, 0.7] }, 's'],
    [1.04, { hipsP: [0, -0.55, 0.3], hips: [20, 8, 0], spine: [12, 6, 0], chest: [16, 10, 0], neck: [-40, 0, 0], head: [-4, 0, 0], shR: [-62, 0, 6], elR: [-8, 0, 0], haR: [20, 0, 0], shL: [-20, 0, 30], elL: [-45, 0, 0], jaw: [6, 0, 0], mv: 0.45, fL: [0.12, 0, 1.0], fist: 2.4 }, 'i'],
    [1.15, { hipsP: [0, -0.62, 0.32], chest: [20, 10, 0], mv: 0.5 }, 'o'],
    [1.7, { hipsP: [0, -0.58, 0.3], hips: [20, 8, 0], spine: [12, 6, 0], chest: [18, 10, 0], shR: [-62, 0, 6], elR: [-10, 0, 0], haR: [20, 0, 0], neck: [-36, 0, 0], fist: 0.6, eye: 0.2, ember: 0.2 }, 's'],
    [2.2, { hipsP: [0, -0.35, 0.1], hips: [16, 0, 0], spine: [14, 0, 0], chest: [12, 0, 0], shR: [-60, 0, -10], elR: [-50, 0, 0], haR: [10, 0, 0], shL: [-15, 0, 15], elL: [-25, 0, 0], fist: 0, eye: 0, ember: 0 }, 'o'],
    [2.55, { fR: [-0.12, 0.3, 0.3] }, 's'],
    [3.0, { ...B, mv: 0.5, fL: [0.12, 0, 1.0], fR: [-0.12, 0, 0.15] }, 's']] });
  // 팔 휩쓸기: 1.0s 예고(몸 오른쪽 비틀고 주먹 뒤로) → 180° 부채꼴 r6
  r.def('sweep', { dur: 2.8, windup: [0, 1.0], hit: [1.0, 1.45], move: 0.3, shape: { type: 'arc', range: 6, angle: 180 }, keys: [
    [0, {}],
    [0.45, { hipsP: [0, -0.5, -0.05], hips: [12, -30, 0], spine: [10, -20, 0], chest: [8, -32, 0], neck: [-30, 30, 0], head: [-6, 18, 0], shR: [-50, 0, -75], elR: [-20, 0, 0], shL: [-70, 0, 30], elL: [-40, 0, 0], fist: 1.5, eye: 0.5 }, 'o'],
    [1.0, { chest: [8, -42, 0], spine: [10, -26, 0], shR: [-48, 0, -82], fist: 3, eye: 1 }, 'l'],
    [1.18, { hips: [16, 6, 0], spine: [14, 10, 0], chest: [16, 18, 0], neck: [-34, 0, 0], head: [-6, 0, 0], shR: [-78, 0, -8], elR: [-6, 0, 0], shL: [-40, 0, 40], hipsP: [0, -0.62, 0.1], mv: 0.15, fL: [0.12, 0, 0.75] }, 'i'],
    [1.08, { fL: [0.12, 0.3, 0.55] }, 's'],
    [1.45, { hips: [16, 30, 0], spine: [14, 26, 0], chest: [16, 50, 0], head: [-6, -20, 0], shR: [-74, 0, 40], elR: [-14, 0, 0], shL: [-15, 0, 35], mv: 0.3, fist: 2 }, 'o'],
    [1.7, { chest: [16, 58, 0], shR: [-66, 0, 48] }, 'o'],
    [2.3, { hipsP: [0, -0.3, 0], hips: [14, 8, 0], spine: [14, 4, 0], chest: [10, 10, 0], shR: [-30, 0, -10], elR: [-30, 0, 0], shL: [-12, 0, 14], fist: 0, eye: 0 }, 's'],
    [2.45, { fR: [-0.12, 0.3, 0.2] }, 's'],
    [2.8, { ...B, mv: 0.3, fL: [0.12, 0, 0.75], fR: [-0.12, 0, 0.05] }, 's']] });
  // 발 구르기: 0.9s 예고(오른발 높이 들고 팔 벌림) → 땅울림 고리 3개(0.22s 간격)
  r.def('stomp', { dur: 2.6, windup: [0, 0.9], hit: [0.9, 1.45], impact: [0.95, 1.17, 1.39], shape: { type: 'rings', radii: [2.5, 4.5, 6.5], interval: 0.22, r: 6.5 }, keys: [
    [0, {}],
    [0.25, { hipsP: [0, -0.35, 0], chest: [16, 0, 0] }, 'o2'],
    [0.7, { hipsP: [0.45, 0.0, 0], hips: [4, 0, -10], spine: [0, 0, -6], chest: [-10, 0, -8], neck: [-20, 0, 0], head: [-18, 0, 0], shR: [-25, 0, -80], elR: [-55, 0, 0], shL: [-25, 0, 80], elL: [-55, 0, 0], fR: [-0.2, 1.45, 0.75], fRa: -25, ember: 0.6, eye: 0.6, jaw: [16, 0, 0] }, 'o'],
    [0.9, { hipsP: [0.5, 0.05, 0], fR: [-0.2, 1.6, 0.8], shR: [-30, 0, -92], shL: [-30, 0, 92], ember: 1.2, eye: 1.2 }, 'l'],
    [0.95, { hipsP: [0, -0.7, 0.05], hips: [24, 0, 4], spine: [16, 0, 2], chest: [22, 0, 0], neck: [-36, 0, 0], head: [-6, 0, 0], shR: [-20, 0, -25], elR: [-30, 0, 0], shL: [-20, 0, 25], elL: [-30, 0, 0], fR: [-0.12, 0, 0.6], fRa: 0, jaw: [4, 0, 0], ember: 2 }, 'i'],
    [1.05, { hipsP: [0, -0.8, 0.05], chest: [27, 0, 0] }, 'o'],
    [1.5, { hipsP: [0, -0.6, 0], chest: [20, 0, 0], ember: 0.6 }, 's'],
    [2.1, { fR: [-0.12, 0.3, 0.2] }, 's'], [2.6, { ...B, fR: [-0.12, 0, -0.2], fL: B.fL, ember: 0, eye: 0 }, 's']] });
  // 바위 던지기: 땅에서 바위 뜯어(0.5s) → 뒤로 크게 감고 → 1.25s 투척(release, 투사체)
  r.def('rockThrow', { dur: 2.8, windup: [0, 1.15], hit: [1.25, 1.35], release: 1.25, shape: { type: 'projectile', speed: 14, len: 16, width: 1.4, arc: true }, keys: [
    [0, {}],
    [0.5, { hipsP: [0, -0.9, 0.1], hips: [30, -15, 0], spine: [20, -10, 0], chest: [20, -15, 0], neck: [-40, 15, 0], shR: [-40, 0, -35], elR: [-20, 0, 0], haR: [30, 0, 0], shL: [-30, 0, 25], elL: [-30, 0, 0], rockOn: 0 }, 'o'],
    [0.52, { rockOn: 1 }, 'h'],
    [0.6, { hipsP: [0, -0.8, 0.05] }, 's'],
    [1.0, { hipsP: [0, -0.1, -0.3], hips: [-6, -24, 0], spine: [-8, -16, 0], chest: [-16, -32, 0], neck: [-20, 30, 0], head: [-14, 10, 0], shR: [-150, 0, -50], elR: [-90, 0, 0], haR: [-10, 0, 0], shL: [-80, 0, 30], elL: [-20, 0, 0], ember: 0.6, fist: 1, eye: 0.8 }, 'o'],
    [1.15, { chest: [-20, -38, 0], shR: [-158, 0, -55], elR: [-100, 0, 0], ember: 1, eye: 1.2 }, 'l'],
    [1.25, { hipsP: [0, -0.45, 0.3], hips: [18, 18, 0], spine: [14, 14, 0], chest: [18, 26, 0], neck: [-32, -10, 0], head: [-10, 0, 0], shR: [-120, 0, 10], elR: [-10, 0, 0], haR: [-20, 0, 0], shL: [-20, 0, 25], elL: [-40, 0, 0], mv: 0.35, fL: [0.12, 0, 0.8] }, 'i'],
    [1.12, { fL: [0.12, 0.35, 0.55] }, 's'],
    [1.26, { rockOn: 0 }, 'h'],
    [1.45, { chest: [22, 32, 0], shR: [-85, 0, 20], mv: 0.4 }, 'o'],
    [2.2, { hipsP: [0, -0.25, 0.05], hips: [14, 4, 0], spine: [14, 2, 0], chest: [10, 4, 0], shR: [-20, 0, -10], elR: [-20, 0, 0], shL: [-10, 0, 12], ember: 0, fist: 0, eye: 0 }, 's'],
    [2.4, { fR: [-0.12, 0.3, 0.2] }, 's'],
    [2.8, { ...B, mv: 0.4, fL: [0.12, 0, 0.8], fR: [-0.12, 0, 0.05] }, 's']] });
  // 포효(2페이즈 전환): 웅크렸다 → 상체 젖히며 팔 벌림, 불씨 폭발적으로 밝아짐(impact=화면 흔들림)
  r.def('roar', { dur: 3.4, impact: 1.25, note: '2페이즈 전환. 끝나면 엔진이 setGlow(1.6~2) 유지 권장', keys: [
    [0, {}],
    [0.7, { hipsP: [0, -0.7, -0.05], hips: [26, 0, 0], spine: [24, 0, 0], chest: [26, 0, 0], neck: [-10, 0, 0], head: [20, 0, 0], shL: [-40, 0, -10], elL: [-100, 0, 0], shR: [-40, 0, 10], elR: [-100, 0, 0], ember: -0.4, core: -0.5, eye: -0.5 }, 'o2'],
    [1.25, { hipsP: [0, 0.05, -0.2], hips: [-4, 0, 0], spine: [-10, 0, 0], chest: [-22, 0, 0], neck: [-14, 0, 0], head: [-40, 0, 0], jaw: [38, 0, 0], shL: [-110, 0, 70], elL: [-30, 0, 0], shR: [-110, 0, -70], elR: [-30, 0, 0], ember: 3.5, core: 3, eye: 3, fist: 2.5, rune: 2 }, 'o'],
    [2.3, { chest: [-18, 0, 0], head: [-36, 0, 0], jaw: [34, 0, 0], shL: [-104, 0, 66], shR: [-104, 0, -66], ember: 2.2, core: 2, eye: 2, fist: 1.5, rune: 1 }, 's'],
    [3.4, { ...B, ember: 0.4, core: 0.4, eye: 0.4, fist: 0, rune: 0 }, 's']] });
  // 돌진: 1.0s 예고(어깨 숙이고 발 긁기) → 12m 직선
  const cv = t => { if (t < 1.0) return 0; if (t < 1.3) { const u = t - 1.0; return 0.5 * 37.4 * u * u; } if (t < 2.2) return 1.683 + 11.22 * (t - 1.3); if (t < 2.75) { const u = t - 2.2; return 11.78 + 11.22 * u - 0.5 * 20.4 * u * u; } return 14.87; };
  const tot = cv(3); const cvn = t => cv(t) * 12 / tot;
  const run = runKeys(cvn, 1.05, 2.25, 5, 'L', { L: 0.12, R: -0.12 }, 0.55, 0.9, { L: 0.35, R: -0.35 });
  r.def('charge', { dur: 3.4, windup: [0, 1.0], hit: [1.0, 2.2], move: 12, shape: { type: 'line', len: 12, width: 3.5 }, ev: [[0.5, 'footstep'], [0.8, 'footstep'], [1.29, 'footstep'], [1.53, 'footstep'], [1.77, 'footstep'], [2.01, 'footstep'], [2.25, 'footstep']], keys: [
    [0, {}],
    [0.4, { hipsP: [0, -0.4, -0.1], hips: [20, 20, 0], spine: [12, 10, 0], chest: [10, 12, 0], neck: [-38, -10, 0], head: [-10, -10, 0], shR: [-30, 0, -15], elR: [-30, 0, 0], shL: [20, 0, 25], elL: [-50, 0, 0], fR: [-0.12, 0.3, -0.6], eye: 0.8, ember: 0.5 }, 'o'],
    [0.6, { fR: [-0.12, 0, -0.85] }, 'i2'], [0.72, { fR: [-0.12, 0.25, -0.55] }, 'o2'], [0.85, { fR: [-0.12, 0, -0.8] }, 'i2'],
    [1.0, { hipsP: [0, -0.45, -0.05], hips: [24, 22, 0], eye: 1.5, ember: 1 }, 'l'],
    [1.3, { hips: [26, 16, 0], spine: [14, 8, 0], chest: [10, 10, 0], hipsP: [0, -0.35, 0.2], shR: [-40, 0, -20], shL: [-20, 0, 30] }, 'o'],
    ...run.keys,
    [2.25, { hips: [8, 0, 0], spine: [4, 0, 0], chest: [0, 0, 0], hipsP: [0, -0.45, -0.2], shR: [-60, 0, -40], shL: [-60, 0, 40], neck: [-24, 0, 0] }, 'o'],
    [2.75, { mv: 12, hipsP: [0, -0.4, -0.1], eye: 0, ember: 0, fL: [0.12, 0, run.end.L], fR: [-0.12, 0, run.end.R] }, 'o'],
    [3.4, { ...B, mv: 12, fL: [0.12, 0, 12.35], fR: [-0.12, 0, 11.65] }, 's']] });
  r.def('hit', { dur: 0.6, keys: [[0, {}], [0.1, { chest: [-6, 8, 4], neck: [-40, -8, 0], head: [-12, -10, 4], shR: [-2, 0, -16], shL: [-4, 0, 18], hipsP: [0, -0.16, -0.06], ember: 0.8, core: 0.8 }, 'o'], [0.6, { ...B, ember: 0, core: 0 }, 's']] });
  // 경직: 한쪽 무릎 꿇고 오른 주먹으로 땅 짚음 → 가슴 핵 노출(약점)
  r.def('stagger', { dur: 2.8, move: -0.4, note: '핵(weakPoint) 노출 — 0.4~2.2초 사이 큰 피해 구간 권장', keys: [[0, {}],
    [0.15, { chest: [-14, -12, -6], spine: [-6, 0, 0], neck: [-20, 12, 0], head: [-20, 14, 8], hipsP: [0, -0.2, -0.15], shR: [10, 0, -35], shL: [6, 0, 35], mv: -0.25, core: 1.5, ember: 1 }, 'o'],
    [0.5, { hipsP: [0, -1.25, 0.05], hips: [8, 0, 4], spine: [-6, 0, 0], chest: [-14, 0, 2], neck: [-24, 0, 0], head: [6, 0, 6], fL: [0.12, 0, 0.9], fR: [-0.12, 0.05, -0.9], fRa: 60, shR: [-35, 0, -8], elR: [-10, 0, 0], shL: [-10, 0, 20], elL: [-60, 0, 0], mv: -0.4, core: 2.5 }, 'i2'],
    [0.6, { hipsP: [0, -1.32, 0.05] }, 'o'],
    [1.3, { hipsP: [0, -1.27, 0.05], chest: [-11, 0, 2], head: [10, -6, 6], core: 1.5 }, 's'], [1.9, { hipsP: [0, -1.3, 0.05], chest: [-14, 0, 2], head: [4, 6, 6], core: 2.5 }, 's'],
    [2.3, { hipsP: [0, -0.5, 0], hips: [16, 0, 0], spine: [12, 0, 0], chest: [8, 0, 0], neck: [-32, 0, 0], head: [-4, 0, 0], shR: [-10, 0, -10], elR: [-20, 0, 0], shL: [-8, 0, 12], elL: [-22, 0, 0], fR: [-0.12, 0.3, -0.5], fRa: 10, core: 0.3 }, 's'],
    [2.8, { ...B, mv: -0.4, fL: [0.12, 0, 0.9], fR: [-0.12, 0, 0.2], fRa: 0, core: 0, ember: 0 }, 's']] });
  // 죽음: 뒤로 휘청 → 무릎 꿇음 → 금이 터질 듯 빛나고 → 바위 조각으로 무너짐(핵은 마지막에 꺼짐)
  r.def('death', { dur: 4.6, ev: [[2.0, 'break'], [2.0, 'impact']], keys: [[0, {}],
    [0.3, { chest: [-20, 10, -8], neck: [-14, 0, 0], head: [-40, 10, 0], jaw: [36, 0, 0], shR: [-50, 0, -40], shL: [-60, 0, 40], hipsP: [0, -0.1, -0.2], mv: -0.3, ember: 1.5, core: 2, eye: 2 }, 'o'],
    [1.1, { hipsP: [0, -1.35, 0.0], hips: [10, 0, 0], spine: [6, 0, 0], chest: [14, 0, 0], neck: [-20, 0, 0], head: [20, 0, 0], jaw: [10, 0, 0], shR: [-10, 0, -20], elR: [-10, 0, 0], shL: [-10, 0, 20], elL: [-20, 0, 0], fL: [0.12, 0, 0.5], fR: [-0.12, 0.05, -0.9], fRa: 60, ember: 2, eye: 0.5 }, 'i2'],
    [1.95, { chest: [18, 0, 0], head: [30, 0, 0], ember: 4.5, core: 4, eye: -1, fist: 3, rune: -1 }, 'i2'],
    [2.05, { ember: 1.5 }, 'o'], [3.2, { ember: -0.3, fist: 0 }, 's'], [3.8, { core: -1, ember: -0.6 }, 's'], [4.6, { core: -1, ember: -1 }]] });
  return r;
}

// ═════════════════════════ 공개 API ═════════════════════════
export const ENEMY_TYPES = ['skeleton', 'brute', 'wraith', 'golem'];
export function createEnemy(type) {
  const b = { skeleton: () => buildSkeleton(), brute: () => buildBrute(), wraith: () => buildWraith(), golem: () => buildGolem() }[type];
  if (!b) throw new Error('unknown enemy type ' + type);
  const r = b(); r.play('idle', { fade: 0 }); return r.api();
}
