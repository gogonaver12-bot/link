// 환경 아트: 방(크립트·정원·용광로) 생성기. createRoom(def) / ROOMS / makeSky / makeParticles
// 재질은 toon()/glow()/outline()만 사용. 반복 메시는 테마별로 병합(Mesher) → 방당 드로우콜 ~20.
import * as THREE from 'three';
import { toon, glow, outline, PAL } from './toon.js';

const TAU = Math.PI * 2;
// ---------------------------------------------------------------- 유틸
function mulberry(seed) {
  let a = seed >>> 0 || 1;
  return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function hash3(x, y, z, s) {
  let h = Math.imul(Math.round(x * 997) | 0, 73856093) ^ Math.imul(Math.round(y * 997) | 0, 19349663) ^ Math.imul(Math.round(z * 997) | 0, 83492791) ^ Math.imul((s | 0) + 7, 668265263);
  h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16;
  return ((h >>> 0) / 4294967295) * 2 - 1;
}
const C = (hex, k = 1) => { const c = new THREE.Color(hex); return [c.r * k, c.g * k, c.b * k]; };
const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const clamp01 = v => v < 0 ? 0 : v > 1 ? 1 : v;
const smooth = (a, b, v) => { const t = clamp01((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(), _s = new THREE.Vector3(), _p = new THREE.Vector3();
function mat(x = 0, y = 0, z = 0, ry = 0, rx = 0, rz = 0, sx = 1, sy = sx, sz = sx) {
  _e.set(rx, ry, rz, 'YXZ'); _q.setFromEuler(_e); _p.set(x, y, z); _s.set(sx, sy, sz);
  return new THREE.Matrix4().compose(_p, _q, _s);
}
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);

// 병합용 메시 빌더(비인덱스·면 법선·정점색)
class Mesher {
  constructor() { this.p = []; this.c = []; }
  add(geo, m, col, opt = {}) {
    const g = geo.index ? geo.toNonIndexed() : geo;
    const pos = g.attributes.position; const v = new THREE.Vector3();
    const jit = opt.jit || 0, js = opt.js || 0;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i);
      const cl = typeof col === 'function' ? col(v) : col;
      if (jit) { const x = v.x, y = v.y, z = v.z; v.x += hash3(x, y, z, js) * jit; v.y += hash3(y, z, x, js + 1) * jit * (opt.jy ?? 1); v.z += hash3(z, x, y, js + 2) * jit; }
      v.applyMatrix4(m);
      this.p.push(v.x, v.y, v.z); this.c.push(cl[0], cl[1], cl[2]);
    }
    if (g !== geo) g.dispose();
    geo.dispose();
  }
  tri(a, b, c, ca, cb = ca, cc = ca) { this.p.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z); this.c.push(...ca, ...cb, ...cc); }
  // 법선 힌트로 감김 자동 보정
  face(pts, cols, hint) {
    const a = pts[0], b = pts[1], c = pts[2];
    const n = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a));
    const cl = i => Array.isArray(cols[0]) ? cols[i] : cols;
    if (hint && n.dot(hint) < 0) { for (let i = pts.length - 1; i >= 2; i--) this.tri(pts[0], pts[i], pts[i - 1], cl(0), cl(i), cl(i - 1)); }
    else for (let i = 1; i + 1 < pts.length; i++) this.tri(pts[0], pts[i], pts[i + 1], cl(0), cl(i), cl(i + 1));
  }
  get tris() { return this.p.length / 9; }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    g.computeVertexNormals(); g.computeBoundingSphere();
    return g;
  }
}
// 외곽선용: 위치 용접 → 부드러운 법선 → outline() 헐을 떼어 그룹에 직접 붙임
function hullFor(geo, thick) {
  const pos = geo.attributes.position; const map = new Map(); const verts = []; const idx = [];
  for (let i = 0; i < pos.count; i++) {
    const k = Math.round(pos.getX(i) * 500) + ',' + Math.round(pos.getY(i) * 500) + ',' + Math.round(pos.getZ(i) * 500);
    let j = map.get(k); if (j === undefined) { j = verts.length / 3; map.set(k, j); verts.push(pos.getX(i), pos.getY(i), pos.getZ(i)); }
    idx.push(j);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3)); g.setIndex(idx);
  const proxy = new THREE.Mesh(g, toon(0xffffff));
  const o = outline(proxy, thick); proxy.remove(o); g.dispose();
  o.matrixAutoUpdate = false; o.updateMatrix();
  return o;
}
// 정점색 발광 재질(glow 기반, 가산·그라데이션용)
function glowV(k = 1, opt = {}) { const m = glow(0xffffff, k, opt); m.vertexColors = true; return m; }

// ---------------------------------------------------------------- 팔레트
const THEMES = {
  crypt: {
    tile: 0x5b5762, tileB: 0x55596a, tileW: 0x615a57, edge: 0x3f3c46, moss: 0x48523f, grout: 0x17141d, rim: 0x6c6873,
    wallTop: 0x4c4856, wallBot: 0x2a2731, trim: 0x625d6b, niche: 0x09070d, cliffTop: 0x3c3845, cliffBot: 0x0a0910,
    fog: 0x1b1526, fogNear: 20, fogFar: 62, abyss: 0x08070d,
    ambient: { sky: 0x6a5c8c, ground: 0x1c1622, intensity: 1.4 }, sun: { dir: [-0.55, 1, -0.35], color: 0x93a4ff, intensity: 1.15 },
  },
  garden: {
    tile: 0x5c6458, tileB: 0x54605a, tileW: 0x636252, edge: 0x424a3e, moss: 0x3e5c2e, grout: 0x1e2c18, rim: 0x6c7364,
    wallTop: 0x5a6352, wallBot: 0x2f382d, trim: 0x6e7766, niche: 0x07110c, cliffTop: 0x434c3c, cliffBot: 0x0a100c,
    fog: 0x15242b, fogNear: 20, fogFar: 64, abyss: 0x060c0d,
    ambient: { sky: 0x58789a, ground: 0x18221a, intensity: 1.45 }, sun: { dir: [-0.4, 1, -0.55], color: 0xa8c8ff, intensity: 1.25 },
  },
  forge: {
    tile: 0x5a5250, tileB: 0x524e54, tileW: 0x605450, edge: 0x3b3331, moss: 0x4a3028, grout: 0x140c0a, rim: 0x6a605a,
    wallTop: 0x4e4440, wallBot: 0x241c1a, trim: 0x5e524c, niche: 0x070404, cliffTop: 0x3a302c, cliffBot: 0x160906,
    arena: 0x6c6868, fog: 0x1c0c0a, fogNear: 28, fogFar: 95, abyss: 0x1a0604,
    ambient: { sky: 0x8a5a4a, ground: 0x24120c, intensity: 1.9 }, sun: { dir: [0.35, 1, -0.6], color: 0xffb080, intensity: 1.3 },
  },
};

// ---------------------------------------------------------------- 방 컨텍스트
function makeCtx(def) {
  const theme = THEMES[def.theme] ? def.theme : 'crypt';
  const seed = (def.seed ?? 1) | 0;
  const r = mulberry(seed * 9973 + theme.charCodeAt(0) * 131 + theme.length);
  const H = (theme === 'forge' || def.boss) ? 15 : 11;
  const ctx = {
    def, theme, seed, H, pal: THEMES[theme], r,
    rn: (a, b) => a + (b - a) * r(), chance: p => r() < p, pick: a => a[Math.floor(r() * a.length)],
    F: new Mesher(), P: new Mesher(), D: new Mesher(), W: new Mesher(), G: {},
    flames: [], lights: [], colliders: [], doors: (def.doors && def.doors.length ? def.doors : ['S', 'N']).map(d => d.toUpperCase()),
    doorObjs: [], updaters: [], group: new THREE.Group(), pulses: [],
  };
  ctx.glowM = (key, color, k, opt) => { if (!ctx.G[key]) ctx.G[key] = { m: new Mesher(), mat: glow(color, k, opt), k, color }; return ctx.G[key].m; };
  return ctx;
}
const DOOR_POS = { N: [0, -1], S: [0, 1], E: [1, 0], W: [-1, 0] };
function doorXZ(ctx, d) { const [a, b] = DOOR_POS[d]; return [a * ctx.H, b * ctx.H]; }
// 문 통로·중앙 전투 공간 비우기 검사
function freeSpot(ctx, x, z, r, keepCenter = 0, mg = 0.25) {
  if (Math.hypot(x, z) < keepCenter + r) return false;
  const lim = ctx.H - 0.6 - r; if (Math.abs(x) > lim || Math.abs(z) > lim) return false;
  for (const d of ctx.doors) {
    const [dx, dz] = DOOR_POS[d];
    // 문에서 중앙으로 5m, 폭 3.4m 통로
    const along = -(x * dx + z * dz) + ctx.H; const side = Math.abs(x * dz - z * dx);
    if (along > -1 && along < 5.5 && side < 1.9 + r) return false;
  }
  for (const c of ctx.colliders) {
    if (c.type === 'circle') { if (Math.hypot(x - c.x, z - c.z) < c.r + r + mg) return false; }
    else if (x > c.min.x - r - mg && x < c.max.x + r + mg && z > c.min.z - r - mg && z < c.max.z + r + mg) return false;
  }
  return true;
}
function place(ctx, cands, r, keepCenter, tries = 30) {
  for (let i = 0; i < tries; i++) {
    const c = typeof cands === 'function' ? cands() : ctx.pick(cands);
    if (freeSpot(ctx, c[0], c[1], r, keepCenter)) return c;
  }
  return null;
}
const boxCol = (ctx, x0, z0, x1, z1, tag) => ctx.colliders.push({ type: 'box', min: { x: Math.min(x0, x1), z: Math.min(z0, z1) }, max: { x: Math.max(x0, x1), z: Math.max(z0, z1) }, tag });
const circCol = (ctx, x, z, r, tag) => ctx.colliders.push({ type: 'circle', x, z, r, tag });
function addLight(ctx, color, x, y, z, intensity, dist, flicker = 0.12, pool = 1) {
  ctx.lights.push({ color, x, y, z, intensity, dist, flicker, ph: ctx.rn(0, 10) });
  if (pool > 0) lightPool(ctx, x, z, color, dist * 0.42, 0.22 * pool);
}
// 바닥 빛 웅덩이(가산 데칼, 스냅샷에서도 보이고 런타임 비용 0)
function lightPool(ctx, x, z, color, R, k, y = 0.075) {
  const c = mul(C(color), k); const seg = 20; const rings = [0, 0.35, 0.7, 1];
  const fall = [1, 0.62, 0.22, 0];
  for (let ri = 0; ri < rings.length - 1; ri++) for (let s = 0; s < seg; s++) {
    const a0 = s / seg * TAU, a1 = (s + 1) / seg * TAU;
    const r0 = rings[ri] * R, r1 = rings[ri + 1] * R;
    const p = (rr, a) => V3(x + Math.cos(a) * rr, y, z + Math.sin(a) * rr);
    ctx.D.face([p(r0, a0), p(r1, a0), p(r1, a1), p(r0, a1)], [mul(c, fall[ri]), mul(c, fall[ri + 1]), mul(c, fall[ri + 1]), mul(c, fall[ri])], V3(0, 1, 0));
  }
}
function flame(ctx, x, y, z, s, kind = 'warm') { ctx.flames.push({ x, y, z, s, kind, ph: ctx.rn(0, TAU) }); }

