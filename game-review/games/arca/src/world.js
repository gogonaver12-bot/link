// ARCA — city generation (pure data + collision queries) and city meshes.
// Units: metres, Y up. City centred on origin. The data half runs in Node (tests).
import * as THREE from 'three';

export const PITCH = 78;        // block + street
export const STREET = 20;
export const NB = 13;           // blocks per side
export const HALF = (NB * PITCH) / 2;
export const SPIRE = { x: 0, z: 0, w: 44, h: 300, top: 300 };

function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

const PALETTE = [0x55688f, 0x6475a0, 0x4b5a85, 0x7a84a6, 0x8a95b8, 0x5f7a99, 0x9a8db0, 0x4f6b80, 0xa597b5, 0x47667a, 0xc9a48f, 0xb5806e];

// ---------------------------------------------------------------- data
export function genCity(seed = 7) {
  const R = rng(seed), boxes = [], props = [], shards = [], parks = [];
  const add = (cx, cz, w, d, y0, y1, kind = 'tower', color) => {
    boxes.push({ minX: cx - w / 2, maxX: cx + w / 2, minZ: cz - d / 2, maxZ: cz + d / 2, minY: y0, maxY: y1, kind, color: color ?? PALETTE[(R() * PALETTE.length) | 0], seed: R() });
    return boxes[boxes.length - 1];
  };
  for (let i = 0; i < NB; i++) for (let j = 0; j < NB; j++) {
    const bx = -HALF + PITCH * (i + 0.5), bz = -HALF + PITCH * (j + 0.5);
    const blockW = PITCH - STREET;
    const dist = Math.hypot(bx, bz) / HALF;           // 0 centre .. 1.4 corner
    if (Math.abs(bx) < PITCH / 2 && Math.abs(bz) < PITCH / 2) {          // spire block
      add(0, 0, SPIRE.w + 14, SPIRE.w + 14, 0, 26, 'podium', 0x3b3f5e);
      add(0, 0, SPIRE.w, SPIRE.w, 26, 240, 'spire', 0x2e3556);
      add(0, 0, SPIRE.w - 10, SPIRE.w - 10, 240, SPIRE.h - 4, 'spire', 0x343c63);
      add(0, 0, 60, 60, SPIRE.h - 4, SPIRE.h, 'deck', 0x2a2f48);          // boss platform
      continue;
    }
    // parks / plazas: open arenas (a few, never adjacent to spire)
    if (j === NB - 1) { // 항구 구역: 낮은 창고 + 컨테이너 + 크레인
      const w0 = blockW - 6; add(bx, bz - 10, w0, blockW * 0.45, 0, 10 + R() * 8, 'warehouse', [0x8a5a4a, 0x5a6a7a, 0x9a7a5a][(R() * 3) | 0]);
      for (let k = 0; k < 10; k++) { const pr = { x: bx - w0 / 2 + 3 + R() * (w0 - 6), z: bz + 12 + R() * 14, y: 0, t: 5, s: 1, r: R() < 0.5 ? 0 : Math.PI / 2, c: (R() * 6) | 0, stack: 1 + ((R() * 3) | 0) }; props.push(pr);
        const hx = pr.r ? 3.05 : 1.25, hz = pr.r ? 1.25 : 3.05; boxes.push({ minX: pr.x - hx, maxX: pr.x + hx, minZ: pr.z - hz, maxZ: pr.z + hz, minY: 0, maxY: pr.stack * 2.6, kind: 'container', color: 0, seed: 0 }); }
      const cx0 = bx + (R() - 0.5) * 20, cz0 = bz + 30; props.push({ x: cx0, z: cz0, y: 0, t: 4, s: 1, r: Math.PI, c: 0 });
      boxes.push({ minX: cx0 - 1, maxX: cx0 + 1, minZ: cz0 - 34, maxZ: cz0 + 18, minY: 33.9, maxY: 36.1, kind: 'crane', color: 0, seed: 0 });
      continue;
    }
    const park = (i + j * 3 + seed) % 11 === 0 && dist > 0.25;
    if (park) { parks.push({ x: bx, z: bz, w: blockW }); add(bx, bz, blockW, blockW, 0, 0.6, 'park', 0x2f5d4a); continue; }
    const split = R(); let lots;
    const g = 3;
    if (split < 0.3) lots = [[0, 0, blockW, blockW]];
    else if (split < 0.6) { const a = blockW * (0.35 + R() * 0.3); lots = R() < 0.5 ? [[-blockW / 2 + a / 2, 0, a - g, blockW], [a / 2 + g / 2, 0, blockW - a - g, blockW]] : [[0, -blockW / 2 + a / 2, blockW, a - g], [0, a / 2 + g / 2, blockW, blockW - a - g]]; }
    else { const q = blockW / 2; lots = [[-q / 2, -q / 2, q - g, q - g], [q / 2, -q / 2, q - g, q - g], [-q / 2, q / 2, q - g, q - g], [q / 2, q / 2, q - g, q - g]]; }
    for (const [ox, oz, lw, ld] of lots) {
      const sb = 1.5 + R() * 2.5, w = lw - sb * 2, d = ld - sb * 2;
      if (w < 8 || d < 8) continue;
      const tall = THREE.MathUtils.lerp(210, 40, Math.min(1, dist)) * (0.55 + R() * 0.75);
      const h = Math.max(18, tall);
      const cx = bx + ox, cz = bz + oz;
      const b = add(cx, cz, w, d, 0, h);
      // setback crown
      if (h > 70 && R() < 0.6) { const k = 0.55 + R() * 0.25; add(cx + (R() - 0.5) * w * 0.1, cz + (R() - 0.5) * d * 0.1, w * k, d * k, h, h + 12 + R() * h * 0.25, 'crown', b.color); }
      const top = boxes[boxes.length - 1];
      // rooftop props
      const n = 1 + ((R() * 4) | 0);
      for (let p = 0; p < n; p++) props.push({ x: top.minX + 2 + R() * (top.maxX - top.minX - 4), z: top.minZ + 2 + R() * (top.maxZ - top.minZ - 4), y: top.maxY, t: (R() * 3) | 0, s: 0.8 + R() * 0.8, r: R() * 6.28 });
      if (R() < 0.35) props.push({ x: (top.minX + top.maxX) / 2, z: (top.minZ + top.maxZ) / 2, y: top.maxY, t: 3, s: 1, r: 0 }); // antenna
      if (R() < 0.45) shards.push({ x: (top.minX + top.maxX) / 2 + (R() - 0.5) * 6, y: top.maxY + 1.6, z: (top.minZ + top.maxZ) / 2 + (R() - 0.5) * 6 });
    }
  }
  // sky bridges between some neighbouring tall towers (thin, swingable, walkable)
  const towers = boxes.filter(b => b.kind === 'tower' && b.maxY > 90);
  for (let k = 0; k < towers.length && k < 400; k++) {
    const a = towers[k];
    for (const b of towers) {
      if (b === a || R() > 0.04) continue;
      const ax = (a.minX + a.maxX) / 2, az = (a.minZ + a.maxZ) / 2, bxx = (b.minX + b.maxX) / 2, bzz = (b.minZ + b.maxZ) / 2;
      const y = Math.min(a.maxY, b.maxY) * (0.45 + R() * 0.3);
      if (Math.abs(az - bzz) < 6 && Math.abs(ax - bxx) < PITCH * 1.1 && Math.abs(ax - bxx) > 20) { const x0 = Math.min(a.maxX, b.maxX), x1 = Math.max(a.minX, b.minX); if (x1 - x0 > 4) add((x0 + x1) / 2, az, x1 - x0, 6, y, y + 3.5, 'bridge', 0x5a6a8a); }
    }
  }
  return { boxes, props, shards, parks, grid: buildGrid(boxes) };
}

