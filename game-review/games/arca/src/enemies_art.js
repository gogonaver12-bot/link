// ARCA — 잿빛 기계단 (Ash Legion) enemy art.
// Procedural, cel-shaded (MeshToonMaterial + 3-step gradient) machine enemies with
// inverted-hull outlines and magenta-red (#ff2a6d) emissive cores.
//
// Exports: createDrone, createGunship, createSentry, createBoss
// Each returns { root, update(dt, s), muzzleWorld(out, i), hitFlash(), radius,
//                breakApart(scene, impulseDir), weakPoints (boss), dispose(), ... }
//
// Geometry is built once per part (module-level cache) and shared by every instance.
// Solid parts use ONE shared vertex-coloured toon material, so a drone costs only a
// handful of draw calls. Only the glowing cores get a per-instance material clone
// (so each enemy can pulse on its own); call e.dispose() when an enemy is gone for good.

import * as THREE from 'three';

const { Vector3, Quaternion, Matrix4, Matrix3, Euler, Color, Group, Mesh, Object3D } = THREE;
const PI = Math.PI;
const TAU = PI * 2;

// ---------------------------------------------------------------------------
// Shared materials
// ---------------------------------------------------------------------------
const GRADIENT = (() => {
  const d = new Uint8Array([72, 72, 72, 255, 158, 158, 158, 255, 255, 255, 255, 255]);
  const t = new THREE.DataTexture(d, 3, 1, THREE.RGBAFormat);
  t.minFilter = THREE.NearestFilter;
  t.magFilter = THREE.NearestFilter;
  t.generateMipmaps = false;
  t.needsUpdate = true;
  return t;
})();

const CORE_COLOR = 0xff2a6d;
const SOLID = new THREE.MeshToonMaterial({ color: 0xffffff, vertexColors: true, gradientMap: GRADIENT });
SOLID.name = 'ash_solid';
const CORE_BASE = new THREE.MeshToonMaterial({
  color: CORE_COLOR, emissive: CORE_COLOR, emissiveIntensity: 2.5, gradientMap: GRADIENT,
});
CORE_BASE.name = 'ash_core';
const OUTLINE = new THREE.MeshBasicMaterial({ color: 0x0b0f1a, side: THREE.BackSide });
OUTLINE.name = 'ash_outline';
const FLASH = new THREE.MeshToonMaterial({
  color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 1.8, gradientMap: GRADIENT,
});
FLASH.name = 'ash_flash';
const ADDITIVE = new THREE.MeshBasicMaterial({
  vertexColors: true, transparent: true, blending: THREE.AdditiveBlending,
  depthWrite: false, side: THREE.DoubleSide, fog: false,
});
ADDITIVE.name = 'ash_additive';
const ROTOR_BLUR = new THREE.MeshBasicMaterial({
  color: 0xd6dce6, transparent: true, opacity: 0.14, depthWrite: false, side: THREE.DoubleSide,
});
ROTOR_BLUR.name = 'ash_rotor_blur';
const LAMP = new THREE.MeshBasicMaterial({ color: new Color(1.0, 0.86, 0.9).multiplyScalar(2.2) });
LAMP.name = 'ash_lamp';

// Palette (sRGB hex; Color() converts to linear for vertex colours)
const C = {
  ash: 0x9aa1ab,    // main armor
  ashMid: 0x737a86, // secondary plates
  ashLt: 0xc6cad0,  // trims / edge highlights
  frame: 0x3a3f4a,  // joints, frame, barrels
  deep: 0x262a32,   // recesses
  band: 0x8a2a40,   // dull crimson hazard band (non-emissive)
};

// ---------------------------------------------------------------------------
// Small math helpers
// ---------------------------------------------------------------------------
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const damp = (cur, tgt, lambda, dt) => tgt + (cur - tgt) * Math.exp(-lambda * dt);
const wrapAngle = (a) => { a = (a + PI) % TAU; if (a < 0) a += TAU; return a - PI; };
const dampAngle = (cur, tgt, lambda, dt) => cur + wrapAngle(tgt - cur) * (1 - Math.exp(-lambda * dt));
const noise = (t) => Math.sin(t * 31.7) * 0.5 + Math.sin(t * 17.3 + 2.1) * 0.3 + Math.sin(t * 53.9 + 0.7) * 0.2;
const smooth = (u) => u * u * (3 - 2 * u);
const fin = (v, d = 0) => (Number.isFinite(v) ? v : d);

const _v1 = new Vector3(), _v2 = new Vector3(), _v3 = new Vector3();
const _q1 = new Quaternion(), _q2 = new Quaternion();
const _m1 = new Matrix4(), _m2 = new Matrix4();

function aimAngles(parent, worldDir, out) {
  // returns {yaw, pitch} for a child of `parent` that faces +Z
  parent.getWorldQuaternion(_q1).invert();
  _v1.copy(worldDir).applyQuaternion(_q1);
  const h = Math.hypot(_v1.x, _v1.z);
  out.yaw = Math.atan2(_v1.x, _v1.z);
  out.pitch = -Math.atan2(_v1.y, h);
  if (!Number.isFinite(out.yaw)) out.yaw = 0;
  if (!Number.isFinite(out.pitch)) out.pitch = 0;
  return out;
}

// ---------------------------------------------------------------------------
// Geometry primitives (all non-indexed, position + normal, outward winding)
// ---------------------------------------------------------------------------
function signedVolume(g) {
  const p = g.attributes.position.array;
  let v = 0;
  for (let i = 0; i < p.length; i += 9) {
    const ax = p[i], ay = p[i + 1], az = p[i + 2];
    const bx = p[i + 3], by = p[i + 4], bz = p[i + 5];
    const cx = p[i + 6], cy = p[i + 7], cz = p[i + 8];
    v += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx);
  }
  return v / 6;
}

function flipWinding(g) {
  for (const name of ['position', 'normal']) {
    const a = g.attributes[name];
    if (!a) continue;
    const arr = a.array;
    for (let i = 0; i < arr.length; i += 9) {
      for (let k = 0; k < 3; k++) {
        const t = arr[i + 3 + k]; arr[i + 3 + k] = arr[i + 6 + k]; arr[i + 6 + k] = t;
      }
    }
    if (name === 'normal') for (let i = 0; i < arr.length; i++) arr[i] = -arr[i];
    a.needsUpdate = true;
  }
}

function prep(geo, flat = true) {
  let g = geo.index ? geo.toNonIndexed() : geo;
  if (g !== geo) geo.dispose();
  for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
  if (flat || !g.attributes.normal) g.computeVertexNormals();
  if (signedVolume(g) < 0) flipWinding(g);
  return g;
}

