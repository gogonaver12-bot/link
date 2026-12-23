// 공용 셀셰이딩 재질·외곽선 (모든 팀원 이걸로만 재질 만들기)
import * as THREE from 'three';
let ramp = null;
export function rampTex() {
  if (ramp) return ramp;
  const d = new Uint8Array([97, 97, 97, 255, 184, 184, 184, 255, 255, 255, 255, 255]); // 0.38 0.72 1.0
  ramp = new THREE.DataTexture(d, 3, 1, THREE.RGBAFormat);
  ramp.minFilter = ramp.magFilter = THREE.NearestFilter; ramp.generateMipmaps = false; ramp.needsUpdate = true;
  return ramp;
}
const cache = new Map();
// color: hex. opt: {emissive:hex, glow:number(>1이면 블룸), side, transparent, opacity, vertexColors}
export function toon(color, opt = {}) {
  const key = JSON.stringify([color, opt]);
  if (cache.has(key) && !opt.unique) return cache.get(key);
  const m = new THREE.MeshToonMaterial({ color, gradientMap: rampTex() });
  if (opt.emissive !== undefined) { m.emissive = new THREE.Color(opt.emissive); m.emissiveIntensity = opt.glow ?? 1; }
  if (opt.side !== undefined) m.side = opt.side;
  if (opt.transparent) { m.transparent = true; m.opacity = opt.opacity ?? 1; m.depthWrite = opt.depthWrite ?? false; }
  if (opt.vertexColors) m.vertexColors = true;
  cache.set(key, m); return m;
}
// 발광 전용(빛 안 받음): 색값에 glow 곱해서 >1 → 블룸
export function glow(color, k = 2.5, opt = {}) {
  const c = new THREE.Color(color).multiplyScalar(k);
  const m = new THREE.MeshBasicMaterial({ color: c, toneMapped: false, transparent: !!opt.transparent, opacity: opt.opacity ?? 1, depthWrite: !opt.transparent, blending: opt.additive ? THREE.AdditiveBlending : THREE.NormalBlending, side: opt.side ?? THREE.FrontSide });
  return m;
}
const outlineMat = new THREE.MeshBasicMaterial({ color: 0x0d0a14, side: THREE.BackSide });
// 인버티드 헐 외곽선: mesh 자식으로 붙음. 두께 미터(캐릭터 0.018~0.03, 보스 0.05)
export function outline(mesh, thick = 0.022) {
  const g = mesh.geometry.clone();
  g.computeVertexNormals();
  const p = g.attributes.position, n = g.attributes.normal;
  for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) + n.getX(i) * thick, p.getY(i) + n.getY(i) * thick, p.getZ(i) + n.getZ(i) * thick);
  const o = mesh.isSkinnedMesh ? new THREE.SkinnedMesh(g, outlineMat) : new THREE.Mesh(g, outlineMat);
  if (mesh.isSkinnedMesh) o.bind(mesh.skeleton, mesh.bindMatrix);
  o.name = 'outline'; o.castShadow = false; o.raycast = () => {};
  mesh.add(o); return o;
}
export const PAL = {
  armor: 0x9fb3c8, armorDark: 0x5d6f86, cape: 0xb3263a, capeDark: 0x6e1424, rune: 0x5ff0ff, skin: 0xf2d3bf, hair: 0x2a2433, leather: 0x4a3328, gold: 0xd6a648,
  bone: 0xe8dcc0, rust: 0x6b5a4a, curse: 0xc040ff, goblin: 0x6f8a3a,
  stone: 0x6a7268, stoneDark: 0x4d5550, moss: 0x4f6b3a, torch: 0xffb35c, ember: 0xff6a2a,
};