const CELL = PITCH;
function buildGrid(boxes) {
  const g = new Map();
  boxes.forEach((b, i) => {
    for (let cx = Math.floor(b.minX / CELL); cx <= Math.floor(b.maxX / CELL); cx++) for (let cz = Math.floor(b.minZ / CELL); cz <= Math.floor(b.maxZ / CELL); cz++) {
      const k = cx * 1000 + cz; if (!g.has(k)) g.set(k, []); g.get(k).push(i);
    }
  });
  return g;
}

export function near(city, x, z, r, out = []) {
  out.length = 0; const seen = near._s || (near._s = new Set()); seen.clear();
  for (let cx = Math.floor((x - r) / CELL); cx <= Math.floor((x + r) / CELL); cx++) for (let cz = Math.floor((z - r) / CELL); cz <= Math.floor((z + r) / CELL); cz++) {
    const l = city.grid.get(cx * 1000 + cz); if (!l) continue;
    for (const i of l) if (!seen.has(i)) { seen.add(i); out.push(city.boxes[i]); }
  }
  return out;
}

// ray vs boxes; returns {t, point, normal, box} or null
const _near = [];
export function raycast(city, o, d, maxT) {
  const ex = o.x + d.x * maxT, ez = o.z + d.z * maxT;
  near(city, (o.x + ex) / 2, (o.z + ez) / 2, maxT / 2 + 2, _near);
  let best = null;
  for (const b of _near) {
    let t0 = 0, t1 = maxT, nAxis = -1, nSign = 0;
    for (let a = 0; a < 3; a++) {
      const oa = a === 0 ? o.x : a === 1 ? o.y : o.z, da = a === 0 ? d.x : a === 1 ? d.y : d.z;
      const mn = a === 0 ? b.minX : a === 1 ? b.minY : b.minZ, mx = a === 0 ? b.maxX : a === 1 ? b.maxY : b.maxZ;
      if (Math.abs(da) < 1e-9) { if (oa < mn || oa > mx) { t0 = 2; t1 = 1; break; } continue; }
      let ta = (mn - oa) / da, tb = (mx - oa) / da, s = -1;
      if (ta > tb) { const q = ta; ta = tb; tb = q; s = 1; }
      if (ta > t0) { t0 = ta; nAxis = a; nSign = s; }
      if (tb < t1) t1 = tb;
      if (t0 > t1) break;
    }
    if (t0 <= t1 && nAxis >= 0 && (!best || t0 < best.t)) best = { t: t0, nAxis, nSign, box: b };
  }
  if (!best) return null;
  const p = new THREE.Vector3(o.x + d.x * best.t, o.y + d.y * best.t, o.z + d.z * best.t);
  const n = new THREE.Vector3(); n.setComponent(best.nAxis, best.nSign);
  return { t: best.t, point: p, normal: n, box: best.box };
}