// ---------------------------------------------------------------- 바닥
function edgeness(ctx, x, z) { return smooth(0.55, 1.0, Math.max(Math.abs(x), Math.abs(z)) / ctx.H); }
function tileColor(ctx, x, z) {
  const p = ctx.pal; const e = edgeness(ctx, x, z);
  let c = C(ctx.pick([p.tile, p.tile, p.tileB, p.tileW]));
  c = mul(c, 0.93 + ctx.r() * 0.14);
  c = mix(c, C(p.edge), e * (0.45 + ctx.r() * 0.35));
  const mossN = hash3(Math.floor(x / 3), 0, Math.floor(z / 3), ctx.seed) * 0.5 + 0.5;
  const mossAmt = ctx.theme === 'garden' ? 0.25 + 0.5 * mossN * (0.4 + e) : (ctx.theme === 'crypt' ? 0.35 * e * mossN : 0);
  if (ctx.r() < mossAmt) c = mix(c, C(p.moss), 0.35 + ctx.r() * 0.35);
  return c;
}
function slab(ctx, M, x0, z0, x1, z1, base, o = {}) {
  const g = o.gap ?? 0.035, b = o.bevel ?? 0.07;
  const ax = x0 + g, az = z0 + g, bx = x1 - g, bz = z1 - g;
  const e = o.e ?? 0;
  const h0 = (o.h ?? 0) + ctx.rn(-0.012, 0.018) + e * ctx.rn(-0.025, 0.03);
  const tilt = 0.012 * (1 + e * 2);
  const hc = [0, 1, 2, 3].map(() => h0 + ctx.rn(-tilt, tilt));
  const cs = [[ax, az], [ax, bz], [bx, bz], [bx, az]];
  const inner = [[ax + b, az + b], [ax + b, bz - b], [bx - b, bz - b], [bx - b, az + b]];
  const top = inner.map((q, i) => V3(q[0], hc[i], q[1]));
  const outer = cs.map((q, i) => V3(q[0], hc[i] - 0.05, q[1]));
  const bot = cs.map(q => V3(q[0], -0.14, q[1]));
  const cen = V3((ax + bx) / 2, hc.reduce((s, v) => s + v, 0) / 4, (az + bz) / 2);
  const up = V3(0, 1, 0);
  const ct = mul(base, 1.04), cb = mul(base, 0.9), csd = mul(base, 0.55);
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; M.face([cen, top[i], top[j]], [ct, base, base], up); }
  const outN = [V3(-1, 0, 0), V3(0, 0, 1), V3(1, 0, 0), V3(0, 0, -1)];
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4;
    const n = outN[i].clone().add(V3(0, 1.2, 0));
    M.face([top[i], outer[i], outer[j], top[j]], cb, n);
    M.face([outer[i], bot[i], bot[j], outer[j]], csd, outN[i]);
  }
  // 금(크랙): 손그림 느낌의 가는 어두운 선
  if (o.crack) {
    const dark = mul(C(ctx.pal.grout), 1.2);
    const yAt = (x, z) => { const u = (x - ax) / (bx - ax), v = (z - az) / (bz - az); return hc[0] * (1 - u) * (1 - v) + hc[3] * u * (1 - v) + hc[2] * u * v + hc[1] * (1 - u) * v + 0.006; };
    let px = ctx.rn(ax + b, bx - b), pz = az + b; if (ctx.chance(0.5)) { px = ax + b; pz = ctx.rn(az + b, bz - b); }
    const tx = ctx.rn(ax + b, bx - b), tz = ctx.rn(az + b, bz - b);
    const n = 3;
    for (let k = 0; k < n; k++) {
      const t1 = (k + 1) / n;
      let qx = px + (tx - px) / (n - k) + ctx.rn(-0.12, 0.12), qz = pz + (tz - pz) / (n - k) + ctx.rn(-0.12, 0.12);
      qx = Math.min(bx - b, Math.max(ax + b, qx)); qz = Math.min(bz - b, Math.max(az + b, qz));
      const dx = qx - px, dz = qz - pz, L = Math.hypot(dx, dz) || 1; const w = 0.022 * (1 - t1 * 0.5);
      const nx = -dz / L * w, nz = dx / L * w;
      M.face([V3(px + nx, yAt(px, pz), pz + nz), V3(qx + nx, yAt(qx, qz), qz + nz), V3(qx - nx, yAt(qx, qz), qz - nz), V3(px - nx, yAt(px, pz), pz - nz)], dark, up);
      px = qx; pz = qz;
    }
  }
}
function rubble(ctx, M, x, z, n, col, s = 0.18, y = -0.05) {
  for (let i = 0; i < n; i++) {
    const r = s * ctx.rn(0.5, 1.2);
    M.add(new THREE.DodecahedronGeometry(r, 0), mat(x + ctx.rn(-0.35, 0.35), y + r * 0.4, z + ctx.rn(-0.35, 0.35), ctx.rn(0, TAU), ctx.rn(0, 1), 0, 1, 0.6, 1), mul(col, 0.85 + ctx.r() * 0.3), { jit: r * 0.25, js: i + ctx.seed });
  }
}
// 바닥 구성: 바깥 띠(작고 부서진 돌) / 테두리 장식돌 / 안쪽 큰 판석 / 문 사이 닳은 길
function zoneOf(ctx, x, z) { const m = Math.max(Math.abs(x), Math.abs(z)); return m > ctx.H - 2 ? 0 : m > ctx.H - 3 ? 1 : 2; }
function pathK(ctx, x, z) {
  let k = 0;
  for (const d of ctx.doors) { const [dx, dz] = DOOR_POS[d]; const t = Math.max(0, Math.min(ctx.H, x * dx + z * dz)); const px = dx * t, pz = dz * t; k = Math.max(k, 1 - smooth(0.6, 1.9, Math.hypot(x - px, z - pz))); }
  return k;
}
function buildFloor(ctx, skipCell) {
  const { H, F, pal } = ctx; const n = 2 * H + 1; const used = new Uint8Array(n * n);
  const zc = (i, j) => zoneOf(ctx, -H + i + 0.5, -H + j + 0.5);
  const at = (i, j) => i >= 0 && j >= 0 && i < n && j < n && !used[j * n + i];
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    if (used[j * n + i]) continue;
    const cx = -H + i + 0.5, cz = -H + j + 0.5;
    const rim = i === n - 1 || j === n - 1;
    if (skipCell && skipCell(cx, cz)) { used[j * n + i] = 1; continue; }
    let w = 1, h = 1;
    const zone = zc(i, j);
    if (!rim) {
      const roll = ctx.r();
      const okC = (ii, jj) => at(ii, jj) && ii < n - 1 && jj < n - 1 && zc(ii, jj) === zone && !(skipCell && skipCell(-H + ii + 0.5, -H + jj + 0.5));
      if (zone === 1) { if (Math.abs(cz) > Math.abs(cx) ? okC(i + 1, j) : false) w = 2; else if (Math.abs(cx) >= Math.abs(cz) && okC(i, j + 1)) h = 2; }
      else if (zone === 2) {
        if (roll < 0.34 && okC(i + 1, j) && okC(i, j + 1) && okC(i + 1, j + 1)) { w = 2; h = 2; }
        else if (roll < 0.62 && okC(i + 1, j)) w = 2;
        else if (roll < 0.86 && okC(i, j + 1)) h = 2;
      } else if (roll < 0.18 && okC(i + 1, j)) w = 2;
    }
    for (let b = 0; b < h; b++) for (let a = 0; a < w; a++) used[(j + b) * n + i + a] = 1;
    const x0 = -H + i, z0 = -H + j, x1 = x0 + w, z1 = z0 + h;
    const mx = (x0 + x1) / 2, mz = (z0 + z1) / 2; const e = edgeness(ctx, mx, mz);
    if (rim) { slab(ctx, F, x0, z0, x1, z1, mul(C(pal.rim), 0.9 + ctx.r() * 0.15), { h: 0.1, e: 0.3, bevel: 0.09 }); continue; }
    if (zone === 0 && ctx.chance(0.07)) { rubble(ctx, F, mx, mz, 3, C(pal.tile)); continue; } // 빠진 돌
    if (zone === 1) { slab(ctx, F, x0, z0, x1, z1, mul(C(pal.rim), 0.88 + ctx.r() * 0.1), { e: 0.1, h: 0.025, bevel: 0.05, gap: 0.025 }); continue; }
    let c = tileColor(ctx, mx, mz); const pk = pathK(ctx, mx, mz);
    if (zone === 0) c = mul(c, 0.86); else if (ctx.chance(0.1)) c = mul(c, 0.82);
    if (pk > 0) c = mix(c, mul(C(pal.rim), 1.0), pk * 0.35);
    slab(ctx, F, x0, z0, x1, z1, c, { e: zone === 0 ? Math.max(e, 0.6) : e * (1 - pk), crack: ctx.chance(zone === 0 ? 0.35 : 0.1 * (1 - pk)), bevel: zone === 0 ? 0.09 : 0.07 });
  }
}
// 떠 있는 고원 + 절벽 + 종유석 + 심연의 떠도는 바위
function buildPlateau(ctx) {
  const { H, F, pal } = ctx; const xa = -H - (ctx.theme === 'forge' ? 4.2 : 2.7), xb = H + 1.12;
  const pts = []; const step = 0.9;
  const sideDef = [[[xa, xb], [xb, xb], V3(0, 0, 1)], [[xb, xb], [xb, xa], V3(1, 0, 0)], [[xb, xa], [xa, xa], V3(0, 0, -1)], [[xa, xa], [xa, xb], V3(-1, 0, 0)]];
  for (const [[ax, az], [bx, bz], nrm] of sideDef) {
    const L = Math.hypot(bx - ax, bz - az); const k = Math.ceil(L / step);
    for (let i = 0; i < k; i++) { const t = i / k; pts.push({ x: ax + (bx - ax) * t, z: az + (bz - az) * t, n: nrm, corner: i === 0 }); }
  }
  const rings = [{ y: -0.06, ins: 0, nz: 0.06 }, { y: -0.7, ins: -0.1, nz: 0.25 }, { y: -2.0, ins: 0.5, nz: 0.6 }, { y: -3.6, ins: 2.0, nz: 1.0 }, { y: -5.2, ins: 4.2, nz: 1.4 }];
  const ringP = rings.map((rg, ri) => pts.map((p, pi) => {
    const nn = p.corner ? V3(Math.sign(p.x), 0, Math.sign(p.z)).normalize() : p.n;
    const no = ri === 0 ? 0 : hash3(pi, ri, 0, ctx.seed) * rg.nz;
    const ins = rg.ins - no;
    return V3(p.x - nn.x * ins, rg.y + (ri ? hash3(pi, ri, 3, ctx.seed) * 0.35 : 0), p.z - nn.z * ins);
  }));
  const colY = (y, pi) => mul(mix(C(pal.cliffTop), C(pal.cliffBot), clamp01(-y / 5.2) ** 0.8), 0.9 + 0.2 * (hash3(pi, 1, 2, ctx.seed) * 0.5 + 0.5));
  for (let ri = 0; ri < rings.length - 1; ri++) for (let pi = 0; pi < pts.length; pi++) {
    const pj = (pi + 1) % pts.length; const A = ringP[ri][pi], B = ringP[ri][pj], Cc = ringP[ri + 1][pj], D = ringP[ri + 1][pi];
    const out = V3((A.x + B.x) / 2, 0, (A.z + B.z) / 2).normalize();
    F.face([A, B, Cc, D], [colY(A.y, pi), colY(B.y, pj), colY(Cc.y, pj), colY(D.y, pi)], out);
  }
  const last = ringP[rings.length - 1]; const bc = V3(0, -7.5, 0);
  for (let pi = 0; pi < pts.length; pi++) F.face([last[pi], last[(pi + 1) % pts.length], bc], C(pal.cliffBot), V3(0, -1, 0));
  // 윗면(줄눈 바탕)
  const top = ringP[0]; const tc = V3(0, -0.06, 0);
  for (let pi = 0; pi < pts.length; pi++) F.face([top[pi], top[(pi + 1) % pts.length], tc], C(pal.grout), V3(0, 1, 0));
  // 절벽 테두리 띠(밝은 모서리 → 고원 윤곽이 읽히게)
  // 종유석
  for (let i = 0; i < 26; i++) {
    const x = ctx.rn(xa + 1.5, xb - 1), z = ctx.rn(xa + 1.5, xb - 1);
    const edgeD = Math.min(x - xa, xb - x, z - xa, xb - z);
    const yTop = -1.6 - Math.min(edgeD, 6) * 0.5; const len = ctx.rn(1.5, 4.5); const rad = ctx.rn(0.5, 1.4);
    F.add(new THREE.ConeGeometry(rad, len, 5, 2), mat(x, yTop - len / 2, z, ctx.rn(0, TAU), Math.PI, 0), v => colY(yTop - (0.5 - v.y / len) * len * 0.5 - 1, i), { jit: rad * 0.3, js: i });
  }
  // 심연의 떠도는 바위 섬
  const nR = 14;
  for (let i = 0; i < nR; i++) {
    const ang = ctx.rn(-0.9, 2.5) + (i % 3 === 0 ? Math.PI : 0); // 주로 남·동쪽(카메라 쪽)과 옆
    const dist = ctx.rn(H + 4, H + 16); const x = Math.cos(ang) * dist, z = Math.sin(ang) * dist;
    const y = ctx.rn(-8, -1.5); const s = ctx.rn(0.7, 2.2);
    F.add(new THREE.DodecahedronGeometry(s, 0), mat(x, y, z, ctx.rn(0, TAU), 0, 0, 1, 0.32, 1), v => v.y > s * 0.3 ? mul(C(pal.rim), 0.8) : mul(C(pal.cliffTop), 0.75), { jit: s * 0.16, js: i * 3, jy: 0.4 });
    F.add(new THREE.ConeGeometry(s * 0.8, s * 2.2, 7, 2), mat(x, y - s * 0.12 - s * 1.1, z, ctx.rn(0, TAU), Math.PI), v => mix(C(pal.cliffTop), C(pal.cliffBot), clamp01(0.5 - v.y / (s * 2.2)) * 0.9 + 0.1), { jit: s * 0.25, js: i * 7 });
    if (ctx.theme !== 'forge' && ctx.chance(0.35)) F.add(new THREE.CylinderGeometry(0.22 * s, 0.25 * s, s * ctx.rn(0.6, 1.6), 6), mat(x + s * 0.2, y + s * 0.5, z, 0, 0, ctx.rn(-0.2, 0.2)), mul(C(pal.wallTop), 0.8), { jit: 0.05 });
    if (ctx.theme === 'garden') F.add(new THREE.ConeGeometry(s * 0.6, s * 0.5, 5), mat(x, y + s * 0.4, z), C(0x2e4a26), { jit: 0.1 });
  }
  // 심연 바닥 그라데이션(안개가 대부분 덮음)
  const ab = C(pal.abyss); const R = 90; const seg = 16;
  for (let s = 0; s < seg; s++) { const a0 = s / seg * TAU, a1 = (s + 1) / seg * TAU; F.face([V3(0, -26, 0), V3(Math.cos(a0) * R, -26, Math.sin(a0) * R), V3(Math.cos(a1) * R, -26, Math.sin(a1) * R)], [mul(ab, 1.4), ab, ab], V3(0, 1, 0)); }
  // 가장자리 아래로 흘러내리는 안개
  for (let i = 0; i < 8; i++) {
    const side = ctx.chance(0.5); const u = ctx.rn(-H, H);
    const x = side ? H + 2.2 : u, z = side ? u : H + 2.2; const w = ctx.rn(4, 7);
    wisp(ctx, x, ctx.rn(-3.5, -1.0), z, w, w * 0.6, C(pal.fog, 1.4), 0.5);
  }
}
function wisp(ctx, x, y, z, w, d, col, k, M = ctx.W) {
  const seg = 10; const rings = [0, 0.5, 1]; const fall = [1, 0.5, 0];
  for (let ri = 0; ri < 2; ri++) for (let s = 0; s < seg; s++) {
    const a0 = s / seg * TAU, a1 = (s + 1) / seg * TAU;
    const p = (rr, a) => V3(x + Math.cos(a) * rr * w / 2, y, z + Math.sin(a) * rr * d / 2);
    M.face([p(rings[ri], a0), p(rings[ri + 1], a0), p(rings[ri + 1], a1), p(rings[ri], a1)], [mul(col, k * fall[ri]), mul(col, k * fall[ri + 1]), mul(col, k * fall[ri + 1]), mul(col, k * fall[ri])], V3(0, 1, 0));
  }
}

