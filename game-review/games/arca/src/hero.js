// ARCA — procedural cel-shaded courier-hero.
// Built entirely from code: joints are Groups, parts are rigid low-poly meshes
// with inverted-hull outlines. Origin at the feet, facing +Z, 1.75 m tall.
// Character left = +X, character right = -X (gauntlet arm).
import * as THREE from 'three';

// ---------------------------------------------------------------- palette
const PAL = {
  teal: 0x1d5c63, tealDeep: 0x16484e, white: 0xf1f3f4, whiteShade: 0xdde3e6,
  coral: 0xff6b4a, gold: 0xffb347, skin: 0xf7d9c4, hair: 0x222e55, hairHi: 0x34477e,
  pants: 0x16181e, inner: 0x262b36, glove: 0x22252d, metal: 0x4b5563, metalDark: 0x2c323c,
  shell: 0xe8ecef, outline: 0x0b0f1a, sole: 0xf4f4f2, iris: 0x2b4677, irisHi: 0x5f8fc9,
  pupil: 0x0d1322, sclera: 0xf8f5ef, lash: 0x10131c, mouth: 0x6b2f2f, buckle: 0xc9963f,
};

const D = Math.PI / 180;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const fin = (v, d = 0) => (Number.isFinite(v) ? v : d);

// ---------------------------------------------------------------- joint ids
const J = {
  tilt: 0, hips: 1, spine: 2, chest: 3, neck: 4, head: 5, clavL: 6, clavR: 7,
  uArmL: 8, uArmR: 9, lArmL: 10, lArmR: 11, handL: 12, handR: 13, fingL: 14, fingR: 15,
  uLegL: 16, uLegR: 17, lLegL: 18, lLegR: 19, footL: 20, footR: 21,
};
const NJ = 22;

// rig dimensions (metres)
const HIP_Y = 0.95, HIPJ_Y = -0.04, HIPJ_X = 0.085;
const L_THIGH = 0.415, L_SHIN = 0.415, ANKLE_Y = 0.08;
const TILT_Y = 1.0;
const U_ARM = 0.27, L_ARM = 0.24;
const HC = new THREE.Vector3(0, 0.115, 0.01); // head sphere centre in head-joint space

// ---------------------------------------------------------------- geometry helpers
function limbGeo(r1, r2, len, radial = 8, cap = 3) {
  const pts = [];
  for (let i = 0; i <= cap; i++) {
    const a = -Math.PI / 2 + (i / cap) * (Math.PI / 2);
    pts.push(new THREE.Vector2(Math.cos(a) * r2, -len + Math.sin(a) * r2));
  }
  for (let i = 0; i <= cap; i++) {
    const a = (i / cap) * (Math.PI / 2);
    pts.push(new THREE.Vector2(Math.cos(a) * r1, Math.sin(a) * r1));
  }
  pts[0].x = 0; pts[pts.length - 1].x = 0;
  return new THREE.LatheGeometry(pts, radial);
}
function latheGeo(prof, radial = 12, phiStart = 0, phiLen = Math.PI * 2) {
  return new THREE.LatheGeometry(prof.map(([r, y]) => new THREE.Vector2(r, y)), radial, phiStart, phiLen);
}
function ellipsoid(rx, ry, rz, w = 10, h = 7) {
  const g = new THREE.SphereGeometry(1, w, h);
  g.scale(rx, ry, rz);
  return g;
}
function ringGeo(r, h, radial = 12) { return new THREE.CylinderGeometry(r, r, h, radial, 1, true); }
function torusGeo(R, r, radial = 4, tubular = 14) {
  const g = new THREE.TorusGeometry(R, r, radial, tubular);
  g.rotateX(Math.PI / 2); // lie flat (ring around Y)
  return g;
}
// tapered, optionally bent spike (hair strand) along +Y; frame Z = "outward"
function spikeGeo(len, w, th, bendZ = 0, bendX = 0, segs = 3, sides = 4) {
  const pos = [], idx = [];
  for (let i = 0; i < segs; i++) {
    const s = i / segs, tp = Math.pow(1 - s, 0.8);
    const cx = bendX * s * s, cy = len * s, cz = bendZ * s * s;
    for (let k = 0; k < sides; k++) {
      const a = (k / sides) * Math.PI * 2 + Math.PI / sides;
      pos.push(cx + Math.cos(a) * w * 0.5 * tp, cy, cz + Math.sin(a) * th * 0.5 * tp);
    }
  }
  const tip = pos.length / 3; pos.push(bendX, len, bendZ);
  const base = pos.length / 3; pos.push(0, 0, 0);
  for (let i = 0; i < segs - 1; i++) for (let k = 0; k < sides; k++) {
    const a = i * sides + k, b = i * sides + (k + 1) % sides, c = a + sides, d = b + sides;
    idx.push(a, c, b, b, c, d);
  }
  const lr = (segs - 1) * sides;
  for (let k = 0; k < sides; k++) {
    idx.push(lr + k, tip, lr + (k + 1) % sides);
    idx.push(base, k, (k + 1) % sides);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}
// footprint-shaped slab (sneaker sole) in XZ, from y=0 down to -depth
function soleGeo(scale = 1, depth = 0.03, bevel = true) {
  const s = new THREE.Shape();
  const hw = 0.047 * scale, fw = 0.054 * scale, heelZ = -0.07, toeZ = 0.2;
  s.moveTo(0, heelZ - 0.035 * scale);
  s.bezierCurveTo(hw * 1.1, heelZ - 0.035 * scale, hw, heelZ + 0.05, hw * 0.95, heelZ + 0.09);
  s.bezierCurveTo(hw * 1.05, 0.06, fw * 1.05, 0.11, fw, 0.15);
  s.bezierCurveTo(fw * 0.9, toeZ + 0.03 * scale, -fw * 0.75, toeZ + 0.035 * scale, -fw * 0.95, 0.15);
  s.bezierCurveTo(-fw, 0.1, -hw * 0.85, 0.06, -hw * 0.9, heelZ + 0.09);
  s.bezierCurveTo(-hw, heelZ + 0.05, -hw * 1.1, heelZ - 0.035 * scale, 0, heelZ - 0.035 * scale);
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: bevel, bevelThickness: 0.006, bevelSize: 0.006, bevelSegments: 1, curveSegments: 3 });
  g.rotateX(Math.PI / 2); // shape y -> +z, extrusion -> -y
  return g;
}
function shapeGeo(points, curveSegs = 6) {
  const sh = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));
  return new THREE.ShapeGeometry(sh, curveSegs);
}
function ellipsePts(cx, cy, rx, ry, n = 14, rot = 0) {
  const p = [];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2, x = Math.cos(a) * rx, y = Math.sin(a) * ry;
    p.push([cx + x * Math.cos(rot) - y * Math.sin(rot), cy + x * Math.sin(rot) + y * Math.cos(rot)]);
  }
  return p;
}

// inverted-hull outline geometry: offset along position-merged (smooth) normals
function outlineGeo(src, thick) {
  const g = new THREE.BufferGeometry();
  const pos = src.attributes.position;
  const out = new Float32Array(pos.count * 3);
  const key = new Map(), gid = new Int32Array(pos.count), acc = [];
  for (let i = 0; i < pos.count; i++) {
    const k = `${Math.round(pos.getX(i) * 2e4)},${Math.round(pos.getY(i) * 2e4)},${Math.round(pos.getZ(i) * 2e4)}`;
    let id = key.get(k);
    if (id === undefined) { id = acc.length / 3; key.set(k, id); acc.push(0, 0, 0); }
    gid[i] = id;
  }
  const idx = src.index ? src.index.array : null;
  const nt = idx ? idx.length / 3 : pos.count / 3;
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let t = 0; t < nt; t++) {
    const i0 = idx ? idx[t * 3] : t * 3, i1 = idx ? idx[t * 3 + 1] : t * 3 + 1, i2 = idx ? idx[t * 3 + 2] : t * 3 + 2;
    a.fromBufferAttribute(pos, i0); b.fromBufferAttribute(pos, i1); c.fromBufferAttribute(pos, i2);
    b.sub(a); c.sub(a); b.cross(c);
    for (const i of [i0, i1, i2]) { const o = gid[i] * 3; acc[o] += b.x; acc[o + 1] += b.y; acc[o + 2] += b.z; }
  }
  for (let i = 0; i < pos.count; i++) {
    const o = gid[i] * 3; const l = Math.hypot(acc[o], acc[o + 1], acc[o + 2]) || 1;
    out[i * 3] = pos.getX(i) + (acc[o] / l) * thick;
    out[i * 3 + 1] = pos.getY(i) + (acc[o + 1] / l) * thick;
    out[i * 3 + 2] = pos.getZ(i) + (acc[o + 2] / l) * thick;
  }
  g.setAttribute('position', new THREE.BufferAttribute(out, 3));
  if (src.index) g.setIndex(src.index.clone());
  return g;
}