// sphere (centre p, radius r) vs boxes and ground; pushes p out, returns contacts [{n, box}]
export function collide(city, p, r, contacts = []) {
  contacts.length = 0;
  if (p.y < r) { p.y = r; contacts.push({ n: new THREE.Vector3(0, 1, 0), box: null }); }
  near(city, p.x, p.z, r + 2, _near);
  for (const b of _near) {
    const qx = Math.max(b.minX, Math.min(p.x, b.maxX)), qy = Math.max(b.minY, Math.min(p.y, b.maxY)), qz = Math.max(b.minZ, Math.min(p.z, b.maxZ));
    let dx = p.x - qx, dy = p.y - qy, dz = p.z - qz; const d2 = dx * dx + dy * dy + dz * dz;
    if (d2 >= r * r) continue;
    let n;
    if (d2 > 1e-8) { const dl = Math.sqrt(d2); n = new THREE.Vector3(dx / dl, dy / dl, dz / dl); p.addScaledVector(n, r - dl); }
    else { // centre inside: push out along smallest axis
      const pen = [p.x - b.minX, b.maxX - p.x, p.y - b.minY, b.maxY - p.y, p.z - b.minZ, b.maxZ - p.z];
      let k = 0; for (let i = 1; i < 6; i++) if (pen[i] < pen[k]) k = i;
      n = new THREE.Vector3(); n.setComponent(k >> 1, k & 1 ? 1 : -1); p.addScaledVector(n, pen[k] + r);
    }
    // snap near-axis normals (clean wall / floor detection)
    const ax = Math.abs(n.x), ay = Math.abs(n.y), az = Math.abs(n.z);
    if (ay > 0.7) n.set(0, Math.sign(n.y), 0); else if (ax > 0.7 && ay < 0.5) n.set(Math.sign(n.x), 0, 0); else if (az > 0.7 && ay < 0.5) n.set(0, 0, Math.sign(n.z));
    contacts.push({ n, box: b });
  }
  return contacts;
}

export function roofAt(city, x, z) {
  near(city, x, z, 1, _near); let y = 0;
  for (const b of _near) if (x >= b.minX && x <= b.maxX && z >= b.minZ && z <= b.maxZ && b.maxY > y) y = b.maxY;
  return y;
}