// ---------------------------------------------------------------- 벽(북·서쪽 먼 벽) + 근경 난간(남·동)
// 로컬: u = 벽 방향, 안쪽 면 z=0(+z가 방 안), 높이 y
function wallFrame(ctx, side) {
  const H = ctx.H;
  // N: u→x, W: u→ -z (u가 클수록 북쪽)
  return side === 'N' ? { M: mat(0, 0, -H), toW: (u, v) => [u, -H + v], near: +1 } : { M: mat(-H, 0, 0, Math.PI / 2), toW: (u, v) => [-H + v, -u], near: -1 };
}
function buildWall(ctx, side) {
  const { H, P, F, pal } = ctx; const fr = wallFrame(ctx, side); const M0 = fr.M;
  const hasDoor = ctx.doors.includes(side);
  const full = ctx.theme === 'forge' ? 5.6 : 4.6;
  const nearEnd = fr.near; // +1: u1 쪽이 카메라 가까운 끝, -1: u0 쪽
  const u0 = nearEnd > 0 ? -H - 1.6 : -H - 1.0, u1 = nearEnd > 0 ? H + 1.0 : H + 1.6; // +1: u1 쪽이 카메라 가까운 끝, -1: u0 쪽
  const style = ctx.theme;
  const wallCol = (y, k = 1) => mul(mix(C(pal.wallBot), C(pal.wallTop), clamp01(y / full) ** 0.7), k);
  const addP = (geo, m, col, o) => P.add(geo, M0.clone().multiply(m), col, o);
  const addF = (geo, m, col, o) => F.add(geo, M0.clone().multiply(m), col, o);
  const facePF = (Mx, pts, col, hint) => Mx.face(pts.map(p => p.clone().applyMatrix4(M0)), col, hint.clone().transformDirection(M0));
  const doorW = ctx.theme === 'forge' ? 1.8 : 1.4; // 반폭
  const heightAt = u => {
    const s = nearEnd > 0 ? u1 - u : u - u0;
    if (s > 7) return full;
    const t = s / 7; return Math.max(0.6, 0.6 + (full - 0.6) * t ** 0.8) + hash3(Math.floor(u), 2, 3, ctx.seed) * 0.35;
  };
  // 세로 띠(1m)로 벽체 → 무너진 윗선
  const strips = [];
  for (let u = u0; u < u1 - 0.01; u += 1) {
    const uc = u + 0.5;
    if (hasDoor && Math.abs(uc) < doorW) continue;
    const h = heightAt(uc); strips.push({ u, h });
    const tint = 0.92 + 0.12 * (hash3(u, 7, 1, ctx.seed) * 0.5 + 0.5);
    addP(new THREE.BoxGeometry(1.0, h, 1.1), mat(uc, h / 2, -0.55), v => wallCol(v.y + h / 2, tint));
    if (h < full - 0.01) { // 부서진 윗돌
      for (let k = 0; k < 2; k++) addP(new THREE.BoxGeometry(ctx.rn(0.3, 0.55), ctx.rn(0.2, 0.4), ctx.rn(0.4, 0.9)), mat(uc + ctx.rn(-0.3, 0.3), h + 0.1, -0.55 + ctx.rn(-0.2, 0.2), ctx.rn(-0.4, 0.4), ctx.rn(-0.2, 0.2), ctx.rn(-0.3, 0.3)), wallCol(h, 1.05), { jit: 0.04 });
    } else addP(new THREE.BoxGeometry(1.02, 0.32, 1.45), mat(uc, full + 0.1, -0.45), wallCol(full, 1.12)); // 처마
    addP(new THREE.BoxGeometry(1.02, 0.45, 1.4), mat(uc, 0.2, -0.5), wallCol(0.3, 1.1)); // 받침
    // 석재 줄눈(가는 어두운 선, 손그림 벽돌)
    const dark = mul(C(pal.wallBot), 0.55);
    for (let y = 0.95; y < h - 0.3; y += 0.62) {
      facePF(F, [V3(u, y, 0.004), V3(u + 1, y, 0.004), V3(u + 1, y + 0.03, 0.004), V3(u, y + 0.03, 0.004)], dark, V3(0, 0, 1));
      const jx = u + ((Math.round(y / 0.62) % 2) ? 0.25 : 0.75) + hash3(u, y, 1, ctx.seed) * 0.08;
      facePF(F, [V3(jx, y + 0.03, 0.004), V3(jx + 0.03, y + 0.03, 0.004), V3(jx + 0.03, y + 0.62, 0.004), V3(jx, y + 0.62, 0.004)], dark, V3(0, 0, 1));
    }
  }
  // 바닥 쪽 무너진 돌
  for (let k = 0; k < 7; k++) {
    const u = ctx.rn(u0 + 1, u1 - 1); if (hasDoor && Math.abs(u) < doorW + 1) continue;
    const s = ctx.rn(0.2, 0.45);
    addP(new THREE.BoxGeometry(s * 1.6, s, s * 1.2), mat(u, s / 2, ctx.rn(0.25, 0.7), ctx.rn(-0.5, 0.5), 0, ctx.rn(-0.2, 0.2)), wallCol(0.5, 1.05), { jit: 0.04, js: k });
  }
  // 기둥(필라스터) + 벽감 아치 + 벽 횃불
  const pil = [-2.4, 2.4, -6.6, 6.6, -10.8, 10.8].filter(u => u > u0 + 0.6 && u < u1 - 0.6);
  for (const u of pil) {
    const h = heightAt(u); if (h < 1.5) { addP(new THREE.BoxGeometry(0.9, h * 0.8, 0.4), mat(u, h * 0.4, 0.18), wallCol(0.5, 1.15), { jit: 0.05 }); continue; }
    const ph = Math.min(h + 0.35, full + 0.35);
    addP(new THREE.BoxGeometry(0.85, ph, 0.42), mat(u, ph / 2, 0.19), v => wallCol(v.y + ph / 2, 1.12));
    addP(new THREE.BoxGeometry(1.15, 0.6, 0.62), mat(u, 0.3, 0.29), wallCol(0.3, 1.2));
    if (h >= full - 0.01) addP(new THREE.BoxGeometry(1.15, 0.3, 0.7), mat(u, ph - 0.05, 0.3), wallCol(full, 1.25));
    const isDoorPil = hasDoor && Math.abs(Math.abs(u) - 2.4) < 0.01;
    if (h > 3 && (isDoorPil || ((Math.round(u * 10) + ctx.seed) % 3 === 0))) {
      // 벽 횃불(쇠 받침 + 컵 + 불꽃)
      const iron = C(0x2c2626);
      addP(new THREE.BoxGeometry(0.08, 0.08, 0.5), mat(u, 2.45, 0.6), iron);
      addP(new THREE.CylinderGeometry(0.17, 0.09, 0.22, 6), mat(u, 2.55, 0.85), iron);
      const [wx, wz] = fr.toW(u, 0.85);
      flame(ctx, wx, 2.64, wz, 0.75, ctx.theme === 'garden' ? 'cyan' : 'warm');
      const [px, pz] = fr.toW(u, 1.4);
      lightPool(ctx, px, pz, ctx.theme === 'garden' ? PAL.rune : PAL.torch, 2.6, 0.16);
    }
  }
  // 벽감(아치형 오목 공간)
  const bays = [];
  const sorted = [u0 + 0.2, ...pil.slice().sort((a, b) => a - b), u1 - 0.2];
  for (let i = 0; i + 1 < sorted.length; i++) {
    const a = sorted[i], b = sorted[i + 1]; const c = (a + b) / 2; const w = b - a;
    if (w < 2.6) continue; if (hasDoor && Math.abs(c) < doorW + 0.5) continue;
    const h = Math.min(heightAt(a + 0.6), heightAt(b - 0.6), heightAt(c)); if (h < full - 0.2) continue;
    bays.push(c);
    const nw = Math.min(0.85, w * 0.24), sill = 0.55, top = 2.9;
    const nicheC = C(pal.niche);
    // 아치 실루엣(어두운 판)
    const pts = [V3(c - nw, sill, 0.012), V3(c + nw, sill, 0.012)];
    for (let k = 0; k <= 8; k++) { const t = k / 8 * Math.PI; pts.push(V3(c + Math.cos(t) * nw, top + Math.sin(t) * nw, 0.012)); }
    facePF(P, [V3(c, top, 0.012), ...pts.slice(2)], nicheC, V3(0, 0, 1));
    facePF(P, [V3(c - nw, sill, 0.012), V3(c + nw, sill, 0.012), V3(c + nw, top, 0.012), V3(c - nw, top, 0.012)], nicheC, V3(0, 0, 1));
    // 아치 테두리 돌
    for (let k = 0; k <= 6; k++) {
      const t = k / 6 * Math.PI; const rr = nw + 0.12;
      addP(new THREE.BoxGeometry(0.24, 0.2, 0.14), mat(c + Math.cos(t) * rr, top + Math.sin(t) * rr, 0.06, 0, 0, t + Math.PI / 2), wallCol(3.5, 1.3));
    }
    addP(new THREE.BoxGeometry(nw * 2 + 0.4, 0.14, 0.3), mat(c, sill - 0.06, 0.12), wallCol(0.6, 1.25));
    addP(new THREE.BoxGeometry(0.2, top - sill, 0.14), mat(c - nw - 0.1, (top + sill) / 2, 0.06), wallCol(2, 1.2));
    addP(new THREE.BoxGeometry(0.2, top - sill, 0.14), mat(c + nw + 0.1, (top + sill) / 2, 0.06), wallCol(2, 1.2));
    // 벽감 안 소품
    const [wx, wz] = fr.toW(c, 0.2);
    if (style === 'crypt') {
      const lm = mat(c, sill, 0.0);
      skull(ctx, F, M0.clone().multiply(mat(c + ctx.rn(-0.2, 0.2), sill + 0.13, 0.05, ctx.rn(-0.5, 0.5))), 0.9);
      for (let k = 0; k < 3; k++) { const cx = c + ctx.rn(-0.55, 0.55); const hh = ctx.rn(0.12, 0.32); addF(new THREE.CylinderGeometry(0.04, 0.05, hh, 5), mat(cx, sill + hh / 2, 0.12), C(PAL.bone, 0.9)); const [fx, fz] = fr.toW(cx, 0.12); flame(ctx, fx, sill + hh, fz, 0.22, ctx.chance(0.3) ? 'curse' : 'warm'); }
    } else if (style === 'garden') {
      for (let k = 0; k < 3; k++) mushroom(ctx, ...fr.toW(c + ctx.rn(-0.5, 0.5), 0.12), sill, 0.6);
    } else {
      // 용광로: 벽감에서 용암이 흘러내림
      // 아치 창 안이 용암빛 + 창턱에서 수로로 쏟아지는 용암
      const win = ctx.glowM('lavaWin', 0xff5a1e, 1.5);
      const wp = [V3(c - nw * 0.8, sill + 0.1, 0.02), V3(c + nw * 0.8, sill + 0.1, 0.02)];
      for (let k = 0; k <= 8; k++) { const t = k / 8 * Math.PI; wp.push(V3(c + Math.cos(t) * nw * 0.8, top + Math.sin(t) * nw * 0.8, 0.02)); }
      facePF(win, [V3(c, top, 0.02), ...wp.slice(2)], [1, 1, 1], V3(0, 0, 1));
      facePF(win, [V3(c - nw * 0.8, sill + 0.1, 0.02), V3(c + nw * 0.8, sill + 0.1, 0.02), V3(c + nw * 0.8, top, 0.02), V3(c - nw * 0.8, top, 0.02)], [1, 1, 1], V3(0, 0, 1));
      // 창살
      for (let k = -2; k <= 2; k++) addP(new THREE.BoxGeometry(0.06, top - sill + nw * 0.6, 0.06), mat(c + k * nw * 0.32, (top + sill) / 2 + nw * 0.25, 0.06), C(0x1a1414));
      const lav = ctx.glowM('lava', PAL.ember, 2.2), hot = ctx.glowM('lavaHot', 0xffc070, 2.6);
      facePF(lav, [V3(c - 0.38, -0.05, 0.75), V3(c + 0.38, -0.05, 0.75), V3(c + 0.3, sill, 0.32), V3(c - 0.3, sill, 0.32)], [1, 1, 1], V3(0, 0.5, 1));
      facePF(hot, [V3(c - 0.1, -0.04, 0.77), V3(c + 0.1, -0.04, 0.77), V3(c + 0.08, sill, 0.34), V3(c - 0.08, sill, 0.34)], [1, 1, 1], V3(0, 0.5, 1));
      addP(new THREE.BoxGeometry(0.9, 0.16, 0.5), mat(c, sill - 0.02, 0.3), C(0x2a2220));
    }
    if (style === 'garden' || (style === 'crypt' && ctx.chance(0.5))) { // 늘어진 담쟁이/거미줄 대신 덩굴
      if (style === 'garden') ivy(ctx, M0, c + ctx.rn(-1, 1), full + 0.2, ctx.rn(1.2, 2.8));
    }
  }
  if (style === 'garden') for (let k = 0; k < 9; k++) { const u = ctx.rn(u0 + 1, u1 - 1); if (hasDoor && Math.abs(u) < doorW) continue; const h = heightAt(u); ivy(ctx, M0, u, h + 0.15, ctx.rn(0.8, Math.min(3.2, h - 0.5))); }
  // 쇠사슬(크립트·용광로: 처마에서 늘어짐)
  if (style !== 'garden') for (const c of bays.slice(0, 3)) {
    if (!ctx.chance(0.75)) continue;
    const off = ctx.chance(0.5) ? -1.3 : 1.3;
    const [x, z] = fr.toW(c + off, 0.35);
    const len = ctx.rn(1.2, 2.2), cs = style === 'forge' ? 2.2 : 1.7;
    chainV(ctx, P, x, full - 0.1, z, len, side === 'N' ? 0 : Math.PI / 2, cs);
    if (style === 'crypt' && ctx.chance(0.6)) cage(ctx, x, full - 0.1 - len - 0.55, z);
  }
  // 문(아치 + 내리닫이 쇠창살)
  if (hasDoor) buildFarDoor(ctx, side, fr, full, doorW, wallCol);
  // 벽 충돌체
  const t = 1.1;
  const segs = hasDoor ? [[u0, -doorW], [doorW, u1]] : [[u0, u1]];
  for (const [a, b] of segs) {
    const [x0, z0] = fr.toW(a, 0.0), [x1, z1] = fr.toW(b, -t);
    boxCol(ctx, x0, z0, x1, z1, 'wall');
  }
  // 받침돌·기둥이 안쪽으로 튀어나온 만큼(0.5m) 얇은 충돌 띠
  for (const [a, b] of segs) { const [x0, z0] = fr.toW(a, 0.0), [x1, z1] = fr.toW(b, 0.45); boxCol(ctx, x0, z0, x1, z1, 'wallbase'); }
}
function buildFarDoor(ctx, side, fr, full, dw, wallCol) {
  const { P, F, pal } = ctx; const M0 = fr.M;
  const archY = ctx.theme === 'forge' ? 3.0 : 2.3; const lint = archY + dw + 0.15;
  // 문 위 벽(아치 채움)
  const sh = new THREE.Shape();
  sh.moveTo(-dw, full); sh.lineTo(-dw, archY);
  for (let k = 1; k <= 12; k++) { const a = Math.PI - k / 12 * Math.PI; sh.lineTo(Math.cos(a) * dw, archY + Math.sin(a) * dw); }
  sh.lineTo(dw, full); sh.lineTo(-dw, full);
  const eg = new THREE.ExtrudeGeometry(sh, { depth: 1.1, bevelEnabled: false, curveSegments: 4 });
  P.add(eg, M0.clone().multiply(mat(0, 0, -1.1)), v => wallCol(v.y));
  P.add(new THREE.BoxGeometry(dw * 2 + 0.1, 0.32, 1.45), M0.clone().multiply(mat(0, full + 0.1, -0.45)), wallCol(full, 1.12));
  // 홍예석
  for (let k = 0; k < 9; k++) {
    const a = Math.PI * (k + 0.5) / 9; const key = k === 4; const rr = dw + 0.2;
    P.add(new THREE.BoxGeometry(key ? 0.5 : 0.38, key ? 0.62 : 0.44, 0.22), M0.clone().multiply(mat(Math.cos(a) * rr, archY + Math.sin(a) * rr, 0.08, 0, 0, a - Math.PI / 2)), wallCol(4, key ? 1.45 : 1.3));
  }
  for (const s of [-1, 1]) P.add(new THREE.BoxGeometry(0.36, archY, 0.2), M0.clone().multiply(mat(s * (dw + 0.2), archY / 2, 0.08)), wallCol(1.5, 1.28));
  // 열쇠돌 룬(출구 표시)
  const runeCol = ctx.theme === 'forge' ? PAL.ember : (ctx.theme === 'garden' ? PAL.rune : PAL.curse);
  const rg = ctx.glowM('doorRune', runeCol, 2.4);
  const kr = archY + dw + 0.2;
  rg.face([V3(-0.09, kr - 0.18, 0.2), V3(0.09, kr - 0.18, 0.2), V3(0.09, kr + 0.18, 0.2), V3(-0.09, kr + 0.18, 0.2)].map(p => p.applyMatrix4(M0)), [1, 1, 1], V3(0, 0, 1).transformDirection(M0));
  // 어둠(문 안쪽)
  const voidC = C(0x040306);
  P.face([V3(-dw, 0, -0.9), V3(dw, 0, -0.9), V3(dw, archY + dw, -0.9), V3(-dw, archY + dw, -0.9)].map(p => p.applyMatrix4(M0)), voidC, V3(0, 0, 1).transformDirection(M0));
  F.face([V3(-dw, 0.02, 0.2), V3(dw, 0.02, 0.2), V3(dw, 0.02, -0.9), V3(-dw, 0.02, -0.9)].map(p => p.applyMatrix4(M0)), C(pal.grout, 1.5), V3(0, 1, 0));
  // 내리닫이 창살(문 그룹, 열리면 바닥 아래로)
  const gm = new Mesher(); const iron = C(0x3a3331), ironD = C(0x221d1c);
  const gh = archY + dw;
  const nb = Math.round(dw * 2 / 0.36);
  for (let i = 0; i <= nb; i++) { const x = -dw + 0.12 + i * (dw * 2 - 0.24) / nb; gm.add(new THREE.BoxGeometry(0.08, gh, 0.08), mat(x, gh / 2, 0), iron); gm.add(new THREE.ConeGeometry(0.07, 0.2, 4), mat(x, -0.05, 0, 0, Math.PI), ironD); }
  for (const y of [0.5, 1.4, 2.3, 3.2]) if (y < gh - 0.2) gm.add(new THREE.BoxGeometry(dw * 2 - 0.1, 0.09, 0.12), mat(0, y, 0), ironD);
  const gate = new THREE.Mesh(gm.build(), toon(0xffffff, { vertexColors: true }));
  gate.add(hullFor(gate.geometry, 0.02));
  const [dx, dz] = fr.toW(0, -0.35);
  const grp = new THREE.Group(); grp.position.set(dx, 0, dz); grp.rotation.y = side === 'N' ? 0 : Math.PI / 2; grp.add(gate);
  grp.name = 'door_' + side;
  const [ex, ez] = fr.toW(0, 0);
  registerDoor(ctx, side, ex, ez, grp, (o) => { gate.position.y = -o * (gh + 0.3); gate.visible = o < 0.995; });
  // 문 양옆 횃불 빛
  const [lx, lz] = fr.toW(0, 1.6);
  ctx._doorLight = ctx._doorLight || [];
  ctx._doorLight.push([lx, lz]);
}
function registerDoor(ctx, dir, x, z, grp, apply) {
  const d = { dir, x, z, group: grp, isOpen: false, t: 0, target: 0 };
  d.open = () => { d.target = 1; d.isOpen = true; return d; };
  d.close = () => { d.target = 0; d.isOpen = false; return d; };
  d._apply = apply; apply(0);
  ctx.doorObjs.push(d); ctx.group.add(grp);
}
// 근경(남·동) 낮은 난간 + 남·동 문(오벨리스크 + 다리 + 룬 장벽)
function buildNearRim(ctx, side) {
  const { H, P, F, pal } = ctx; const hasDoor = ctx.doors.includes(side);
  // 로컬 u: S → x, E → z. 바깥 방향 +v
  const toW = (u, v) => side === 'S' ? [u, H + v] : [H + v, u];
  const rot = side === 'S' ? 0 : Math.PI / 2;
  const stone = C(pal.rim);
  const u0 = -H + 0.1, u1 = H + 1.1; let u = u0;
  const dg = 1.7;
  while (u < u1) {
    const len = ctx.rn(0.7, 1.3); const uc = u + len / 2;
    if (hasDoor && Math.abs(uc) < dg + 0.3) { u += len; continue; }
    if (side === 'E' && uc > H - 0.2) { u += len; continue; } // 남동 모서리는 S가 담당
    if (ctx.chance(0.22)) { // 끊긴 곳: 부서져 떨어진 돌
      if (ctx.chance(0.6)) { const [x, z] = toW(uc, ctx.rn(1.0, 1.6)); P.add(new THREE.BoxGeometry(len * 0.8, 0.45, 0.5), mat(x, ctx.rn(-0.9, -0.2), z, rot + ctx.rn(-0.6, 0.6), ctx.rn(-0.8, 0.8), ctx.rn(-0.6, 0.6)), mul(stone, 0.85), { jit: 0.05 }); }
      u += len; continue;
    }
    const h = ctx.rn(0.32, 0.62); const [x, z] = toW(uc, 0.5);
    P.add(new THREE.BoxGeometry(len - 0.06, h, 0.5), mat(x, 0.1 + h / 2, z, rot + ctx.rn(-0.06, 0.06), 0, ctx.rn(-0.04, 0.04)), v => mul(stone, 0.8 + 0.35 * clamp01(v.y / h + 0.5)), { jit: 0.035, js: Math.round(u * 10) });
    const [ax, az] = toW(u, 0.25), [bx, bz] = toW(u + len, 0.75); boxCol(ctx, ax, az, bx, bz, 'rim');
    u += len;
  }
  if (!hasDoor) return;
  // 오벨리스크 기둥 2개 + 다리
  const runeC = ctx.theme === 'forge' ? PAL.ember : (ctx.theme === 'crypt' ? PAL.curse : PAL.rune);
  const crys = ctx.glowM('crystal', PAL.rune, 2.6);
  for (const s of [-1, 1]) {
    const [x, z] = toW(s * dg, 0.45);
    P.add(new THREE.BoxGeometry(0.7, 0.35, 0.7), mat(x, 0.17, z, rot), mul(stone, 1.05));
    P.add(new THREE.CylinderGeometry(0.2, 0.3, 1.25, 4), mat(x, 0.35 + 0.62, z, rot + Math.PI / 4), v => mul(stone, 0.75 + 0.3 * (v.y + 0.62)));
    crys.add(new THREE.OctahedronGeometry(0.2, 0), mat(x, 1.85, z, rot, 0, 0, 1, 1.6, 1), [1, 1, 1]);
    ctx.pulses.push({ key: 'crystal' });
    circCol(ctx, x, z, 0.42, 'post');
  }
  // 다리(심연 위로 뻗음)
  const [bx, bz] = toW(0, 3.3);
  F.add(new THREE.BoxGeometry(dg * 2 - 0.3, 0.5, 5.6), mat(bx, -0.2, bz, rot), v => mul(mix(C(pal.rim), C(pal.cliffBot), clamp01(-v.y * 1.5 + 0.2)), 0.9), { jit: 0.03 });
  for (let k = 0; k < 5; k++) { const [x, z] = toW(ctx.rn(-dg + 0.4, dg - 0.4), 1.2 + k * 1.05); slab(ctx, F, x - 0.45, z - 0.45, x + 0.45, z + 0.45, mul(C(pal.rim), 0.85 + ctx.r() * 0.15), { h: 0.08, bevel: 0.06 }); }
  for (const s of [-1, 1]) { const [x, z] = toW(s * (dg - 0.1), 3.3); F.add(new THREE.BoxGeometry(0.25, 0.3, 5.6), mat(x, 0.15, z, rot), mul(stone, 0.85), { jit: 0.03 }); }
  // 룬 장벽(문 그룹)
  const bm = new Mesher(); const bc = mul(C(runeC), 0.55);
  const W2 = dg - 0.25, bh = 1.6;
  bm.face([V3(-W2, 0, 0), V3(W2, 0, 0), V3(W2, bh, 0), V3(-W2, bh, 0)], [bc, bc, [0, 0, 0], [0, 0, 0]], V3(0, 0, 1));
  bm.face([V3(-W2, 0, 0), V3(W2, 0, 0), V3(W2, bh, 0), V3(-W2, bh, 0)], [bc, bc, [0, 0, 0], [0, 0, 0]], V3(0, 0, -1));
  for (let i = 0; i < 7; i++) { const x = -W2 + 0.2 + i * (W2 * 2 - 0.4) / 6; const c2 = mul(C(runeC), 1.1); for (const hn of [1, -1]) bm.face([V3(x - 0.025, 0, 0.01 * hn), V3(x + 0.025, 0, 0.01 * hn), V3(x + 0.025, bh * 0.85, 0.01 * hn), V3(x - 0.025, bh * 0.85, 0.01 * hn)], [c2, c2, [0, 0, 0], [0, 0, 0]], V3(0, 0, hn)); }
  const barrier = new THREE.Mesh(bm.build(), glowV(1.6, { transparent: true, additive: true }));
  const grp = new THREE.Group(); const [gx, gz] = toW(0, 0.45); grp.position.set(gx, 0.05, gz); grp.rotation.y = rot; grp.add(barrier); grp.name = 'door_' + side;
  const [ex, ez] = toW(0, 0);
  registerDoor(ctx, side, ex, ez, grp, o => { barrier.scale.y = Math.max(0.001, 1 - o); barrier.visible = o < 0.99; });
}

