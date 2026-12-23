// 잿빛 맹세 — 시각 효과: 입자(불꽃·먼지·잿불), 충격 고리, 타격 별, 칼 궤적 리본, 바닥 예고 데칼, 소환 기둥. 전부 풀링.
import * as THREE from 'three';

const UP = new THREE.Vector3(0, 1, 0);
const tv = new THREE.Vector3(), tc = new THREE.Color(); const ec = { r: 0, g: 0, b: 0 };

export function createFX(scene) {
  const fx = {};
  let R = 1; const rnd = () => (R = (R * 16807) % 2147483647) / 2147483647;
  // ───────── 입자 ─────────
  const N = 3000;
  const pos = new Float32Array(N * 3), col = new Float32Array(N * 3), size = new Float32Array(N), alpha = new Float32Array(N);
  const vel = new Float32Array(N * 3), life = new Float32Array(N), maxLife = new Float32Array(N), drag = new Float32Array(N), grav = new Float32Array(N), size0 = new Float32Array(N);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('size', new THREE.BufferAttribute(size, 1).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('alpha', new THREE.BufferAttribute(alpha, 1).setUsage(THREE.DynamicDrawUsage));
  const pm = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false,
    uniforms: { uScale: { value: 500 } },
    vertexShader: `attribute float size; attribute float alpha; attribute vec3 color; varying vec3 vC; varying float vA; uniform float uScale;
      void main(){ vC = color; vA = alpha; vec4 mv = modelViewMatrix*vec4(position,1.0); gl_PointSize = size * uScale / max(1.0, -mv.z); gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying vec3 vC; varying float vA; void main(){ vec2 d = gl_PointCoord-0.5; float r = length(d); if (r>0.5) discard;
      float core = smoothstep(0.5, 0.0, r); gl_FragColor = vec4(vC * (core*core*1.4 + core*0.3) * vA, 1.0); }`,
  });
  const points = new THREE.Points(g, pm); points.frustumCulled = false; points.renderOrder = 5; scene.add(points);
  let head = 0, liveMax = 0;
  function emit(x, y, z, vx, vy, vz, c, s, l, o) {
    const i = head; head = (head + 1) % N; if (i + 1 > liveMax) liveMax = i + 1;
    pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z; vel[i * 3] = vx; vel[i * 3 + 1] = vy; vel[i * 3 + 2] = vz;
    col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
    size0[i] = s; size[i] = s; life[i] = l; maxLife[i] = l; drag[i] = o && o.drag !== undefined ? o.drag : 2; grav[i] = o && o.grav !== undefined ? o.grav : 0; alpha[i] = 1;
  }
  // p: Vector3-like, dir: 선택(편향)
  fx.burst = (p, n, color, speed, s, l, o = {}) => {
    const c = color.isColor ? color : tc.set(color);
    for (let k = 0; k < n; k++) {
      tv.set(rnd() - 0.5, rnd() - 0.5 + (o.up || 0), rnd() - 0.5); if (o.flat) tv.y *= 0.2; tv.normalize().multiplyScalar(speed * (0.3 + rnd() * 0.7));
      if (o.dir) tv.addScaledVector(o.dir, speed * (o.dirK ?? 0.8));
      const k2 = 0.7 + rnd() * 0.6; ec.r = c.r * k2; ec.g = c.g * k2; ec.b = c.b * k2;
      emit(p.x + (o.spread ? (rnd() - 0.5) * o.spread : 0), p.y, p.z + (o.spread ? (rnd() - 0.5) * o.spread : 0), tv.x, tv.y, tv.z, ec, s * (0.6 + rnd() * 0.8), l * (0.6 + rnd() * 0.6), o);
    }
  };
  fx.emit = emit;

  // ───────── 충격 고리 (바닥) ─────────
  const ringGeo = new THREE.RingGeometry(0.86, 1, 64); ringGeo.rotateX(-Math.PI / 2);
  const rings = [];
  for (let i = 0; i < 28; i++) { const m = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); m.visible = false; m.renderOrder = 4; scene.add(m); rings.push({ m, t: 0, life: 0, r0: 0, r1: 1 }); }
  let ringHead = 0;
  fx.ring = (x, z, r1, color, life = 0.45, r0 = 0.3, y = 0.06) => {
    const R0 = rings[ringHead]; ringHead = (ringHead + 1) % rings.length;
    R0.m.visible = true; R0.m.position.set(x, y, z); R0.m.material.color.set(color); R0.t = 0; R0.life = life; R0.r0 = r0; R0.r1 = r1;
  };
  // ───────── 타격 별 (화면을 향한 빛 조각) ─────────
  const starGeo = (() => { const s = new THREE.Shape(); const n = 6; for (let i = 0; i <= n * 2; i++) { const a = (i / (n * 2)) * Math.PI * 2, r = i % 2 ? 0.16 : 1; const x = Math.cos(a) * r, y = Math.sin(a) * r * (i % 4 === 0 ? 1.6 : 1); i ? s.lineTo(x, y) : s.moveTo(x, y); } return new THREE.ShapeGeometry(s); })();
  const stars = [];
  for (let i = 0; i < 16; i++) { const m = new THREE.Mesh(starGeo, new THREE.MeshBasicMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, side: THREE.DoubleSide, toneMapped: false })); m.visible = false; m.renderOrder = 9; scene.add(m); stars.push({ m, t: 0, scale: 1, life: 0.14 }); }
  let starHead = 0;
  fx.star = (p, color, scale = 1) => { const S = stars[starHead]; starHead = (starHead + 1) % stars.length; S.m.visible = true; S.m.position.copy(p); S.m.material.color.set(color); S.t = 0; S.scale = scale; S.rot = rnd() * 6.28; };

  // ───────── 소환 기둥 ─────────
  const pillarGeo = new THREE.CylinderGeometry(0.6, 0.9, 1, 16, 1, true); pillarGeo.translate(0, 0.5, 0);
  const pillars = [];
  for (let i = 0; i < 10; i++) { const m = new THREE.Mesh(pillarGeo, new THREE.MeshBasicMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, toneMapped: false })); m.visible = false; scene.add(m); pillars.push({ m, t: 0, life: 1 }); }
  let pilHead = 0;
  fx.pillar = (x, z, color, h = 4, life = 1.1, w = 1) => { const P = pillars[pilHead]; pilHead = (pilHead + 1) % pillars.length; P.m.visible = true; P.m.position.set(x, 0, z); P.m.material.color.set(color); P.t = 0; P.life = life; P.h = h; P.w = w; };

  // ───────── 칼 궤적 리본 ─────────
  const TR = 18;
  const trGeo = new THREE.BufferGeometry(); const trPos = new Float32Array(TR * 2 * 3); const trA = new Float32Array(TR * 2); const trE = new Float32Array(TR * 2); for (let i = 0; i < TR; i++) trE[i * 2 + 1] = 1;
  trGeo.setAttribute('position', new THREE.BufferAttribute(trPos, 3).setUsage(THREE.DynamicDrawUsage)); trGeo.setAttribute('aA', new THREE.BufferAttribute(trA, 1).setUsage(THREE.DynamicDrawUsage)); trGeo.setAttribute('aE', new THREE.BufferAttribute(trE, 1));
  const tidx = []; for (let i = 0; i < TR - 1; i++) { const q = i * 2; tidx.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); } trGeo.setIndex(tidx);
  const trMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false,
    uniforms: { uC: { value: new THREE.Color(0.45, 1.9, 2.4) }, uC2: { value: new THREE.Color(2.6, 3.0, 3.2) }, uO: { value: 0 } },
    vertexShader: 'attribute float aA; attribute float aE; varying float vA; varying float vEdge; void main(){ vA = aA; vEdge = aE; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0);} ',
    fragmentShader: 'uniform vec3 uC; uniform vec3 uC2; uniform float uO; varying float vA; varying float vEdge; void main(){ float a = vA*vA; vec3 c = mix(uC, uC2, pow(vEdge, 3.0) * a); gl_FragColor = vec4(c * a * uO * (0.35 + 0.65 * vEdge), 1.0);} ' });
  const trail = new THREE.Mesh(trGeo, trMat); trail.frustumCulled = false; trail.renderOrder = 6; scene.add(trail);
  const tb = Array.from({ length: TR }, () => new THREE.Vector3()), tt = Array.from({ length: TR }, () => new THREE.Vector3());
  let trInit = false, trOn = 0;
  fx.trail = (base, tip, on, dt, color) => {
    if (!trInit) { tb.forEach(v => v.copy(base)); tt.forEach(v => v.copy(tip)); trInit = true; }
    if (color) trMat.uniforms.uC.value.copy(color);
    trOn += ((on ? 1 : 0) - trOn) * Math.min(1, dt * (on ? 40 : 10));
    for (let i = TR - 1; i > 0; i--) { tb[i].copy(tb[i - 1]); tt[i].copy(tt[i - 1]); }
    tb[0].copy(base); tt[0].copy(tip);
    if (!on) for (let i = 1; i < TR; i++) { tb[i].lerp(tb[0], 0.35); tt[i].lerp(tt[0], 0.35); }
    for (let i = 0; i < TR; i++) {
      trPos[i * 6] = tb[i].x; trPos[i * 6 + 1] = tb[i].y; trPos[i * 6 + 2] = tb[i].z;
      trPos[i * 6 + 3] = tt[i].x; trPos[i * 6 + 4] = tt[i].y; trPos[i * 6 + 5] = tt[i].z;
      trA[i * 2] = trA[i * 2 + 1] = 1 - i / (TR - 1);
    }
    trGeo.attributes.position.needsUpdate = true; trGeo.attributes.aA.needsUpdate = true; trMat.uniforms.uO.value = trOn;
  };
  fx.trailReset = () => { trInit = false; };

  // ───────── 바닥 예고 데칼 ─────────
  const geoCache = new Map();
  function teleGeo(t) {
    const key = t.type === 'arc' ? `a${t.range.toFixed(2)}_${t.angle}` : t.type === 'circle' ? `c${t.r.toFixed(2)}` : t.type === 'line' ? `l${t.len.toFixed(2)}_${t.width.toFixed(2)}` : `r${t.inner.toFixed(2)}_${t.outer.toFixed(2)}`;
    if (geoCache.has(key)) return geoCache.get(key);
    const P = [], D = [], S = [], I = [];
    const v = (x, z, d, s) => { P.push(x, 0, z); D.push(d); S.push(s); return P.length / 3 - 1; };
    if (t.type === 'arc' || t.type === 'circle') {
      const R0 = t.type === 'arc' ? t.range : t.r; const ang = t.type === 'arc' ? t.angle * Math.PI / 180 : Math.PI * 2; const seg = Math.max(16, Math.round(ang / (Math.PI * 2) * 64));
      const rings = 6;
      for (let r = 0; r <= rings; r++) for (let i = 0; i <= seg; i++) { const a = -ang / 2 + ang * i / seg; const rr = R0 * r / rings; v(Math.sin(a) * rr, Math.cos(a) * rr, r / rings, t.type === 'arc' ? i / seg : 0.5); }
      for (let r = 0; r < rings; r++) for (let i = 0; i < seg; i++) { const a = r * (seg + 1) + i, b = a + seg + 1; I.push(a, b, a + 1, a + 1, b, b + 1); }
    } else if (t.type === 'line') {
      const n = 8; for (let k = 0; k <= n; k++) for (let s = 0; s <= 1; s++) v((s - 0.5) * t.width, t.len * k / n, k / n, s);
      for (let k = 0; k < n; k++) { const a = k * 2; I.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    } else {
      const seg = 72; for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2; for (let s = 0; s <= 1; s++) { const rr = s ? t.outer : t.inner; v(Math.sin(a) * rr, Math.cos(a) * rr, 0, s); } }
      for (let i = 0; i < seg; i++) { const a = i * 2; I.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('aD', new THREE.Float32BufferAttribute(D, 1)); geo.setAttribute('aS', new THREE.Float32BufferAttribute(S, 1)); geo.setIndex(I);
    geoCache.set(key, geo); return geo;
  }
  const teleMatBase = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    uniforms: { uP: { value: 0 }, uC: { value: new THREE.Color() }, uA: { value: 0 }, uFade: { value: 1 }, uSides: { value: 0 }, uRing: { value: 0 }, uT: { value: 0 } },
    vertexShader: 'attribute float aD; attribute float aS; varying float vD; varying float vS; void main(){ vD = aD; vS = aS; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0);} ',
    fragmentShader: `uniform float uP, uA, uFade, uSides, uRing, uT; uniform vec3 uC; varying float vD; varying float vS;
      void main(){
        float edgeS = (1.0 - smoothstep(0.0, 0.05, min(vS, 1.0 - vS))) * uSides;
        float a;
        if (uRing > 0.5) {
          float band = 1.0 - smoothstep(0.0, 0.12, min(vS, 1.0 - vS));
          a = 0.12 + uP * 0.38 + band * (0.55 + 0.4 * uP);
        } else {
          float fill = step(vD, uP);
          float front = (1.0 - smoothstep(0.0, 0.035, abs(vD - uP))) * step(0.02, uP);
          float rim = smoothstep(0.9, 0.995, vD);
          float soft = 0.06 + fill * 0.22;
          vec3 cN = uC / max(1.0, max(uC.r, max(uC.g, uC.b)));
          float hard = rim * 0.75 + front * 0.8 + edgeS * 0.6 + uA * (0.5 + 0.2 * sin(uT * 60.0));
          gl_FragColor = vec4((cN * soft + uC * hard) * uFade, 1.0);
          return;
        }
        a += uA * (0.9 + 0.3 * sin(uT * 60.0));
        gl_FragColor = vec4(uC * a * uFade, 1.0);
      }`,
  });
  const decals = [];
  for (let i = 0; i < 28; i++) { const m = new THREE.Mesh(teleGeo({ type: 'circle', r: 1 }), teleMatBase.clone()); m.visible = false; m.renderOrder = 3; scene.add(m); decals.push({ m, key: null, used: false, fade: 0 }); }
  const COL = { enemy: new THREE.Color(1.15, 0.3, 0.07), boss: new THREE.Color(1.35, 0.2, 0.04), spawn: new THREE.Color(0.55, 0.18, 1.0), thin: new THREE.Color(0.9, 0.2, 0.9) };
  const active = new Map();
  fx.telegraphs = (list, dt, time) => {
    for (const d of decals) d.used = false;
    for (const t of list) {
      let d = active.get(t.key);
      if (!d) { d = decals.find(x => !x.key); if (!d) continue; d.key = t.key; d.fade = 0; active.set(t.key, d); d.m.geometry = teleGeo(t); }
      d.used = true; d.dying = false;
      const m = d.m, U = m.material.uniforms;
      m.visible = true; m.position.set(t.x, 0.045 + (t.spawn ? 0 : 0.004 * (decals.indexOf(d) % 5)), t.z); m.rotation.y = t.yaw || 0;
      d.fade = Math.min(1, d.fade + dt * 10);
      U.uP.value = Math.min(1, Math.max(0, t.p)); U.uA.value = t.active ? 1 : 0; U.uT.value = time; U.uFade.value = d.fade;
      U.uSides.value = t.type === 'arc' || t.type === 'line' ? 1 : 0; U.uRing.value = t.type === 'ring' ? 1 : 0;
      U.uC.value.copy(t.spawn ? COL.spawn : t.thin ? COL.thin : t.boss ? COL.boss : COL.enemy);
    }
    for (const d of decals) {
      if (!d.key || d.used) continue;
      d.fade -= dt * 6; d.m.material.uniforms.uFade.value = Math.max(0, d.fade);
      if (d.fade <= 0) { d.m.visible = false; active.delete(d.key); d.key = null; }
    }
  };
  fx.clearTelegraphs = () => { for (const d of decals) { d.m.visible = false; d.key = null; } active.clear(); };

  // ───────── 갱신 ─────────
  fx.update = (dt, camera) => {
    let maxAlive = 0;
    for (let i = 0; i < liveMax; i++) {
      if (life[i] <= 0) { if (alpha[i] !== 0) { alpha[i] = 0; size[i] = 0; } continue; }
      maxAlive = i + 1;
      life[i] -= dt; const k = Math.max(0, life[i] / maxLife[i]);
      const dr = Math.exp(-drag[i] * dt);
      vel[i * 3] *= dr; vel[i * 3 + 1] = vel[i * 3 + 1] * dr - grav[i] * dt; vel[i * 3 + 2] *= dr;
      pos[i * 3] += vel[i * 3] * dt; pos[i * 3 + 1] += vel[i * 3 + 1] * dt; pos[i * 3 + 2] += vel[i * 3 + 2] * dt;
      if (pos[i * 3 + 1] < 0.02 && grav[i] > 0) { pos[i * 3 + 1] = 0.02; vel[i * 3 + 1] *= -0.3; vel[i * 3] *= 0.6; vel[i * 3 + 2] *= 0.6; }
      alpha[i] = k; size[i] = size0[i] * (0.35 + 0.65 * k);
    }
    g.setDrawRange(0, Math.max(liveMax, 1));
    for (const a of ['position', 'color', 'size', 'alpha']) g.attributes[a].needsUpdate = true;
    for (const r of rings) { if (!r.m.visible) continue; r.t += dt; const k = r.t / r.life; const e = 1 - Math.pow(1 - Math.min(1, k), 3); r.m.scale.setScalar(r.r0 + (r.r1 - r.r0) * e); r.m.material.opacity = Math.max(0, 1 - k); if (k >= 1) r.m.visible = false; }
    for (const s of stars) { if (!s.m.visible) continue; s.t += dt; const k = s.t / s.life; s.m.scale.setScalar(s.scale * (0.5 + k * 0.9)); s.m.material.opacity = Math.max(0, 1 - k * k); s.m.quaternion.copy(camera.quaternion); s.m.rotateZ(s.rot); if (k >= 1) s.m.visible = false; }
    for (const p of pillars) { if (!p.m.visible) continue; p.t += dt; const k = p.t / p.life; p.m.scale.set(p.w * (1 - k * 0.6), p.h * Math.min(1, k * 4), p.w * (1 - k * 0.6)); p.m.material.opacity = Math.sin(Math.min(1, k) * Math.PI) * 0.8; if (k >= 1) p.m.visible = false; }
  };
  fx.setViewport = h => { pm.uniforms.uScale.value = h * 0.55; };
  return fx;
}