// ---------------------------------------------------------------- meshes
export function toonRamp(steps = [0.35, 0.72, 1.0]) {
  const d = new Uint8Array(steps.length * 4);
  steps.forEach((s, i) => { d.set([s * 255, s * 255, s * 255, 255], i * 4); });
  const t = new THREE.DataTexture(d, steps.length, 1, THREE.RGBAFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
}

const GLSL_HASH = `float ah(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}`;

export function buildCityMeshes(city, scene, quality = 1) {
  const ramp = toonRamp([0.42, 0.74, 1.0]);
  const group = new THREE.Group(); scene.add(group);
  const uni = { uTime: { value: 0 }, uLit: { value: 0.42 } };
  const mat = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: ramp });
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uni.uTime; sh.uniforms.uLit = uni.uLit;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aSeed; attribute vec3 aSize; varying vec3 vW; varying vec3 vN; varying float vSeed; varying vec3 vLoc; varying vec3 vSize;')
      .replace('#include <fog_vertex>', `#include <fog_vertex>
        vec4 aw = vec4(transformed,1.0);
        #ifdef USE_INSTANCING
          aw = instanceMatrix * aw;
        #endif
        aw = modelMatrix * aw; vW = aw.xyz; vSeed = aSeed; vLoc = position; vSize = aSize;
        vec3 nn = objectNormal;
        vN = normalize(nn);`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform float uTime; uniform float uLit; varying vec3 vW; varying vec3 vN; varying float vSeed; varying vec3 vLoc; varying vec3 vSize;\n${GLSL_HASH}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        {
          float side = 1.0 - abs(vN.y);
          float ao = mix(0.5, 1.0, smoothstep(0.0, 70.0, vW.y));
          diffuseColor.rgb *= ao;
          if (side > 0.5) {
            bool xf = abs(vN.x) > abs(vN.z);
            vec2 f = xf ? vec2(vW.z, vW.y) : vec2(vW.x, vW.y);
            float style = floor(vSeed * 3.0);
            vec2 cell = style < 1.0 ? vec2(3.2, 3.8) : (style < 2.0 ? vec2(2.2, 3.6) : vec2(5.0, 4.2));
            vec2 g = f / cell; vec2 id = floor(g); vec2 fr = fract(g);
            float mx = style < 2.0 ? 0.16 : 0.06;
            float win = step(mx, fr.x) * step(fr.x, 1.0 - mx) * step(0.2, fr.y) * step(fr.y, 0.8);
            float aa = clamp(max(fwidth(g.x), fwidth(g.y)) * 1.6 - 0.3, 0.0, 1.0);
            // corner fins: darken a band near box edges in local space
            vec2 lc = xf ? vec2(vLoc.z, vLoc.y) : vec2(vLoc.x, vLoc.y);
            float edge = 1.0 - smoothstep(0.44, 0.48, abs(lc.x));
            win *= edge;
            float h = ah(id + vec2(vSeed * 91.0, xf ? 17.0 : 3.0));
            float lit = step(1.0 - uLit, h) * step(4.5, vW.y);
            // far / grazing windows: blend to their average so they don't sparkle
            win = mix(win, 0.5 * edge, aa); lit = mix(lit, uLit * 0.8, aa); h = mix(h, 0.5, aa);
            vec3 wc = mix(vec3(1.0, 0.70, 0.40), vec3(0.45, 0.85, 1.0), step(0.86, h));
            wc = mix(wc, vec3(1.0, 0.45, 0.75), step(0.97, h));
            vec3 glass = vec3(0.10, 0.15, 0.28) + vec3(0.25, 0.18, 0.30) * smoothstep(0.0, 1.0, fr.y);
            diffuseColor.rgb = mix(diffuseColor.rgb, glass, win * 0.85);
            totalEmissiveRadiance += win * lit * wc * (0.35 + 0.75 * fract(h * 13.7));
            // storefront band at street level
            float shop = step(0.8, vW.y) * step(vW.y, 4.2) * step(0.3, fract(f.x / 7.0)) * edge;
            vec3 sc = 0.5 + 0.5 * cos(6.2831 * (vSeed + floor(f.x / 7.0) * 0.17 + vec3(0.0, 0.33, 0.67)));
            totalEmissiveRadiance += shop * sc * 1.3;
            // floor lines
            float fl = smoothstep(0.03, 0.0, abs(fract(vW.y / cell.y) - 0.04)) * 0.25;
            diffuseColor.rgb *= 1.0 - fl;
          } else if (vN.y > 0.5) {
            vec2 lc = vec2(vLoc.x, vLoc.z);
            float rim = step(0.47, max(abs(lc.x), abs(lc.y)));
            diffuseColor.rgb = mix(diffuseColor.rgb * 0.62, diffuseColor.rgb * 1.15, rim);
          }
        }`);
  };
  // buildings (one instanced mesh)
  const geo = new THREE.BoxGeometry(1, 1, 1); geo.translate(0, 0.5, 0);
  const B = city.boxes.filter(b => b.kind !== 'park' && b.kind !== 'container' && b.kind !== 'crane');
  const seeds = new Float32Array(B.length), sizes = new Float32Array(B.length * 3);
  const im = new THREE.InstancedMesh(geo, mat, B.length);
  const m4 = new THREE.Matrix4(), c = new THREE.Color();
  B.forEach((b, i) => {
    m4.makeScale(b.maxX - b.minX, b.maxY - b.minY, b.maxZ - b.minZ); m4.setPosition((b.minX + b.maxX) / 2, b.minY, (b.minZ + b.maxZ) / 2);
    im.setMatrixAt(i, m4); im.setColorAt(i, c.setHex(b.color)); seeds[i] = b.seed; sizes.set([b.maxX - b.minX, b.maxY - b.minY, b.maxZ - b.minZ], i * 3);
  });
  geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 1));
  geo.setAttribute('aSize', new THREE.InstancedBufferAttribute(sizes, 3));
  im.castShadow = true; im.receiveShadow = true; group.add(im);
  // outlines for buildings: back-face hull, dark navy
  const ol = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ color: 0x0b0f1a, side: THREE.BackSide }), B.length);
  B.forEach((b, i) => { const e = 0.35; m4.makeScale(b.maxX - b.minX + e, b.maxY - b.minY + e, b.maxZ - b.minZ + e); m4.setPosition((b.minX + b.maxX) / 2, b.minY - e / 2, (b.minZ + b.maxZ) / 2); ol.setMatrixAt(i, m4); });
  group.add(ol);

  // parks
  for (const p of city.parks) {
    const g = new THREE.Mesh(new THREE.BoxGeometry(p.w, 0.6, p.w), new THREE.MeshToonMaterial({ color: 0x2f6a4e, gradientMap: ramp })); g.position.set(p.x, 0.3, p.z); g.receiveShadow = true; group.add(g);
    const tg = new THREE.ConeGeometry(2.2, 6, 6), tm = new THREE.MeshToonMaterial({ color: 0x3f8f5f, gradientMap: ramp });
    const trees = new THREE.InstancedMesh(tg, tm, 24); const R = rng((p.x * 7 + p.z) | 0);
    for (let k = 0; k < 24; k++) { m4.makeScale(1, 0.8 + R() * 0.6, 1); m4.setPosition(p.x + (R() - 0.5) * p.w * 0.85, 3.6, p.z + (R() - 0.5) * p.w * 0.85); trees.setMatrixAt(k, m4); }
    trees.castShadow = true; group.add(trees);
  }

  // rooftop props: AC unit, water tank, vent, antenna
  const propGeo = [new THREE.BoxGeometry(3, 1.6, 2.2).translate(0, 0.8, 0), new THREE.CylinderGeometry(1.6, 1.6, 3.2, 10).translate(0, 3.0, 0), new THREE.BoxGeometry(1.2, 2.2, 1.2).translate(0, 1.1, 0), new THREE.CylinderGeometry(0.12, 0.25, 14, 5).translate(0, 7, 0)];
  const propMat = new THREE.MeshToonMaterial({ color: 0x8a90a8, gradientMap: ramp });
  const lights = [];
  propGeo.forEach((pg, t) => {
    const list = city.props.filter(p => p.t === t); if (!list.length) return;
    const pm = new THREE.InstancedMesh(pg, propMat, list.length);
    list.forEach((p, i) => { m4.makeRotationY(p.r); m4.scale(new THREE.Vector3(p.s, p.s, p.s)); m4.setPosition(p.x, p.y, p.z); pm.setMatrixAt(i, m4); if (t === 3) lights.push(new THREE.Vector3(p.x, p.y + 14.2, p.z)); });
    pm.castShadow = true; group.add(pm);
  });
  // harbor cranes + containers
  { const cr = city.props.filter(p => p.t === 4), co = city.props.filter(p => p.t === 5);
    const craneMat = new THREE.MeshToonMaterial({ color: 0xf0a63a, gradientMap: ramp });
    for (const p of cr) { const g = new THREE.Group(); const leg = new THREE.BoxGeometry(1.2, 34, 1.2);
      for (const [lx, lz] of [[-5, -5], [5, -5], [-5, 5], [5, 5]]) { const m = new THREE.Mesh(leg, craneMat); m.position.set(lx, 17, lz); g.add(m); }
      const boom = new THREE.Mesh(new THREE.BoxGeometry(2, 2.2, 52), craneMat); boom.position.set(0, 35, 8); g.add(boom);
      const cab = new THREE.Mesh(new THREE.BoxGeometry(4, 3, 4), new THREE.MeshToonMaterial({ color: 0xe8ecef, gradientMap: ramp })); cab.position.set(0, 33, -3); g.add(cab);
      const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.5, 6, 4), new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 0.4, 0.5) })); lamp.position.set(0, 36.6, 33); g.add(lamp);
      g.position.set(p.x, 0, p.z); g.rotation.y = p.r; g.traverse(o => { if (o.isMesh) o.castShadow = true; }); group.add(g); }
    if (co.length) { const n = co.reduce((a, p) => a + p.stack, 0); const cm = new THREE.InstancedMesh(new THREE.BoxGeometry(2.5, 2.6, 6.1).translate(0, 1.3, 0), new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: ramp }), n); const cc = [0xd9473b, 0x2f7fc4, 0xf2c14e, 0x3fa36b, 0xe07a2f, 0x8a5ab8]; let k = 0;
      for (const p of co) for (let h = 0; h < p.stack; h++) { m4.makeRotationY(p.r); m4.setPosition(p.x, h * 2.6, p.z); cm.setMatrixAt(k, m4); cm.setColorAt(k, c.setHex(cc[(p.c + h) % 6])); k++; }
      cm.castShadow = true; cm.receiveShadow = true; group.add(cm); }
  }
  // blinking aircraft warning lights
  const lightMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 0.4, 0.5) });
  const lm = new THREE.InstancedMesh(new THREE.SphereGeometry(0.45, 6, 4), lightMat, Math.max(1, lights.length));
  lights.forEach((p, i) => { m4.makeTranslation(p.x, p.y, p.z); lm.setMatrixAt(i, m4); }); group.add(lm);

  // spire crown: glowing rings
  const ringMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.6, 2.4, 3.2) });
  for (let k = 0; k < 6; k++) { const r = new THREE.Mesh(new THREE.TorusGeometry(SPIRE.w * 0.72 - k, 0.35, 4, 48), ringMat); r.rotation.x = Math.PI / 2; r.position.y = 60 + k * 36; group.add(r); }
  const deckEdge = new THREE.Mesh(new THREE.TorusGeometry(42, 0.5, 4, 4), new THREE.MeshBasicMaterial({ color: new THREE.Color(3.5, 0.6, 1.6) })); deckEdge.rotation.set(Math.PI / 2, 0, Math.PI / 4); deckEdge.position.y = SPIRE.h + 0.3; group.add(deckEdge);

  // holographic signs on some facades
  const signs = makeSigns(city, group);

  // ground: streets with lane lines
  const groundMat = new THREE.MeshToonMaterial({ color: 0x23273a, gradientMap: ramp });
  groundMat.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW2;').replace('#include <fog_vertex>', '#include <fog_vertex>\n vW2 = (modelMatrix*vec4(transformed,1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW2;`).replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      { vec2 q = mod(vW2.xz + ${HALF.toFixed(1)}, ${PITCH.toFixed(1)});
        float road = 1.0 - step(${(STREET).toFixed(1)}, min(mod(q.x + ${(STREET / 2).toFixed(1)}, ${PITCH.toFixed(1)}), mod(q.y + ${(STREET / 2).toFixed(1)}, ${PITCH.toFixed(1)})));
        vec2 c = abs(mod(vW2.xz + ${HALF.toFixed(1)}, ${PITCH.toFixed(1)}));
        float dash = step(0.5, fract((vW2.x + vW2.z) / 6.0));
        float lx = smoothstep(0.25, 0.0, abs(mod(vW2.x + ${HALF.toFixed(1)}, ${PITCH.toFixed(1)}) )) ;
        diffuseColor.rgb = mix(vec3(0.30,0.31,0.40), diffuseColor.rgb, road);
        float lane = road * dash * (smoothstep(0.18,0.0,abs(mod(vW2.x + ${HALF.toFixed(1)}, ${PITCH.toFixed(1)}))) + smoothstep(0.18,0.0,abs(mod(vW2.z + ${HALF.toFixed(1)}, ${PITCH.toFixed(1)}))));
        totalEmissiveRadiance += vec3(0.9,0.75,0.4) * lane * 0.6;
      }`);
  };
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(HALF * 2 + 40, HALF * 2 + 40), groundMat); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; group.add(ground);

  // water ring + distant skyline
  const water = makeWater(); group.add(water.mesh);
  const far = new THREE.Group(); const fm = new THREE.MeshBasicMaterial({ color: 0x2a2347, fog: true });
  const R2 = rng(99); const fg = new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0);
  const fi = new THREE.InstancedMesh(fg, fm, 160);
  for (let k = 0; k < 160; k++) { const a = (k / 160) * Math.PI * 2 + R2() * 0.03, r = HALF + 420 + R2() * 300, h = 40 + R2() * 220; m4.makeScale(30 + R2() * 50, h, 30 + R2() * 50); m4.setPosition(Math.cos(a) * r, 0, Math.sin(a) * r); fi.setMatrixAt(k, m4); }
  far.add(fi); group.add(far);

  const traffic = makeTraffic(group, ramp);
  return { group, ramp, update(t, dt) { uni.uTime.value = t; water.update(t); traffic.update(dt); signs.update(t); lightMat.color.setRGB(3 + 2 * Math.max(0, Math.sin(t * 3)), 0.3, 0.4); }, uni };
}

function makeWater() {
  const mat = new THREE.ShaderMaterial({
    uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { uTime: { value: 0 } }]),
    fog: true,
    vertexShader: `varying vec3 vW; #include <fog_pars_vertex>
      void main(){ vec4 w = modelMatrix*vec4(position,1.0); vW=w.xyz; vec4 mvPosition = viewMatrix*w; gl_Position = projectionMatrix*mvPosition; #include <fog_vertex> }`.replace(/#include <(\w+)>/g, '\n#include <$1>\n'),
    fragmentShader: `uniform float uTime; varying vec3 vW; #include <fog_pars_fragment>
      float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
      void main(){ vec2 p = vW.xz*0.05; float w = sin(p.x*3.0+uTime*0.8)*sin(p.y*2.3-uTime*0.6);
        float sp = step(0.985, h(floor(vW.xz*0.6)+floor(uTime*3.0)));
        vec3 col = mix(vec3(0.10,0.12,0.30), vec3(0.55,0.32,0.55), 0.5+0.5*w);
        col += vec3(1.0,0.75,0.5)*sp*0.8;
        gl_FragColor = vec4(col,1.0); #include <fog_fragment> }`.replace(/#include <(\w+)>/g, '\n#include <$1>\n'),
  });
  const mesh = new THREE.Mesh(new THREE.RingGeometry(HALF + 30, HALF + 1400, 64, 1), mat); mesh.rotation.x = -Math.PI / 2; mesh.position.y = -0.4;
  return { mesh, update(t) { mat.uniforms.uTime.value = t; } };
}