// ---------------------------------------------------------------- 소품
function skull(ctx, M, m, s = 1) {
  const bone = C(PAL.bone, 0.95), dark = C(0x1a1214);
  M.add(new THREE.IcosahedronGeometry(0.13 * s, 0), m.clone().multiply(mat(0, 0.02 * s, 0, 0, 0, 0, 1, 0.9, 1.1)), bone, { jit: 0.012 * s });
  M.add(new THREE.BoxGeometry(0.15 * s, 0.07 * s, 0.1 * s), m.clone().multiply(mat(0, -0.08 * s, 0.05 * s)), mul(bone, 0.85));
  for (const sx of [-1, 1]) M.add(new THREE.BoxGeometry(0.05 * s, 0.045 * s, 0.03 * s), m.clone().multiply(mat(sx * 0.045 * s, 0.0, 0.122 * s)), dark);
}
function bonePile(ctx, x, z, n = 5, s = 1) {
  const { F } = ctx; const bone = C(PAL.bone, 0.9);
  for (let i = 0; i < n; i++) {
    const a = ctx.rn(0, TAU), d = ctx.rn(0, 0.55 * s), px = x + Math.cos(a) * d, pz = z + Math.sin(a) * d;
    if (ctx.chance(0.35)) skull(ctx, F, mat(px, 0.1, pz, ctx.rn(0, TAU), ctx.rn(-0.4, 0.4), ctx.rn(-0.4, 0.4)), ctx.rn(0.85, 1.1));
    else {
      const L = ctx.rn(0.3, 0.55); const m = mat(px, 0.05 + ctx.rn(0, 0.08), pz, ctx.rn(0, TAU), 0, Math.PI / 2 + ctx.rn(-0.3, 0.3));
      F.add(new THREE.CylinderGeometry(0.03, 0.03, L, 4), m, mul(bone, 0.9 + ctx.r() * 0.15));
      for (const e of [-1, 1]) F.add(new THREE.IcosahedronGeometry(0.05, 0), m.clone().multiply(mat(0, e * L / 2, 0)), bone);
    }
  }
}
function chainV(ctx, M, x, yTop, z, len, ry, s = 1) {
  const iron = C(0x3a3433); const step = 0.17 * s; const n = Math.floor(len / step);
  for (let i = 0; i < n; i++) M.add(new THREE.TorusGeometry(0.075 * s, 0.022 * s, 3, 6), mat(x, yTop - i * step, z, ry + (i % 2) * Math.PI / 2, 0, Math.PI / 2), mul(iron, 0.9 + (i % 2) * 0.2));
  // 끝에 달린 고리
  M.add(new THREE.TorusGeometry(0.16 * s, 0.035 * s, 3, 8), mat(x, yTop - n * step - 0.12 * s, z, ry, 0, Math.PI / 2), iron);
}
function cage(ctx, x, yTop, z) {
  const { P } = ctx; const iron = C(0x2e2828); const h = 0.9, r = 0.32;
  P.add(new THREE.ConeGeometry(r + 0.05, 0.22, 6), mat(x, yTop - 0.05, z), iron);
  for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; P.add(new THREE.BoxGeometry(0.035, h, 0.035), mat(x + Math.cos(a) * r, yTop - 0.15 - h / 2, z + Math.sin(a) * r), iron); }
  P.add(new THREE.CylinderGeometry(r + 0.04, r + 0.04, 0.06, 6), mat(x, yTop - 0.15 - h, z), iron);
  skull(ctx, ctx.F, mat(x, yTop - 0.15 - h + 0.15, z, ctx.rn(0, TAU), 0.3), 1.0);
}
function chainCurve(ctx, M, a, b, sag, s) {
  const iron = C(0x2e2928); const L = a.distanceTo(b); const n = Math.floor(L / (0.55 * s));
  const prev = new THREE.Vector3();
  for (let i = 0; i <= n; i++) {
    const t = i / n; const p = a.clone().lerp(b, t); p.y -= sag * 4 * t * (1 - t);
    const t2 = Math.min(1, (i + 1) / n); const q = a.clone().lerp(b, t2); q.y -= sag * 4 * t2 * (1 - t2);
    const dir = q.sub(p); if (dir.lengthSq() < 1e-6) dir.set(1, 0, 0); dir.normalize();
    const m = new THREE.Matrix4().compose(p, new THREE.Quaternion().setFromUnitVectors(V3(0, 1, 0), dir), V3(1, 1, 1));
    M.add(new THREE.TorusGeometry(0.32 * s, 0.09 * s, 4, 8), m.multiply(mat(0, 0, 0, (i % 2) * Math.PI / 2, 0, 0, 1, 1.7, 1)), mul(iron, 0.85 + (i % 2) * 0.25));
  }
}
function candles(ctx, x, y, z, n, kind = 'warm', spread = 0.3) {
  const wax = C(0xe6dcc4);
  ctx.F.add(new THREE.CylinderGeometry(spread * 0.9, spread, 0.03, 8), mat(x, y + 0.015, z), mul(wax, 0.75));
  for (let i = 0; i < n; i++) {
    const a = ctx.rn(0, TAU), d = ctx.rn(0, spread), px = x + Math.cos(a) * d, pz = z + Math.sin(a) * d;
    const h = ctx.rn(0.1, 0.42), r = ctx.rn(0.035, 0.06);
    ctx.F.add(new THREE.CylinderGeometry(r, r * 1.15, h, 6), mat(px, y + h / 2, pz), v => mul(wax, 0.8 + 0.25 * (v.y / h + 0.5)), { jit: 0.006 });
    flame(ctx, px, y + h, pz, 0.24, kind);
  }
}
function brazier(ctx, x, z, s = 1, kind = 'warm') {
  const { P, F } = ctx; const iron = C(0x2f2a2a), ironL = C(0x4a403c);
  P.add(new THREE.CylinderGeometry(0.55 * s, 0.62 * s, 0.16 * s, 8), mat(x, 0.08 * s, z), C(ctx.pal.rim, 0.9));
  for (let i = 0; i < 3; i++) { const a = i / 3 * TAU + 0.3; P.add(new THREE.BoxGeometry(0.07 * s, 0.95 * s, 0.07 * s), mat(x + Math.cos(a) * 0.25 * s, 0.6 * s, z + Math.sin(a) * 0.25 * s, -a, 0, 0.28).premultiply(new THREE.Matrix4()), iron); }
  P.add(new THREE.CylinderGeometry(0.5 * s, 0.26 * s, 0.34 * s, 8), mat(x, 1.08 * s, z), v => mix(iron, ironL, clamp01(v.y / (0.34 * s) + 0.5)));
  P.add(new THREE.TorusGeometry(0.5 * s, 0.045 * s, 3, 10), mat(x, 1.25 * s, z, 0, Math.PI / 2), ironL);
  const coal = ctx.glowM('coal', PAL.ember, 1.6);
  coal.add(new THREE.CylinderGeometry(0.44 * s, 0.44 * s, 0.05, 8), mat(x, 1.22 * s, z), [1, 1, 1]);
  flame(ctx, x, 1.22 * s, z, 1.35 * s, kind);
  circCol(ctx, x, z, 0.58 * s, 'brazier');
}
function pillar(ctx, x, z, h, broken, s = 1) {
  const { P, F, pal } = ctx; const col = C(pal.wallTop, 1.15);
  P.add(new THREE.BoxGeometry(1.05 * s, 0.42, 1.05 * s), mat(x, 0.21, z), mul(col, 1.05), { jit: 0.02 });
  P.add(new THREE.BoxGeometry(0.85 * s, 0.2, 0.85 * s), mat(x, 0.5, z), mul(col, 1.1));
  const sh = broken ? h * ctx.rn(0.35, 0.7) : h;
  P.add(new THREE.CylinderGeometry(0.36 * s, 0.4 * s, sh, 10, 2), mat(x, 0.6 + sh / 2, z), v => mul(mix(C(pal.wallBot), col, clamp01((v.y + sh / 2) / 4)), 1.0), broken ? { jit: 0.04, js: Math.round(x * 10) } : {});
  if (broken) {
    P.add(new THREE.ConeGeometry(0.38 * s, 0.5, 10, 1), mat(x, 0.6 + sh + 0.12, z, ctx.rn(0, TAU)), col, { jit: 0.13, js: Math.round(z * 10) });
    rubble(ctx, F, x + ctx.rn(-0.9, 0.9), z + ctx.rn(-0.9, 0.9), 4, col, 0.2, 0);
    // 쓰러진 기둥 토막
    if (ctx.chance(0.5)) { const a = ctx.rn(0, TAU); const L = ctx.rn(0.7, 1.2); const px = x + Math.cos(a) * 1.2, pz = z + Math.sin(a) * 1.2; if (freeSpot(ctx, px, pz, 0.4, 0)) { P.add(new THREE.CylinderGeometry(0.36 * s, 0.36 * s, L, 10), mat(px, 0.36 * s, pz, a, 0, Math.PI / 2), col, { jit: 0.03 }); circCol(ctx, px, pz, 0.5, 'drum'); } }
  } else {
    P.add(new THREE.CylinderGeometry(0.62 * s, 0.4 * s, 0.35, 10), mat(x, 0.6 + sh + 0.17, z), mul(col, 1.1));
    P.add(new THREE.BoxGeometry(1.2 * s, 0.25, 1.2 * s), mat(x, 0.6 + sh + 0.45, z), mul(col, 1.15));
  }
  circCol(ctx, x, z, 0.62 * s, 'pillar');
}
function sarcophagus(ctx, x, z, alongZ, ajar) {
  const { P, F, pal } = ctx; const ry = alongZ ? Math.PI / 2 : 0; const st = C(pal.wallTop, 1.2), dk = C(pal.wallBot);
  const L = 2.3, W = 1.05;
  P.add(new THREE.BoxGeometry(L + 0.2, 0.2, W + 0.2), mat(x, 0.1, z, ry), mul(st, 0.95));
  P.add(new THREE.BoxGeometry(L, 0.7, W), mat(x, 0.55, z, ry), v => mix(dk, st, clamp01((v.y + 0.35) / 0.7)));
  // 측면 장식 띠
  P.add(new THREE.BoxGeometry(L + 0.04, 0.08, W + 0.04), mat(x, 0.78, z, ry), mul(st, 1.15));
  const lm = ajar ? mat(x, 0, z, ry + 0.22).multiply(mat(0.35, 0, 0.18)) : mat(x, 0, z, ry);
  P.add(new THREE.BoxGeometry(L + 0.12, 0.16, W + 0.12), lm.clone().multiply(mat(0, 0.98, 0)), mul(st, 1.1));
  P.add(new THREE.BoxGeometry(L - 0.1, 0.1, W - 0.25), lm.clone().multiply(mat(0, 1.1, 0)), mul(st, 1.15));
  // 누운 기사 부조(머리·몸·검)
  P.add(new THREE.BoxGeometry(1.2, 0.14, 0.42), lm.clone().multiply(mat(-0.1, 1.2, 0)), mul(st, 1.3));
  P.add(new THREE.IcosahedronGeometry(0.17, 0), lm.clone().multiply(mat(0.72, 1.24, 0)), mul(st, 1.3));
  P.add(new THREE.BoxGeometry(1.5, 0.06, 0.08), lm.clone().multiply(mat(-0.05, 1.3, 0)), mul(st, 1.45));
  P.add(new THREE.BoxGeometry(0.08, 0.06, 0.36), lm.clone().multiply(mat(0.55, 1.3, 0)), mul(st, 1.45));
  if (ajar) { F.face([V3(-L / 2 + 0.1, 0.905, -W / 2 + 0.1), V3(L / 2 - 0.1, 0.905, -W / 2 + 0.1), V3(L / 2 - 0.1, 0.905, W / 2 - 0.1), V3(-L / 2 + 0.1, 0.905, W / 2 - 0.1)].map(p => p.applyMatrix4(mat(x, 0, z, ry))), C(0x060408), V3(0, 1, 0)); }
  const hx = alongZ ? W / 2 + 0.1 : L / 2 + 0.1, hz = alongZ ? L / 2 + 0.1 : W / 2 + 0.1;
  boxCol(ctx, x - hx, z - hz, x + hx, z + hz, 'sarcophagus');
}
// 저주 룬 원(바닥 위 발광 선)
function runeCircle(ctx, x, z, R, k = 1, key = 'rune', color = PAL.curse) {
  const M = ctx.glowM(key, color, 1.7 * k); const y = 0.06; const seg = Math.max(24, Math.round(R * 10));
  const ring = (r, w) => { for (let s = 0; s < seg; s++) { const a0 = s / seg * TAU, a1 = (s + 1) / seg * TAU; M.face([V3(x + Math.cos(a0) * (r - w), y, z + Math.sin(a0) * (r - w)), V3(x + Math.cos(a0) * r, y, z + Math.sin(a0) * r), V3(x + Math.cos(a1) * r, y, z + Math.sin(a1) * r), V3(x + Math.cos(a1) * (r - w), y, z + Math.sin(a1) * (r - w))], [1, 1, 1], V3(0, 1, 0)); } };
  const line = (x0, z0, x1, z1, w) => { const dx = x1 - x0, dz = z1 - z0, L = Math.hypot(dx, dz) || 1; const nx = -dz / L * w / 2, nz = dx / L * w / 2; M.face([V3(x0 + nx, y, z0 + nz), V3(x1 + nx, y, z1 + nz), V3(x1 - nx, y, z1 - nz), V3(x0 - nx, y, z0 - nz)], [1, 1, 1], V3(0, 1, 0)); };
  ring(R, 0.06); ring(R * 0.84, 0.035);
  // 글리프(원 사이 띠)
  const ng = Math.round(R * 4); const rr = R * 0.92;
  for (let i = 0; i < ng; i++) {
    const a = i / ng * TAU; const ca = Math.cos(a), sa = Math.sin(a); const tx = -sa, tz = ca;
    const gx = x + ca * rr, gz = z + sa * rr; const g = 0.09 * Math.min(1.4, R / 3);
    const kind = Math.floor(hash3(i, R, 1, ctx.seed) * 2 + 2) % 3;
    line(gx - tx * g, gz - tz * g, gx + tx * g, gz + tz * g, 0.03);
    if (kind === 0) line(gx, gz, gx + ca * g, gz + sa * g, 0.03);
    else if (kind === 1) { line(gx - tx * g, gz - tz * g, gx + ca * g, gz + sa * g, 0.03); }
    else line(gx + tx * g * 0.5 - ca * g * 0.6, gz + tz * g * 0.5 - sa * g * 0.6, gx + tx * g * 0.5 + ca * g * 0.6, gz + tz * g * 0.5 + sa * g * 0.6, 0.03);
  }
  // 칠각성
  const n = 7, r2 = R * 0.8;
  for (let i = 0; i < n; i++) { const a0 = i / n * TAU - Math.PI / 2, a1 = ((i + 3) % n) / n * TAU - Math.PI / 2; line(x + Math.cos(a0) * r2, z + Math.sin(a0) * r2, x + Math.cos(a1) * r2, z + Math.sin(a1) * r2, 0.028); }
  ring(R * 0.22, 0.04);
  lightPool(ctx, x, z, color, R * 1.25, 0.2 * k, 0.07);
  ctx.pulses.push({ key });
}
function mushroom(ctx, x, z, y = 0, s = 1) {
  const stem = C(0xc8d6cc);
  const h = ctx.rn(0.12, 0.32) * s, r = ctx.rn(0.07, 0.16) * s;
  ctx.F.add(new THREE.CylinderGeometry(r * 0.25, r * 0.35, h, 5), mat(x, y + h / 2, z, 0, ctx.rn(-0.2, 0.2), ctx.rn(-0.2, 0.2)), stem);
  ctx.glowM('bio', PAL.rune, 1.7).add(new THREE.SphereGeometry(r, 6, 3, 0, TAU, 0, Math.PI / 2), mat(x, y + h * 0.95, z, 0, 0, 0, 1, 0.7, 1), [1, 1, 1]);
}
function flower(ctx, x, z, s = 1, col = PAL.rune) {
  const h = ctx.rn(0.2, 0.45) * s; const stem = C(0x2f5a2c);
  ctx.F.add(new THREE.CylinderGeometry(0.012, 0.015, h, 3), mat(x, h / 2, z), stem);
  const M = ctx.glowM(col === PAL.rune ? 'bio' : 'bio2', col, 1.8);
  const r = 0.09 * s; const a0 = ctx.rn(0, TAU);
  for (let i = 0; i < 5; i++) { const a = a0 + i / 5 * TAU; M.face([V3(x, h, z), V3(x + Math.cos(a - 0.35) * r, h + 0.03, z + Math.sin(a - 0.35) * r), V3(x + Math.cos(a) * r * 1.5, h + 0.05, z + Math.sin(a) * r * 1.5), V3(x + Math.cos(a + 0.35) * r, h + 0.03, z + Math.sin(a + 0.35) * r)], [1, 1, 1], V3(0, 1, 0)); }
}
function grassTuft(ctx, x, z, s = 1, y = 0) {
  const base = C(0x26421f), tip = C(0x7a9a48);
  const n = 5; const a0 = ctx.rn(0, TAU);
  for (let i = 0; i < n; i++) {
    const a = a0 + i / n * TAU + ctx.rn(-0.3, 0.3); const h = ctx.rn(0.25, 0.55) * s; const lean = ctx.rn(0.08, 0.25) * s;
    const ca = Math.cos(a), sa = Math.sin(a); const w = 0.07 * s;
    const p0 = V3(x - sa * w, y, z + ca * w), p1 = V3(x + sa * w, y, z - ca * w), tp = V3(x + ca * lean, y + h, z + sa * lean);
    ctx.F.face([p0, p1, tp], [base, base, tip], V3(ca, 0.3, sa).add(V3(0.3, 0.6, 0.5)));
  }
}
function ivy(ctx, M0, u, yTop, len) {
  const leaf = C(0x3b6330), leafD = C(0x22401f); const w = ctx.rn(0.25, 0.55); const n = Math.max(2, Math.round(len / 0.45));
  let cx = u;
  for (let i = 0; i < n; i++) {
    const y0 = yTop - i * len / n, y1 = yTop - (i + 1) * len / n; const nx = cx + ctx.rn(-0.12, 0.12); const ww = w * (1 - i / n * 0.6);
    const c0 = mix(leaf, leafD, i / n), c1 = mix(leaf, leafD, (i + 1) / n);
    ctx.F.face([V3(cx - ww, y0, 0.05), V3(cx + ww, y0, 0.05), V3(nx + ww * 0.8, y1, 0.08), V3(nx - ww * 0.8, y1, 0.08)].map(p => p.applyMatrix4(M0)), [c0, c0, c1, c1], V3(0, 0, 1).transformDirection(M0));
    cx = nx;
  }
}

