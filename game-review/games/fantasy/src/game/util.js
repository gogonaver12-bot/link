// 잿빛 맹세 — 공용 수학·난수 (렌더러 불필요)
export const TAU = Math.PI * 2;
export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = t => t * t * (3 - 2 * t);
export function rng(seed) {
  let a = (seed >>> 0) || 1;
  const next = () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  return { next, range: (x, y) => x + (y - x) * next(), int: n => Math.floor(next() * n), pick: arr => arr[Math.floor(next() * arr.length)], chance: p => next() < p };
}
// 방향: yaw 0 = +Z 정면 (리그 정면), x = sin(yaw), z = cos(yaw)
export const yawOf = (x, z) => Math.atan2(x, z);
export const fwdX = y => Math.sin(y), fwdZ = y => Math.cos(y);
export function angDiff(a, b) { let d = (b - a) % TAU; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU; return d; }
export function turnTo(cur, target, maxStep) { const d = angDiff(cur, target); return cur + clamp(d, -maxStep, maxStep); }
export const dist = (ax, az, bx, bz) => Math.hypot(bx - ax, bz - az);
// 모양 판정 (pr = 피격자 반지름)
export function inCircle(px, pz, pr, cx, cz, r) { return Math.hypot(px - cx, pz - cz) <= r + pr; }
export function inArc(px, pz, pr, ox, oz, yaw, range, angleDeg) {
  const dx = px - ox, dz = pz - oz, d = Math.hypot(dx, dz);
  if (d > range + pr) return false;
  if (d < pr + 0.3) return true;
  const half = angleDeg * Math.PI / 360 + Math.asin(Math.min(1, pr / Math.max(d, 1e-3)));
  return Math.abs(angDiff(yaw, Math.atan2(dx, dz))) <= half;
}
export function segDist(px, pz, ax, az, bx, bz) {
  const vx = bx - ax, vz = bz - az, L2 = vx * vx + vz * vz;
  const t = L2 > 1e-9 ? clamp(((px - ax) * vx + (pz - az) * vz) / L2, 0, 1) : 0;
  return Math.hypot(px - (ax + vx * t), pz - (az + vz * t));
}
export function inLine(px, pz, pr, ox, oz, yaw, len, width) {
  return segDist(px, pz, ox, oz, ox + Math.sin(yaw) * len, oz + Math.cos(yaw) * len) <= width / 2 + pr;
}