function makeSigns(city, group) {
  const texts = ['아르카', '光速', 'NEON 24', '하늘길', '夜市', 'ARCA LINE', '빛줄', 'SKY CAFE', '環状', '라멘', 'CYBER', '星'];
  const list = []; const R = rng(5);
  const towers = city.boxes.filter(b => b.kind === 'tower' && b.maxY > 40);
  for (let k = 0; k < Math.min(46, towers.length); k++) {
    const b = towers[(R() * towers.length) | 0]; const txt = texts[(R() * texts.length) | 0];
    const cv = typeof document !== 'undefined' ? document.createElement('canvas') : null; if (!cv) break;
    const vertical = R() < 0.5; cv.width = vertical ? 64 : 256; cv.height = vertical ? 256 : 64;
    const g = cv.getContext('2d'); const hue = (R() * 360) | 0;
    g.fillStyle = `hsla(${hue},80%,12%,0.75)`; g.fillRect(0, 0, cv.width, cv.height);
    g.strokeStyle = `hsl(${hue},100%,70%)`; g.lineWidth = 4; g.strokeRect(3, 3, cv.width - 6, cv.height - 6);
    g.fillStyle = `hsl(${hue},100%,80%)`; g.font = 'bold 40px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    if (vertical) [...txt].slice(0, 5).forEach((ch, i, a) => g.fillText(ch, 32, 256 * (i + 0.5) / a.length)); else g.fillText(txt, 128, 34);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.MeshBasicMaterial({ map: tex, transparent: true, color: new THREE.Color(2.2, 2.2, 2.2), side: THREE.DoubleSide, depthWrite: false });
    const w = vertical ? 4 : 16, h = vertical ? 16 : 4;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m);
    const face = (R() * 4) | 0, y = 12 + R() * Math.min(60, b.maxY - 20);
    const cx = (b.minX + b.maxX) / 2, cz = (b.minZ + b.maxZ) / 2;
    if (face === 0) mesh.position.set(b.maxX + 0.6, y, cz + (R() - 0.5) * 6), mesh.rotation.y = Math.PI / 2;
    else if (face === 1) mesh.position.set(b.minX - 0.6, y, cz), mesh.rotation.y = -Math.PI / 2;
    else if (face === 2) mesh.position.set(cx, y, b.maxZ + 0.6);
    else mesh.position.set(cx, y, b.minZ - 0.6), mesh.rotation.y = Math.PI;
    group.add(mesh); list.push({ m, ph: R() * 6 });
  }
  return { update(t) { for (const s of list) { const f = 1.6 + 0.7 * Math.sin(t * 2 + s.ph) + (Math.sin(t * 37 + s.ph * 9) > 0.97 ? -1.2 : 0); s.m.color.setScalar(f); } } };
}