// ---------------------------------------------------------------- 테마: 크립트
function themeCrypt(ctx) {
  const { H } = ctx;
  buildFloor(ctx);
  buildPlateau(ctx);
  buildWall(ctx, 'N'); buildWall(ctx, 'W');
  buildNearRim(ctx, 'S'); buildNearRim(ctx, 'E');
  cornerTower(ctx);
  // 중앙: 희미한 저주 룬 원(전투 공간을 감싸는 틀)
  runeCircle(ctx, 0, 0, 4.6, 0.42, 'runeBig');
  // 석관 2개 + 의식 원(서쪽 벽 앞)
  const sz = ctx.rn(2.6, 3.6);
  const wx = -H + 1.95;
  const sarcs = [];
  for (const s of [-1, 1]) { const z = s * sz + ctx.rn(-0.4, 0.4); if (freeSpot(ctx, wx, z, 0.9, 0)) { sarcophagus(ctx, wx, z, true, ctx.chance(0.45)); sarcs.push(z); candles(ctx, wx + 0.85, 0.02, z + s * 1.15, 4, 'curse', 0.22); } }
  if (!ctx.doors.includes('W')) { runeCircle(ctx, -H + 3.9, 0, 1.35, 1.25, 'rune'); candles(ctx, -H + 3.9 + 1.5, 0.02, 0.9, 3, 'curse', 0.18); candles(ctx, -H + 3.9 + 1.4, 0.02, -1.0, 3, 'curse', 0.18); }
  else runeCircle(ctx, 4.5, -H + 3.6, 1.35, 1.25, 'rune');
  // 화로 4개(따뜻한 빛 웅덩이) — 대칭 살짝 깨기
  const bz = [[-6.2, -6.0], [6.4, -6.2], [-6.0, 6.3], [6.3, 6.0]];
  let li = 0;
  for (const [bx, bzz] of bz) {
    const p = place(ctx, () => [bx + ctx.rn(-0.8, 0.8), bzz + ctx.rn(-0.8, 0.8)], 0.6, 3.5, 20);
    if (!p) continue;
    brazier(ctx, p[0], p[1]);
    addLight(ctx, PAL.torch, p[0], 2.0, p[1], 30, 11, 0.14, 1.0); li++;
  }
  // 기둥: 북동 큰 기둥, 북서 안쪽, 근경 쪽은 부러진 낮은 기둥
  const pils = [[[-H + 2.6, -H + 2.6], 3.8, false], [[H - 2.4, -H + 2.5], 3.8, false], [[H - 2.4, H - 2.4], 2.2, true], [[-H + 2.5, H - 2.5], 2.2, true], [[ctx.rn(1.5, 4), H - 2.2], 1.8, true]];
  for (const [[x, z], h, br] of pils) if (freeSpot(ctx, x, z, 0.65, 3)) pillar(ctx, x, z, h, br);
  // 해골 더미
  for (let i = 0; i < 7; i++) {
    const p = place(ctx, () => { const e = ctx.chance(0.5); return e ? [ctx.rn(-H + 1, H - 1), -H + ctx.rn(0.8, 1.6)] : [-H + ctx.rn(0.8, 1.6), ctx.rn(-H + 1, H - 1)]; }, 0.4, 0, 10);
    if (p) { bonePile(ctx, p[0], p[1], 6); if (i < 4) circCol(ctx, p[0], p[1], 0.35, 'bones'); }
  }
  for (let i = 0; i < 4; i++) { const p = place(ctx, () => { const a = ctx.rn(0, TAU), d = ctx.rn(H - 3.5, H - 1.5); return [Math.cos(a) * d, Math.sin(a) * d]; }, 0.3, 6, 10); if (p) bonePile(ctx, p[0], p[1], 3, 0.6); }
  // 벽 아래 촛대 무리
  for (let i = 0; i < 3; i++) { const p = place(ctx, () => [ctx.rn(-H + 2, H - 3), -H + 0.95], 0.3, 0, 10); if (p) candles(ctx, p[0], 0.02, p[1], 5, ctx.chance(0.3) ? 'curse' : 'warm', 0.3); }
  // 빛: 화로 4 + 저주 보라 1 + 문 쪽 냉기 1
  const rc = ctx.doors.includes('W') ? [4.5, -H + 3.6] : [-H + 3.9, 0];
  addLight(ctx, PAL.curse, rc[0], 1.4, rc[1], 22, 8, 0.2, 0);
  addLight(ctx, 0x6a7cff, 0, 5.5, 0, 14, 14, 0.0, 0);
  // 신의 빛줄기(북서 천장 균열에서)
  godRays(ctx, 2, C(0x9aa8ff), 0.06);
  // 먼지·불씨
  ctx.particles = [{ kind: 'dust', count: 160, area: [-H, H, 0.2, 4, -H, H] }, { kind: 'embers', count: 70, area: [-H + 2, H - 2, 0.8, 3.5, -H + 2, H - 2] }];
  for (let i = 0; i < 6; i++) wisp(ctx, ctx.rn(-H, H), ctx.rn(0.15, 0.4), ctx.rn(-H, H), ctx.rn(4, 7), ctx.rn(3, 5), C(0x6a5a8a), 0.12);
}
function cornerTower(ctx) {
  const { H, P, pal } = ctx; const x = -H - 0.8, z = -H - 0.8; const h = ctx.theme === 'forge' ? 6.8 : 5.6;
  const col = v => mul(mix(C(pal.wallBot), C(pal.wallTop), clamp01((v.y + h / 2) / h)), 1.05);
  P.add(new THREE.CylinderGeometry(1.35, 1.5, h, 8), mat(x, h / 2, z, Math.PI / 8), col);
  P.add(new THREE.CylinderGeometry(1.6, 1.6, 0.4, 8), mat(x, h + 0.2, z, Math.PI / 8), C(pal.wallTop, 1.2));
  for (let i = 0; i < 8; i += 2) { const a = i / 8 * TAU; P.add(new THREE.BoxGeometry(0.5, 0.5, 0.4), mat(x + Math.cos(a) * 1.4, h + 0.6, z + Math.sin(a) * 1.4, -a), C(pal.wallTop, 1.15), { jit: 0.03 }); }
  P.add(new THREE.CylinderGeometry(1.6, 1.75, 0.6, 8), mat(x, 0.3, z, Math.PI / 8), C(pal.wallTop, 1.1));
}
function godRays(ctx, n, col, k) {
  const { H } = ctx;
  for (let i = 0; i < n; i++) {
    const fx = ctx.rn(-H * 0.6, H * 0.2), fz = ctx.rn(-H * 0.6, H * 0.2); const w = ctx.rn(0.5, 1.0);
    const top = V3(fx - 4, 9.5, fz - 5); const dir = V3(fx, 0, fz).sub(top).normalize(); const side = V3().crossVectors(dir, V3(0, 1, 0)).normalize();
    const bot = V3(fx, 0.05, fz);
    const pts = [top.clone().addScaledVector(side, -w * 0.6), top.clone().addScaledVector(side, w * 0.6), bot.clone().addScaledVector(side, w), bot.clone().addScaledVector(side, -w)];
    const mid = [top.clone().lerp(bot, 0.75).addScaledVector(side, -w * 0.9), top.clone().lerp(bot, 0.75).addScaledVector(side, w * 0.9)];
    const c0 = [0, 0, 0], c1 = mul(col, k), c2 = mul(col, k * 0.25);
    for (const hint of [V3(1, 1, 1), V3(-1, -1, -1)]) {
      ctx.D.face([pts[0], pts[1], mid[1], mid[0]], [c0, c0, c1, c1], hint);
      ctx.D.face([mid[0], mid[1], pts[2], pts[3]], [c1, c1, c2, c2], hint);
    }
    lightPool(ctx, fx, fz, 0xffffff, w * 1.8, k * 1.6, 0.07);
  }
}