function mulberry(seed) {
  return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

// ---------------------------------------------------------------- pose container
class Pose {
  constructor() {
    this.q = Array.from({ length: NJ }, () => new THREE.Quaternion());
    this.pos = new THREE.Vector3();   // hips offset from rest
    this.scale = new THREE.Vector3(1, 1, 1); // squash & stretch (pivot at feet)
    this.orb = 0; this.glow = 1; this.windUp = 0;
  }
  reset() {
    for (const q of this.q) q.identity();
    this.pos.set(0, 0, 0); this.scale.set(1, 1, 1); this.orb = 0; this.glow = 1; this.windUp = 0;
    return this;
  }
  copy(p) {
    for (let i = 0; i < NJ; i++) this.q[i].copy(p.q[i]);
    this.pos.copy(p.pos); this.scale.copy(p.scale); this.orb = p.orb; this.glow = p.glow; this.windUp = p.windUp;
    return this;
  }
  blend(a, b, w) {
    for (let i = 0; i < NJ; i++) this.q[i].slerpQuaternions(a.q[i], b.q[i], w);
    this.pos.lerpVectors(a.pos, b.pos, w); this.scale.lerpVectors(a.scale, b.scale, w);
    this.orb = lerp(a.orb, b.orb, w); this.glow = lerp(a.glow, b.glow, w); this.windUp = lerp(a.windUp, b.windUp, w);
    return this;
  }
}
const _eu = new THREE.Euler();
const _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _v4 = new THREE.Vector3();
const _m4 = new THREE.Matrix4();
const AX_X = new THREE.Vector3(1, 0, 0), AX_Y = new THREE.Vector3(0, 1, 0), AX_Z = new THREE.Vector3(0, 0, 1);
const DOWN = new THREE.Vector3(0, -1, 0);

function E(P, j, x = 0, y = 0, z = 0) { _eu.set(fin(x), fin(y), fin(z), 'XYZ'); P.q[j].setFromEuler(_eu); }

// 2-bone sagittal IK: foot target (y,z) relative to hip joint, in the
// un-pitched body frame. pitch = total ancestor pitch (tilt.x + hips.x).
function legIK(P, side, fy, fz, opts = {}) {
  const pitch = opts.pitch || 0, hipsPitch = opts.hipsPitch || 0;
  // express target in hips space (undo hips pitch)
  const c = Math.cos(-hipsPitch), s = Math.sin(-hipsPitch);
  const y = fy * c - fz * s, z = fy * s + fz * c;
  let d = Math.hypot(y, z);
  d = clamp(d, 0.12, L_THIGH + L_SHIN - 1e-4);
  const phi = Math.atan2(z, -y); // forward angle of hip->foot line
  const cosK = clamp((L_THIGH * L_THIGH + L_SHIN * L_SHIN - d * d) / (2 * L_THIGH * L_SHIN), -1, 1);
  const knee = Math.PI - Math.acos(cosK);
  const cosA = clamp((L_THIGH * L_THIGH + d * d - L_SHIN * L_SHIN) / (2 * L_THIGH * d), -1, 1);
  const alpha = Math.acos(cosA);
  const thigh = -(phi + alpha);
  const spread = (opts.spread || 0) * (side ? -1 : 1);
  const footPitch = opts.footPitch || 0;
  const ju = side ? J.uLegR : J.uLegL, jl = side ? J.lLegR : J.lLegL, jf = side ? J.footR : J.footL;
  E(P, ju, thigh, opts.twist || 0, spread);
  E(P, jl, knee, 0, 0);
  E(P, jf, -(pitch + hipsPitch + thigh + knee) + footPitch, 0, -spread * 0.9);
}

// ---------------------------------------------------------------- the hero
export function createHero(opts = {}) {
  const useOutline = opts.outline !== false;
  const shadows = opts.castShadow !== false;
  const OUT = opts.outlineWidth ?? 0.014;

  // ---- materials
  const grad = new THREE.DataTexture(new Uint8Array([105, 185, 255]), 3, 1, THREE.RedFormat);
  grad.minFilter = THREE.NearestFilter; grad.magFilter = THREE.NearestFilter; grad.generateMipmaps = false; grad.needsUpdate = true;
  const matRecs = [];
  const toon = (color, extra = {}) => {
    const m = new THREE.MeshToonMaterial({ color, gradientMap: grad, ...extra });
    matRecs.push({ m, emissive: m.emissive.clone(), intensity: m.emissiveIntensity, glow: !!extra.__glow });
    return m;
  };
  const glowToon = (color, intensity) => {
    const m = new THREE.MeshToonMaterial({ color: new THREE.Color(color).multiplyScalar(0.9), gradientMap: grad, emissive: color, emissiveIntensity: intensity });
    matRecs.push({ m, emissive: m.emissive.clone(), intensity, glow: true });
    return m;
  };
  const M = {
    teal: toon(PAL.teal), tealDeep: toon(PAL.tealDeep), white: toon(PAL.white), coral: toon(PAL.coral),
    skin: toon(PAL.skin, { emissive: 0x4a2c1e }), hair: toon(PAL.hair), hairHi: toon(PAL.hairHi), pants: toon(PAL.pants),
    inner: toon(PAL.inner), glove: toon(PAL.glove), metal: toon(PAL.metal), metalDark: toon(PAL.metalDark),
    shell: toon(PAL.shell), sole: toon(PAL.sole), buckle: toon(PAL.buckle),
    piping: glowToon(PAL.gold, 1.6), core: glowToon(PAL.gold, 2.6), coralGlow: glowToon(PAL.coral, 0.9),
    scarf: toon(PAL.coral, { side: THREE.DoubleSide }),
  };
  const outlineMat = new THREE.MeshBasicMaterial({ color: PAL.outline, side: THREE.BackSide });
  const flat = (color) => new THREE.MeshBasicMaterial({ color, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const orbMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(PAL.gold).multiplyScalar(2.5) });

  let triCount = 0;
  const countTris = (g) => (g.index ? g.index.count : g.attributes.position.count) / 3;
  function part(parent, geo, mat, o = {}) {
    if (o.scale) geo.scale(o.scale[0], o.scale[1], o.scale[2]);
    const m = new THREE.Mesh(geo, mat);
    if (o.pos) m.position.set(o.pos[0], o.pos[1], o.pos[2]);
    if (o.rot) m.rotation.set(o.rot[0], o.rot[1], o.rot[2]);
    if (o.quat) m.quaternion.copy(o.quat);
    m.castShadow = shadows && o.shadow !== false;
    parent.add(m);
    triCount += countTris(geo);
    const ow = o.outline === undefined ? OUT : o.outline;
    if (useOutline && ow > 0) {
      const og = outlineGeo(geo, ow);
      const om = new THREE.Mesh(og, outlineMat);
      om.castShadow = false; om.userData.outline = true;
      m.add(om);
      triCount += countTris(og);
    }
    return m;
  }

  // ---- skeleton
  const root = new THREE.Group(); root.name = 'hero';
  const squash = new THREE.Group(); root.add(squash);
  const tilt = new THREE.Group(); tilt.position.y = TILT_Y; squash.add(tilt);
  const body = new THREE.Group(); body.position.y = -TILT_Y; tilt.add(body);
  const G = (name, parent, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.name = name; g.position.set(x, y, z); parent.add(g); return g; };
  const joints = [];
  joints[J.tilt] = tilt;
  const hips = joints[J.hips] = G('hips', body, 0, HIP_Y, 0);
  const spine = joints[J.spine] = G('spine', hips, 0, 0.08, 0);
  const chest = joints[J.chest] = G('chest', spine, 0, 0.14, 0);
  const neck = joints[J.neck] = G('neck', chest, 0, 0.23, -0.005);
  const head = joints[J.head] = G('head', neck, 0, 0.07, 0.005);
  for (const [sd, sg] of [['L', 1], ['R', -1]]) {
    const clav = joints[J['clav' + sd]] = G('clav' + sd, chest, sg * 0.06, 0.19, -0.01);
    const ua = joints[J['uArm' + sd]] = G('uArm' + sd, clav, sg * 0.115, -0.01, 0);
    const la = joints[J['lArm' + sd]] = G('lArm' + sd, ua, 0, -U_ARM, 0);
    const hd = joints[J['hand' + sd]] = G('hand' + sd, la, 0, -L_ARM, 0);
    joints[J['fing' + sd]] = G('fing' + sd, hd, 0, -0.075, 0);
    const ul = joints[J['uLeg' + sd]] = G('uLeg' + sd, hips, sg * HIPJ_X, HIPJ_Y, 0);
    const ll = joints[J['lLeg' + sd]] = G('lLeg' + sd, ul, 0, -L_THIGH, 0);
    joints[J['foot' + sd]] = G('foot' + sd, ll, 0, -L_SHIN, 0);
  }
  const hipsRest = hips.position.clone();

  // ---- pelvis / legs (black fitted pants, chunky sneakers)
  part(hips, ellipsoid(0.145, 0.1, 0.112, 10, 7), M.pants, { pos: [0, -0.025, 0] });
  part(hips, ringGeo(0.133, 0.034, 14), M.metalDark, { pos: [0, 0.028, 0], scale: [1, 1, 0.8], outline: 0.008 });
  part(hips, new THREE.BoxGeometry(0.04, 0.03, 0.012), M.buckle, { pos: [0, 0.028, 0.108], outline: 0.006 });
  // courier waist pouch (left hip)
  const pouch = part(hips, ellipsoid(0.03, 0.045, 0.05, 8, 6), M.teal, { pos: [0.14, -0.01, -0.035], rot: [0, 0, 0.12] });
  part(pouch, ellipsoid(0.031, 0.02, 0.051, 8, 5), M.white, { pos: [0.002, 0.03, 0], outline: 0.006 });
  part(pouch, torusGeo(0.032, 0.0035, 3, 12), M.piping, { pos: [0.002, 0.018, 0], scale: [1, 1, 1.55], outline: 0, shadow: false });

  for (const [sd, sg] of [['L', 1], ['R', -1]]) {
    const ul = joints[J['uLeg' + sd]], ll = joints[J['lLeg' + sd]], ft = joints[J['foot' + sd]];
    part(ul, limbGeo(0.082, 0.058, L_THIGH, 9, 3), M.pants, { scale: [1, 1, 0.95] });
    if (sg < 0) part(ul, ringGeo(0.079, 0.026, 10), M.coral, { pos: [0, -0.13, 0], rot: [0, 0, -0.05], outline: 0.007 }); // thigh strap
    part(ll, limbGeo(0.058, 0.042, L_SHIN - 0.02, 8, 3), M.pants, { scale: [1, 1, 1] });
    // sneaker
    part(ft, soleGeo(1, 0.024), M.sole, { pos: [0, -0.044, 0], outline: 0.01 });
    part(ft, soleGeo(1.0, 0.009, false), M.coral, { pos: [0, -0.036, 0], outline: 0 });
    part(ft, ellipsoid(0.05, 0.046, 0.118, 10, 7), M.white, { pos: [0, -0.035, 0.06] });
    part(ft, ellipsoid(0.052, 0.042, 0.055, 8, 6), M.coral, { pos: [0, -0.03, -0.045] });           // heel counter
    part(ft, ringGeo(0.05, 0.04, 10), M.coral, { pos: [0, 0.0, -0.005], outline: 0.008 });             // collar
    part(ft, new THREE.BoxGeometry(0.104, 0.02, 0.035), M.coral, { pos: [0, -0.006, 0.075], rot: [-0.45, 0, 0], outline: 0.007 }); // strap
    part(ft, new THREE.BoxGeometry(0.03, 0.012, 0.06), M.white, { pos: [0, 0.008, 0.035], rot: [-0.55, 0, 0], outline: 0.005 }); // tongue
    part(ft, torusGeo(0.051, 0.003, 3, 10), M.piping, { pos: [0, 0.019, -0.005], outline: 0, shadow: false });
  }

  // ---- torso (inner shirt + cropped teal jacket with white panels and glowing piping)
  part(spine, ellipsoid(0.115, 0.125, 0.085, 12, 8), M.inner, { pos: [0, 0.07, 0] });
  const JZ = 0.7; // jacket depth scale
  const jacketProf = [[0.135, -0.075], [0.15, -0.02], [0.16, 0.05], [0.165, 0.11], [0.15, 0.17], [0.11, 0.215], [0.07, 0.232]];
  part(chest, latheGeo(jacketProf, 12), M.teal, { scale: [1, 1, JZ] });
  const yokeProf = [[0.1695, 0.1], [0.1545, 0.17], [0.1145, 0.216], [0.0745, 0.2335]];
  part(chest, latheGeo(yokeProf, 12), M.white, { scale: [1, 1, JZ], outline: 0 });
  part(chest, torusGeo(0.1685, 0.005, 3, 18), M.piping, { pos: [0, 0.1, 0], scale: [1, 1, JZ], outline: 0, shadow: false });
  part(chest, torusGeo(0.137, 0.006, 3, 18), M.piping, { pos: [0, -0.073, 0], scale: [1, 1, JZ], outline: 0, shadow: false });
  // side panels (white) under the arms
  const sideProf = [[0.1395, -0.074], [0.1545, -0.02], [0.1645, 0.05], [0.1695, 0.102]];
  for (const sg of [1, -1]) {
    const phi0 = sg > 0 ? Math.PI / 2 - 0.42 : Math.PI * 1.5 - 0.42;
    part(chest, latheGeo(sideProf, 3, phi0, 0.84), M.white, { scale: [1, 1, JZ], outline: 0 });
    // piping on the front edge of the side panel
    const phiE = sg > 0 ? phi0 : phi0 + 0.84;
    const pts = sideProf.map(([r, y]) => new THREE.Vector3(Math.sin(phiE) * (r + 0.003), y, Math.cos(phiE) * (r + 0.003) * JZ));
    const tube = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 6, 0.0045, 3, false);
    part(chest, tube, M.piping, { outline: 0, shadow: false });
  }
  // zip line (front centre) and back emblem chevron
  {
    const pts = jacketProf.slice(0, 5).map(([r, y]) => new THREE.Vector3(0, y, r * JZ + 0.003));
    part(chest, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 8, 0.0045, 3, false), M.piping, { outline: 0, shadow: false });
    const chev = new THREE.Shape([new THREE.Vector2(0, 0.045), new THREE.Vector2(0.042, -0.02), new THREE.Vector2(0.026, -0.03), new THREE.Vector2(0, 0.012), new THREE.Vector2(-0.026, -0.03), new THREE.Vector2(-0.042, -0.02)].map((v) => v));
    const cg = new THREE.ExtrudeGeometry(chev, { depth: 0.006, bevelEnabled: false });
    part(chest, cg, M.piping, { pos: [0, 0.04, -0.117], rot: [0.12, Math.PI, 0], outline: 0.004, shadow: false });
  }
  // scarf loop around neck + knot at the back
  part(chest, new THREE.TorusGeometry(0.074, 0.03, 5, 12), M.scarf, { pos: [0, 0.236, -0.004], rot: [Math.PI / 2 + 0.18, 0, 0], scale: [1, 0.86, 1] });
  part(chest, ellipsoid(0.04, 0.034, 0.03, 8, 6), M.scarf, { pos: [0, 0.226, -0.092] });

  // ---- neck & head
  part(neck, new THREE.CylinderGeometry(0.041, 0.046, 0.12, 8, 1, true), M.skin, { pos: [0, 0.04, 0], outline: 0.006 });
  const headGeo = new THREE.SphereGeometry(0.108, 16, 12);
  {
    const p = headGeo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      if (y < 0) {
        const t = clamp(-y / 0.108, 0, 1);
        x *= 1 - 0.36 * Math.pow(t, 1.5);
        y *= 1 + 0.3 * t;
        if (z > 0) z = z * (1 - 0.1 * t) + 0.012 * t * t;
        else z *= 1 - 0.18 * t;
      } else if (z < 0) z *= 1.05;
      x *= 0.96;
      p.setXYZ(i, x, y, z);
    }
    headGeo.computeVertexNormals();
  }
  const headMesh = part(head, headGeo, M.skin, { pos: [HC.x, HC.y, HC.z] });
  for (const sg of [1, -1]) part(headMesh, ellipsoid(0.014, 0.024, 0.011, 6, 5), M.skin, { pos: [sg * 0.1, -0.012, -0.004], rot: [0, sg * 0.3, 0], outline: 0.005 });

  // face decals, conformed onto the head surface by ray casting (head-centred space)
  {
    const probe = new THREE.Mesh(headGeo, new THREE.MeshBasicMaterial());
    probe.updateMatrixWorld(true);
    const rc = new THREE.Raycaster();
    const surf = (x, y) => {
      rc.set(new THREE.Vector3(x, y, 0.5), new THREE.Vector3(0, 0, -1));
      const h = rc.intersectObject(probe, false)[0];
      if (!h) return null;
      return { p: h.point.clone(), n: h.face.normal.clone().normalize() };
    };
    const decal = (geo, mat, x, y, off) => {
      const s = surf(x, y); if (!s) return null;
      const n = s.n.clone().lerp(AX_Z, 0.35).normalize();
      const holder = new THREE.Object3D();
      holder.position.copy(s.p);
      holder.lookAt(s.p.clone().add(n));
      holder.updateMatrix();
      const inv = holder.matrix.clone().invert();
      const gp = geo.attributes.position, v = new THREE.Vector3();
      for (let i = 0; i < gp.count; i++) {
        v.fromBufferAttribute(gp, i).applyMatrix4(holder.matrix);
        rc.set(v.clone().addScaledVector(n, 0.04), n.clone().negate());
        const h = rc.intersectObject(probe, false)[0];
        if (h) v.copy(h.point).addScaledVector(n, off);
        v.applyMatrix4(inv);
        gp.setXYZ(i, v.x, v.y, v.z);
      }
      gp.needsUpdate = true;
      const m = new THREE.Mesh(geo, mat);
      m.position.copy(holder.position); m.quaternion.copy(holder.quaternion);
      headMesh.add(m);
      triCount += countTris(geo);
      return m;
    };
    const mSclera = flat(PAL.sclera), mIris = flat(PAL.iris), mIrisHi = flat(PAL.irisHi), mPupil = flat(PAL.pupil);
    const mLash = flat(PAL.lash), mHi = flat(0xffffff), mMouth = flat(PAL.mouth), mBrow = flat(PAL.hair), mNose = flat(0xd9a991);
    for (const sg of [1, -1]) { // sg = +1 character left eye (outer corner +x)
      const ex = sg * 0.04, ey = -0.014;
      const sx = (x) => x * sg;
      decal(shapeGeo([[sx(-0.016), -0.004], [sx(-0.012), 0.008], [sx(0), 0.0125], [sx(0.014), 0.009], [sx(0.019), 0.002], [sx(0.012), -0.01], [sx(0), -0.0125], [sx(-0.011), -0.01]]), mSclera, ex, ey, 0.0018);
      decal(shapeGeo(ellipsePts(0, -0.0015, 0.0102, 0.0135, 14)), mIris, ex + sg * 0.001, ey, 0.0028);
      decal(shapeGeo(ellipsePts(0, -0.0075, 0.0078, 0.005, 10)), mIrisHi, ex + sg * 0.001, ey, 0.0034);
      decal(shapeGeo(ellipsePts(0, 0.0, 0.0045, 0.0068, 10)), mPupil, ex + sg * 0.001, ey, 0.0038);
      decal(shapeGeo(ellipsePts(sx(0.0035), 0.0045, 0.0034, 0.0042, 10)), mHi, ex, ey, 0.0046);
      decal(shapeGeo(ellipsePts(sx(-0.0035), -0.0065, 0.0016, 0.0016, 8)), mHi, ex, ey, 0.0046);
      // upper lash: thick crescent with a sharp outer flick
      decal(shapeGeo([[sx(-0.0185), 0.0005], [sx(-0.013), 0.0095], [sx(-0.002), 0.0148], [sx(0.011), 0.0128], [sx(0.02), 0.0065], [sx(0.026), 0.0035], [sx(0.02), 0.0025], [sx(0.0105), 0.0082], [sx(-0.002), 0.0098], [sx(-0.012), 0.0058], [sx(-0.017), -0.002]]), mLash, ex, ey, 0.0044);
      decal(shapeGeo([[sx(0.006), -0.0128], [sx(0.014), -0.0095], [sx(0.0125), -0.0085], [sx(0.005), -0.0112]]), mLash, ex, ey, 0.0042);
      // eyebrow: thick inner end, slanted (determined)
      decal(shapeGeo([[sx(-0.012), 0.024], [sx(0.004), 0.0315], [sx(0.02), 0.0315], [sx(0.004), 0.0275], [sx(-0.011), 0.0205]]), mBrow, ex, ey, 0.0022);
    }
    decal(shapeGeo([[-0.0095, 0.0006], [-0.003, -0.0008], [0.004, -0.0006], [0.0095, 0.0012], [0.0098, 0.0001], [0.004, -0.0022], [-0.003, -0.0022], [-0.0098, -0.0006]]), mMouth, 0, -0.088, 0.0016);
    decal(shapeGeo([[0.0, 0.0], [0.0035, -0.006], [-0.0005, -0.0055]]), mNose, 0.002, -0.046, 0.0016);
  }

  // ---- hair: cap cut from an enlarged copy of the head + hand-placed spikes
  {
    const cap = headGeo.clone(); cap.scale(1.065, 1.07, 1.075);
    const p = cap.attributes.position, idx = cap.index.array, keep = [];
    for (let t = 0; t < idx.length; t += 3) {
      const cy = (p.getY(idx[t]) + p.getY(idx[t + 1]) + p.getY(idx[t + 2])) / 3;
      const cz = (p.getZ(idx[t]) + p.getZ(idx[t + 1]) + p.getZ(idx[t + 2])) / 3;
      const cx = (p.getX(idx[t]) + p.getX(idx[t + 1]) + p.getX(idx[t + 2])) / 3;
      let k = false;
      if (cy > 0.05) k = true;
      else if (cz < -0.015) k = cy > -0.09;
      else if (Math.abs(cx) > 0.08) k = cz < 0.035 ? cy > -0.045 : cy > 0.025;
      if (k) keep.push(idx[t], idx[t + 1], idx[t + 2]);
    }
    cap.setIndex(keep);
    part(headMesh, cap, M.hair, { outline: 0.012 });
  }
  const strands = []; // bouncy strands with springs
  const addSpike = (phiDeg, thDeg, len, w, th, dirv, bendZ = 0, o = {}) => {
    const ph = phiDeg * D, tt = thDeg * D;
    const d = new THREE.Vector3(Math.cos(tt) * Math.sin(ph), Math.sin(tt), Math.cos(tt) * Math.cos(ph));
    const base = d.clone().multiplyScalar(o.baseR ?? 0.1);
    const dir = o.absDir ? new THREE.Vector3(...dirv).normalize() : d.clone().add(new THREE.Vector3(...dirv)).normalize();
    const zA = d.clone().addScaledVector(dir, -d.dot(dir));
    if (zA.lengthSq() < 1e-6) zA.set(0, 0, 1);
    zA.normalize();
    const xA = new THREE.Vector3().crossVectors(dir, zA);
    const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(xA, dir, zA));
    const pivot = new THREE.Group(); pivot.position.copy(base); pivot.quaternion.copy(q);
    headMesh.add(pivot);
    part(pivot, spikeGeo(len, w, th, bendZ, o.bendX || 0, o.segs || 3, 4), o.mat || M.hair, { outline: o.outline ?? 0.01 });
    if (o.bouncy) strands.push({ pivot, rest: q.clone(), tip: dir.clone(), r: new THREE.Vector3(), w: new THREE.Vector3(), k: o.k ?? 260, c: o.c ?? 9, gain: o.gain ?? 0.0035, wind: o.wind ?? 0.012 });
    return pivot;
  };
  // crown
  addSpike(0, 84, 0.085, 0.046, 0.024, [0, 0, -0.9], 0.012);
  addSpike(40, 70, 0.09, 0.044, 0.022, [0.2, 0, -0.8], 0.01, { mat: M.hairHi });
  addSpike(-40, 70, 0.09, 0.044, 0.022, [-0.2, 0, -0.8], 0.01);
  addSpike(88, 60, 0.085, 0.04, 0.02, [0.35, 0, -0.7], 0.008);
  addSpike(-88, 60, 0.085, 0.04, 0.02, [-0.35, 0, -0.7], 0.008, { mat: M.hairHi });
  addSpike(140, 64, 0.1, 0.044, 0.022, [0.1, 0, -0.6], 0.01);
  addSpike(-140, 64, 0.1, 0.044, 0.022, [-0.1, 0, -0.6], 0.01);
  addSpike(180, 68, 0.1, 0.046, 0.022, [0, 0, -0.5], 0.012);
  addSpike(18, 52, 0.08, 0.042, 0.02, [0.1, 0.35, -0.95], 0.014, { mat: M.hairHi });
  addSpike(-18, 52, 0.08, 0.042, 0.02, [-0.1, 0.35, -0.95], 0.014);
  addSpike(58, 44, 0.075, 0.04, 0.02, [0.3, 0.15, -0.8], 0.01);
  addSpike(-58, 44, 0.075, 0.04, 0.02, [-0.3, 0.15, -0.8], 0.01);
  // back
  addSpike(150, 30, 0.095, 0.042, 0.02, [0.1, -0.3, -0.4], 0.006);
  addSpike(-150, 30, 0.095, 0.042, 0.02, [-0.1, -0.3, -0.4], 0.006);
  addSpike(120, 18, 0.085, 0.04, 0.02, [0.2, -0.3, -0.5], 0.006);
  addSpike(-120, 18, 0.085, 0.04, 0.02, [-0.2, -0.3, -0.5], 0.006);
  addSpike(162, 0, 0.085, 0.04, 0.018, [0, -0.6, -0.3], 0.004);
  addSpike(-162, 0, 0.085, 0.04, 0.018, [0, -0.6, -0.3], 0.004);
  addSpike(180, -18, 0.075, 0.042, 0.018, [0, -0.8, -0.2], 0.0, { baseR: 0.095 });
  // sides
  addSpike(96, 28, 0.08, 0.038, 0.018, [0.2, -0.2, -0.7], 0.006);
  addSpike(-96, 28, 0.08, 0.038, 0.018, [-0.2, -0.2, -0.7], 0.006);
  addSpike(102, 4, 0.075, 0.036, 0.018, [0, -0.5, -0.5], 0.004);
  addSpike(-102, 4, 0.075, 0.036, 0.018, [0, -0.5, -0.5], 0.004);
  // side locks in front of the ears
  addSpike(74, 16, 0.085, 0.03, 0.012, [0.22, -1, 0.18], -0.006, { absDir: true, baseR: 0.106, bouncy: true, k: 300, c: 10 });
  addSpike(-74, 16, 0.085, 0.03, 0.012, [-0.22, -1, 0.18], -0.006, { absDir: true, baseR: 0.106, bouncy: true, k: 300, c: 10 });
  // bangs
  const bangs = [[-36, 0.05], [-18, 0.058], [0, 0.07], [18, 0.056], [36, 0.048]];
  for (const [ph, len] of bangs) {
    const s = Math.sin(ph * D);
    addSpike(ph, 38, len, 0.032, 0.012, [s * 0.55, -0.8, 0.62], -0.016, { absDir: true, baseR: 0.112, segs: 2, bouncy: ph === 0 || ph === 18, k: 340, c: 11, gain: 0.0025 });
  }
  addSpike(54, 32, 0.06, 0.03, 0.012, [0.6, -0.85, 0.35], -0.01, { absDir: true, baseR: 0.11 });
  addSpike(-54, 32, 0.06, 0.03, 0.012, [-0.6, -0.85, 0.35], -0.01, { absDir: true, baseR: 0.11 });
  // ahoge + two long back strands (springy)
  addSpike(14, 86, 0.085, 0.018, 0.008, [0.1, 0.55, 0.85], -0.03, { absDir: true, bouncy: true, k: 110, c: 3.2, gain: 0.006, wind: 0.02, outline: 0.006, segs: 4 });
  addSpike(170, 40, 0.125, 0.04, 0.018, [0, -0.15, -0.9], 0.012, { bouncy: true, k: 200, c: 6 });
  addSpike(-160, 36, 0.115, 0.04, 0.018, [0, -0.15, -0.9], 0.012, { bouncy: true, k: 220, c: 7 });

  // ---- arms
  const muzzle = new THREE.Object3D(); muzzle.name = 'gauntletMuzzle';
  const orbs = [];
  for (const [sd, sg] of [['L', 1], ['R', -1]]) {
    const ua = joints[J['uArm' + sd]], la = joints[J['lArm' + sd]], hd = joints[J['hand' + sd]], fg = joints[J['fing' + sd]];
    part(ua, ellipsoid(0.066, 0.064, 0.064, 10, 7), M.white, { pos: [sg * 0.004, -0.014, 0] });          // white shoulder cap
    part(ua, torusGeo(0.064, 0.0045, 3, 12), M.piping, { pos: [0, -0.062, 0], outline: 0, shadow: false });
    part(ua, limbGeo(0.059, 0.05, U_ARM - 0.02, 9, 3), M.teal);
    part(ua, ringGeo(0.056, 0.045, 10), M.white, { pos: [0, -U_ARM + 0.035, 0], outline: 0.008 });     // cuff
    part(ua, torusGeo(0.056, 0.0045, 3, 12), M.piping, { pos: [0, -U_ARM + 0.012, 0], outline: 0, shadow: false });
    if (sg > 0) {
      part(la, limbGeo(0.044, 0.035, L_ARM - 0.01, 8, 3), M.skin);
      part(la, ringGeo(0.04, 0.045, 9), M.glove, { pos: [0, -L_ARM + 0.02, 0], outline: 0.007 });
    } else {
      // mechanical gauntlet (tether launcher) — core on the outer (-X) face
      part(la, limbGeo(0.042, 0.035, L_ARM - 0.01, 8, 3), M.skin, { outline: 0 });
      part(la, latheGeo([[0.034, -0.238], [0.047, -0.232], [0.059, -0.205], [0.065, -0.14], [0.062, -0.06], [0.052, -0.02], [0.038, -0.004]], 10), M.shell);
      part(la, ringGeo(0.067, 0.026, 10), M.metalDark, { pos: [0, -0.098, 0], outline: 0.006 });
      part(la, ringGeo(0.061, 0.014, 10), M.coral, { pos: [0, -0.195, 0], outline: 0.005 });
      const core = part(la, new THREE.CylinderGeometry(0.026, 0.026, 0.014, 6), M.core, { pos: [-0.062, -0.135, 0], rot: [0, 0, Math.PI / 2], outline: 0, shadow: false });
      part(core, new THREE.TorusGeometry(0.03, 0.0065, 4, 12), M.metalDark, { rot: [Math.PI / 2, 0, 0], outline: 0.004 });
      for (const zz of [0.03, -0.03]) {
        const pts = [new THREE.Vector3(-0.058, -0.06, zz * 1.2), new THREE.Vector3(-0.064, -0.14, zz * 1.45), new THREE.Vector3(-0.056, -0.215, zz * 1.1)];
        part(la, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 5, 0.0035, 3, false), M.piping, { outline: 0, shadow: false });
      }
      // fins at the elbow end
      for (const zz of [0.035, -0.035]) part(la, new THREE.BoxGeometry(0.018, 0.05, 0.012), M.shell, { pos: [-0.052, -0.035, zz], rot: [0, 0, -0.35], outline: 0.005 });
      // barrel + glowing muzzle ring at the back of the wrist
      part(la, new THREE.CylinderGeometry(0.014, 0.016, 0.05, 8), M.metalDark, { pos: [-0.046, -0.235, 0], outline: 0.005 });
      part(la, torusGeo(0.0145, 0.0045, 4, 10), M.core, { pos: [-0.046, -0.261, 0], outline: 0, shadow: false });
      muzzle.position.set(-0.046, -0.27, 0);
      la.add(muzzle);
    }
    // fingerless glove: dark palm, skin fingers, thumb, coral knuckle plate
    part(hd, ellipsoid(0.022, 0.046, 0.041, 8, 6), M.glove, { pos: [0, -0.04, 0], outline: 0.008 });
    part(hd, new THREE.BoxGeometry(0.008, 0.022, 0.05), M.coral, { pos: [-sg * 0.021, -0.05, 0], outline: 0.004 });
    part(fg, ellipsoid(0.019, 0.034, 0.039, 8, 6), M.skin, { pos: [0, -0.026, 0], outline: 0.007 });
    part(hd, limbGeo(0.012, 0.01, 0.04, 6, 2), M.skin, { pos: [-sg * 0.008, -0.035, 0.034], rot: [-0.5, 0, -sg * 0.25], outline: 0.006 });
    const orb = new THREE.Mesh(new THREE.IcosahedronGeometry(0.06, 0), orbMat);
    orb.position.set(0, -0.06, 0); orb.scale.setScalar(0.0001); orb.visible = false;
    hd.add(orb); orbs.push(orb); triCount += 20;
  }

  // ---- scarf tails (verlet chains, rendered as thin flat tubes + outline)
  const SEG = 10;
  const scarf = [];
  const scarfGroup = new THREE.Group(); scarfGroup.name = 'scarf'; root.add(scarfGroup);
  for (const [sg, segLen, phase] of [[1, 0.085, 0], [-1, 0.074, 1.7]]) {
    const n = SEG + 1;
    const mk = (mat, castShadow) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 4 * 3), 3));
      const idx = [];
      for (let i = 0; i < SEG; i++) for (let k = 0; k < 4; k++) {
        const a = i * 4 + k, b = i * 4 + (k + 1) % 4, c = a + 4, d = b + 4;
        idx.push(a, b, c, b, d, c);
      }
      const e = SEG * 4; idx.push(e, e + 1, e + 2, e, e + 2, e + 3);
      g.setIndex(idx);
      const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.castShadow = castShadow;
      scarfGroup.add(m); triCount += idx.length / 3;
      return m;
    };
    const mesh = mk(M.scarf, shadows);
    const omesh = useOutline ? mk(outlineMat, false) : null;
    scarf.push({
      sg, segLen, phase, mesh, omesh,
      p: Array.from({ length: n }, () => new THREE.Vector3()), o: Array.from({ length: n }, () => new THREE.Vector3()),
      anchor: new THREE.Vector3(sg * 0.026, 0.226, -0.11), restDir: new THREE.Vector3(sg * 0.3, -0.5, -0.82).normalize(),
    });
  }

  // ---------------------------------------------------------------- state
  const state = { mode: 'idle', speed: 0, vel: new THREE.Vector3(), ropeDir: null, wallSide: 0, grounded: true, t: 0 };
  const ropeDir = new THREE.Vector3(0, 1, 0);
  let hasRope = false;
  const live = new Pose(), snap = new Pose(), applied = new Pose();
  let blendT = 1, blendDur = 0.12, modeT = 0, clock = 0, runPhase = 0, tSynced = false;
  let aimW = 0, glow = 1, flashT = 0; const flashColor = new THREE.Color(1, 1, 1);
  let impact = 0, airMinVy = 0, prevYaw = null, yawRate = 0, scarfReady = false, simAcc = 0;
  const headPrev = new THREE.Vector3(), headVel = new THREE.Vector3(), headAcc = new THREE.Vector3();
  let headInit = false;
  const lag = { r: new THREE.Vector3(), w: new THREE.Vector3() };
  const qRoot = new THREE.Quaternion(), qRootInv = new THREE.Quaternion();
  const vLocal = new THREE.Vector3(), rLocal = new THREE.Vector3();
  const BLEND = { attack1: 0.06, attack2: 0.06, attack3: 0.06, land: 0.05, hurt: 0.04, dash: 0.06, kick: 0.08, skill: 0.08, jump: 0.06 };
  const AIR = new Set(['jump', 'fall', 'swing', 'dash', 'zip', 'kick', 'wallrun']);

  // ---------------------------------------------------------------- poses
  const crouchPose = new Pose();
  function arms(P, lx, lz, lel, rx, rz, rel, curlL = 0.6, curlR = 0.6, ly = 0, ry = 0) {
    E(P, J.uArmL, lx, ly, lz); E(P, J.lArmL, lel, 0, 0);
    E(P, J.uArmR, rx, ry, -rz); E(P, J.lArmR, rel, 0, 0);
    E(P, J.fingL, 0, 0, -curlL); E(P, J.fingR, 0, 0, curlR);
  }
  function groundLegs(P, offY, zl, zr, spread = 0.06, o = {}) {
    const fy = ANKLE_Y - (HIP_Y + HIPJ_Y + offY);
    legIK(P, 0, fy + (o.liftL || 0), zl, { spread, hipsPitch: o.hipsPitch || 0, pitch: o.pitch || 0, footPitch: o.fpL || 0 });
    legIK(P, 1, fy + (o.liftR || 0), zr, { spread, hipsPitch: o.hipsPitch || 0, pitch: o.pitch || 0, footPitch: o.fpR || 0 });
  }
  function guard(P, t, crouch = 1) {
    const b = Math.sin(t * 5) * 0.01;
    P.pos.y = (-0.07 + b) * crouch;
    E(P, J.hips, 0.05, -0.25, 0); E(P, J.spine, 0.06, 0.08, 0); E(P, J.chest, 0.04, 0.12, 0);
    E(P, J.neck, -0.03, 0.03, 0); E(P, J.head, -0.03, 0.02, 0);
    groundLegs(P, P.pos.y, 0.13, -0.12, 0.1, { hipsPitch: 0.05 });
    arms(P, -0.55, 0.32, -1.85, -0.75, 0.25, -1.9, 1.3, 1.3, 0.2, -0.3);
  }

  const POSES = {
    idle(P, t) {
      const b = Math.sin(clock * (2 * Math.PI / 3.2));
      P.pos.y = -0.022 + 0.004 * b; P.pos.x = 0.012 * Math.sin(clock * 0.8);
      E(P, J.hips, 0.02, 0.04, 0.025 * Math.sin(clock * 0.8));
      E(P, J.spine, 0.03 + 0.012 * b, -0.02, -0.02 * Math.sin(clock * 0.8));
      E(P, J.chest, -0.03 - 0.018 * b, -0.03, 0);
      E(P, J.neck, 0.02, 0.08 * Math.sin(clock * 0.31), 0);
      E(P, J.head, -0.03 + 0.012 * Math.sin(clock * 0.7), 0.1 * Math.sin(clock * 0.23), 0.02);
      E(P, J.clavL, 0, 0, 0.018 * b); E(P, J.clavR, 0, 0, -0.018 * b);
      groundLegs(P, P.pos.y, 0.06, -0.05, 0.07, { hipsPitch: 0.02 });
      arms(P, 0.04, 0.16 + 0.01 * b, -0.3, 0.02, 0.19 + 0.01 * b, -0.5, 0.5, 1.3, 0.1, -0.15);
      E(P, J.handR, 0, 0, 0.1);
    },
    run(P, t, s) { runPose(P, s, false); },
    sprint(P, t, s) { runPose(P, s, true); },
    jump(P, t) {
      const pre = 1 - smooth(0.0, 0.07, t), air = smooth(0.05, 0.16, t), apex = smooth(0.35, 0.7, t);
      // airborne pose
      E(P, J.hips, -0.05, 0, 0); E(P, J.spine, -0.04, 0, 0); E(P, J.chest, -0.1 + 0.08 * apex, 0.05, 0);
      E(P, J.neck, 0.02, 0, 0); E(P, J.head, -0.12, 0, 0);
      E(P, J.uLegL, lerp(-1.35, -1.1, apex), 0, 0.06); E(P, J.lLegL, lerp(1.55, 1.8, apex), 0, 0); E(P, J.footL, 0.35, 0, 0);
      E(P, J.uLegR, lerp(0.25, -0.5, apex), 0, -0.05); E(P, J.lLegR, lerp(0.7, 1.4, apex), 0, 0); E(P, J.footR, 0.6, 0, 0);
      arms(P, lerp(0.55, 0.1, apex), lerp(0.55, 0.8, apex), -0.6, lerp(-2.3, -0.6, apex), lerp(0.15, 0.7, apex), -0.35, 0.3, 1.2);
      if (pre > 0) { // anticipation crouch blended in
        const crouch = crouchPose.reset(); crouch.pos.y = -0.13;
        E(crouch, J.hips, 0.15, 0, 0); E(crouch, J.spine, 0.2, 0, 0); E(crouch, J.chest, 0.15, 0, 0); E(crouch, J.head, -0.25, 0, 0);
        groundLegs(crouch, -0.13, 0.04, -0.04, 0.08, { hipsPitch: 0.15 });
        arms(crouch, 0.7, 0.2, -0.4, 0.7, 0.2, -0.4, 0.4, 1.2);
        for (let i = 0; i < NJ; i++) P.q[i].slerp(crouch.q[i], pre);
        P.pos.lerp(crouch.pos, pre);
      }
      const sq = pre * 0.12, st = air * (1 - smooth(0.16, 0.4, t)) * 0.08;
      P.scale.set(1 + sq * 0.5 - st * 0.5, 1 - sq + st, 1 + sq * 0.5 - st * 0.5);
    },
    fall(P, t, s) {
      const vy = s.vel ? s.vel.y : 0, f = clamp(-vy / 15, 0, 1), w = Math.sin(clock * 7);
      E(P, J.tilt, 0.15 * clamp(s.speed / 14, 0, 1), 0, 0);
      E(P, J.spine, -0.05, 0, 0); E(P, J.chest, -0.05 - 0.1 * f, 0, 0); E(P, J.head, 0.1 + 0.15 * f, 0, 0);
      E(P, J.uLegL, -0.65 + 0.06 * Math.sin(clock * 6), 0, 0.08); E(P, J.lLegL, 0.95, 0, 0); E(P, J.footL, 0.45, 0, 0);
      E(P, J.uLegR, -0.1 + 0.06 * Math.sin(clock * 6 + 2), 0, -0.08); E(P, J.lLegR, 0.55 + 0.3 * f, 0, 0); E(P, J.footR, 0.5, 0, 0);
      arms(P, -0.2, 1.15 + 0.1 * w, -0.4, -0.3, 1.05 + 0.1 * Math.sin(clock * 7 + 1), -0.45, 0.2, 0.9);
      P.scale.set(1 - 0.03 * f, 1 + 0.05 * f, 1 - 0.03 * f);
    },
    swing(P, t, s) {
      const r = hasRope ? rLocal : _v4.set(0, 0.8, 0.6).normalize();
      const up = _v3.copy(r).multiplyScalar(0.75).add(_v2.set(0, 0.25, 0)).normalize();
      const bottom = smooth(0.82, 0.98, r.y), ext = 1 - bottom;
      const legDir = clamp(vLocal.z / 7, -1, 1), lf = (legDir + 1) / 2;
      _q1.setFromUnitVectors(AX_Y, up);
      _eu.set(-0.15 * ext * legDir, 0, 0); _q2.setFromEuler(_eu);
      P.q[J.tilt].copy(_q1).multiply(_q2);
      const tuckT = -1.45, tuckK = 2.05, extT = lerp(0.35, -1.0, lf), extK = lerp(0.45, 0.2, lf);
      E(P, J.uLegL, lerp(extT, tuckT, bottom) + 0.12, 0, 0.08); E(P, J.lLegL, lerp(extK, tuckK, bottom), 0, 0); E(P, J.footL, 0.55, 0, 0);
      E(P, J.uLegR, lerp(extT - 0.1, tuckT + 0.15, bottom), 0, -0.06); E(P, J.lLegR, lerp(extK + 0.35, tuckK - 0.2, bottom), 0, 0); E(P, J.footR, 0.6, 0, 0);
      E(P, J.hips, -0.05 * ext, 0, 0); E(P, J.spine, 0.05, 0.05, 0); E(P, J.chest, -0.12, 0.12, -0.14);
      E(P, J.neck, 0.0, -0.08, 0.06); E(P, J.head, -0.1 + 0.15 * bottom, -0.05, 0.04);
      arms(P, 0.45, 1.0, -0.5, -1.5, 0.3, -0.1, 0.25, 1.2);
      P.scale.set(1, 1 + 0.035 * bottom, 1);
    },
    wallrun(P, t, s) {
      const w = s.wallSide || 0;
      runPose(P, { ...s, speed: Math.max(s.speed, 7) }, false, true);
      _eu.set(0.12, 0, -w * 0.42); P.q[J.tilt].setFromEuler(_eu);
      E(P, J.neck, -0.05, 0, w * 0.2); E(P, J.head, -0.06, 0, w * 0.12);
      const c = Math.cos(runPhase);
      if (w < 0) { // wall on the left: left hand brushes the wall, right arm swings out
        arms(P, -0.25, 0.95, -0.25, 0.3 - 0.7 * c, 0.55, -1.2, 0.1, 1.2);
      } else if (w > 0) {
        arms(P, 0.3 + 0.7 * c, 0.55, -1.2, -0.25, 0.95, -0.25, 0.6, 0.2);
      }
    },
    dash(P, t, s) {
      const e = smooth(0, 0.09, t), pulse = Math.sin(clock * 30) * 0.01;
      _eu.set(1.2 * e, 0, 0); P.q[J.tilt].setFromEuler(_eu);
      E(P, J.hips, -0.05, 0, 0); E(P, J.spine, 0.06, 0, 0); E(P, J.chest, 0.1, 0, 0);
      E(P, J.neck, -0.5 * e, 0, 0); E(P, J.head, -0.42 * e, 0, 0);
      E(P, J.uLegL, 0.22, 0, 0.05); E(P, J.lLegL, 0.35, 0, 0); E(P, J.footL, 0.9, 0, 0);
      E(P, J.uLegR, 0.32, 0, -0.04); E(P, J.lLegR, 0.85, 0, 0); E(P, J.footR, 0.9, 0, 0);
      arms(P, 1.3, 0.22, -0.12, 1.3, 0.22, -0.12, 0.1, 0.4, 0, 0);
      E(P, J.handL, 0.35, 0, 0); E(P, J.handR, 0.35, 0, 0);
      P.scale.set(1 - 0.08 * e, 1 - 0.08 * e, 1 + 0.18 * e + pulse);
    },
    zip(P, t, s) {
      const e = smooth(0, 0.1, t);
      const r = hasRope ? rLocal : _v4.set(0, 0.2, 1).normalize();
      const up = _v3.copy(r).multiplyScalar(0.85).add(_v2.set(0, 0.15, 0)).normalize();
      _q1.setFromUnitVectors(AX_Y, up); P.q[J.tilt].identity().slerp(_q1, e);
      E(P, J.spine, 0.05, 0, 0); E(P, J.chest, 0.0, 0.15, -0.1);
      E(P, J.neck, -0.45 * e, 0, 0); E(P, J.head, -0.45 * e, 0, 0);
      E(P, J.uLegL, 0.18, 0, 0.06); E(P, J.lLegL, 0.3, 0, 0); E(P, J.footL, 0.9, 0, 0);
      E(P, J.uLegR, 0.3, 0, -0.04); E(P, J.lLegR, 0.75, 0, 0); E(P, J.footR, 0.85, 0, 0);
      arms(P, 1.25, 0.25, -0.15, -1.5, 0.2, -0.1, 0.1, 1.2);
      E(P, J.handL, 0.3, 0, 0);
      P.scale.set(1 - 0.05 * e, 1 + 0.08 * e, 1 - 0.05 * e);
    },
    kick(P, t, s) {
      const e = smooth(0, 0.08, t);
      // body: kicking leg (R) forward, torso reclined behind it -> straight flying line
      E(P, J.hips, -0.7 * e, 0, 0); E(P, J.spine, -0.4 * e, 0, 0); E(P, J.chest, -0.3 * e, 0.1, 0);
      E(P, J.neck, 0.55 * e, 0, 0); E(P, J.head, 0.45 * e, 0, 0);
      E(P, J.uLegR, lerp(-0.4, -0.82, e), 0, -0.04); E(P, J.lLegR, lerp(0.8, 0.0, e), 0, 0); E(P, J.footR, -0.25, 0, 0);
      E(P, J.uLegL, lerp(-0.6, -1.3, e), 0, 0.1); E(P, J.lLegL, lerp(1.2, 2.3, e), 0, 0); E(P, J.footL, 0.5, 0, 0);
      arms(P, 0.5, 0.35, -0.5, -0.95, 0.35, -1.8, 0.4, 1.4);
      // orient so the kicking leg points along the velocity
      const tot = -0.7 * e + lerp(-0.4, -0.82, e);
      const legDir = _v2.set(0, -Math.cos(tot), -Math.sin(tot));
      const v = vLocal.lengthSq() > 4 ? _v3.copy(vLocal).normalize() : _v3.set(0, -0.5, 0.87);
      _q1.setFromUnitVectors(legDir, v);
      P.q[J.tilt].identity().slerp(_q1, e);
      P.scale.set(1, 1, 1 + 0.06 * e);
    },
    attack1(P, t) { // jab (left straight)
      guard(P, t);
      const wind = smooth(0, 0.05, t) * (1 - smooth(0.05, 0.1, t));
      const hit = smooth(0.05, 0.11, t) * (1 - smooth(0.2, 0.34, t));
      E(P, J.chest, 0.04, 0.12 + 0.18 * wind - 0.65 * hit, 0); E(P, J.hips, 0.05, -0.25 - 0.2 * hit, 0);
      E(P, J.spine, 0.06 + 0.06 * hit, 0.08 - 0.1 * hit, 0);
      E(P, J.head, -0.03, 0.02 + 0.35 * hit, 0);
      E(P, J.uArmL, lerp(-0.55, -1.5, hit), lerp(0.2, 0.0, hit), lerp(0.32, 0.12, hit) + 0.1 * wind);
      E(P, J.lArmL, lerp(-1.85, -0.06, hit), 0, 0);
      P.pos.z = 0.07 * hit;
      groundLegs(P, P.pos.y, 0.13 + 0.12 * hit, -0.12, 0.1, { hipsPitch: 0.05 });
    },
    attack2(P, t) { // spinning hook (right gauntlet)
      guard(P, t);
      const wind = smooth(0, 0.08, t), sp = smooth(0.08, 0.36, t), rec = smooth(0.38, 0.55, t);
      const ang = -0.45 * wind * (1 - sp) + sp * Math.PI * 2;
      E(P, J.tilt, 0.06 * Math.sin(sp * Math.PI), ang, 0);
      P.pos.y += 0.06 * Math.sin(sp * Math.PI) - 0.04 * wind * (1 - sp);
      const ext = Math.sin(clamp(sp * 1.15, 0, 1) * Math.PI * 0.5) * (1 - rec);
      E(P, J.chest, 0.04, 0.12 + 0.35 * wind * (1 - sp) - 0.3 * ext, 0);
      E(P, J.uArmR, lerp(-0.75, -1.35, ext), lerp(-0.3, 0.2, ext), -lerp(0.25, 0.95, ext));
      E(P, J.lArmR, lerp(-1.9, -0.25, ext), 0, 0);
      E(P, J.uArmL, -0.5, 0, 0.5); E(P, J.lArmL, -2.0, 0, 0);
      if (sp > 0 && sp < 1) { // pivot on the toes mid-spin
        groundLegs(P, P.pos.y, 0.08, -0.08, 0.06, { liftL: 0.04 * Math.sin(sp * Math.PI), fpL: 0.3, fpR: 0.2 });
      }
    },
    attack3(P, t) { // rising kick (right leg, launcher)
      guard(P, t);
      const wind = smooth(0, 0.1, t), up = smooth(0.1, 0.24, t), rec = smooth(0.42, 0.62, t);
      const k = up * (1 - rec);
      P.pos.y = lerp(-0.07 - 0.08 * wind, 0.08, up) * (1 - rec) + -0.07 * rec;
      E(P, J.tilt, lerp(0.15 * wind, -0.5, k), 0, 0);
      E(P, J.hips, lerp(0.15, -0.1, k), -0.1, 0); E(P, J.spine, lerp(0.1, -0.15, k), 0, 0); E(P, J.chest, lerp(0.15, -0.2, k), 0, 0);
      E(P, J.head, lerp(-0.1, 0.35, k), 0, 0);
      E(P, J.uLegR, lerp(0.3 * wind, -2.5, k), 0, -0.1); E(P, J.lLegR, lerp(0.6 * wind, 0.05, k), 0, 0); E(P, J.footR, 0.5 * k, 0, 0);
      const fy = ANKLE_Y - (HIP_Y + HIPJ_Y + P.pos.y);
      legIK(P, 0, fy - 0.05 * k, 0.05, { spread: 0.05, hipsPitch: lerp(0.15, -0.1, k), pitch: lerp(0.15 * wind, -0.5, k), footPitch: 0.35 * k });
      arms(P, lerp(0.5 * wind, 0.35, k), lerp(0.3, 1.15, k), -0.4, lerp(0.5 * wind, 0.45, k), lerp(0.3, 1.0, k), -0.45, 0.3, 1.2);
      P.scale.set(1 - 0.03 * k, 1 + 0.06 * k, 1 - 0.03 * k);
    },
    land(P, t) {
      const I = impact, c = t < 0.05 ? smooth(0, 0.05, t) : Math.exp(-(t - 0.05) * lerp(9, 3.8, I));
      const drop = -(0.06 + 0.34 * I) * c;
      P.pos.y = drop;
      const hp = (0.12 + 0.25 * I) * c;
      E(P, J.hips, hp, 0, 0); E(P, J.spine, (0.15 + 0.3 * I) * c, 0, 0); E(P, J.chest, (0.08 + 0.15 * I) * c, 0, 0);
      E(P, J.neck, -0.1 * c, 0, 0); E(P, J.head, -(0.15 + 0.3 * I) * c, 0, 0);
      groundLegs(P, drop, 0.12 + 0.06 * I, -0.14 - 0.12 * I, 0.1 + 0.08 * I, { hipsPitch: hp });
      const hero = smooth(0.55, 0.85, I) * c; // superhero landing: right fist to the ground
      arms(P, lerp(0.3, 0.75, I) * c, lerp(0.25, 0.95, I * c), -0.35, lerp(-0.4, -0.55, hero), lerp(0.25, 0.1, hero), lerp(-0.5, -0.1, hero), 0.3, 1.4);
      const sq = Math.exp(-t * 13) * Math.cos(t * 26) * (0.05 + 0.1 * I);
      P.scale.set(1 + sq * 0.5, 1 - sq, 1 + sq * 0.5);
    },
    hurt(P, t) {
      const f = t < 0.06 ? t / 0.06 : Math.exp(-(t - 0.06) * 5), tr = Math.sin(clock * 60) * 0.03 * f;
      P.pos.y = -0.05 * f; P.pos.z = -0.07 * f;
      E(P, J.hips, 0, 0, 0.05 * f); E(P, J.spine, -0.3 * f, 0, 0); E(P, J.chest, -0.4 * f + tr, 0.12 * f, 0);
      E(P, J.neck, -0.15 * f, 0, 0); E(P, J.head, -0.3 * f - tr, 0.1 * f, 0.1 * f);
      groundLegs(P, P.pos.y, 0.08, -0.1, 0.08);
      arms(P, -1.1 * f, 0.45, -1.5 * f - 0.2, -1.0 * f, 0.45, -1.6 * f - 0.3, 0.2, 0.8);
    },
    skill(P, t) {
      const cr = smooth(0, 0.22, t), out = smooth(0.26, 0.36, t), rel = smooth(0.85, 1.2, t);
      const c = cr * (1 - out), o = out * (1 - rel);
      P.pos.y = -0.1 * c - 0.04 * o;
      E(P, J.hips, 0.1 * c, 0, 0); E(P, J.spine, 0.12 * c - 0.08 * o, 0, 0); E(P, J.chest, 0.15 * c - 0.22 * o, 0, 0);
      E(P, J.neck, 0.1 * c, 0, 0); E(P, J.head, 0.15 * c - 0.18 * o, 0, 0);
      groundLegs(P, P.pos.y, 0.1, -0.1, 0.1 + 0.05 * o, { hipsPitch: 0.1 * c });
      const rest = Math.max(0, 1 - c - o), az = -0.5 * c + 1.45 * o + 0.15 * rest;
      E(P, J.uArmL, -1.35 * c - 0.15 * o, 0.3 * c, az);
      E(P, J.uArmR, -1.35 * c - 0.15 * o, -0.3 * c, -az);
      E(P, J.lArmL, -1.1 * c - 0.05 * o - 0.3 * rest, 0, 0); E(P, J.lArmR, -1.1 * c - 0.05 * o - 0.3 * rest, 0, 0);
      E(P, J.fingL, 0, 0, -lerp(1.3 * c, 0.05, o)); E(P, J.fingR, 0, 0, lerp(1.3 * c + 0.3, 0.05, o));
      const pop = smooth(0.26, 0.3, t) * (1 - smooth(0.3, 0.5, t));
      P.scale.set(1 - 0.03 * pop, 1 + 0.07 * pop, 1 - 0.03 * pop);
      P.orb = o; P.glow = 1 + 0.6 * o;
    },
    ult(P, t) {
      const rise = smooth(0, 0.6, t), b = Math.sin(clock * 2.2);
      P.pos.y = (0.22 + 0.035 * b) * rise;
      E(P, J.hips, -0.05, 0, 0); E(P, J.spine, -0.1 * rise, 0, 0); E(P, J.chest, -0.2 * rise, 0, 0);
      E(P, J.neck, -0.05, 0, 0); E(P, J.head, -0.2 * rise, 0, 0);
      E(P, J.uLegL, -0.28 + 0.04 * b, 0, 0.08); E(P, J.lLegL, 0.55, 0, 0); E(P, J.footL, 0.65, 0, 0);
      E(P, J.uLegR, 0.04 - 0.04 * b, 0, -0.06); E(P, J.lLegR, 0.3, 0, 0); E(P, J.footR, 0.65, 0, 0);
      const spread = lerp(0.2, 1.25 + 0.05 * b, rise);
      arms(P, -0.25 * rise, spread, -0.15, -0.25 * rise, spread, -0.15, 0.0, 0.0);
      E(P, J.handL, 0, 0, 0.3 * rise); E(P, J.handR, 0, 0, -0.3 * rise);
      P.orb = rise * (1 + 0.12 * Math.sin(clock * 10)); P.glow = 1 + 0.8 * rise; P.windUp = rise;
    },
  };

  function runPose(P, s, sprintMode, wall = false) {
    const sp = Math.max(0, fin(s.speed));
    let k = smooth(9, 13.5, sp); if (sprintMode) k = Math.max(k, 0.8); if (wall) k = 0.3;
    const a = smooth(0.4, 6, sp);
    const sF = lerp(0.42, 0.34, k);
    const A = lerp(0.1, 0.27, a) + 0.07 * k;
    const liftAmp = lerp(0.1, 0.3, a) + 0.1 * k, kick = lerp(0.05, 0.16, a) + 0.14 * k;
    const bobAmp = (0.022 + 0.014 * k) * a;
    const pL = runPhase, cL = Math.cos(pL);
    const offY = -(0.03 + 0.06 * k) * a - bobAmp * Math.cos(2 * pL - 2 * Math.PI * sF);
    P.pos.y = offY;
    const hipsPitch = 0.04 + 0.12 * k;
    E(P, J.hips, hipsPitch, -0.13 * a * cL, 0.04 * a * Math.sin(pL));
    E(P, J.spine, 0.05 + 0.1 * k + 0.03 * a, 0.03 * a * cL, 0);
    E(P, J.chest, 0.03 + 0.18 * k, 0.17 * a * cL, -0.03 * a * Math.sin(pL));
    E(P, J.neck, -0.08 * k - 0.02, -0.03 * a * cL, 0);
    E(P, J.head, -0.12 * k - 0.04, -0.05 * a * cL, 0);
    const turnLean = clamp(-yawRate * sp * 0.035, -0.35, 0.35);
    if (!wall) { _eu.set(0, 0, turnLean); P.q[J.tilt].setFromEuler(_eu); }
    for (let side = 0; side < 2; side++) {
      const u = (((pL + side * Math.PI) / (2 * Math.PI)) % 1 + 1) % 1;
      let z, y, fp;
      if (u < sF) { const q = u / sF; z = A * (1 - 2 * q); y = 0; fp = 0.55 * smooth(0.55, 1, q); }
      else {
        const q = (u - sF) / (1 - sF), sn = Math.sin(Math.PI * q);
        z = lerp(-A, A * 1.2, (1 - Math.cos(Math.PI * q)) / 2) - kick * sn * Math.pow(1 - q, 1.5);
        y = liftAmp * Math.pow(sn, 0.8) + kick * 0.6 * sn * (1 - q);
        fp = lerp(0.65, -0.2, q);
      }
      const fy = ANKLE_Y + y - (HIP_Y + HIPJ_Y + offY);
      legIK(P, side, fy, z, { spread: 0.03, hipsPitch, pitch: 0, footPitch: fp });
    }
    // arms: run (bent, pumping) -> sprint (swept back)
    const rl = 0.12 + 0.75 * a * cL, rr = 0.12 - 0.75 * a * cL;
    const sb = 1.15 + 0.06 * Math.sin(2 * pL);
    const lx = lerp(rl, sb, k), rx = lerp(rr, sb, k);
    const lel = lerp(-1.25 - 0.35 * Math.max(0, -cL) * a, -0.15, k), rel = lerp(-1.25 - 0.35 * Math.max(0, cL) * a, -0.15, k);
    arms(P, lx, lerp(0.14, 0.28, k), lel, rx, lerp(0.14, 0.28, k), rel, lerp(0.9, 0.15, k), lerp(1.3, 0.6, k), lerp(0.25, 0, k), lerp(-0.25, 0, k));
    E(P, J.handL, 0.35 * k, 0, 0); E(P, J.handR, 0.35 * k, 0, 0);
  }

  // ---------------------------------------------------------------- apply / secondary
  function applyPose(P) {
    for (let i = 0; i < NJ; i++) joints[i].quaternion.copy(P.q[i]);
    hips.position.copy(hipsRest).add(P.pos);
    squash.scale.copy(P.scale);
  }

  function computeLocals() {
    root.updateMatrixWorld(true);
    root.getWorldQuaternion(qRoot); qRootInv.copy(qRoot).invert();
    vLocal.copy(state.vel).applyQuaternion(qRootInv);
    if (hasRope) rLocal.copy(ropeDir).applyQuaternion(qRootInv);
    // yaw rate (for banking into turns)
    _v1.set(0, 0, 1).applyQuaternion(qRoot);
    const yaw = Math.atan2(_v1.x, _v1.z);
    return yaw;
  }

  function aimArm(dt) {
    const target = (hasRope && (state.mode === 'swing' || state.mode === 'zip')) ? 1 : 0;
    aimW += (target - aimW) * (1 - Math.exp(-dt / 0.045));
    if (aimW < 0.002 || !hasRope) return;
    const ua = joints[J.uArmR], clav = joints[J.clavR];
    clav.updateWorldMatrix(true, false);
    clav.getWorldQuaternion(_q1).invert();
    const dl = _v1.copy(ropeDir).applyQuaternion(_q1).normalize();
    _q2.setFromUnitVectors(DOWN, dl);
    ua.quaternion.slerp(_q2, aimW);
    _eu.set(-0.08, 0, 0); _q2.setFromEuler(_eu); joints[J.lArmR].quaternion.slerp(_q2, aimW);
    _eu.set(-0.25, 0, 0); _q2.setFromEuler(_eu); joints[J.handR].quaternion.slerp(_q2, aimW);
  }

  function springStep(sp, drive, dt) { // rotation-vector spring (semi-implicit Euler)
    _v4.copy(sp.r).multiplyScalar(-sp.k).addScaledVector(sp.w, -sp.c).add(drive);
    sp.w.addScaledVector(_v4, dt); sp.r.addScaledVector(sp.w, dt);
    const l = sp.r.length(); if (l > 0.7) sp.r.multiplyScalar(0.7 / l);
    if (!Number.isFinite(l)) { sp.r.set(0, 0, 0); sp.w.set(0, 0, 0); }
  }

  function secondary(dt) {
    // head kinematics
    head.updateWorldMatrix(true, false);
    head.getWorldPosition(_v1);
    if (!headInit || _v1.distanceTo(headPrev) > 3) { headPrev.copy(_v1); headVel.set(0, 0, 0); headAcc.set(0, 0, 0); headInit = true; }
    _v2.copy(_v1).sub(headPrev).divideScalar(dt);
    _v3.copy(_v2).sub(headVel).divideScalar(dt);
    if (_v3.length() > 80) _v3.setLength(80);
    headAcc.lerp(_v3, 0.5); headVel.copy(_v2); headPrev.copy(_v1);
    // neck lag spring in chest space
    chest.getWorldQuaternion(_q1).invert();
    const aC = _v2.copy(headAcc).applyQuaternion(_q1);
    const drive = _v3.crossVectors(AX_Y, aC.negate()).multiplyScalar(0.018);
    const lagSp = { r: lag.r, w: lag.w, k: 320, c: 22 };
    springStep(lagSp, drive, dt);
    if (lag.r.length() > 0.22) lag.r.setLength(0.22);
    const la = lag.r.length();
    if (la > 1e-5) { _q2.setFromAxisAngle(_v4.copy(lag.r).divideScalar(la), la); neck.quaternion.premultiply(_q2); }
    neck.updateMatrixWorld(true);
    // hair strands in head space
    headMesh.getWorldQuaternion(_q1).invert();
    const aH = _v1.copy(headAcc).applyQuaternion(_q1);
    const vH = _v2.copy(headVel).applyQuaternion(_q1);
    for (const st of strands) {
      _v3.copy(aH).multiplyScalar(-st.gain).addScaledVector(vH, -st.wind * 0.05);
      if (applied.windUp > 0) _v3.y += applied.windUp * 0.02;
      const dr = _v4.crossVectors(st.tip, _v3).multiplyScalar(st.k);
      const tmp = _v3.copy(dr);
      springStep(st, tmp, dt);
      const l = st.r.length();
      if (l > 1e-5) { _q2.setFromAxisAngle(_v4.copy(st.r).divideScalar(l), l); st.pivot.quaternion.copy(_q2).multiply(st.rest); }
      else st.pivot.quaternion.copy(st.rest);
    }
  }

  // ---- scarf simulation
  const colliders = [
    { j: chest, off: new THREE.Vector3(0, 0.09, 0.0), r: 0.112 },
    { j: chest, off: new THREE.Vector3(0, -0.01, 0.0), r: 0.108 },
    { j: spine, off: new THREE.Vector3(0, 0.05, 0), r: 0.095 },
    { j: hips, off: new THREE.Vector3(0, -0.02, 0), r: 0.15 },
    { j: headMesh, off: new THREE.Vector3(0, 0, 0), r: 0.13 },
    { j: joints[J.uLegL], off: new THREE.Vector3(0, -0.15, 0), r: 0.09 },
    { j: joints[J.uLegR], off: new THREE.Vector3(0, -0.15, 0), r: 0.09 },
  ];
  const colW = colliders.map(() => new THREE.Vector3());
  const sideW = new THREE.Vector3(), upWv = new THREE.Vector3(), groundTmp = new THREE.Vector3();
  const tailWorld = scarf.map(() => ({ a: new THREE.Vector3(), d: new THREE.Vector3() }));

  function scarfAnchors() {
    chest.updateWorldMatrix(true, false);
    chest.getWorldQuaternion(_q1);
    scarf.forEach((sc, i) => {
      tailWorld[i].a.copy(sc.anchor).applyMatrix4(chest.matrixWorld);
      tailWorld[i].d.copy(sc.restDir).applyQuaternion(_q1);
    });
    colliders.forEach((c, i) => { c.j.updateWorldMatrix(true, false); colW[i].copy(c.off).applyMatrix4(c.j.matrixWorld); });
  }
  function resetScarf() {
    scarfAnchors();
    scarf.forEach((sc, i) => {
      const { a, d } = tailWorld[i];
      for (let k = 0; k < sc.p.length; k++) {
        sc.p[k].copy(a).addScaledVector(d, sc.segLen * k * 0.4).add(_v1.set(0, -sc.segLen * k * 0.9, 0));
        sc.o[k].copy(sc.p[k]);
      }
    });
    scarfReady = true;
  }
  function simScarf(dt) {
    scarfAnchors();
    if (!scarfReady) resetScarf();
    if (scarf[0].p[0].distanceTo(tailWorld[0].a) > 3) resetScarf();
    chest.getWorldQuaternion(_q1);
    const side = sideW.set(1, 0, 0).applyQuaternion(_q1);
    const upW = upWv.set(0, 1, 0).applyQuaternion(_q1);
    const spd = state.vel.length();
    const groundY = root.getWorldPosition(groundTmp).y + 0.02;
    const h = 1 / 120;
    simAcc = Math.min(simAcc + dt, h * 8);
    while (simAcc >= h) {
      simAcc -= h;
      scarf.forEach((sc, ti) => {
        const { a, d } = tailWorld[ti];
        const n = sc.p.length;
        sc.o[0].copy(sc.p[0]); sc.p[0].copy(a);
        const om = 9 + spd * 0.7, amp = 1.5 + spd * 0.9 + applied.windUp * 6;
        for (let i = 1; i < n; i++) {
          const p = sc.p[i], o = sc.o[i];
          const vx = (p.x - o.x) / h, vy = (p.y - o.y) / h, vz = (p.z - o.z) / h;
          const fi = i / (n - 1);
          const fl = Math.sin(clock * om + i * 0.8 + sc.phase) * amp * fi, fu = Math.cos(clock * om * 1.3 + i * 0.6 + sc.phase) * amp * 0.6 * fi;
          const ax = -4.2 * vx + side.x * fl + upW.x * fu;
          const ay = -7.0 - 4.2 * vy + side.y * fl + upW.y * fu + applied.windUp * 9;
          const az = -4.2 * vz + side.z * fl + upW.z * fu;
          o.copy(p);
          p.x += vx * h + ax * h * h; p.y += vy * h + ay * h * h; p.z += vz * h + az * h * h;
        }
        for (let it = 0; it < 5; it++) {
          // root direction stiffness
          _v1.copy(a).addScaledVector(d, sc.segLen); sc.p[1].lerp(_v1, 0.35);
          if (n > 2) { _v1.copy(sc.p[1]).sub(a).multiplyScalar(2).add(a); sc.p[2].lerp(_v1, 0.12); }
          for (let i = 1; i < n; i++) {
            const pa = sc.p[i - 1], pb = sc.p[i];
            _v1.copy(pb).sub(pa); const l = _v1.length() || 1e-6;
            const diff = (l - sc.segLen) / l;
            if (i === 1) pb.addScaledVector(_v1, -diff);
            else { pa.addScaledVector(_v1, diff * 0.5); pb.addScaledVector(_v1, -diff * 0.5); }
          }
          sc.p[0].copy(a);
          for (let i = 1; i < n; i++) {
            const p = sc.p[i];
            for (let c = 0; c < colliders.length; c++) {
              _v1.copy(p).sub(colW[c]); const l = _v1.length(), r = colliders[c].r + 0.008;
              if (l < r && l > 1e-6) p.addScaledVector(_v1, (r - l) / l);
            }
            if (state.grounded && p.y < groundY) p.y = groundY;
          }
        }
        for (let i = 0; i < n; i++) if (!Number.isFinite(sc.p[i].x + sc.p[i].y + sc.p[i].z)) { scarfReady = false; }
      });
      if (!scarfReady) { resetScarf(); break; }
    }
    // rebuild ribbon meshes in root-local space
    root.updateMatrixWorld(true);
    _m4.copy(root.matrixWorld).invert();
    scarf.forEach((sc, ti) => {
      const n = sc.p.length;
      const build = (mesh, extra) => {
        if (!mesh) return;
        const arr = mesh.geometry.attributes.position.array;
        for (let i = 0; i < n; i++) {
          const c = sc.p[i];
          const t = _v1.copy(sc.p[Math.min(i + 1, n - 1)]).sub(sc.p[Math.max(i - 1, 0)]);
          if (t.lengthSq() < 1e-10) t.set(0, -1, 0); t.normalize();
          const s = _v2.copy(side).addScaledVector(t, -side.dot(t));
          if (s.lengthSq() < 1e-4) s.copy(upW).addScaledVector(t, -upW.dot(t));
          s.normalize();
          const tw = Math.sin(clock * (7 + spd * 0.5) + i * 0.55 + sc.phase) * 0.45 * (i / (n - 1)) * clamp(spd / 8, 0.2, 1);
          s.applyAxisAngle(t, tw);
          const nn = _v4.crossVectors(t, s).normalize();
          const fi = i / (n - 1);
          const hw = (lerp(0.038, 0.033, fi) + (i === n - 1 ? 0.004 : 0)) + extra, ht = 0.007 + extra;
          for (let k = 0; k < 4; k++) {
            const ss = k === 0 || k === 3 ? 1 : -1, ns = k < 2 ? 1 : -1;
            _v3.copy(c).addScaledVector(s, ss * hw).addScaledVector(nn, ns * ht).applyMatrix4(_m4);
            const o = (i * 4 + k) * 3; arr[o] = _v3.x; arr[o + 1] = _v3.y; arr[o + 2] = _v3.z;
          }
        }
        mesh.geometry.attributes.position.needsUpdate = true;
        if (mesh === sc.mesh) mesh.geometry.computeVertexNormals();
      };
      build(sc.mesh, 0); build(sc.omesh, 0.011);
    });
  }

  function applyMaterials() {
    const gf = glow * applied.glow;
    for (const rec of matRecs) {
      if (flashT > 0) { rec.m.emissive.copy(flashColor); rec.m.emissiveIntensity = 0.85 + (rec.glow ? rec.intensity * gf * 0.3 : 0); }
      else { rec.m.emissive.copy(rec.emissive); rec.m.emissiveIntensity = rec.glow ? rec.intensity * gf : rec.intensity; }
    }
    orbMat.color.setRGB(1, 0.702, 0.278).multiplyScalar(2.2 * Math.max(gf, 0.5));
    for (const o of orbs) {
      const s = clamp(applied.orb, 0, 1.3);
      o.visible = s > 0.01; o.scale.setScalar(Math.max(s, 1e-4));
    }
  }

  // ---------------------------------------------------------------- public API
  const hero = {
    root, joints: Object.fromEntries(Object.entries(J).map(([k, i]) => [k, joints[i]])), muzzle,
    get triangles() { return triCount; },
    get mode() { return state.mode; },
    setState(s = {}) {
      const mode = POSES[s.mode] ? s.mode : (s.mode ? 'idle' : state.mode);
      if (mode !== state.mode) {
        snap.copy(applied); blendT = 0; blendDur = BLEND[mode] ?? 0.12;
        if (mode === 'land') {
          const sp = Math.max(fin(s.speed ?? state.speed), -airMinVy, s.vel ? -fin(s.vel.y) : 0);
          impact = clamp((sp - 2) / 16, 0.08, 1);
        }
        if (mode === 'attack2' || mode === 'attack3') blendDur = 0.05;
        modeT = 0;
      }
      state.mode = mode;
      if (s.speed !== undefined) state.speed = fin(s.speed);
      if (s.vel) state.vel.set(fin(s.vel.x), fin(s.vel.y), fin(s.vel.z));
      if (s.ropeDir && s.ropeDir.lengthSq && s.ropeDir.lengthSq() > 1e-8) { ropeDir.copy(s.ropeDir).normalize(); hasRope = Number.isFinite(ropeDir.x + ropeDir.y + ropeDir.z); }
      else if ('ropeDir' in s) hasRope = false;
      if (s.wallSide !== undefined) state.wallSide = Math.sign(fin(s.wallSide));
      if (s.grounded !== undefined) state.grounded = !!s.grounded;
      if (s.t !== undefined && Number.isFinite(s.t)) { modeT = s.t; tSynced = true; }
      if (AIR.has(mode)) airMinVy = Math.min(airMinVy, state.vel.y); else if (mode !== 'land') airMinVy = 0;
      if (mode === 'land' && modeT > 0.6) airMinVy = 0;
    },
    update(dt) {
      dt = clamp(fin(dt, 1 / 60), 1e-4, 0.05);
      clock += dt;
      if (!tSynced) modeT += dt; tSynced = false;
      const yaw = computeLocals();
      if (prevYaw !== null) {
        let dy = yaw - prevYaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
        yawRate += (dy / dt - yawRate) * (1 - Math.exp(-dt / 0.12));
      }
      prevYaw = yaw;
      const m = state.mode;
      if (m === 'run' || m === 'sprint' || m === 'wallrun') {
        const f = clamp(0.9 + 0.11 * Math.max(state.speed, m === 'wallrun' ? 7 : 0), 0.9, 2.7);
        runPhase = (runPhase + dt * 2 * Math.PI * f) % (Math.PI * 2 * 1000);
      }
      live.reset();
      POSES[m](live, modeT, state);
      blendT += dt;
      if (blendT < blendDur) applied.blend(snap, live, smooth(0, 1, blendT / blendDur));
      else applied.copy(live);
      applyPose(applied);
      root.updateMatrixWorld(true);
      aimArm(dt);
      secondary(dt);
      simScarf(dt);
      if (flashT > 0) flashT -= dt;
      applyMaterials();
      return hero;
    },
    handWorld(out = new THREE.Vector3()) { return muzzle.getWorldPosition(out); },
    setGlow(i) { glow = clamp(fin(i, 1), 0, 3); applyMaterials(); },
    flash(color = 0xffffff) { flashColor.set(color); flashT = 0.08; applyMaterials(); },
  };
  applyPose(applied.reset());
  hero.update(1 / 60);
  return hero;
}

export default createHero;