// Box with chamfered (bevel-like) edges and corners: 44 triangles.
// tx/tz taper the top (+Y) half, shz shifts the top along Z (wedge/rake).
function cbox(w, h, d, c = 0.05, tx = 1, tz = 1, shz = 0) {
  const hx = w / 2, hy = h / 2, hz = d / 2;
  c = Math.min(c, hx * 0.45, hy * 0.45, hz * 0.45);
  const P = (sx, sy, sz, a) => {
    let x = a === 0 ? sx * hx : sx * (hx - c);
    const y = a === 1 ? sy * hy : sy * (hy - c);
    let z = a === 2 ? sz * hz : sz * (hz - c);
    if (sy > 0) { x *= tx; z = z * tz + shz; }
    return [x, y, z];
  };
  const S = [-1, 1];
  const faces = [];
  for (const s of S) {
    faces.push([P(s, -1, -1, 0), P(s, 1, -1, 0), P(s, 1, 1, 0), P(s, -1, 1, 0)]);
    faces.push([P(-1, s, -1, 1), P(1, s, -1, 1), P(1, s, 1, 1), P(-1, s, 1, 1)]);
    faces.push([P(-1, -1, s, 2), P(1, -1, s, 2), P(1, 1, s, 2), P(-1, 1, s, 2)]);
  }
  for (const a of S) for (const b of S) {
    faces.push([P(a, b, -1, 0), P(a, b, 1, 0), P(a, b, 1, 1), P(a, b, -1, 1)]);
    faces.push([P(a, -1, b, 0), P(a, 1, b, 0), P(a, 1, b, 2), P(a, -1, b, 2)]);
    faces.push([P(-1, a, b, 1), P(1, a, b, 1), P(1, a, b, 2), P(-1, a, b, 2)]);
  }
  for (const x of S) for (const y of S) for (const z of S) faces.push([P(x, y, z, 0), P(x, y, z, 1), P(x, y, z, 2)]);

  // interior reference point (centroid of all verts)
  let cx = 0, cy = 0, cz = 0, n = 0;
  for (const f of faces) for (const p of f) { cx += p[0]; cy += p[1]; cz += p[2]; n++; }
  cx /= n; cy /= n; cz /= n;

  const pos = [], nor = [];
  const A = new Vector3(), B = new Vector3(), Cc = new Vector3(), N = new Vector3(), F = new Vector3();
  for (const f of faces) {
    F.set(0, 0, 0);
    for (const p of f) F.add(_v3.set(p[0], p[1], p[2]));
    F.multiplyScalar(1 / f.length);
    A.fromArray(f[0]); B.fromArray(f[1]); Cc.fromArray(f[2]);
    N.subVectors(B, A).cross(_v3.subVectors(Cc, A));
    if (N.lengthSq() < 1e-14 && f.length === 4) { Cc.fromArray(f[3]); N.subVectors(B, A).cross(_v3.subVectors(Cc, A)); }
    if (N.lengthSq() < 1e-14) continue;
    N.normalize();
    let ff = f;
    if (N.dot(_v3.set(F.x - cx, F.y - cy, F.z - cz)) < 0) { ff = f.slice().reverse(); N.negate(); }
    for (let i = 1; i < ff.length - 1; i++) {
      for (const p of [ff[0], ff[i], ff[i + 1]]) { pos.push(p[0], p[1], p[2]); nor.push(N.x, N.y, N.z); }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  return g;
}

const box = (w, h, d) => prep(new THREE.BoxGeometry(w, h, d));
const cyl = (rt, rb, h, seg = 8, flat = true) => prep(new THREE.CylinderGeometry(rt, rb, h, seg, 1, false), flat);
const cone = (r, h, seg = 6) => prep(new THREE.ConeGeometry(r, h, seg, 1, false));
const ico = (r, detail = 0) => prep(new THREE.IcosahedronGeometry(r, detail), detail === 0);
// thick ring (square cross-section), axis = Y
function ring(rIn, rOut, h, seg = 8) {
  const pts = [
    new THREE.Vector2(rIn, -h / 2), new THREE.Vector2(rOut, -h / 2),
    new THREE.Vector2(rOut, h / 2), new THREE.Vector2(rIn, h / 2), new THREE.Vector2(rIn, -h / 2),
  ];
  return prep(new THREE.LatheGeometry(pts, seg));
}

// ---------------------------------------------------------------------------
// Part builder: merges primitives into shared geometries per part
//   solid  : vertex-coloured toon (one draw call)
//   em[k]  : emissive buckets (per-instance material, keyed by name)
//   outline: inverted hull (BackSide), per-primitive constant-ish thickness
// ---------------------------------------------------------------------------
const PART_CACHE = new Map();

class PartBuilder {
  constructor(t) { this.t = t; this.solid = []; this.em = {}; this.outline = []; }
  add(geo, col, o = {}) {
    const p = o.p || [0, 0, 0], r = o.r || [0, 0, 0], s = o.s || [1, 1, 1];
    const m = new Matrix4().compose(
      new Vector3(p[0], p[1], p[2]),
      new Quaternion().setFromEuler(new Euler(r[0], r[1], r[2], o.order || 'XYZ')),
      new Vector3(s[0], s[1], s[2]),
    );
    if (typeof col === 'string') (this.em[col] ||= []).push({ geo, m });
    else this.solid.push({ geo, m, color: new Color(col) });
    const ol = o.ol === undefined ? true : o.ol;
    if (ol) {
      const t = typeof ol === 'number' ? ol : this.t;
      geo.computeBoundingBox();
      const bb = geo.boundingBox;
      const size = bb.getSize(new Vector3());
      const ctr = bb.getCenter(new Vector3());
      const k = new Vector3(
        1 + (2 * t) / Math.max(size.x * Math.abs(s[0]), 1e-3),
        1 + (2 * t) / Math.max(size.y * Math.abs(s[1]), 1e-3),
        1 + (2 * t) / Math.max(size.z * Math.abs(s[2]), 1e-3),
      );
      const om = m.clone()
        .multiply(new Matrix4().makeTranslation(ctr.x, ctr.y, ctr.z))
        .multiply(new Matrix4().makeScale(k.x, k.y, k.z))
        .multiply(new Matrix4().makeTranslation(-ctr.x, -ctr.y, -ctr.z));
      this.outline.push({ geo, m: om });
    }
    return this;
  }
}

function mergeList(list, withColor) {
  if (!list.length) return null;
  let n = 0;
  for (const it of list) n += it.geo.attributes.position.count;
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3);
  const col = withColor ? new Float32Array(n * 3) : null;
  const nm = new Matrix3(), v = new Vector3(), nn = new Vector3();
  const order = [0, 1, 2], flipOrder = [0, 2, 1];
  let o = 0;
  for (const it of list) {
    const P = it.geo.attributes.position, N = it.geo.attributes.normal;
    nm.getNormalMatrix(it.m);
    const ord = it.m.determinant() < 0 ? flipOrder : order;
    for (let i = 0; i < P.count; i += 3) {
      for (let k = 0; k < 3; k++) {
        const j = i + ord[k];
        v.fromBufferAttribute(P, j).applyMatrix4(it.m);
        nn.fromBufferAttribute(N, j).applyMatrix3(nm).normalize();
        pos[o * 3] = v.x; pos[o * 3 + 1] = v.y; pos[o * 3 + 2] = v.z;
        nor[o * 3] = nn.x; nor[o * 3 + 1] = nn.y; nor[o * 3 + 2] = nn.z;
        if (col) { col[o * 3] = it.color.r; col[o * 3 + 1] = it.color.g; col[o * 3 + 2] = it.color.b; }
        o++;
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  if (col) g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.computeBoundingSphere();
  g.computeBoundingBox();
  return g;
}

function definePart(key, outlineT, fn) {
  let part = PART_CACHE.get(key);
  if (part) return part;
  const b = new PartBuilder(outlineT);
  fn(b);
  const used = new Set();
  for (const it of b.solid) used.add(it.geo);
  for (const k in b.em) for (const it of b.em[k]) used.add(it.geo);
  part = {
    solid: mergeList(b.solid, true),
    em: Object.fromEntries(Object.entries(b.em).map(([k, l]) => [k, mergeList(l, false)])),
    outline: mergeList(b.outline, false),
  };
  for (const g of used) g.dispose();
  PART_CACHE.set(key, part);
  return part;
}

// Shared one-off geometries
let _shared = null;
function shared() {
  if (_shared) return _shared;
  const glow = ico(1, 1);
  const glowLo = ico(1, 0);
  const disc = new THREE.CircleGeometry(0.145, 10).rotateX(-PI / 2);
  _shared = {
    glow,
    glowLo,
    rotorDisc: disc,
    searchCone: additiveCone(2.8, 15, 16, new Color(0.42, 0.16, 0.26), 1.4),
    flame: additiveCone(0.3, 1.3, 10, new Color(1.0, 0.16, 0.42), 1.2),
    beamHalo: additiveDisc(1.0, 16, new Color(1.0, 0.2, 0.45)),
  };
  return _shared;
}

// open cone, apex at origin, opening along +Z, vertex-colour fade from apex to rim
function additiveCone(r, h, seg, color, power) {
  const g = new THREE.ConeGeometry(r, h, seg, 4, true);
  g.translate(0, -h / 2, 0);
  g.rotateX(-PI / 2);
  const P = g.attributes.position;
  const cols = new Float32Array(P.count * 3);
  for (let i = 0; i < P.count; i++) {
    const z = P.getZ(i);
    const f = Math.pow(clamp(1 - z / h, 0, 1), power);
    cols[i * 3] = color.r * f; cols[i * 3 + 1] = color.g * f; cols[i * 3 + 2] = color.b * f;
  }
  g.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  g.deleteAttribute('uv');
  return g;
}

function additiveDisc(r, seg, color) {
  const g = new THREE.CircleGeometry(r, seg);
  const P = g.attributes.position;
  const cols = new Float32Array(P.count * 3);
  for (let i = 0; i < P.count; i++) {
    const d = Math.hypot(P.getX(i), P.getY(i)) / r;
    const f = Math.pow(clamp(1 - d, 0, 1), 1.6);
    cols[i * 3] = color.r * f; cols[i * 3 + 1] = color.g * f; cols[i * 3 + 2] = color.b * f;
  }
  g.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  g.deleteAttribute('uv');
  return g;
}

// ---------------------------------------------------------------------------
// Rig: per-instance bookkeeping shared by all enemy types
// ---------------------------------------------------------------------------
const STATES = new Set(['idle', 'alert', 'attack', 'charge', 'stagger', 'dead']);

class Rig {
  constructor(type, radius) {
    this.type = type;
    this.radius = radius;
    this.root = new Group();
    this.root.name = 'ash_' + type;
    this.rig = new Group();          // inner group: bob / tilt / shake (root stays game-owned)
    this.rig.name = type + '_rig';
    this.root.add(this.rig);
    this.flash = [];                 // meshes swapped to FLASH on hit
    this.flashT = 0;
    this.pieces = [];                // groups detached on breakApart (children first)
    this.muzzles = [];
    this.ownMats = [];
    this.state = 'idle';
    this.stateT = 0;
    this.clock = 0;
    this.charge = 0;                 // 0..1 charge level
    this.chargePhase = 0;
    this.pulse = 0;
    this.prev = new Vector3();
    this.hasPrev = false;
    this.vel = new Vector3();        // smoothed world velocity
    this.localVel = new Vector3();   // velocity in root space
    this.broken = null;
  }

  core(intensity = 2.5) {
    const m = CORE_BASE.clone();
    m.emissiveIntensity = intensity;
    this.ownMats.push(m);
    return m;
  }

  mount(part, parent, em, pos) {
    const g = new Group();
    if (part.solid) { const m = new Mesh(part.solid, SOLID); g.add(m); this.flash.push(m); }
    for (const k in part.em) {
      const mat = em[k] || em.core;
      const m = new Mesh(part.em[k], mat);
      m.name = k;
      g.add(m); this.flash.push(m);
      g.userData[k] = m;
    }
    if (part.outline) { const m = new Mesh(part.outline, OUTLINE); m.name = 'outline'; g.add(m); }
    if (pos) g.position.set(pos[0], pos[1], pos[2]);
    parent.add(g);
    return g;
  }

  muzzle(parent, x, y, z) {
    const o = new Object3D();
    o.position.set(x, y, z);
    parent.add(o);
    this.muzzles.push(o);
    return o;
  }

  tick(dt, s) {
    this.clock += dt;
    const st = STATES.has(s.state) ? s.state : 'idle';
    if (st !== this.state) { this.state = st; this.stateT = 0; } else this.stateT += dt;

    // charge level and accelerating pulse (phase integrated so frequency can ramp smoothly)
    if (st === 'charge') {
      this.charge = Math.min(1, this.stateT / 1.6);
      const f = 2 + this.charge * this.charge * 12; // Hz: 2 -> 14
      this.chargePhase += TAU * f * dt;
    } else {
      this.charge = damp(this.charge, 0, 8, dt);
      this.chargePhase += TAU * 1.2 * dt;
    }
    this.chargePhase %= TAU * 1000;
    this.pulse = 0.5 + 0.5 * Math.sin(this.chargePhase);

    // hit flash timer
    if (this.flashT > 0) {
      this.flashT -= dt;
      if (this.flashT <= 0) this._restoreFlash();
    }

    // measured velocity (for tilt / foot planting)
    this.root.getWorldPosition(_v1);
    if (this.hasPrev && dt > 1e-5) {
      _v2.subVectors(_v1, this.prev).divideScalar(dt);
      if (_v2.lengthSq() > 60 * 60 || !Number.isFinite(_v2.x + _v2.y + _v2.z)) _v2.set(0, 0, 0);
      this.vel.lerp(_v2, 1 - Math.exp(-10 * dt));
    }
    this.prev.copy(_v1);
    this.hasPrev = true;
    this.root.getWorldQuaternion(_q2).invert();
    this.localVel.copy(this.vel).applyQuaternion(_q2);
  }

  coreLevel(base) {
    const st = this.state, k = this.stateT, t = this.clock;
    switch (st) {
      case 'alert': return base * (1.0 + 0.1 * Math.sin(t * 5));
      case 'attack': return base * 1.25;
      case 'charge': return base * (1 + 1.5 * this.charge) * (0.5 + 0.5 * this.pulse);
      case 'stagger': return base * (0.35 + 0.65 * Math.abs(noise(t * 1.3)));
      case 'dead': return base * 0.6 * Math.max(0, 1 - k * 1.2);
      default: return base * (0.82 + 0.12 * Math.sin(t * 1.8));
    }
  }

  shake(amp) {
    // apply after the rig pose has been set this frame
    const t = this.clock;
    this.rig.position.x += noise(t * 1.1) * amp;
    this.rig.position.y += noise(t * 1.3 + 4) * amp * 0.6;
    this.rig.position.z += noise(t * 0.9 + 9) * amp;
    this.rig.rotation.x += noise(t * 1.2 + 2) * amp * 0.8;
    this.rig.rotation.z += noise(t * 1.4 + 7) * amp * 0.8;
  }

  hitFlash() {
    if (this.broken) return;
    if (this.flashT <= 0) {
      for (const m of this.flash) { m.userData.baseMat = m.material; m.material = FLASH; }
    }
    this.flashT = 0.08;
  }

  _restoreFlash() {
    this.flashT = 0;
    for (const m of this.flash) if (m.userData.baseMat) { m.material = m.userData.baseMat; m.userData.baseMat = null; }
  }

  muzzleWorld(out, i = 0) {
    const n = this.muzzles.length;
    const o = this.muzzles[((i | 0) % n + n) % n];
    return o.getWorldPosition(out || new Vector3());
  }

  dispose() {
    for (const m of this.ownMats) m.dispose();
  }

  breakApart(scene, impulseDir, cfg) {
    if (this.broken) return this.broken;
    this._restoreFlash();
    this.root.updateWorldMatrix(true, true);
    const center = new Vector3();
    this.root.localToWorld(center.copy(cfg.center || _v3.set(0, 0, 0)));
    const dir = new Vector3();
    if (impulseDir && Number.isFinite(impulseDir.x + impulseDir.y + impulseDir.z) && impulseDir.lengthSq() > 1e-8) {
      dir.copy(impulseDir).normalize();
    }
    const list = [];
    for (const p of this.pieces.slice(0, 12)) {
      if (!p.parent) continue;
      scene.attach(p);
      const wp = p.getWorldPosition(new Vector3());
      const out = wp.clone().sub(center);
      if (out.lengthSq() < 1e-6) out.set(Math.random() - 0.5, 0.5, Math.random() - 0.5);
      out.normalize();
      const v = new Vector3()
        .addScaledVector(dir, cfg.impulse * (0.6 + Math.random() * 0.7))
        .addScaledVector(out, cfg.spread * (0.5 + Math.random()))
        .add(_v3.set(0, cfg.up * (0.5 + Math.random()), 0));
      const axis = new Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5);
      if (axis.lengthSq() < 1e-6) axis.set(0, 1, 0);
      axis.normalize();
      list.push({ obj: p, v, axis, spin: cfg.spin * (0.5 + Math.random()), scale: p.scale.clone() });
    }
    this.root.visible = false;
    for (const m of this.ownMats) m.emissiveIntensity *= 0.5;
    const ownMats = this.ownMats;
    const dq = new Quaternion();
    const debris = {
      done: false,
      t: 0,
      pieces: list.map((d) => d.obj),
      update(dt) {
        if (debris.done) return true;
        dt = clamp(fin(dt), 0, 0.1);
        debris.t += dt;
        const t = debris.t;
        for (const d of list) {
          d.v.y -= 22 * dt;
          d.obj.position.addScaledVector(d.v, dt);
          dq.setFromAxisAngle(d.axis, d.spin * dt);
          d.obj.quaternion.premultiply(dq);
          const f = t > 2.5 ? Math.max(0.001, 1 - (t - 2.5) / 0.5) : 1;
          d.obj.scale.copy(d.scale).multiplyScalar(f);
        }
        for (const m of ownMats) m.emissiveIntensity = damp(m.emissiveIntensity, 0, 2.5, dt);
        if (t >= 3.0) {
          for (const d of list) if (d.obj.parent) d.obj.parent.remove(d.obj);
          for (const m of ownMats) m.dispose();
          debris.done = true;
        }
        return debris.done;
      },
    };
    this.broken = debris;
    return debris;
  }

  api(extra) {
    const R = this;
    return Object.assign({
      type: R.type,
      root: R.root,
      radius: R.radius,
      muzzleWorld: (out, i = 0) => R.muzzleWorld(out, i),
      hitFlash: () => R.hitFlash(),
      dispose: () => R.dispose(),
      get state() { return R.state; },
      get muzzleCount() { return R.muzzles.length; },
    }, extra);
  }
}

function normState(s) {
  return s || {};
}

// ===========================================================================
// 모기 드론 — Mosquito Drone (1.2 m)
// ===========================================================================
const DRONE_DUCTS = [[0.42, 0.03, 0.27], [-0.42, 0.03, 0.27], [0.42, 0.03, -0.27], [-0.42, 0.03, -0.27]];

function droneParts() {
  const T = 0.02;
  const body = definePart('drone_body', T, (b) => {
    b.add(cbox(0.42, 0.24, 0.56, 0.05, 0.78, 0.82), C.ash);                                     // hull
    b.add(box(0.28, 0.05, 0.34), C.ashMid, { p: [0, 0.135, -0.04], r: [-0.06, 0, 0], ol: false }); // dorsal plate
    b.add(box(0.008, 0.006, 0.26), C.deep, { p: [0.07, 0.163, -0.04], r: [-0.06, 0, 0], ol: false });     // panel lines
    b.add(box(0.008, 0.006, 0.18), C.deep, { p: [-0.045, 0.163, -0.08], r: [-0.06, 0, 0], ol: false });
    b.add(cbox(0.24, 0.1, 0.22, 0.03, 1.1, 1), C.frame, { p: [0, -0.13, 0.09] });                // chin
    b.add(ring(0.08, 0.115, 0.07, 6), C.frame, { p: [0, 0, 0.268], r: [PI / 2, 0, 0], ol: false }); // eye socket
    b.add(ico(0.085, 1), 'core', { p: [0, 0, 0.272], ol: false });                                   // eye core
    b.add(box(0.32, 0.045, 0.12), C.ashLt, { p: [0, 0.1, 0.235], r: [0.32, 0, 0], ol: false }); // brow visor
    for (const D of DRONE_DUCTS) {
      const ax = Math.sign(D[0]) * 0.13, az = Math.sign(D[2]) * 0.12;
      const dx = D[0] - ax, dz = D[2] - az;
      const len = Math.hypot(dx, dz);
      b.add(box(len, 0.045, 0.065), C.ashMid, { p: [(ax + D[0]) / 2, 0.01, (az + D[2]) / 2], r: [0, Math.atan2(-dz, dx), 0] });
      b.add(ring(0.145, 0.18, 0.075, 6), C.ash, { p: D, r: [0, PI / 6, 0] });                    // hex duct
      b.add(box(0.29, 0.014, 0.02), C.frame, { p: [D[0], D[1] - 0.02, D[2]], r: [0, Math.sign(D[0] * D[2]) * PI / 4, 0], ol: false });
      b.add(box(0.045, 0.04, 0.045), C.frame, { p: [D[0], D[1] - 0.012, D[2]], ol: false });     // motor
    }
    b.add(cone(0.035, 0.32, 5), C.frame, { p: [0, 0.01, -0.42], r: [-PI / 2, 0, 0], ol: false });   // stinger
    b.add(box(0.02, 0.11, 0.14), C.ashMid, { p: [0, 0.15, -0.2], r: [-0.35, 0, 0], ol: false }); // tail fin
    b.add(cyl(0.006, 0.006, 0.22, 4), C.frame, { p: [-0.13, 0.22, -0.12], r: [0, 0, 0.25], ol: false }); // antenna (left)
    b.add(ico(0.016, 0), 'core', { p: [-0.157, 0.327, -0.12], ol: false });
    b.add(box(0.07, 0.06, 0.11), C.ashLt, { p: [0.215, 0.05, 0.12], ol: false });            // sensor pod (right)
    b.add(box(0.074, 0.016, 0.03), C.band, { p: [0.215, 0.05, 0.085], ol: false });
    b.add(ico(0.014, 0), 'core', { p: [0.215, 0.05, 0.178], ol: false });
  });
  const rotor = definePart('drone_rotor', T, (b) => {
    b.add(box(0.13, 0.008, 0.04), C.ashMid, { p: [0.072, 0, 0], r: [0.3, 0, 0], ol: false });
    b.add(box(0.13, 0.008, 0.04), C.ashMid, { p: [-0.072, 0, 0], r: [-0.3, 0, 0], ol: false });
    b.add(box(0.04, 0.03, 0.04), C.frame, { r: [0, PI / 4, 0], ol: false });
  });
  const gunYaw = definePart('drone_gun_yaw', T, (b) => {
    b.add(box(0.09, 0.06, 0.09), C.frame, { ol: false });
  });
  const gunPitch = definePart('drone_gun_pitch', T, (b) => {
    b.add(cbox(0.065, 0.06, 0.13, 0.018), C.ashMid, { p: [0, 0, 0.05] });
    b.add(cyl(0.013, 0.016, 0.15, 6), C.frame, { p: [0, 0, 0.18], r: [PI / 2, 0, 0], ol: false });
    b.add(box(0.01, 0.03, 0.05), C.band, { p: [0.034, 0, 0.04], ol: false });
  });
  return { body, rotor, gunYaw, gunPitch };
}

export function createDrone() {
  const P = droneParts();
  const SH = shared();
  const R = new Rig('drone', 0.65);
  const core = R.core(2.5);
  const em = { core };

  const body = R.mount(P.body, R.rig, em);
  const rotors = DRONE_DUCTS.map((d) => {
    const g = R.mount(P.rotor, R.rig, em, [d[0], d[1] + 0.006, d[2]]);
    const disc = new Mesh(SH.rotorDisc, ROTOR_BLUR);
    disc.position.y = 0.004;
    g.add(disc);
    return g;
  });
  const gunYaw = R.mount(P.gunYaw, R.rig, em, [0, -0.2, 0.07]);
  const gunPitch = R.mount(P.gunPitch, gunYaw, em, [0, -0.035, 0]);
  const glow = new Mesh(SH.glowLo, core);
  glow.position.set(0, 0, 0.262);
  glow.visible = false;
  gunPitch.add(glow);
  R.flash.push(glow);
  R.muzzle(gunPitch, 0, 0, 0.27);
  R.pieces = [...rotors, gunPitch, gunYaw, body];

  const phase = Math.random() * 100;
  let rotorAng = Math.random() * TAU, rotorSpeed = 28, tiltX = 0, tiltZ = 0;
  const aim = { yaw: 0, pitch: 0.2 };
  let yaw = 0, pitch = 0.2;

  function update(dt, s) {
    if (R.broken) return;
    s = normState(s);
    dt = clamp(fin(dt), 0, 0.1);
    R.tick(dt, s);
    const st = R.state, k = R.stateT, t = R.clock + phase;

    // rotors
    const tgt = st === 'dead' ? 0 : st === 'idle' ? 28 : st === 'stagger' ? 16 + 12 * Math.abs(noise(t)) : 42;
    rotorSpeed = damp(rotorSpeed, tgt, st === 'dead' ? 1.2 : 6, dt);
    rotorAng = (rotorAng + rotorSpeed * dt) % (TAU * 64);
    for (let i = 0; i < 4; i++) rotors[i].rotation.y = (i === 0 || i === 3 ? 1 : -1) * rotorAng + i;

    // hover + tilt into motion
    const bob = st === 'idle' ? 0.05 : 0.035;
    const lv = R.localVel;
    const moving = Math.abs(lv.x) + Math.abs(lv.z) > 0.05;
    const fwd = moving ? lv.z : fin(s.speed);
    tiltX = damp(tiltX, clamp(fwd * 0.035, -0.45, 0.45), 5, dt);
    tiltZ = damp(tiltZ, clamp(-(moving ? lv.x : 0) * 0.035, -0.45, 0.45), 5, dt);
    R.rig.position.set(0, Math.sin(t * 2.6) * bob + Math.sin(t * 1.3) * bob * 0.4, 0);
    R.rig.rotation.set(tiltX + Math.sin(t * 1.7) * 0.03, 0, tiltZ + Math.sin(t * 2.1) * 0.03);
    if (st === 'dead') {
      const d = Math.min(k, 1.5);
      R.rig.rotation.x += d * 0.5;
      R.rig.rotation.z += d * 0.9;
      R.rig.position.y -= d * d * 0.6;
    }

    // gun tracking
    if (s.aimDir && st !== 'dead') aimAngles(gunYaw.parent, s.aimDir, aim);
    else { aim.yaw = Math.sin(t * 0.4) * 0.6; aim.pitch = 0.25; }
    const lam = st === 'idle' ? 3 : 9;
    yaw = dampAngle(yaw, aim.yaw, lam, dt);
    pitch = damp(pitch, clamp(aim.pitch, -0.5, 1.35), lam, dt);
    gunYaw.rotation.y = yaw;
    gunPitch.rotation.x = pitch;
    const rec = st === 'attack' ? Math.pow(Math.max(0, Math.sin(k * TAU * 4)), 6) * 0.025 : 0;
    gunPitch.position.z = -rec;

    // glow
    core.emissiveIntensity = R.coreLevel(2.5);
    if (R.charge > 0.02) {
      glow.visible = true;
      glow.scale.setScalar(0.008 + R.charge * 0.022 + R.pulse * 0.006 * R.charge);
    } else glow.visible = false;

    if (st === 'stagger') R.shake(0.045 * Math.max(0.3, 1 - k * 1.5));
  }

  return R.api({
    update,
    weakPoints: null,
    centerOffset: new Vector3(0, 0, 0),
    breakApart: (scene, dir) => R.breakApart(scene, dir, { impulse: 7, spread: 4, up: 4, spin: 10 }),
  });
}

// ===========================================================================
// 망치 함선 — Hammer Gunship (4 m)
// ===========================================================================
function gunshipParts() {
  const T = 0.035;
  const hammer = definePart('gs_hammer', T, (b) => {
    b.add(cbox(2.3, 0.75, 1.0, 0.12, 0.92, 0.85, -0.04), C.ashMid, { p: [0, 0.05, 1.45] });
    b.add(cbox(2.1, 0.5, 0.16, 0.05), C.frame, { p: [0, 0.0, 1.98] });
    b.add(cbox(1.05, 0.09, 0.06, 0.02), 'core', { p: [0.05, 0.13, 2.06], ol: false });         // visor slit
    b.add(ico(0.12, 1), 'core', { p: [-0.64, -0.07, 2.04], ol: false });                       // big eye (left)
    b.add(ico(0.075, 1), 'core', { p: [0.68, -0.09, 2.04], ol: false });
    b.add(ico(0.045, 0), 'core', { p: [0.84, 0.05, 2.04], ol: false });
    b.add(ring(0.12, 0.17, 0.08, 8), C.deep, { p: [-0.64, -0.07, 2.04], r: [PI / 2, 0, 0], ol: false });
    b.add(cbox(0.55, 0.16, 0.9, 0.05), C.ashLt, { p: [-0.75, 0.46, 1.42], r: [0.05, 0, 0.05], ol: false }); // hammer top plates
    b.add(cbox(0.55, 0.16, 0.9, 0.05), C.ash, { p: [0.75, 0.46, 1.42], r: [0.05, 0, -0.05], ol: false });
    b.add(box(0.22, 0.02, 0.5), C.band, { p: [-0.75, 0.545, 1.4], r: [0.05, 0, 0.05], ol: false });
    b.add(cbox(0.2, 0.6, 0.85, 0.05), C.ash, { p: [1.17, 0.02, 1.45] });                       // hammer end caps
    b.add(cbox(0.2, 0.6, 0.85, 0.05), C.ash, { p: [-1.17, 0.02, 1.45] });
  });
  const fuselage = definePart('gs_fuselage', T, (b) => {
    b.add(cbox(1.3, 0.9, 2.8, 0.14, 0.85, 0.9), C.ash, { p: [0, 0, -0.2] });
    b.add(cbox(0.9, 0.25, 2.0, 0.08), C.frame, { p: [0, -0.52, -0.1] });                        // belly
    for (const x of [-1, 1]) {
      b.add(box(0.01, 0.04, 1.9), C.deep, { p: [x * 0.655, 0.12, -0.25], ol: false });           // panel lines
      b.add(box(0.01, 0.3, 0.02), C.deep, { p: [x * 0.655, 0.0, 0.3], ol: false });
      b.add(cbox(1.0, 0.24, 0.5, 0.05, 1, 0.8), C.frame, { p: [x * 1.05, 0.0, 0.5] });             // sponson pylon
    }
    b.add(ico(0.17, 1), C.deep, { p: [-0.36, 0.5, 0.85], ol: false });                           // sensor dome (left)
    b.add(ico(0.06, 0), 'core', { p: [-0.36, 0.55, 0.99], ol: false });
    b.add(cyl(0.02, 0.02, 0.8, 4), C.frame, { p: [0.4, 0.85, -0.6], r: [-0.3, 0, 0], ol: false }); // antenna (right)
    b.add(box(0.12, 0.06, 0.06), C.ashLt, { p: [0.4, 1.23, -0.72], ol: false });
    for (const x of [-1, 1]) b.add(cyl(0.1, 0.12, 0.08, 6), C.deep, { p: [x * 0.3, -0.66, -0.6], ol: false }); // lift pads
    b.add(cyl(0.07, 0.07, 0.03, 6), 'core', { p: [-0.3, -0.71, -0.6], ol: false });
    b.add(cyl(0.07, 0.07, 0.03, 6), 'core', { p: [0.3, -0.71, -0.6], ol: false });
  });
  const plates = definePart('gs_plates', T, (b) => {
    const zs = [0.62, -0.15, -0.92];
    zs.forEach((z, i) => {
      b.add(cbox(1.0 - i * 0.06, 0.12, 0.82, 0.04, 0.95, 1), C.ash, { p: [0, 0.5 + (i === 1 ? 0.02 : 0), z], r: [-0.07, 0, 0] });
      b.add(box(1.0 - i * 0.06, 0.035, 0.06), C.ashLt, { p: [0, 0.57, z + 0.39], r: [-0.07, 0, 0], ol: false });
    });
    b.add(box(0.12, 0.02, 0.5), C.band, { p: [0.3, 0.575, -0.15], r: [-0.07, 0, 0], ol: false });
  });
  const skirt = definePart('gs_skirt', T, (b) => {
    b.add(cbox(0.12, 0.6, 1.8, 0.04, 1, 0.9), C.ashMid, {});
    b.add(box(0.02, 0.02, 1.5), C.deep, { p: [0.065, 0.12, 0], ol: false });
    b.add(box(0.02, 0.18, 0.04), C.deep, { p: [0.065, -0.05, 0.35], ol: false });
  });
  const engine = definePart('gs_engine', T, (b) => {
    b.add(cyl(0.42, 0.46, 0.55, 8), C.frame, { r: [PI / 2, 0, 0] });
    b.add(ring(0.28, 0.47, 0.22, 8), C.ashMid, { p: [0, 0, -0.32], r: [PI / 2, 0, 0] });
    b.add(cyl(0.29, 0.29, 0.05, 8), 'core', { p: [0, 0, -0.36], r: [PI / 2, 0, 0], ol: false });
    for (const x of [-1, 1]) b.add(cbox(0.08, 0.55, 0.6, 0.03, 1, 0.6, -0.1), C.ashMid, { p: [x * 0.45, 0.62, 0.15], r: [0, 0, -x * 0.35] }); // fins
    b.add(box(0.5, 0.06, 0.08), C.band, { p: [0, 0.44, -0.2], ol: false });
  });
  const cannonMount = definePart('gs_cannon_mount', T, (b) => {
    b.add(cyl(0.24, 0.28, 0.22, 8), C.frame, {});
  });
  const cannon = definePart('gs_cannon', T, (b) => {
    b.add(cbox(0.5, 0.5, 1.05, 0.09, 0.85, 0.9), C.ash, { p: [0, 0, 0.1] });
    b.add(cbox(0.3, 0.14, 0.7, 0.04), C.ashLt, { p: [0, 0.3, 0.0], ol: false });
    b.add(cyl(0.1, 0.13, 1.2, 8), C.frame, { p: [0, 0, 0.98], r: [PI / 2, 0, 0] });
    b.add(cbox(0.3, 0.3, 0.24, 0.06), C.ashMid, { p: [0, 0, 1.58] });
    b.add(box(0.32, 0.05, 0.05), C.deep, { p: [0, 0, 1.66], ol: false });
    b.add(cbox(0.03, 0.22, 0.46, 0.01), 'core', { p: [0.255, 0, 0.14], ol: false });             // heat slits
    b.add(cbox(0.03, 0.22, 0.46, 0.01), 'core', { p: [-0.255, 0, 0.14], ol: false });
    b.add(box(0.52, 0.06, 0.12), C.band, { p: [0, 0.2, -0.25], ol: false });
  });
  const lamp = definePart('gs_lamp', T, (b) => {
    b.add(cyl(0.16, 0.2, 0.28, 8), C.frame, { p: [0, 0, 0.05], r: [PI / 2, 0, 0] });
    b.add(ring(0.13, 0.18, 0.05, 8), C.ashLt, { p: [0, 0, 0.2], r: [PI / 2, 0, 0], ol: false });
  });
  return { hammer, fuselage, plates, skirt, engine, cannonMount, cannon, lamp };
}

export function createGunship() {
  const P = gunshipParts();
  const SH = shared();
  const R = new Rig('gunship', 2.2);
  const core = R.core(2.5);
  const cannonCore = R.core(1.4);
  const em = { core };
  const emCannon = { core: cannonCore };

  const fuselage = R.mount(P.fuselage, R.rig, em);
  const hammer = R.mount(P.hammer, R.rig, em);
  const plates = R.mount(P.plates, R.rig, em);
  const skirtL = R.mount(P.skirt, R.rig, em, [-0.72, -0.05, -0.1]);
  skirtL.rotation.z = -0.08;
  const skirtR = R.mount(P.skirt, R.rig, em, [0.72, -0.05, -0.1]);
  skirtR.rotation.set(0, PI, 0.08);
  const engine = R.mount(P.engine, R.rig, em, [0, 0, -1.75]);

  const flame = new Mesh(SH.flame, ADDITIVE);
  flame.position.set(0, 0, -0.38);
  flame.rotation.y = PI;
  engine.add(flame);

  const cannons = [-1, 1].map((x, i) => {
    const mount = R.mount(P.cannonMount, R.rig, em, [x * 1.68, 0.0, 0.5]);
    const pitch = R.mount(P.cannon, mount, emCannon, [0, -0.02, 0]);
    const glow = new Mesh(SH.glow, core);
    glow.position.set(0, 0, 1.72);
    glow.visible = false;
    pitch.add(glow);
    R.flash.push(glow);
    R.muzzle(pitch, 0, 0, 1.74);
    return { mount, pitch, glow, x, yaw: 0, p: 0, rec: 0, side: i };
  });

  const lampYaw = new Group();
  lampYaw.position.set(0, -0.42, 1.5);
  R.rig.add(lampYaw);
  const lamp = R.mount(P.lamp, lampYaw, em);
  const lens = new Mesh(SH.glow, LAMP);
  lens.scale.set(0.13, 0.13, 0.03);
  lens.position.z = 0.21;
  lamp.add(lens);
  const cone = new Mesh(SH.searchCone, ADDITIVE);
  cone.position.z = 0.22;
  lamp.add(cone);

  R.pieces = [cannons[0].pitch, cannons[1].pitch, lamp, hammer, plates, skirtL, skirtR, engine, fuselage, cannons[0].mount];

  const phase = Math.random() * 100;
  const aim = { yaw: 0, pitch: 0 };
  let tiltX = 0, tiltZ = 0, lampY = 0, lampP = 0.5;

  function update(dt, s) {
    if (R.broken) return;
    s = normState(s);
    dt = clamp(fin(dt), 0, 0.1);
    R.tick(dt, s);
    const st = R.state, k = R.stateT, t = R.clock + phase;

    // heavy hover
    const lv = R.localVel;
    const moving = Math.abs(lv.x) + Math.abs(lv.z) > 0.05;
    const fwd = moving ? lv.z : fin(s.speed);
    tiltX = damp(tiltX, clamp(fwd * 0.02, -0.25, 0.25), 2.5, dt);
    tiltZ = damp(tiltZ, clamp(-(moving ? lv.x : 0) * 0.02, -0.3, 0.3), 2.5, dt);
    R.rig.position.set(0, Math.sin(t * 1.4) * 0.09 + Math.sin(t * 0.63) * 0.05, 0);
    R.rig.rotation.set(tiltX + Math.sin(t * 0.9) * 0.015, Math.sin(t * 0.37) * 0.02, tiltZ + Math.sin(t * 1.1) * 0.02);
    if (st === 'dead') {
      const d = Math.min(k, 2);
      R.rig.rotation.x += d * 0.25;
      R.rig.rotation.z -= d * 0.35;
      R.rig.position.y -= d * d * 0.5;
    }

    // cannons
    for (const c of cannons) {
      if (s.aimDir && st !== 'dead') aimAngles(c.mount.parent, s.aimDir, aim);
      else { aim.yaw = Math.sin(t * 0.3 + c.side) * 0.15; aim.pitch = 0.15; }
      const lam = st === 'idle' ? 1.5 : 4;
      c.yaw = dampAngle(c.yaw, clamp(wrapAngle(aim.yaw), -0.9, 0.9), lam, dt);
      c.p = damp(c.p, clamp(aim.pitch, -0.6, 1.0), lam, dt);
      c.mount.rotation.y = c.yaw;
      c.pitch.rotation.x = c.p;
      // alternating recoil while attacking (2 Hz per side)
      const ph = k * 2 + c.side * 0.5;
      c.rec = st === 'attack' ? Math.pow(1 - (ph % 1), 5) * 0.18 : damp(c.rec, 0, 10, dt);
      c.pitch.position.z = -c.rec;
      if (R.charge > 0.02) {
        c.glow.visible = true;
        c.glow.scale.setScalar(0.03 + R.charge * 0.11 + R.pulse * 0.03 * R.charge);
      } else c.glow.visible = false;
    }

    // searchlight: sweeps when idle, locks on otherwise
    if (s.aimDir && st !== 'dead' && st !== 'idle') aimAngles(lampYaw.parent, s.aimDir, aim);
    else { aim.yaw = Math.sin(t * 0.45) * 0.7; aim.pitch = 0.75 + Math.sin(t * 0.31) * 0.2; }
    lampY = dampAngle(lampY, clamp(wrapAngle(aim.yaw), -1.3, 1.3), 3, dt);
    lampP = damp(lampP, clamp(aim.pitch, -0.2, 1.4), 3, dt);
    lampYaw.rotation.y = lampY;
    lamp.rotation.x = lampP;
    cone.visible = st !== 'dead';
    const coneFlick = st === 'stagger' ? 0.5 + 0.5 * Math.abs(noise(t * 2)) : 1;
    cone.scale.set(coneFlick, coneFlick, 1);

    // thruster flame
    const spd = Math.hypot(lv.x, lv.z) || fin(s.speed);
    const fl = st === 'dead' ? 0.001 : 0.75 + Math.min(spd, 20) * 0.04 + 0.12 * Math.abs(noise(t * 1.7));
    flame.scale.set(1, 1, fl);
    flame.visible = st !== 'dead';

    core.emissiveIntensity = R.coreLevel(2.5);
    cannonCore.emissiveIntensity = st === 'dead' ? core.emissiveIntensity * 0.5
      : 1.2 + R.charge * 3.5 * (0.6 + 0.4 * R.pulse) + (st === 'attack' ? 1.0 : 0);

    if (st === 'stagger') R.shake(0.09 * Math.max(0.3, 1 - k * 1.3));
  }

  return R.api({
    update,
    weakPoints: null,
    centerOffset: new Vector3(0, 0, 0),
    breakApart: (scene, dir) => R.breakApart(scene, dir, { impulse: 6, spread: 3.5, up: 4, spin: 5 }),
  });
}

// ===========================================================================
// 가시 포탑 — Thorn Sentry (2 m, rooftop)
// ===========================================================================
function sentryParts() {
  const T = 0.03;
  const base = definePart('st_base', T, (b) => {
    b.add(cyl(0.55, 0.66, 0.32, 6), C.frame, { p: [0, 0.16, 0], r: [0, PI / 6, 0] });
    for (let i = 0; i < 4; i++) {
      const a = i * PI / 2 + PI / 4;
      b.add(cbox(0.18, 0.34, 0.5, 0.04, 0.6, 0.7, -0.08), C.ashMid, {
        p: [Math.sin(a) * 0.62, 0.13, Math.cos(a) * 0.62], r: [0.35, a, 0], order: 'YXZ',
      });
    }
    b.add(box(0.3, 0.04, 0.12), C.band, { p: [0.35, 0.33, 0.25], r: [0, 0.6, 0], ol: false });
  });
  const column = definePart('st_column', T, (b) => {
    b.add(cyl(0.24, 0.3, 0.62, 8), C.ashMid, { p: [0, 0.31, 0] });
    b.add(ring(0.27, 0.42, 0.1, 8), C.frame, { p: [0, 0.62, 0] });
    b.add(box(0.08, 0.5, 0.08), C.frame, { p: [-0.28, 0.3, -0.06], ol: false });                   // conduit
    b.add(cyl(0.305, 0.305, 0.06, 8), C.band, { p: [0, 0.18, 0], ol: false });
  });
  const turret = definePart('st_turret', T, (b) => {
    b.add(cbox(0.82, 0.56, 0.92, 0.1, 0.78, 0.82, -0.04), C.ash, { p: [0, 0.3, -0.02] });
    b.add(cbox(0.6, 0.12, 0.5, 0.04), C.ashMid, { p: [0, 0.62, -0.12], r: [-0.12, 0, 0], ol: false });
    b.add(box(0.008, 0.01, 0.42), C.deep, { p: [0.12, 0.69, -0.12], r: [-0.12, 0, 0], ol: false });
    b.add(cbox(0.3, 0.22, 0.16, 0.04), C.frame, { p: [0.2, 0.4, 0.43] });                          // sensor housing (offset)
    b.add(ico(0.075, 1), 'core', { p: [0.2, 0.41, 0.52], ol: false });
    b.add(ico(0.036, 0), 'core', { p: [0.32, 0.36, 0.5], ol: false });
    b.add(cbox(0.24, 0.16, 0.24, 0.04), C.frame, { p: [0, 0.1, 0.42] });                           // gun saddle
  });
  const shoulder = definePart('st_shoulder', T, (b) => {
    b.add(cbox(0.2, 0.42, 0.74, 0.05, 0.7, 0.85, -0.05), C.ashMid, {});
    b.add(box(0.02, 0.3, 0.04), C.deep, { p: [0.105, 0, 0.12], ol: false });
    b.add(box(0.02, 0.3, 0.04), C.deep, { p: [0.105, 0, -0.06], ol: false });
  });
  const thorns = definePart('st_thorns', T, (b) => {
    const sp = [
      [-0.22, 0.6, -0.3, -0.9, 0.0, 0.25, 0.42],
      [0.05, 0.62, -0.38, -1.1, 0.0, -0.05, 0.5],
      [0.28, 0.55, -0.32, -0.95, 0.0, -0.35, 0.36],
      [-0.08, 0.45, -0.48, -1.5, 0.0, 0.1, 0.32],
      [0.18, 0.4, -0.5, -1.45, 0.0, -0.2, 0.26],
    ];
    for (const s of sp) b.add(cone(0.055, s[6], 5), C.frame, { p: [s[0], s[1], s[2]], r: [s[3], s[4], s[5]], ol: 0.015 });
  });
  const shroud = definePart('st_shroud', T, (b) => {
    b.add(cbox(0.3, 0.28, 0.5, 0.06, 0.85, 1), C.ashMid, { p: [0, 0, 0.22] });
    b.add(box(0.31, 0.04, 0.1), C.band, { p: [0, 0.1, 0.05], ol: false });
  });
  const barrel = definePart('st_barrel', T, (b) => {
    b.add(cyl(0.065, 0.11, 1.3, 8), C.frame, { p: [0, 0, 0.75], r: [PI / 2, 0, 0] });
    for (let i = 0; i < 3; i++) {
      const a = i * TAU / 3;
      b.add(cone(0.035, 0.22, 4), C.ashLt, {
        p: [Math.cos(a) * 0.075, Math.sin(a) * 0.075, 1.43], r: [PI / 2 - 0.25 * Math.sin(a), 0, 0.25 * Math.cos(a)], ol: false,
      });
    }
    b.add(box(0.02, 0.16, 0.8), C.ashLt, { p: [0, 0.07, 0.6], ol: false });                        // spine fin
  });
  const coil = definePart('st_coil', T, (b) => {
    b.add(ring(0.085, 0.14, 0.06, 8), 'core', { r: [PI / 2, 0, 0], ol: false });
  });
  return { base, column, turret, shoulder, thorns, shroud, barrel, coil };
}

export function createSentry() {
  const P = sentryParts();
  const SH = shared();
  const R = new Rig('sentry', 1.0);
  const core = R.core(2.5);
  const coils = [R.core(0.4), R.core(0.4), R.core(0.4)];
  const em = { core };

  const base = R.mount(P.base, R.rig, em);
  const column = R.mount(P.column, R.rig, em, [0, 0.32, 0]);
  const yawG = new Group();
  yawG.position.set(0, 1.0, 0);
  R.rig.add(yawG);
  const turret = R.mount(P.turret, yawG, em);
  const shL = R.mount(P.shoulder, yawG, em, [-0.46, 0.3, -0.02]);
  shL.rotation.set(0, PI, 0);
  const shR = R.mount(P.shoulder, yawG, em, [0.46, 0.3, -0.02]);
  const thorns = R.mount(P.thorns, yawG, em);
  const pitchG = R.mount(P.shroud, yawG, em, [0, 0.12, 0.42]);
  const barrelG = R.mount(P.barrel, pitchG, em);
  const coilMeshes = [0.62, 0.86, 1.1].map((z, i) => {
    const g = R.mount(P.coil, barrelG, { core: coils[i] }, [0, 0, z]);
    const sc = 1 - i * 0.1;
    g.scale.set(sc, sc, 1);
    return g;
  });
  const glow = new Mesh(SH.glow, core);
  glow.position.set(0, 0, 1.52);
  glow.visible = false;
  pitchG.add(glow);
  R.flash.push(glow);
  R.muzzle(pitchG, 0, 0, 1.55);
  R.pieces = [barrelG, pitchG, thorns, shL, shR, turret, column, base];

  const phase = Math.random() * 100;
  const aim = { yaw: 0, pitch: 0 };
  let yaw = 0, pitch = 0, spin = 0, spinV = 0;

  function update(dt, s) {
    if (R.broken) return;
    s = normState(s);
    dt = clamp(fin(dt), 0, 0.1);
    R.tick(dt, s);
    const st = R.state, k = R.stateT, t = R.clock + phase;

    R.rig.position.set(0, 0, 0);
    R.rig.rotation.set(0, 0, 0);

    if (s.aimDir && st !== 'dead' && st !== 'idle') aimAngles(yawG.parent, s.aimDir, aim);
    else if (st === 'dead') { aim.yaw = yaw; aim.pitch = 0.55; }
    else { aim.yaw = Math.sin(t * 0.5) * 0.9 + Math.sin(t * 0.23) * 0.4; aim.pitch = -0.1 + Math.sin(t * 0.7) * 0.08; }
    const lam = st === 'idle' ? 2 : st === 'charge' ? 3.5 : 6;   // tracks slower while charging (dodge window)
    yaw = dampAngle(yaw, aim.yaw, lam, dt);
    pitch = damp(pitch, clamp(aim.pitch, -1.1, st === 'dead' ? 0.6 : 0.45), st === 'dead' ? 3 : lam, dt);
    yawG.rotation.y = yaw;
    pitchG.rotation.x = pitch;

    // barrel spins up while charging
    spinV = damp(spinV, st === 'charge' ? 4 + R.charge * 18 : st === 'attack' ? 8 : 0, 3, dt);
    spin = (spin + spinV * dt) % TAU;
    barrelG.rotation.z = spin;
    const rec = st === 'attack' ? Math.pow(1 - ((k * 1.5) % 1), 6) * 0.12 : 0;
    barrelG.position.z = -rec;

    // coils light up in sequence
    for (let i = 0; i < 3; i++) {
      const on = clamp(R.charge * 3 - i, 0, 1);
      let lvl = 0.35 + on * (2.2 + 2.0 * R.pulse);
      if (st === 'attack') lvl = 2.0;
      if (st === 'stagger') lvl *= Math.abs(noise(t * 1.6 + i));
      if (st === 'dead') lvl = 0.35 * Math.max(0, 1 - k);
      coils[i].emissiveIntensity = lvl;
      const sc = (1 - i * 0.1) * (1 + on * 0.12 * R.pulse);
      coilMeshes[i].scale.set(sc, sc, 1);
    }
    core.emissiveIntensity = R.coreLevel(2.5);
    if (R.charge > 0.02) {
      glow.visible = true;
      glow.scale.setScalar(0.02 + R.charge * 0.1 + R.pulse * 0.025 * R.charge);
    } else glow.visible = false;

    if (st === 'stagger') {
      // shake only the rotating head, the base is bolted down
      const amp = 0.05 * Math.max(0.3, 1 - k * 1.4);
      yawG.position.set(noise(t * 1.1) * amp, 1.0 + noise(t * 1.3 + 3) * amp * 0.5, noise(t * 0.9 + 5) * amp);
      yawG.rotation.x = noise(t * 1.2) * amp * 1.5;
      yawG.rotation.z = noise(t * 1.4 + 1) * amp * 1.5;
    } else {
      yawG.position.set(0, 1.0, 0);
      yawG.rotation.x = 0;
      yawG.rotation.z = st === 'dead' ? Math.min(k, 1) * 0.25 : 0;
    }
  }

  return R.api({
    update,
    weakPoints: null,
    centerOffset: new Vector3(0, 1.1, 0),
    breakApart: (scene, dir) => R.breakApart(scene, dir, { impulse: 6, spread: 3, up: 5, spin: 6, center: new Vector3(0, 0.9, 0) }),
  });
}

// ===========================================================================
// 바실리스크 — Basilisk spider-tank boss (18 m)
// ===========================================================================
const BL = { L1: 5.2, L2: 5.4, L3: 1.8 };
const BOSS_HIPS = [
  [2.75, 5.5, 4.6], [-2.75, 5.5, 4.6], // front R, front L
  [2.75, 5.5, 1.6], [-2.75, 5.5, 1.6], // rear R, rear L
];
const BOSS_HOME = [[7.4, 0, 8.6], [-7.4, 0, 8.6], [7.6, 0, -2.6], [-7.6, 0, -2.6]];
const BOSS_GAIT = [0.0, 0.5, 0.75, 0.25]; // FR, FL, RR, RL — one leg swings at a time
const SEGS = [
  { w: 4.0, h: 2.6 },
  { w: 3.6, h: 2.3 },
  { w: 3.1, h: 2.0 },
];

function bossParts() {
  const T = 0.05;
  const { L1, L2, L3 } = BL;
  const thorax = definePart('bs_thorax', T, (b) => {
    b.add(cbox(4.6, 2.4, 5.4, 0.45, 0.82, 0.85), C.ash, { p: [0, 6.0, 3.2] });
    b.add(cbox(3.6, 0.45, 2.6, 0.16, 0.9, 0.9), C.ashMid, { p: [0, 7.35, 4.3], r: [-0.12, 0, 0] });
    b.add(cbox(3.9, 0.45, 2.4, 0.16, 0.9, 0.9), C.ashMid, { p: [0, 7.3, 2.1], r: [0.05, 0, 0] });
    b.add(box(3.3, 0.12, 0.18), C.ashLt, { p: [0, 7.6, 5.55], r: [-0.12, 0, 0], ol: false });
    b.add(box(3.6, 0.12, 0.18), C.ashLt, { p: [0, 7.58, 3.28], r: [0.05, 0, 0], ol: false });
    b.add(box(0.04, 0.05, 2.0), C.deep, { p: [0.7, 7.6, 4.2], r: [-0.12, 0, 0], ol: false });
    b.add(box(0.04, 0.05, 1.6), C.deep, { p: [-1.1, 7.55, 2.1], r: [0.05, 0, 0], ol: false });
    for (const x of [-1, 1]) {
      b.add(cbox(0.45, 1.5, 4.2, 0.14), C.ashMid, { p: [x * 2.45, 5.7, 3.2], r: [0, 0, x * 0.14] });
      b.add(box(0.08, 0.45, 1.4), 'core', { p: [x * 2.66, 5.75, 4.0], r: [0, 0, x * 0.14], ol: false });
    }
    b.add(cbox(3.2, 0.8, 4.2, 0.25), C.frame, { p: [0, 4.55, 3.2] });
    for (const h of BOSS_HIPS) b.add(cyl(0.75, 0.75, 0.7, 8), C.frame, { p: [h[0] * 0.93, h[1], h[2]], r: [0, 0, PI / 2] });
    b.add(cbox(1.8, 1.3, 1.4, 0.25), C.frame, { p: [0, 6.2, 6.0] });                               // neck
    b.add(cyl(0.2, 0.26, 1.3, 6), C.frame, { p: [1.25, 7.85, 1.0], r: [-0.25, 0, -0.08] });        // exhaust stacks (right)
    b.add(cyl(0.18, 0.24, 1.1, 6), C.frame, { p: [1.72, 7.7, 1.3], r: [-0.3, 0, -0.12] });
    b.add(cyl(0.05, 0.05, 2.2, 4), C.frame, { p: [-1.5, 8.4, 1.7], r: [0.15, 0, 0.1], ol: false }); // antenna (left)
    b.add(box(0.3, 0.12, 0.3), C.ashLt, { p: [-1.61, 9.48, 1.86], ol: false });
    b.add(box(0.5, 0.3, 1.3), C.band, { p: [-2.7, 6.3, 4.4], r: [0, 0, -0.14], ol: false });
    b.add(box(0.9, 0.06, 0.3), C.band, { p: [0.8, 7.62, 3.7], r: [-0.12, 0, 0], ol: false });
  });

  const head = definePart('bs_head', T, (b) => {
    b.add(cbox(2.9, 1.7, 2.8, 0.32, 0.72, 0.75), C.ash, { p: [0, 0.25, 1.3] });
    b.add(cbox(3.1, 0.36, 1.4, 0.12, 0.8, 0.7, 0.2), C.ashMid, { p: [0, 1.15, 1.4], r: [0.18, 0, 0] });
    b.add(cbox(2.3, 1.05, 0.35, 0.1), C.frame, { p: [0, 0.3, 2.7] });
    for (const x of [-1, 1]) b.add(cbox(0.4, 1.0, 1.6, 0.1, 1, 0.8), C.ashMid, { p: [x * 1.38, 0.05, 1.6], r: [0, -x * 0.2, 0] });
    const eyes = [
      [-0.52, 0.55, 2.9, 0.27, 1], [0.52, 0.55, 2.9, 0.27, 1],
      [-0.98, 0.32, 2.86, 0.17, 0], [0.96, 0.3, 2.86, 0.15, 0],
      [0.22, 0.9, 2.88, 0.12, 0], [-0.28, 0.95, 2.88, 0.1, 0],
      [0.78, 0.83, 2.85, 0.09, 0], [-0.76, 0.04, 2.87, 0.08, 0],
    ];
    for (const e of eyes) b.add(ico(e[3], e[4]), 'core', { p: [e[0], e[1], e[2]], ol: false });
    b.add(ring(0.27, 0.36, 0.14, 8), C.deep, { p: [-0.52, 0.55, 2.86], r: [PI / 2, 0, 0], ol: false });
    b.add(ring(0.27, 0.36, 0.14, 8), C.deep, { p: [0.52, 0.55, 2.86], r: [PI / 2, 0, 0], ol: false });
    // beam emitter
    b.add(cyl(0.62, 0.78, 1.5, 10), C.ashMid, { p: [0, -0.5, 2.45], r: [PI / 2, 0, 0] });
    b.add(ring(0.6, 0.84, 0.18, 10), C.frame, { p: [0, -0.5, 2.95], r: [PI / 2, 0, 0], ol: false });
    b.add(ring(0.52, 0.72, 0.14, 10), C.ashLt, { p: [0, -0.5, 3.18], r: [PI / 2, 0, 0], ol: false });
    b.add(cyl(0.5, 0.5, 0.1, 10), 'beam', { p: [0, -0.5, 3.2], r: [PI / 2, 0, 0], ol: false });
    // mandible guns
    for (const x of [-1, 1]) {
      const ry = -x * 0.12;
      const c = [x * 1.0, -0.6, 2.5];
      b.add(cbox(0.42, 0.42, 1.5, 0.1, 0.8, 0.7), C.frame, { p: c, r: [0, ry, 0] });
      const bp = [c[0] + Math.sin(ry) * 1.05, c[1], c[2] + Math.cos(ry) * 1.05];
      b.add(cyl(0.09, 0.1, 0.7, 6), C.ashLt, { p: bp, r: [PI / 2, ry, 0], order: 'YXZ', ol: false });
    }
    b.add(box(0.5, 0.08, 0.6), C.band, { p: [0.6, 1.33, 1.4], r: [0.18, 0, 0], ol: false });
  });

  const segs = SEGS.map((S, i) => definePart('bs_seg' + i, T, (b) => {
    const { w, h } = S;
    b.add(cbox(w, h, 2.9, 0.35, 0.8, 0.88), C.ash, { p: [0, 0, -1.45] });
    b.add(cbox(w * 0.8, 0.4, 2.4, 0.12), C.frame, { p: [0, -h / 2, -1.45] });
    b.add(box(w * 0.78, 0.12, 0.16), C.ashLt, { p: [0, h / 2 + 0.01, -0.3], ol: false });
    for (const x of [-1, 1]) b.add(cbox(0.3, h * 0.7, 0.5, 0.08), C.ashMid, { p: [x * w * 0.47, 0, -0.45] });
    b.add(cbox(1.8, 0.32, 1.8, 0.1), C.frame, { p: [0, h / 2 - 0.02, -1.45] });                 // vent frame
    b.add(cbox(1.25, 0.3, 1.25, 0.08), 'vent', { p: [0, h / 2 + 0.04, -1.45], ol: false });      // weak point core
    for (const z of [-0.4, 0, 0.4]) b.add(box(1.3, 0.06, 0.08), C.deep, { p: [0, h / 2 + 0.2, -1.45 + z], ol: false });
    const sp = i === 1 ? [[0.95, -2.6, 0.2]] : [[-0.9, -2.55, -0.2], [0.75, -2.7, 0.15]];
    for (const q of sp) b.add(cone(0.16, 0.75, 5), C.frame, { p: [q[0], h / 2 + 0.05, q[1]], r: [-0.6, 0, q[2]], ol: 0.03 });
    if (i === 2) {
      b.add(cone(0.42, 1.7, 6), C.frame, { p: [0, 0.15, -3.6], r: [-PI / 2 - 0.15, 0, 0] });       // tail stinger
      b.add(cone(0.13, 0.4, 4), 'core', { p: [0, 0.34, -4.35], r: [-PI / 2 - 0.15, 0, 0], ol: false });
    }
    if (i === 0) b.add(box(0.7, 0.3, 0.9), C.band, { p: [w * 0.44, 0.35, -1.7], r: [0, 0, 0.3], ol: false });
  }));

  const shutter = definePart('bs_shutter', T, (b) => {
    b.add(cbox(0.9, 0.16, 1.9, 0.05, 0.95, 0.97), C.ashMid, { p: [0.45, 0, 0] });
    b.add(box(0.7, 0.025, 0.06), C.ashLt, { p: [0.47, 0.085, 0.8], ol: false });
    b.add(box(0.45, 0.025, 0.28), C.band, { p: [0.5, 0.085, -0.5], ol: false });
    b.add(cyl(0.08, 0.08, 1.9, 6), C.frame, { r: [PI / 2, 0, 0], ol: false });                    // hinge pin
  });

  const hip = definePart('bs_hip', T, (b) => {
    b.add(cyl(0.8, 0.95, 0.7, 8), C.ashMid, { p: [0, 0.35, 0] });
    b.add(cyl(0.5, 0.5, 0.4, 8), C.frame, { p: [0, 0.85, 0], ol: false });
  });
  const femur = definePart('bs_femur', T, (b) => {
    b.add(cbox(0.8, 1.0, L1 + 0.4, 0.18), C.ashMid, { p: [0, 0, L1 / 2] });
    b.add(cbox(1.0, 0.32, L1 * 0.72, 0.1, 0.8, 0.95), C.ash, { p: [0, 0.6, L1 * 0.46] });
    b.add(box(0.04, 0.05, L1 * 0.6), C.deep, { p: [0.2, 0.77, L1 * 0.46], ol: false });
    b.add(cyl(0.14, 0.14, L1 * 0.6, 6), C.ashLt, { p: [0, -0.62, L1 * 0.45], r: [PI / 2, 0, 0], ol: false });
    b.add(cyl(0.62, 0.62, 1.05, 8), C.frame, { p: [0, 0, L1], r: [0, 0, PI / 2] });                // knee
    b.add(cone(0.22, 1.0, 5), C.frame, { p: [0, 0.8, L1 + 0.15], r: [-0.45, 0, 0], ol: 0.03 });
    b.add(box(0.06, 0.24, L1 * 0.45), 'core', { p: [0.42, 0.05, L1 * 0.5], ol: false });
  });
  const tibia = definePart('bs_tibia', T, (b) => {
    b.add(cbox(0.66, 0.8, L2, 0.14, 0.8, 1), C.ash, { p: [0, 0, L2 / 2] });
    b.add(cbox(0.2, 0.5, L2 * 0.8, 0.06, 0.6, 0.9), C.ashLt, { p: [0, 0.5, L2 * 0.45] });
    b.add(box(0.7, 0.84, 0.42), C.band, { p: [0, -0.02, L2 * 0.22], ol: false });
    b.add(cyl(0.42, 0.42, 0.78, 8), C.frame, { p: [0, 0, L2], r: [0, 0, PI / 2] });                // ankle
    b.add(box(0.06, 0.1, L2 * 0.6), 'core', { p: [0, -0.43, L2 * 0.5], ol: false });
  });
  const tarsus = definePart('bs_tarsus', T, (b) => {
    b.add(cbox(0.55, L3, 0.55, 0.12, 0.55, 0.55), C.frame, { p: [0, 0, L3 / 2], r: [PI / 2, 0, 0] });
    const toes = [[0, 1, 0.3], [0.85, -0.45, 0.3], [-0.85, -0.45, 0.3]];
    for (const d of toes) {
      const dir = new Vector3(d[0], d[1], d[2]).normalize();
      const q = new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), dir);
      const e = new Euler().setFromQuaternion(q);
      b.add(cone(0.17, 0.85, 5), C.ashMid, {
        p: [dir.x * 0.42, dir.y * 0.42, L3 - 0.12 + dir.z * 0.42], r: [e.x, e.y, e.z], ol: 0.03,
      });
    }
  });
  return { thorax, head, segs, shutter, hip, femur, tibia, tarsus };
}

function solveLeg(leg, ankleBody) {
  const { L1, L2 } = BL;
  const dx = ankleBody.x - leg.hipPos.x, dy = ankleBody.y - leg.hipPos.y, dz = ankleBody.z - leg.hipPos.z;
  const r = Math.hypot(dx, dz);
  leg.hip.rotation.y = r > 1e-4 ? Math.atan2(dx, dz) : leg.hip.rotation.y;
  let d = Math.hypot(r, dy);
  d = clamp(d, Math.abs(L1 - L2) + 0.05, L1 + L2 - 0.02);
  const phi = Math.atan2(dy, r);
  const alpha = Math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1));
  const e1 = phi + alpha;                    // femur elevation (knee up)
  const kx = L1 * Math.cos(e1), ky = L1 * Math.sin(e1);
  const tx = (r === 0 && dy === 0) ? 0 : d * Math.cos(phi), ty = d * Math.sin(phi);
  const e2 = Math.atan2(ty - ky, tx - kx);   // tibia elevation
  leg.femur.rotation.x = -e1;
  leg.knee.rotation.x = -(e2 - e1);
  leg.ankle.rotation.x = PI / 2 + e2;        // tarsus points straight down
}