function makeTraffic(group, ramp) {
  const N = 140, R = rng(3);
  const body = new THREE.InstancedMesh(new THREE.BoxGeometry(1.9, 1.3, 4.2).translate(0, 0.9, 0), new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: ramp }), N);
  const head = new THREE.InstancedMesh(new THREE.BoxGeometry(1.7, 0.25, 0.1), new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 2.8, 2.2) }), N);
  const tail = new THREE.InstancedMesh(new THREE.BoxGeometry(1.7, 0.25, 0.1), new THREE.MeshBasicMaterial({ color: new THREE.Color(3.5, 0.2, 0.2) }), N);
  const cars = []; const cols = [0xe8e8ee, 0x22252f, 0xd9473b, 0x3b82c4, 0xf2c14e, 0x6c757d];
  for (let i = 0; i < N; i++) {
    const alongX = R() < 0.5, lane = Math.floor(R() * (NB + 1)), dir = R() < 0.5 ? 1 : -1;
    const fixed = -HALF + lane * PITCH + dir * 4.5 * (alongX ? 1 : -1);
    cars.push({ alongX, fixed, dir, s: (R() - 0.5) * HALF * 2, v: 10 + R() * 8 }); body.setColorAt(i, new THREE.Color(cols[(R() * cols.length) | 0]));
  }
  group.add(body, head, tail); body.castShadow = true;
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), one = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3(), off = new THREE.Vector3();
  const update = (dt) => {
    cars.forEach((c, i) => {
      c.s += c.v * c.dir * dt; if (c.s > HALF) c.s = -HALF; if (c.s < -HALF) c.s = HALF;
      const yaw = c.alongX ? (c.dir > 0 ? Math.PI / 2 : -Math.PI / 2) : (c.dir > 0 ? 0 : Math.PI);
      q.setFromEuler(e.set(0, yaw, 0));
      if (c.alongX) p.set(c.s, 0, c.fixed); else p.set(c.fixed, 0, c.s);
      m4.compose(p, q, one); body.setMatrixAt(i, m4);
      off.set(0, 1.0, 2.12).applyQuaternion(q).add(p); m4.compose(off, q, one); head.setMatrixAt(i, m4);
      off.set(0, 1.0, -2.12).applyQuaternion(q).add(p); m4.compose(off, q, one); tail.setMatrixAt(i, m4);
    });
    body.instanceMatrix.needsUpdate = head.instanceMatrix.needsUpdate = tail.instanceMatrix.needsUpdate = true;
  };
  update(0);
  return { update };
}