// ---------------------------------------------------------------- 테마: 정원
function deadTree(ctx, x, z, s = 1) {
  const { P, F } = ctx; const bark = C(0x3d3431), barkD = C(0x241e1c);
  const seg = (a, b, r0, r1) => {
    const dir = b.clone().sub(a); const L = dir.length(); dir.normalize();
    const q = new THREE.Quaternion().setFromUnitVectors(V3(0, 1, 0), dir);
    const m = new THREE.Matrix4().compose(a.clone().addScaledVector(dir, L / 2), q, V3(1, 1, 1));
    P.add(new THREE.CylinderGeometry(r1, r0, L, 6), m, v => mix(barkD, bark, clamp01(v.y / L + 0.5) * 0.6 + 0.3), { jit: Math.min(r0, 0.06) * 0.5 });
  };
  const branch = (a, dir, len, r, depth) => {
    let p = a.clone(); let d = dir.clone(); const n = 3;
    for (let i = 0; i < n; i++) {
      d.add(V3(ctx.rn(-0.35, 0.35), ctx.rn(-0.05, 0.25), ctx.rn(-0.35, 0.35))).normalize();
      const q = p.clone().addScaledVector(d, len / n); const r1 = r * (1 - (i + 1) / n * 0.55);
      seg(p, q, r * (1 - i / n * 0.55), r1);
      if (depth > 0 && i >= 1 && ctx.chance(0.75)) branch(q, d.clone().add(V3(ctx.rn(-1, 1), ctx.rn(0, 0.6), ctx.rn(-1, 1))).normalize(), len * 0.6, r1 * 0.8, depth - 1);
      p = q;
    }
    return p;
  };
  // 줄기(살짝 기울고 꼬임)
  const top = branch(V3(x, 0, z), V3(0.15, 1, 0.1).normalize(), 3.6 * s, 0.42 * s, 0);
  for (let i = 0; i < 4; i++) branch(top.clone().lerp(V3(x, 0, z), ctx.rn(0, 0.35)), V3(Math.cos(i * 1.7 + 0.5), ctx.rn(0.3, 0.8), Math.sin(i * 1.7 + 0.5)).normalize(), ctx.rn(1.8, 2.8) * s, 0.2 * s, 1);
  // 뿌리(바닥 위로 기어 나감)
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * TAU + ctx.rn(-0.3, 0.3); let p = V3(x, 0.45, z); const L = ctx.rn(2.0, 3.4) * s;
    let r = 0.26 * s;
    for (let k = 0; k < 3; k++) { const q = p.clone().add(V3(Math.cos(a + ctx.rn(-0.3, 0.3)) * L / 3, -0.13, Math.sin(a + ctx.rn(-0.3, 0.3)) * L / 3)); q.y = Math.max(0.02, q.y); seg(p, q, r, r * 0.65); p = q; r *= 0.65; }
  }
  circCol(ctx, x, z, 0.75 * s, 'tree');
  // 가지에 매달린 빛 열매
  for (let i = 0; i < 5; i++) { const a = ctx.rn(0, TAU), d = ctx.rn(0.8, 2.2); const fx = x + Math.cos(a) * d, fz = z + Math.sin(a) * d; const y = ctx.rn(2.4, 3.6); F.add(new THREE.CylinderGeometry(0.008, 0.008, 0.5, 3), mat(fx, y + 0.25, fz), C(0x2a2420)); ctx.glowM('bio', PAL.rune, 1.7).add(new THREE.IcosahedronGeometry(0.09, 0), mat(fx, y, fz), [1, 1, 1]); }
}
function knightStatue(ctx, x, z, ry) {
  const { P, F, pal } = ctx; const st = C(0x858b80), stD = C(0x5a6058), moss = C(pal.moss);
  const sc = v => { const n = hash3(Math.round(v.x * 3), Math.round(v.y * 3), Math.round(v.z * 3), 5); return n > 0.35 ? mix(st, moss, 0.6) : mix(stD, st, clamp01(v.y / 3)); };
  const M = mat(x, 0, z, ry, 0, 0, 1.45);
  const add = (geo, m, o) => P.add(geo, M.clone().multiply(m), v => sc(V3().copy(v).applyMatrix4(m)), o);
  add(new THREE.BoxGeometry(1.7, 0.7, 1.7), mat(0, 0.35, 0), { jit: 0.03 });
  add(new THREE.BoxGeometry(1.4, 0.25, 1.4), mat(0, 0.82, 0));
  // 다리·몸통·팔·대검(머리는 떨어져 나감)
  for (const s of [-1, 1]) add(new THREE.BoxGeometry(0.3, 1.1, 0.34), mat(s * 0.2, 1.5, 0, 0, 0, s * 0.05));
  add(new THREE.BoxGeometry(0.78, 0.95, 0.46), mat(0, 2.45, 0, 0.1), { jit: 0.02 });
  add(new THREE.BoxGeometry(0.95, 0.25, 0.55), mat(0, 2.9, 0, 0.1)); // 어깨
  add(new THREE.BoxGeometry(0.22, 0.75, 0.22), mat(-0.5, 2.4, 0.15, 0.1, -0.5, 0.1));
  add(new THREE.BoxGeometry(0.12, 2.0, 0.06), mat(0.05, 1.55, 0.5, 0.1)); // 대검 날
  add(new THREE.BoxGeometry(0.55, 0.1, 0.12), mat(0.05, 2.5, 0.5, 0.1));
  add(new THREE.ConeGeometry(0.33, 0.25, 6), mat(0, 3.12, 0, 0.3), { jit: 0.06 }); // 부러진 목 단면
  add(new THREE.CylinderGeometry(0.5, 0.5, 0.1, 7, 1), mat(-0.55, 2.3, 0.2, 0.1, Math.PI / 2, 0.15), { jit: 0.02 }); // 방패
  add(new THREE.BoxGeometry(0.4, 1.0, 0.3), mat(0, 1.75, -0.28, 0.1, 0.2)); // 망토 자락
  // 떨어진 투구 머리
  const hx = x + Math.cos(ry + 0.9) * 2.0, hz = z + Math.sin(ry + 0.9) * 2.0;
  P.add(new THREE.IcosahedronGeometry(0.45, 1), mat(hx, 0.4, hz, 0.6, 0.3, 0.7, 1, 1.15, 1), sc(V3(0, 1, 0)), { jit: 0.03 });
  P.add(new THREE.BoxGeometry(0.08, 0.55, 0.42), mat(hx, 0.6, hz, 0.6, 0.3, 0.7), mul(st, 1.1));
  circCol(ctx, hx, hz, 0.5, 'head');
  boxCol(ctx, x - 1.3, z - 1.3, x + 1.3, z + 1.3, 'statue');
}
function pool(ctx, x, z, R) {
  const { F, P, pal } = ctx; const n = 14; const pts = [];
  for (let i = 0; i < n; i++) { const a = i / n * TAU; const r = R * (0.85 + 0.15 * hash3(i, 1, 2, ctx.seed)); pts.push([x + Math.cos(a) * r, z + Math.sin(a) * r, a]); }
  // 물(어둡고 반사 느낌: 물가 쪽 밝게, 가운데 깊게)
  const deep = C(0x06141a), shal = C(0x1a3e48);
  for (let i = 0; i < n; i++) { const [ax, az] = pts[i], [bx, bz] = pts[(i + 1) % n]; F.face([V3(x, -0.03, z), V3(ax, -0.03, az), V3(bx, -0.03, bz)], [deep, shal, shal], V3(0, 1, 0)); }
  // 테두리 돌
  for (let i = 0; i < n; i++) { const [ax, az] = pts[i], [bx, bz] = pts[(i + 1) % n]; const mx = (ax + bx) / 2, mz = (az + bz) / 2; const L = Math.hypot(bx - ax, bz - az); const a = Math.atan2(mz - z, mx - x); P.add(new THREE.BoxGeometry(L + 0.08, 0.16, 0.42), mat(mx + Math.cos(a) * 0.14, 0.04, mz + Math.sin(a) * 0.14, -a + Math.PI / 2, 0, ctx.rn(-0.04, 0.04)), mul(C(pal.rim), 0.8 + ctx.r() * 0.2), { jit: 0.025, js: i }); }
  // 반사 하이라이트(달빛 줄)
  const hl = ctx.glowM('water', 0x9fd8ff, 0.7, { transparent: true, opacity: 0.5 });
  for (let i = 0; i < 6; i++) { const ox = x + ctx.rn(-R * 0.5, R * 0.5), oz = z + ctx.rn(-R * 0.5, R * 0.5); const L = ctx.rn(0.3, 0.9); hl.face([V3(ox - L, -0.02, oz - 0.02), V3(ox + L, -0.02, oz - 0.02), V3(ox + L * 0.8, -0.02, oz + 0.025), V3(ox - L * 0.8, -0.02, oz + 0.025)], [1, 1, 1], V3(0, 1, 0)); }
  // 연잎 + 빛꽃
  for (let i = 0; i < 4; i++) { const a = ctx.rn(0, TAU), d = ctx.rn(0.3, R * 0.7); const px = x + Math.cos(a) * d, pz = z + Math.sin(a) * d; F.add(new THREE.CylinderGeometry(0.28, 0.28, 0.02, 7, 1, false, 0, TAU * 0.88), mat(px, -0.015, pz, ctx.rn(0, TAU)), C(0x2f5a2a)); if (i < 2) ctx.glowM('bio2', 0xff8ad8, 1.6).add(new THREE.ConeGeometry(0.1, 0.12, 5), mat(px, 0.06, pz, 0, Math.PI), [1, 1, 1]); }
  lightPool(ctx, x, z, PAL.rune, R * 1.2, 0.05);
  circCol(ctx, x, z, R * 0.92, 'pool');
}
function lanternPost(ctx, x, z) {
  const { P } = ctx; const iron = C(0x2c2a28);
  P.add(new THREE.BoxGeometry(0.5, 0.25, 0.5), mat(x, 0.12, z), C(ctx.pal.rim));
  P.add(new THREE.CylinderGeometry(0.05, 0.07, 2.1, 5), mat(x, 1.2, z), iron);
  P.add(new THREE.BoxGeometry(0.6, 0.06, 0.06), mat(x + 0.25, 2.2, z), iron);
  P.add(new THREE.CylinderGeometry(0.14, 0.1, 0.32, 6), mat(x + 0.5, 1.95, z), iron);
  P.add(new THREE.ConeGeometry(0.2, 0.18, 6), mat(x + 0.5, 2.18, z), iron);
  flame(ctx, x + 0.5, 1.84, z, 0.5, 'warm');
  circCol(ctx, x, z, 0.3, 'lantern');
  return [x + 0.5, z];
}
function mossPatch(ctx, x, z, R, col = C(0x3a5a2a)) {
  const n = 22; const pts = []; const y = 0.045;
  for (let i = 0; i < n; i++) { const a = i / n * TAU; const r = R * (0.45 + 0.55 * (hash3(i, x, z, ctx.seed) * 0.5 + 0.5)) * (0.85 + 0.15 * Math.sin(a * 3 + x)); pts.push(V3(x + Math.cos(a) * r, y, z + Math.sin(a) * r)); }
  const cen = V3(x, y + 0.005, z); const inner = mul(col, 1.05), outer = mul(col, 0.78);
  for (let i = 0; i < n; i++) ctx.F.face([cen, pts[i], pts[(i + 1) % n]], [inner, outer, outer], V3(0, 1, 0));
  for (let k = 0; k < Math.round(R * 7); k++) { const a = ctx.rn(0, TAU), d = ctx.rn(0, R * 0.8); grassTuft(ctx, x + Math.cos(a) * d, z + Math.sin(a) * d, ctx.rn(0.9, 1.4), y); }
}
function themeGarden(ctx) {
  const { H } = ctx;
  const PR = 2.2;
  const pp = place(ctx, () => [ctx.rn(2.5, H - 3.8) * (ctx.chance(0.7) ? 1 : -1), ctx.rn(3, H - 3.8)], PR + 0.4, 3.5, 40);
  buildFloor(ctx, pp ? (x, z) => { for (const [a, b] of [[-0.5, -0.5], [0.5, -0.5], [-0.5, 0.5], [0.5, 0.5]]) if (Math.hypot(x + a - pp[0], z + b - pp[1]) < PR + 0.05) return true; return false; } : null);
  if (pp) { // 못 둘레 이끼 흙(타일 빈틈 메움)
    const n = 20, soil = C(0x2a3a22);
    for (let i = 0; i < n; i++) { const a0 = i / n * TAU, a1 = (i + 1) / n * TAU; const p = (r, a) => V3(pp[0] + Math.cos(a) * r, -0.035, pp[1] + Math.sin(a) * r); ctx.F.face([p(PR - 0.2, a0), p(PR + 1.3, a0), p(PR + 1.3, a1), p(PR - 0.2, a1)], [mul(soil, 0.8), soil, soil, mul(soil, 0.8)], V3(0, 1, 0)); }
  }
  buildPlateau(ctx);
  buildWall(ctx, 'N'); buildWall(ctx, 'W');
  buildNearRim(ctx, 'S'); buildNearRim(ctx, 'E');
  cornerTower(ctx);
  // 고원 가장자리 아래로 늘어진 뿌리·덩굴
  for (let i = 0; i < 18; i++) {
    const side = ctx.chance(0.5); const u = ctx.rn(-H, H); const L = ctx.rn(0.8, 2.6);
    const x = side ? H + 1.15 : u, z = side ? u : H + 1.15;
    const M0 = side ? mat(x, 0, z, Math.PI / 2) : mat(x, 0, z);
    ivy(ctx, M0, 0, 0.02, L);
  }
  // 죽은 나무(북서)
  const tp = place(ctx, () => [ctx.rn(-H + 3.5, -3.5), ctx.rn(-H + 3.5, -3.5)], 1.2, 3.5, 20) || [-6, -6];
  deadTree(ctx, tp[0], tp[1], 1.05);
  addLight(ctx, PAL.rune, tp[0] + 0.5, 2.4, tp[1] + 0.5, 20, 9, 0.06, 0.8);
  // 부서진 기사 석상(북동)
  const sp = place(ctx, () => [ctx.rn(3, H - 3), ctx.rn(-H + 2.8, -4)], 1.6, 4, 25);
  if (sp) knightStatue(ctx, sp[0], sp[1], ctx.rn(-0.4, 0.4));
  // 얕은 못(남동이나 남서) — 낮아서 가리지 않음
  if (pp) { pool(ctx, pp[0], pp[1], PR); addLight(ctx, PAL.rune, pp[0], 1.2, pp[1], 6, 5, 0.05, 0); }
  // 등불 기둥 2개(따뜻한 빛)
  for (const c of [[-ctx.rn(4, 7), ctx.rn(3, 7)], [ctx.rn(4, 7), -ctx.rn(1, 3)]]) {
    const p = place(ctx, () => [c[0] + ctx.rn(-1, 1), c[1] + ctx.rn(-1, 1)], 0.4, 3, 20);
    if (p) { const [lx, lz] = lanternPost(ctx, p[0], p[1]); addLight(ctx, PAL.torch, lx, 2.0, lz, 26, 10, 0.12, 0.9); }
  }
  // 기둥 몇 개(회랑 잔해)
  for (const [x, z, h, b] of [[H - 2.4, -H + 2.4, 3.6, false], [-H + 2.4, H - 2.6, 2, true], [H - 2.5, H - 2.5, 1.6, true]]) if (freeSpot(ctx, x, z, 0.65, 3)) pillar(ctx, x, z, h, b);
  // 빛나는 버섯·꽃 군락(가장자리 위주)
  for (let i = 0; i < 16; i++) {
    const p = place(ctx, () => { const e = ctx.r(); const u = ctx.rn(-H + 1, H - 1); return e < 0.3 ? [u, -H + ctx.rn(0.7, 1.8)] : e < 0.6 ? [-H + ctx.rn(0.7, 1.8), u] : [ctx.rn(-H + 1, H - 1), ctx.rn(-H + 1, H - 1)]; }, 0.2, 4.5, 10);
    if (!p) continue;
    const n = ctx.rn(3, 7) | 0;
    for (let k = 0; k < n; k++) { const px = p[0] + ctx.rn(-0.5, 0.5), pz = p[1] + ctx.rn(-0.5, 0.5); if (ctx.chance(0.5)) mushroom(ctx, px, pz, 0.02, 1.1); else flower(ctx, px, pz, 1, ctx.chance(0.8) ? PAL.rune : 0xff8ad8); }
    for (let k = 0; k < 3; k++) grassTuft(ctx, p[0] + ctx.rn(-0.7, 0.7), p[1] + ctx.rn(-0.7, 0.7), 1.2);
  }
  // 이끼 융단(가장자리·벽 밑·나무 밑동) — 바닥 가운데는 비워 텔레그래프 가독성 유지
  mossPatch(ctx, tp[0], tp[1], 2.4, C(0x34522a));
  for (let i = 0; i < 16; i++) {
    const p = place(ctx, () => { const e = ctx.r(); const u = ctx.rn(-H + 1, H - 1); return e < 0.35 ? [u, -H + ctx.rn(0.6, 2.2)] : e < 0.7 ? [-H + ctx.rn(0.6, 2.2), u] : e < 0.85 ? [u, H - ctx.rn(0.5, 1.6)] : [H - ctx.rn(0.5, 1.6), u]; }, 0.1, 5.5, 8);
    if (p) mossPatch(ctx, p[0], p[1], ctx.rn(0.8, 2.0), mix(C(0x3a5a2a), C(0x4a6030), ctx.r()));
  }
  // 풀 포기(줄눈·가장자리)
  for (let i = 0; i < 150; i++) {
    const x = ctx.rn(-H, H), z = ctx.rn(-H, H); const e = edgeness(ctx, x, z);
    if (ctx.r() > 0.25 + e * 0.9) continue;
    if (!freeSpot(ctx, x, z, 0.05, 0)) continue;
    grassTuft(ctx, Math.round(x) + ctx.rn(-0.08, 0.08), Math.round(z) + ctx.rn(-0.08, 0.08), ctx.rn(1.0, 1.6));
  }
  addLight(ctx, 0xb8d8ff, -3, 7, -3, 12, 16, 0, 0);
  godRays(ctx, 2, C(0xb0e8ff), 0.035);
  ctx.particles = [{ kind: 'fireflies', count: 90, area: [-H, H, 0.3, 3, -H, H] }, { kind: 'dust', count: 80, area: [-H, H, 0.2, 4, -H, H] }];
  for (let i = 0; i < 6; i++) wisp(ctx, ctx.rn(-H, H), ctx.rn(0.12, 0.3), ctx.rn(-H, H), ctx.rn(4, 7), ctx.rn(3, 5), C(0x6aa0a0), 0.1);
}