export function createBoss() {
  const P = bossParts();
  const SH = shared();
  const { L1, L2, L3 } = BL;
  const R = new Rig('boss', 7.5);
  const core = R.core(2.5);
  const beam = R.core(1.5);
  const ventMats = [R.core(0.8), R.core(0.8), R.core(0.8)];
  const em = { core, beam };

  const body = new Group();
  body.name = 'boss_body';
  R.rig.add(body);
  const thorax = R.mount(P.thorax, body, em);

  // head
  const head = R.mount(P.head, body, em, [0, 6.3, 6.6]);
  head.rotation.order = 'YXZ';
  const halo = new Mesh(SH.beamHalo, ADDITIVE);
  halo.position.set(0, -0.5, 3.3);
  halo.visible = false;
  head.add(halo);
  R.muzzle(head, 0, -0.5, 3.35);
  for (const x of [-1, 1]) {
    const ry = -x * 0.12;
    R.muzzle(head, x * 1.0 + Math.sin(ry) * 1.45, -0.6, 2.5 + Math.cos(ry) * 1.45);
  }

  // abdomen chain + weak points
  const segG = [];
  let parent = body;
  const segPos = [[0, 6.4, 0.6], [0, -0.12, -2.75], [0, -0.12, -2.6]];
  const weakPoints = [];
  SEGS.forEach((S, i) => {
    const g = R.mount(P.segs[i], parent, { core, vent: ventMats[i] }, segPos[i]);
    segG.push(g);
    const hL = new Group(), hR = new Group();
    hL.position.set(-0.9, S.h / 2 + 0.24, -1.45);
    hR.position.set(0.9, S.h / 2 + 0.24, -1.45);
    hR.rotation.y = PI;
    g.add(hL, hR);
    R.mount(P.shutter, hL, em);
    R.mount(P.shutter, hR, em);
    const wp = {
      index: i,
      mesh: g.userData.vent,
      hinges: [hL, hR],
      openAmount: 0,
      _open: false,
      get open() { return this._open; },
      set open(v) { this._open = !!v; },
    };
    weakPoints.push(wp);
    parent = g;
  });

  // legs
  const legs = BOSS_HIPS.map((h, i) => {
    const hip = R.mount(P.hip, body, em, h);
    const femur = new Group();
    hip.add(femur);
    R.mount(P.femur, femur, em);
    const knee = new Group();
    knee.position.set(0, 0, L1);
    femur.add(knee);
    R.mount(P.tibia, knee, em);
    const ankle = new Group();
    ankle.position.set(0, 0, L2);
    knee.add(ankle);
    R.mount(P.tarsus, ankle, em);
    const home = new Vector3(...BOSS_HOME[i]);
    return {
      hip, femur, knee, ankle, hipPos: new Vector3(...h),
      home, foot: home.clone(), swing: null, off: BOSS_GAIT[i], lastPh: BOSS_GAIT[i],
    };
  });

  R.pieces = [
    ...legs.map((l) => l.knee), ...legs.map((l) => l.femur),
    segG[2], segG[0], head, thorax,
  ];

  const phase = Math.random() * 100;
  const aim = { yaw: 0, pitch: 0 };
  let hy = 0, hp = 0, gait = 0, sink = 0;
  const bodyInv = new Matrix4();
  const ank = new Vector3();
  const moveDir = new Vector3(0, 0, 1);
  const STRIDE = 4.2, BETA = 0.75, LIFT = 1.5;

  function update(dt, s) {
    if (R.broken) return;
    s = normState(s);
    dt = clamp(fin(dt), 0, 0.1);
    R.tick(dt, s);
    const st = R.state, k = R.stateT, t = R.clock + phase;

    // ---- locomotion speed in root space
    const lv = R.localVel;
    const measured = Math.hypot(lv.x, lv.z);
    let speed;
    if (measured > 0.05) { speed = measured; moveDir.set(lv.x / measured, 0, lv.z / measured); }
    else { speed = Math.max(0, fin(s.speed)); moveDir.set(0, 0, 1); }
    if (st === 'dead') speed = 0;
    const walking = speed > 0.05;

    // ---- gait clock & foot planting
    gait = (gait + dt * (walking ? (BETA * speed) / STRIDE : 0)) % 1000;
    let swinging = 0;
    for (const l of legs) if (l.swing) swinging++;
    let liftSum = 0;
    for (const l of legs) {
      const ph = (gait + l.off) % 1;
      if (!l.swing) {
        if (walking) { l.foot.x -= moveDir.x * speed * dt; l.foot.z -= moveDir.z * speed * dt; }
        const drift = Math.hypot(l.foot.x - l.home.x, l.foot.z - l.home.z);
        const cross = walking && ph >= BETA && l.lastPh < BETA;
        const settle = !walking && st !== 'dead' && drift > 0.45 && swinging === 0;
        if (cross || drift > STRIDE * 0.8 || settle) {
          const reach = walking ? STRIDE * 0.5 : 0;
          l.swing = {
            from: l.foot.clone(),
            to: new Vector3(l.home.x + moveDir.x * reach, 0, l.home.z + moveDir.z * reach),
            t: 0,
            dur: walking ? clamp(((1 - BETA) * STRIDE) / (BETA * speed), 0.3, 0.9) : 0.6,
          };
          swinging++;
        }
      }
      if (l.swing) {
        const sw = l.swing;
        sw.t += dt;
        if (walking) { sw.to.x = l.home.x + moveDir.x * STRIDE * 0.5; sw.to.z = l.home.z + moveDir.z * STRIDE * 0.5; }
        const u = Math.min(1, sw.t / sw.dur);
        const e = smooth(u);
        l.foot.lerpVectors(sw.from, sw.to, e);
        l.foot.y = Math.sin(PI * u) * LIFT;
        liftSum += Math.sin(PI * u);
        if (u >= 1) { l.foot.y = 0; l.swing = null; }
      }
      l.lastPh = ph;
    }

    // ---- body pose
    const walkAmt = Math.min(speed / 3, 1);
    let targetSink = 0;
    if (st === 'stagger') targetSink = 0.8;
    if (st === 'charge') targetSink = 0.35 * R.charge;
    if (st === 'dead') targetSink = 2.4;
    sink = damp(sink, targetSink, st === 'dead' ? 1.5 : 6, dt);
    body.position.set(
      Math.sin(gait * TAU * 2) * 0.08 * walkAmt,
      Math.sin(t * 1.1) * 0.08 - liftSum * 0.12 * walkAmt - sink + Math.sin(gait * TAU * 4) * 0.06 * walkAmt,
      0,
    );
    body.rotation.set(
      Math.sin(t * 0.8) * 0.01 + (st === 'charge' ? 0.04 * R.charge : 0) + (st === 'dead' ? Math.min(k, 2) * 0.05 : 0),
      Math.sin(gait * TAU) * 0.02 * walkAmt,
      Math.sin(gait * TAU * 2 + 0.6) * 0.025 * walkAmt + (st === 'dead' ? Math.min(k, 2) * 0.04 : 0),
    );
    R.rig.position.set(0, 0, 0);
    R.rig.rotation.set(0, 0, 0);
    if (st === 'stagger') R.shake(0.22 * Math.max(0.3, 1 - k * 1.2));

    // ---- legs IK (feet in root space -> body space)
    R.rig.updateMatrix();
    body.updateMatrix();
    bodyInv.multiplyMatrices(R.rig.matrix, body.matrix).invert();
    for (const l of legs) {
      ank.set(l.foot.x, l.foot.y + L3, l.foot.z).applyMatrix4(bodyInv);
      solveLeg(l, ank);
    }

    // ---- head tracking
    if (s.aimDir && st !== 'dead' && st !== 'idle') aimAngles(head.parent, s.aimDir, aim);
    else if (st === 'dead') { aim.yaw = hy * 0.5; aim.pitch = 0.45; }
    else { aim.yaw = Math.sin(t * 0.25) * 0.6; aim.pitch = 0.12 + Math.sin(t * 0.41) * 0.08; }
    const lam = st === 'charge' ? 1.8 : st === 'idle' ? 1.2 : 3.5;
    hy = dampAngle(hy, clamp(wrapAngle(aim.yaw), -1.2, 1.2), lam, dt);
    hp = damp(hp, clamp(aim.pitch, -0.55, 0.6), lam, dt);
    head.rotation.y = hy;
    head.rotation.x = hp + (st === 'stagger' ? noise(t * 1.5) * 0.12 : 0);
    head.rotation.z = st === 'stagger' ? noise(t * 1.2 + 3) * 0.08 : 0;

    // ---- abdomen breathing / sway
    for (let i = 0; i < segG.length; i++) {
      const g = segG[i];
      const br = Math.sin(t * 1.5 - i * 0.7);
      const bs = 1 + br * 0.02;
      g.scale.set(bs, 1 + br * 0.025, 1);
      g.rotation.y = Math.sin(t * 0.6 - i * 0.5) * 0.03 + Math.sin(gait * TAU - i * 0.6) * 0.03 * walkAmt;
      g.rotation.x = (i === 0 ? -0.04 : 0.05) + Math.sin(t * 0.9 - i * 0.6) * 0.015 + (st === 'dead' ? Math.min(k, 2) * 0.06 : 0);
    }

    // ---- weak point vents
    for (let i = 0; i < 3; i++) {
      const wp = weakPoints[i];
      const tgt = wp._open && st !== 'dead' ? 1 : 0;
      wp.openAmount = damp(wp.openAmount, tgt, tgt ? 3.5 : 6, dt);
      if (Math.abs(wp.openAmount - tgt) < 1e-4) wp.openAmount = tgt;
      const a = smooth(clamp(wp.openAmount, 0, 1)) * 1.95;
      wp.hinges[0].rotation.z = a;
      wp.hinges[1].rotation.z = a;
      const breath = 0.5 + 0.5 * Math.sin(t * 1.5 - i * 0.7);
      let lvl = 0.6 + 0.4 * breath + wp.openAmount * (2.2 + 1.0 * Math.sin(t * 6 + i));
      if (st === 'charge') lvl += 1.2 * R.charge * R.pulse;
      if (st === 'stagger') lvl *= 0.5 + 0.5 * Math.abs(noise(t + i));
      if (st === 'dead') lvl *= Math.max(0, 1 - k * 0.8);
      ventMats[i].emissiveIntensity = lvl;
    }

    // ---- glow
    core.emissiveIntensity = R.coreLevel(2.5);
    beam.emissiveIntensity = st === 'dead' ? 0.2 * Math.max(0, 1 - k)
      : 1.5 + R.charge * 5 * (0.55 + 0.45 * R.pulse) + (st === 'attack' ? 1.5 : 0);
    if (R.charge > 0.02) {
      halo.visible = true;
      const hs = 0.6 + R.charge * 1.6 + R.pulse * 0.4 * R.charge;
      halo.scale.set(hs, hs, hs);
      halo.rotation.z = t * 2;
    } else halo.visible = false;
  }

  return R.api({
    update,
    weakPoints,
    legs: legs.map((l) => ({ hip: l.hip, femur: l.femur, knee: l.knee, ankle: l.ankle, foot: l.foot, home: l.home })),
    head,
    centerOffset: new Vector3(0, 6.0, 1.0),
    breakApart: (scene, dir) => R.breakApart(scene, dir, { impulse: 4, spread: 3, up: 3, spin: 1.5, center: new Vector3(0, 5.5, 1) }),
  });
}