export function makeSky(scene) {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { uTime: { value: 0 }, uSun: { value: new THREE.Vector3(-0.55, 0.16, -0.82).normalize() } },
    vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); vec4 p = projectionMatrix*modelViewMatrix*vec4(position,1.0); gl_Position = p.xyww; }`,
    fragmentShader: `uniform float uTime; uniform vec3 uSun; varying vec3 vD;
      float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
      float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
      void main(){ vec3 d = normalize(vD); float y = d.y;
        vec3 top = vec3(0.10,0.10,0.32), mid = vec3(0.62,0.33,0.62), hor = vec3(1.0,0.56,0.38);
        vec3 col = mix(hor, mid, smoothstep(0.0, 0.22, y)); col = mix(col, top, smoothstep(0.18, 0.75, y));
        float sd = max(dot(d, uSun), 0.0);
        col += vec3(1.0,0.6,0.35)*pow(sd, 6.0)*0.6 + vec3(1.0,0.85,0.6)*smoothstep(0.9975,0.999,sd)*2.5;
        // stylised cloud bands
        vec2 uv = d.xz/(y+0.25)*1.4 + vec2(uTime*0.004,0.0);
        float c = n(uv*1.3)*0.6 + n(uv*3.1)*0.3 + n(uv*7.0)*0.1;
        float band = smoothstep(0.55, 0.62, c) * smoothstep(0.02, 0.15, y) * (1.0 - smoothstep(0.35, 0.7, y));
        vec3 cc = mix(vec3(1.0,0.62,0.55), vec3(0.45,0.30,0.55), smoothstep(0.05,0.4,y));
        col = mix(col, cc + vec3(0.25,0.15,0.05)*pow(sd,3.0), band*0.85);
        // stars
        float st = step(0.9965, h(floor(d.xz/(y+1.0)*420.0))) * smoothstep(0.35, 0.8, y);
        col += st * 0.8;
        col = mix(col, vec3(0.22,0.14,0.30), smoothstep(0.0,-0.2,y));
        gl_FragColor = vec4(col, 1.0); }`,
  });
  const m = new THREE.Mesh(new THREE.SphereGeometry(5000, 32, 16), mat); m.frustumCulled = false; m.renderOrder = -1; scene.add(m);
  return { mesh: m, mat };
}