// ---------------------------------------------------------------- 테마: 용광로(보스)
function anvil(ctx, x, z, ry) {
  const { P } = ctx; const iron = C(0x3a3537), ironL = C(0x57504c);
  const M = mat(x, 0, z, ry);
  P.add(new THREE.BoxGeometry(1.1, 0.6, 0.9), M.clone().multiply(mat(0, 0.3, 0)), C(ctx.pal.rim), { jit: 0.04 });
  P.add(new THREE.BoxGeometry(0.45, 0.4, 0.4), M.clone().multiply(mat(0, 0.8, 0)), iron);
  P.add(new THREE.BoxGeometry(1.0, 0.32, 0.48), M.clone().multiply(mat(0, 1.15, 0)), v => mix(iron, ironL, clamp01(v.y / 0.32 + 0.5)));
  P.add(new THREE.ConeGeometry(0.2, 0.6, 5), M.clone().multiply(mat(0.75, 1.17, 0, 0, 0, -Math.PI / 2)), ironL);
  // 기댄 망치
  P.add(new THREE.CylinderGeometry(0.035, 0.035, 1.0, 4), M.clone().multiply(mat(-0.55, 0.55, 0.42, 0, 0.0, 0.35)), C(0x4a3328));
  P.add(new THREE.BoxGeometry(0.3, 0.16, 0.16), M.clone().multiply(mat(-0.38, 1.02, 0.42, 0, 0, 0.35)), iron);
  circCol(ctx, x, z, 0.75, 'anvil');
}
function basaltCluster(ctx, x, z, n, hMax) {
  const { P } = ctx; const c1 = C(0x2c2524), c2 = C(0x6a5c56);
  for (let i = 0; i < n; i++) {
    const a = ctx.rn(0, TAU), d = ctx.rn(0, 0.9), px = x + Math.cos(a) * d, pz = z + Math.sin(a) * d; const h = ctx.rn(0.3, hMax), r = ctx.rn(0.28, 0.45);
    P.add(new THREE.CylinderGeometry(r, r, h, 6), mat(px, h / 2, pz, ctx.rn(0, 1)), v => mix(c1, c2, clamp01(v.y / h + 0.5)));
  }
  circCol(ctx, x, z, 1.25, 'basalt');
}
function fallenHead(ctx, x, z, ry) {
  const { P } = ctx; const st = C(0x7a6e66), stD = C(0x3e3430);
  // 하늘을 보고 누운 거대 투구 머리(카메라에서 얼굴이 읽히게): 로컬 +z = 얼굴 → 위
  const M = mat(x, 1.0, z, ry, -Math.PI / 2 + 0.25, 0.2);
  const add = (g, m, c, o) => P.add(g, M.clone().multiply(m), c, o);
  add(new THREE.IcosahedronGeometry(1.25, 1), mat(0, 0.2, 0, 0, 0, 0, 1, 1.25, 1), v => mix(stD, st, clamp01(v.z / 1.2 * 0.5 + 0.6)), { jit: 0.06 });
  add(new THREE.BoxGeometry(0.32, 1.9, 0.5), mat(0, 0.0, 1.08), mul(st, 1.12)); // 코 가리개
  add(new THREE.BoxGeometry(1.9, 0.26, 0.5), mat(0, 0.55, 1.0), mul(stD, 0.5)); // 눈 틈
  for (const sx of [-1, 1]) { add(new THREE.ConeGeometry(0.35, 1.7, 6), mat(sx * 1.25, 1.25, 0, 0, 0, -sx * 0.75), mul(st, 0.95), { jit: 0.04 }); add(new THREE.BoxGeometry(0.5, 1.3, 0.25), mat(sx * 0.8, -0.65, 0.95, 0, 0, sx * 0.25), mul(st, 1.05)); }
  const eye = ctx.glowM('eye', PAL.ember, 2.2);
  for (const sx of [-1, 1]) eye.add(new THREE.BoxGeometry(0.55, 0.1, 0.08), M.clone().multiply(mat(sx * 0.45, 0.55, 1.26)), [1, 1, 1]);
  circCol(ctx, x, z, 1.5, 'head');
  rubble(ctx, ctx.F, x + 1.3, z + 0.6, 5, st, 0.25, 0);
}
function themeForge(ctx) {
  const { H, F, P, pal } = ctx; const AR = 7.2;
  buildFloor(ctx, (x, z) => Math.hypot(x, z) < AR + 0.45);
  buildPlateau(ctx);
  // 중앙 원형 경기장: 동심원 부채꼴 판석 + 청동 테 + 불씨 룬
  const arena = C(pal.arena);
  const rings = [[0, 1.6, 1], [1.6, 4.0, 10], [4.0, AR, 18]];
  for (const [r0, r1, n] of rings) {
    for (let i = 0; i < n; i++) {
      const a0 = i / n * TAU + 0.012, a1 = (i + 1) / n * TAU - 0.012; const segs = r0 === 0 ? 10 : Math.ceil((a1 - a0) * r1 / 0.6);
      const c = mul(arena, 0.88 + ctx.r() * 0.18); const h = ctx.rn(-0.005, 0.02); const g = 0.035;
      const ri = r0 === 0 ? 0 : r0 + g, ro = r1 - g;
      for (let s = 0; s < (r0 === 0 ? 1 : segs); s++) {
        if (r0 === 0) { for (let k = 0; k < 10; k++) { const b0 = k / 10 * TAU, b1 = (k + 1) / 10 * TAU; F.face([V3(0, h, 0), V3(Math.cos(b0) * ro, h, Math.sin(b0) * ro), V3(Math.cos(b1) * ro, h, Math.sin(b1) * ro)], c, V3(0, 1, 0)); F.face([V3(Math.cos(b0) * ro, h, Math.sin(b0) * ro), V3(Math.cos(b0) * ro, -0.14, Math.sin(b0) * ro), V3(Math.cos(b1) * ro, -0.14, Math.sin(b1) * ro), V3(Math.cos(b1) * ro, h, Math.sin(b1) * ro)], mul(c, 0.55), V3(Math.cos(b0 + 0.3), 0, Math.sin(b0 + 0.3))); } break; }
        const b0 = a0 + (a1 - a0) * s / segs, b1 = a0 + (a1 - a0) * (s + 1) / segs;
        const p = (r, b, y) => V3(Math.cos(b) * r, y, Math.sin(b) * r);
        F.face([p(ri, b0, h), p(ro, b0, h), p(ro, b1, h), p(ri, b1, h)], c, V3(0, 1, 0));
        F.face([p(ro, b0, h), p(ro, b0, -0.14), p(ro, b1, -0.14), p(ro, b1, h)], mul(c, 0.55), V3(Math.cos(b0), 0, Math.sin(b0)));
        if (s === 0) F.face([p(ri, b0, h), p(ri, b0, -0.14), p(ro, b0, -0.14), p(ro, b0, h)], mul(c, 0.6), V3(Math.sin(b0), 0, -Math.cos(b0)));
        if (s === segs - 1) F.face([p(ri, b1, h), p(ri, b1, -0.14), p(ro, b1, -0.14), p(ro, b1, h)], mul(c, 0.6), V3(-Math.sin(b1), 0, Math.cos(b1)));
      }
    }
  }
  // 청동 테(경기장 경계)
  const bronze = C(0x6a5238);
  const seg = 48;
  for (let i = 0; i < seg; i++) { const a0 = i / seg * TAU, a1 = (i + 1) / seg * TAU; const p = (r, a, y) => V3(Math.cos(a) * r, y, Math.sin(a) * r); F.face([p(AR, a0, 0.04), p(AR + 0.38, a0, 0.04), p(AR + 0.38, a1, 0.04), p(AR, a1, 0.04)], bronze, V3(0, 1, 0)); F.face([p(AR + 0.38, a0, 0.04), p(AR + 0.38, a0, -0.1), p(AR + 0.38, a1, -0.1), p(AR + 0.38, a1, 0.04)], mul(bronze, 0.6), p(1, a0 + 0.06, 0)); F.face([p(AR, a0, 0.04), p(AR, a0, -0.1), p(AR, a1, -0.1), p(AR, a1, 0.04)], mul(bronze, 0.5), p(-1, a0, 0)); }
  runeCircle(ctx, 0, 0, AR - 0.25, 0.45, 'runeBig', PAL.ember);
  // 테 밖 틈에 불씨 균열
  const crack = ctx.glowM('lava', PAL.ember, 2.2);
  for (let i = 0; i < 26; i++) {
    let x = ctx.rn(-H + 1, H - 1), z = ctx.rn(-H + 1, H - 1); if (Math.hypot(x, z) < AR + 1) continue;
    let a = ctx.rn(0, TAU); const n = 4;
    for (let k = 0; k < n; k++) { const L = ctx.rn(0.3, 0.7); const nx = x + Math.cos(a) * L, nz = z + Math.sin(a) * L; const w = 0.035 * (1 - k / n); const dx = -Math.sin(a) * w, dz = Math.cos(a) * w; crack.face([V3(x + dx, 0.045, z + dz), V3(nx + dx, 0.045, nz + dz), V3(nx - dx, 0.045, nz - dz), V3(x - dx, 0.045, z - dz)], [1, 1, 1], V3(0, 1, 0)); x = nx; z = nz; a += ctx.rn(-0.8, 0.8); }
  }
  // 벽 앞 용암 수로(경계 바깥)
  const lava = ctx.glowM('lava', PAL.ember, 2.2), lavaHot = ctx.glowM('lavaHot', 0xffc070, 2.6);
  const ch = (x0, z0, x1, z1) => {
    lava.face([V3(x0, -0.03, z0), V3(x0, -0.03, z1), V3(x1, -0.03, z1), V3(x1, -0.03, z0)], [1, 1, 1], V3(0, 1, 0));
    // 뜨거운 줄무늬
    const alongX = Math.abs(x1 - x0) > Math.abs(z1 - z0);
    for (let i = 0; i < 14; i++) { const t = ctx.r(); const L = ctx.rn(0.5, 1.6); if (alongX) { const px = x0 + (x1 - x0) * t, pz = ctx.rn(z0 + 0.2, z1 - 0.2); lavaHot.face([V3(px, -0.02, pz - 0.04), V3(px + L, -0.02, pz - 0.04), V3(px + L, -0.02, pz + 0.04), V3(px, -0.02, pz + 0.04)], [1, 1, 1], V3(0, 1, 0)); } else { const pz = z0 + (z1 - z0) * t, px = ctx.rn(x0 + 0.2, x1 - 0.2); lavaHot.face([V3(px - 0.04, -0.02, pz), V3(px + 0.04, -0.02, pz), V3(px + 0.04, -0.02, pz + L), V3(px - 0.04, -0.02, pz + L)], [1, 1, 1], V3(0, 1, 0)); } }
  };
  // 수로: 바닥 북·서 가장자리 줄 1.2m를 파냄 → buildFloor 이후라 덮어씀: 수로 칸은 바닥에서 미리 빼지 않고 벽을 1.4m 뒤로
  ch(-H - 0.2, -H - 1.6, H + 1.0, -H - 0.25); ch(-H - 1.6, -H - 0.2, -H - 0.25, H + 1.0);
  lightPool(ctx, 0, -H, PAL.ember, 6, 0.25); lightPool(ctx, -H, 0, PAL.ember, 6, 0.25);
  // 벽을 수로 뒤로 밀기 위해 H를 잠깐 늘려 벽 생성
  const saveH = ctx.H; ctx.H = H + 1.45;
  buildWall(ctx, 'N'); buildWall(ctx, 'W'); cornerTower(ctx); ctx.H = saveH;
  // 수로 가장자리 돌(바닥 → 수로 경계)
  for (const [x0, z0, x1, z1] of [[-H, -H - 0.3, H + 1, -H - 0.02], [-H - 0.3, -H, -H - 0.02, H + 1]]) {
    const alongX = Math.abs(x1 - x0) > 1; const L = alongX ? x1 - x0 : z1 - z0; const n = Math.ceil(L / 1.1);
    for (let i = 0; i < n; i++) { const a = (alongX ? x0 : z0) + i * L / n + L / n / 2; const cx = alongX ? a : (x0 + x1) / 2, cz = alongX ? (z0 + z1) / 2 : a; P.add(new THREE.BoxGeometry(alongX ? L / n - 0.05 : 0.3, 0.32, alongX ? 0.3 : L / n - 0.05), mat(cx, 0.04, cz), mul(C(pal.rim), 0.75 + ctx.r() * 0.15), { jit: 0.025, js: i }); }
  }
  // 문 앞 수로 위 돌다리
  for (const d of ctx.doors) if (d === 'N' || d === 'W') { const [dx, dz] = DOOR_POS[d]; const bx = dx * (H + 0.9), bz = dz * (H + 0.9); F.add(new THREE.BoxGeometry(d === 'N' ? 3.4 : 1.8, 0.35, d === 'N' ? 1.8 : 3.4), mat(bx, -0.1, bz), C(pal.rim, 0.9), { jit: 0.03 }); }
  buildNearRim(ctx, 'S'); buildNearRim(ctx, 'E');
  // 거대 쇠사슬: 북벽 높은 고리 → 바닥 닻
  for (const [ax, fx, fz] of [[-8, -9.5, -8.8], [8.5, 9.2, -9.2]]) {
    if (!freeSpot(ctx, fx, fz, 0.6, 0)) continue;
    const a = V3(ax, 5.3, -H - 1.3), b = V3(fx, 0.5, fz);
    chainCurve(ctx, P, a, b, 1.3, 1);
    P.add(new THREE.CylinderGeometry(0.55, 0.7, 0.5, 8), mat(fx, 0.25, fz), C(0x2f2a2a));
    P.add(new THREE.TorusGeometry(0.4, 0.1, 4, 8), mat(fx, 0.55, fz, 0, Math.PI / 2), C(0x3a3434));
    circCol(ctx, fx, fz, 0.75, 'anchor');
  }
  // 모루, 현무암 기둥 무리, 무너진 석상
  const anv = [[-H + 3, -2.5], [ctx.rn(2, 5), -H + 2.6], [H - 3, H - 3.5]];
  for (const [x, z] of anv) { const p = place(ctx, () => [x + ctx.rn(-1, 1), z + ctx.rn(-1, 1)], 0.8, AR + 0.8, 15); if (p) anvil(ctx, p[0], p[1], ctx.rn(-0.5, 0.5)); }
  const hp = place(ctx, () => [ctx.rn(-H + 3, -AR + 0.5), ctx.rn(4, H - 3)], 1.6, AR + 1.2, 20); if (hp) fallenHead(ctx, hp[0], hp[1], ctx.rn(0, TAU));
  for (const [x, z, h] of [[-H + 2.4, -H + 2.4, 3.2], [H - 2.5, -H + 2.5, 2.6], [-H + 2.4, -H + 6.5, 2.4], [H - 2.4, H - 2.6, 1.0], [-H + 2.4, H - 2.4, 1.1], [ctx.rn(-6, -3), -H + 2.4, 2.2], [H - 2.4, ctx.rn(-2, 2), 1.6]]) if (freeSpot(ctx, x, z, 1.25, AR + 0.5, 0.1)) basaltCluster(ctx, x, z, 7, h);
  // 거대 검(경기장 북쪽 박힘)
  const swp = place(ctx, () => [ctx.rn(-3, 3), -AR - 2.4], 0.6, 0, 10);
  if (swp) { const [x, z] = swp; const st = C(0x6a6260); P.add(new THREE.BoxGeometry(0.5, 4.2, 0.14), mat(x, 1.6, z, 0.3, 0.12, 0.15), v => mix(C(0x3a3433), st, clamp01(v.y / 4.2 + 0.5))); P.add(new THREE.BoxGeometry(1.8, 0.3, 0.32), mat(x + 0.25, 3.5, z - 0.1, 0.3, 0.12, 0.15), C(0x3a3030)); P.add(new THREE.CylinderGeometry(0.1, 0.1, 1.0, 5), mat(x + 0.33, 4.1, z - 0.18, 0.3, 0.12, 0.15), C(PAL.leather)); rubble(ctx, F, x, z, 5, C(pal.tile), 0.25, 0); circCol(ctx, x, z, 0.55, 'sword'); }
  // 빛: 수로 2 + 경기장 중앙 + 화로 2(문 양옆 혹은 남쪽 모서리) + 1
  addLight(ctx, PAL.ember, -2, 0.6, -H - 0.8, 34, 12, 0.08, 0);
  addLight(ctx, PAL.ember, -H - 0.8, 0.6, 3, 34, 12, 0.08, 0);
  addLight(ctx, 0x8a86ff, 0, 7, 0, 22, 14, 0.0, 0);
  for (const [x, z] of [[-AR - 1.6, AR + 1.3], [AR + 1.5, -AR - 1.2], [AR + 1.6, AR + 1.6]]) { const p = place(ctx, () => [x + ctx.rn(-2, 2), z + ctx.rn(-2, 2)], 0.6, AR + 0.6, 30); if (p) { brazier(ctx, p[0], p[1], 1.1); if (ctx.lights.length < 6) addLight(ctx, PAL.torch, p[0], 2.2, p[1], 30, 11, 0.14, 1); else lightPool(ctx, p[0], p[1], PAL.torch, 4, 0.22); } }
  ctx.particles = [{ kind: 'embers', count: 260, area: [-H - 1.5, H, -0.3, 6, -H - 1.5, H] }, { kind: 'ash', count: 120, area: [-H, H, 0.5, 6, -H, H] }];
  for (let i = 0; i < 7; i++) wisp(ctx, ctx.rn(-H, H), ctx.rn(0.2, 0.5), ctx.rn(-H, H), ctx.rn(5, 9), ctx.rn(3, 6), C(0xa04020), 0.09);
  // 아래 용암 바다(심연이 붉게 빛남)
  const sea = ctx.glowM('sea', 0xff4a1a, 0.28);
  const R = 70, sg = 18; for (let i = 0; i < sg; i++) { const a0 = i / sg * TAU, a1 = (i + 1) / sg * TAU; sea.face([V3(0, -22, 0), V3(Math.cos(a0) * R, -22, Math.sin(a0) * R), V3(Math.cos(a1) * R, -22, Math.sin(a1) * R)], [1, 1, 1], V3(0, 1, 0)); }
  for (let i = 0; i < 14; i++) wisp(ctx, ctx.rn(-40, 40), -21.5, ctx.rn(-40, 40), ctx.rn(6, 14), ctx.rn(6, 14), C(0xff7a30), 0.45, ctx.D);
  const riv = ctx.glowM('river', 0xff6a28, 0.95);
  for (let i = 0; i < 6; i++) { let x = ctx.rn(-45, 45), z = ctx.rn(-45, 45), a = ctx.rn(0, TAU); const w0 = ctx.rn(0.35, 0.8); for (let k = 0; k < 16; k++) { const L = ctx.rn(1.2, 2.4), w = w0 * (0.6 + 0.4 * Math.sin(k * 0.9 + i)); const nx = x + Math.cos(a) * L, nz = z + Math.sin(a) * L; const dx = -Math.sin(a) * w, dz = Math.cos(a) * w; riv.face([V3(x + dx, -21.8, z + dz), V3(nx + dx, -21.8, nz + dz), V3(nx - dx, -21.8, nz - dz), V3(x - dx, -21.8, z - dz)], [1, 1, 1], V3(0, 1, 0)); x = nx; z = nz; a += ctx.rn(-0.5, 0.5); } }
}

// ---------------------------------------------------------------- 조립
function flameGeo(core) {
  const g = new THREE.ConeGeometry(core ? 0.09 : 0.17, core ? 0.42 : 0.72, 6, 1);
  g.translate(0, core ? 0.21 : 0.36, 0); return g;
}
const FLAME_COL = { warm: [0xff7a2a, 0xffe0a0], curse: [0xa030ff, 0xf0b0ff], cyan: [0x30c8ff, 0xc8fbff] };
export function createRoom(def = {}) {
  const ctx = makeCtx(def);
  ({ crypt: themeCrypt, garden: themeGarden, forge: themeForge })[ctx.theme](ctx);
  const { group, pal, H } = ctx; group.name = 'room_' + ctx.theme + '_' + ctx.seed;
  const vc = toon(0xffffff, { vertexColors: true });
  const floor = new THREE.Mesh(ctx.F.build(), vc); floor.name = 'floor'; floor.receiveShadow = true; group.add(floor);
  const props = new THREE.Mesh(ctx.P.build(), vc); props.name = 'props'; props.castShadow = true; props.receiveShadow = true; group.add(props);
  group.add(hullFor(props.geometry, 0.035));
  const glowMeshes = {};
  for (const [k, g] of Object.entries(ctx.G)) { if (!g.m.tris) continue; const m = new THREE.Mesh(g.m.build(), g.mat); m.name = 'glow_' + k; glowMeshes[k] = m; group.add(m); }
  const decal = new THREE.Mesh(ctx.D.build(), glowV(1, { transparent: true, additive: true, side: THREE.DoubleSide })); decal.name = 'lightpools'; decal.renderOrder = 2; group.add(decal);
  const wisps = new THREE.Mesh(ctx.W.build(), glowV(1, { transparent: true, additive: true })); wisps.name = 'fog'; wisps.renderOrder = 3; group.add(wisps);
  // 불꽃(인스턴스: 종류당 바깥+심지 2콜)
  const flameSets = [];
  for (const kind of Object.keys(FLAME_COL)) {
    const list = ctx.flames.filter(f => f.kind === kind); if (!list.length) continue;
    const outer = new THREE.InstancedMesh(flameGeo(false), glow(FLAME_COL[kind][0], 2.2, { transparent: true, additive: true, opacity: 0.9 }), list.length);
    const core = new THREE.InstancedMesh(flameGeo(true), glow(FLAME_COL[kind][1], 3.0), list.length);
    outer.name = 'flames_' + kind; core.name = 'flamecore_' + kind; outer.frustumCulled = core.frustumCulled = false;
    group.add(outer, core); flameSets.push({ list, outer, core });
  }
  const tmpM = new THREE.Matrix4(), tq = new THREE.Quaternion(), te = new THREE.Euler(), tp = new THREE.Vector3(), ts = new THREE.Vector3();
  const setFlames = t => {
    for (const { list, outer, core } of flameSets) {
      list.forEach((f, i) => {
        const k1 = Math.sin(t * 13 + f.ph) * 0.16 + Math.sin(t * 23.7 + f.ph * 2) * 0.09;
        te.set(Math.sin(t * 5 + f.ph) * 0.12, 0, Math.cos(t * 4.3 + f.ph) * 0.12); tq.setFromEuler(te);
        tp.set(f.x, f.y, f.z); ts.set(f.s * (1 - k1 * 0.4), f.s * (1 + k1), f.s * (1 - k1 * 0.4));
        outer.setMatrixAt(i, tmpM.compose(tp, tq, ts));
        ts.set(f.s * (1 - k1 * 0.3), f.s * (1 + k1 * 0.6), f.s * (1 - k1 * 0.3)); core.setMatrixAt(i, tmpM.compose(tp, tq, ts));
      });
      outer.instanceMatrix.needsUpdate = core.instanceMatrix.needsUpdate = true;
    }
  };
  setFlames(0);
  // 빛(≤6)
  const lights = ctx.lights.slice(0, 6).map(L => { const pl = new THREE.PointLight(L.color, L.intensity, L.dist, 1.5); pl.position.set(L.x, L.y, L.z); pl.userData = { base: L.intensity, flicker: L.flicker, ph: L.ph }; group.add(pl); return pl; });
  // 입자
  const parts = (ctx.particles || []).map(p => { const pt = makeParticles(p.kind, { count: p.count, area: p.area, seed: ctx.seed }); group.add(pt); return pt; });
  // 경계·스폰
  const bounds = { minX: -H + 0.5, maxX: H - 0.5, minZ: -H + 0.5, maxZ: H - 0.5 };
  const blocked = (x, z, r) => ctx.colliders.some(c => c.type === 'circle' ? Math.hypot(x - c.x, z - c.z) < c.r + r : (x > c.min.x - r && x < c.max.x + r && z > c.min.z - r && z < c.max.z + r));
  const entry = ctx.doors[0]; const [ex, ez] = DOOR_POS[entry];
  let playerStart = { x: ex * (H - 2.6), z: ez * (H - 2.6) };
  if (blocked(playerStart.x, playerStart.z, 0.5)) playerStart = { x: 0, z: 0 };
  const spawns = [];
  const sr = mulberry(ctx.seed * 31 + 7);
  for (let i = 0; i < 400 && spawns.length < (def.boss ? 10 : 8); i++) {
    const x = (sr() * 2 - 1) * (H - 2), z = (sr() * 2 - 1) * (H - 2);
    if (blocked(x, z, 0.9)) continue; if (Math.hypot(x - playerStart.x, z - playerStart.z) < 6) continue;
    if (spawns.some(s => Math.hypot(s.x - x, s.z - z) < 2.5)) continue;
    spawns.push({ x: +x.toFixed(2), z: +z.toFixed(2) });
  }
  if (def.boss) spawns.unshift({ x: 0, z: 0, boss: true });
  // 갱신
  const pulseKeys = new Set(ctx.pulses.map(p => p.key));
  const baseCol = {}; for (const k of Object.keys(glowMeshes)) baseCol[k] = glowMeshes[k].material.color.clone();
  const doors = ctx.doorObjs;
  const update = (dt, t) => {
    setFlames(t);
    for (const pl of lights) { const u = pl.userData; pl.intensity = u.base * (1 + u.flicker * (Math.sin(t * 11 + u.ph) * 0.6 + Math.sin(t * 27.3 + u.ph * 3) * 0.4)); }
    for (const k of pulseKeys) if (glowMeshes[k]) glowMeshes[k].material.color.copy(baseCol[k]).multiplyScalar(0.8 + 0.25 * Math.sin(t * 2.2 + k.length));
    if (glowMeshes.lava) glowMeshes.lava.material.color.copy(baseCol.lava).multiplyScalar(0.9 + 0.12 * Math.sin(t * 1.7));
    if (glowMeshes.bio) glowMeshes.bio.material.color.copy(baseCol.bio).multiplyScalar(0.85 + 0.2 * Math.sin(t * 1.3));
    wisps.position.set(Math.sin(t * 0.13) * 0.9, 0, Math.cos(t * 0.1) * 0.7);
    for (const p of parts) p.userData.update(dt, t);
    for (const d of doors) { const s = Math.min(1, dt * 2.2); d.t += (d.target - d.t) * s; if (Math.abs(d.target - d.t) < 0.002) d.t = d.target; d._apply(d.t); }
  };
  const doorsOut = doors.map(d => d);
  return {
    group, lights, colliders: ctx.colliders, floorY: 0, bounds, spawns, playerStart,
    doors: doorsOut, update, theme: ctx.theme, size: H * 2,
    fogColor: pal.fog, fog: { color: pal.fog, near: pal.fogNear, far: pal.fogFar },
    ambient: { ...pal.ambient }, sun: { dir: new THREE.Vector3(...pal.sun.dir).normalize(), color: pal.sun.color, intensity: pal.sun.intensity },
  };
}

// ---------------------------------------------------------------- 하늘 + 입자
export function makeSky(scene, theme = 'crypt') {
  const cols = theme === 'forge' ? [0x1a0a10, 0x3a1418, 0x9a3a1c, 0x1a0806] : theme === 'garden' ? [0x0c1830, 0x22365a, 0x6a7a8a, 0x080e12] : [0x120c26, 0x2c1a44, 0x9a4a3a, 0x0a0812];
  const g = new THREE.SphereGeometry(300, 24, 12); const pos = g.attributes.position; const c = [];
  const cs = cols.map(h => C(h));
  for (let i = 0; i < pos.count; i++) {
    const y = pos.getY(i) / 300; let col;
    if (y > 0.35) col = mix(cs[1], cs[0], (y - 0.35) / 0.65); else if (y > 0) col = mix(cs[2], cs[1], y / 0.35); else col = mix(cs[2], cs[3], Math.min(1, -y / 0.25));
    c.push(...col);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
  const m = glowV(1, { side: THREE.BackSide }); m.fog = false; m.depthWrite = false;
  const sky = new THREE.Mesh(g, m); sky.name = 'sky'; sky.renderOrder = -10; sky.frustumCulled = false;
  if (scene) scene.add(sky);
  return sky;
}
let softTex = null;
function dotTexture() {
  if (softTex) return softTex;
  if (typeof document !== 'undefined' && document.createElement) {
    try {
      const cv = document.createElement('canvas'); cv.width = cv.height = 64; const g = cv.getContext('2d');
      const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.6)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr; g.fillRect(0, 0, 64, 64); softTex = new THREE.CanvasTexture(cv); return softTex;
    } catch (e) { /* 아래 DataTexture로 */ }
  }
  const N = 32, d = new Uint8Array(N * N * 4);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const r = Math.hypot(x - N / 2 + 0.5, y - N / 2 + 0.5) / (N / 2); const a = Math.max(0, 1 - r) ** 1.8; const i = (y * N + x) * 4; d[i] = d[i + 1] = d[i + 2] = 255; d[i + 3] = Math.round(a * 255); }
  softTex = new THREE.DataTexture(d, N, N, THREE.RGBAFormat); softTex.needsUpdate = true; softTex.magFilter = THREE.LinearFilter; softTex.minFilter = THREE.LinearFilter;
  return softTex;
}
const PART = {
  embers: { color: 0xff7a30, size: 0.12, k: 2.2, rise: [0.6, 1.6], drift: 0.4, blink: 6 },
  ash: { color: 0x8a7a70, size: 0.07, k: 0.8, rise: [-0.25, 0.1], drift: 0.5, blink: 0 },
  fireflies: { color: 0x9affd0, size: 0.14, k: 2.0, rise: [-0.1, 0.1], drift: 0.6, blink: 2 },
  dust: { color: 0xc8c0e0, size: 0.05, k: 0.7, rise: [-0.05, 0.08], drift: 0.15, blink: 0 },
};
export function makeParticles(kind = 'embers', opt = {}) {
  const P = PART[kind] || PART.embers; const n = opt.count ?? 100; const [x0, x1, y0, y1, z0, z1] = opt.area || [-10, 10, 0, 4, -10, 10];
  const r = mulberry((opt.seed ?? 1) * 101 + kind.length * 17);
  const pos = new Float32Array(n * 3), col = new Float32Array(n * 3), seed = new Float32Array(n * 3);
  const base = C(P.color);
  for (let i = 0; i < n; i++) {
    pos[i * 3] = x0 + (x1 - x0) * r(); pos[i * 3 + 1] = y0 + (y1 - y0) * r(); pos[i * 3 + 2] = z0 + (z1 - z0) * r();
    seed[i * 3] = r() * TAU; seed[i * 3 + 1] = P.rise[0] + (P.rise[1] - P.rise[0]) * r(); seed[i * 3 + 2] = 0.5 + r();
    col.set(mul(base, P.k * (0.5 + r() * 0.5)), i * 3);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const m = new THREE.PointsMaterial({ size: P.size, map: dotTexture(), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true, toneMapped: false });
  const pts = new THREE.Points(g, m); pts.name = 'particles_' + kind; pts.frustumCulled = false;
  pts.userData.update = (dt, t) => {
    dt = Math.min(dt, 0.1);
    for (let i = 0; i < n; i++) {
      const ph = seed[i * 3], rise = seed[i * 3 + 1], sp = seed[i * 3 + 2];
      let x = pos[i * 3] + Math.sin(t * 0.9 * sp + ph) * P.drift * dt, y = pos[i * 3 + 1] + rise * dt, z = pos[i * 3 + 2] + Math.cos(t * 0.7 * sp + ph) * P.drift * dt;
      if (y > y1) y = y0; if (y < y0) y = y1; if (x < x0) x = x1; if (x > x1) x = x0; if (z < z0) z = z1; if (z > z1) z = z0;
      pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z;
      if (P.blink) { const b = 0.55 + 0.45 * Math.sin(t * P.blink * sp + ph * 3); const k = P.k * b * (kind === 'embers' ? clamp01(1.2 - (y - y0) / (y1 - y0)) : 1); col[i * 3] = base[0] * k; col[i * 3 + 1] = base[1] * k; col[i * 3 + 2] = base[2] * k; }
    }
    g.attributes.position.needsUpdate = true; if (P.blink) g.attributes.color.needsUpdate = true;
  };
  return pts;
}

// 미리 정한 방 목록(게임 진행용)
export const ROOMS = {
  crypt_entry: { theme: 'crypt', seed: 1, doors: ['S', 'N'] },
  crypt_ossuary: { theme: 'crypt', seed: 7, doors: ['W', 'E'] },
  crypt_ritual: { theme: 'crypt', seed: 13, doors: ['S', 'E', 'N'] },
  garden_cloister: { theme: 'garden', seed: 3, doors: ['S', 'N'] },
  garden_pool: { theme: 'garden', seed: 11, doors: ['E', 'W'] },
  garden_tree: { theme: 'garden', seed: 21, doors: ['S', 'W', 'N'] },
  forge_boss: { theme: 'forge', seed: 5, doors: ['S', 'N'], boss: true },
};
export const THEME_LIST = Object.keys(THEMES);
