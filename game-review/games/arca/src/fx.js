// ARCA — visual effects: tether beam, GPU-light particles, shockwaves, impact stars, trails, beams.
import * as THREE from 'three';

const UP = new THREE.Vector3(0, 1, 0);
export function createFX(scene) {
  const fx = {};
  // ---------------- particles (one Points cloud, additive)
  const N = 4000;
  const pos = new Float32Array(N * 3), col = new Float32Array(N * 3), size = new Float32Array(N), alpha = new Float32Array(N);
  const vel = new Float32Array(N * 3), life = new Float32Array(N), maxLife = new Float32Array(N), drag = new Float32Array(N), grav = new Float32Array(N), size0 = new Float32Array(N);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('size', new THREE.BufferAttribute(size, 1).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('alpha', new THREE.BufferAttribute(alpha, 1).setUsage(THREE.DynamicDrawUsage));
  const pm = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uScale: { value: 600 } },
    vertexShader: `attribute float size; attribute float alpha; attribute vec3 color; varying vec3 vC; varying float vA; uniform float uScale;
      void main(){ vC = color; vA = alpha; vec4 mv = modelViewMatrix*vec4(position,1.0); gl_PointSize = size * uScale / max(1.0, -mv.z); gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying vec3 vC; varying float vA; void main(){ vec2 d = gl_PointCoord-0.5; float r = length(d); if (r>0.5) discard;
      float core = smoothstep(0.5, 0.0, r); gl_FragColor = vec4(vC * (core*core*1.6 + core*0.4) * vA, 1.0); }`,
  });
  const points = new THREE.Points(g, pm); points.frustumCulled = false; scene.add(points);
  let head = 0;
  function emit(p, v, c, s, l, o = {}) {
    const i = head; head = (head + 1) % N;
    pos.set([p.x, p.y, p.z], i * 3); vel.set([v.x, v.y, v.z], i * 3); col.set([c.r, c.g, c.b], i * 3);
    size0[i] = s; size[i] = s; life[i] = l; maxLife[i] = l; drag[i] = o.drag ?? 2; grav[i] = o.grav ?? 0; alpha[i] = 1;
  }
  const tv = new THREE.Vector3(), tc = new THREE.Color();
  function burst(p, n, c, speed, s, l, o = {}) {
    for (let k = 0; k < n; k++) {
      tv.set(Math.random() - 0.5, Math.random() - 0.5 + (o.up || 0), Math.random() - 0.5).normalize().multiplyScalar(speed * (0.3 + Math.random() * 0.7));
      if (o.dir) tv.addScaledVector(o.dir, speed * 0.6);
      tc.copy(c).multiplyScalar(0.7 + Math.random() * 0.6);
      emit(p, tv, tc, s * (0.6 + Math.random() * 0.8), l * (0.6 + Math.random() * 0.6), o);
    }
  }

  // ---------------- tether beam (hand -> anchor), shoots out over 70 ms
  const beamMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 2.2, 0.8), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  const beamCore = new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 4.6, 3.6) });
  const bgeo = new THREE.CylinderGeometry(1, 1, 1, 6, 1, true); bgeo.translate(0, 0.5, 0); bgeo.rotateX(Math.PI / 2);
  const beam = new THREE.Mesh(bgeo, beamMat), core = new THREE.Mesh(bgeo, beamCore); scene.add(beam, core); beam.visible = core.visible = false;
  const anchorGlow = new THREE.Mesh(new THREE.SphereGeometry(0.6, 10, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 3, 1.2), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); scene.add(anchorGlow); anchorGlow.visible = false;
  let tetherT = 0, tetherOn = false; const tA = new THREE.Vector3();
  fx.tether = (on, from, to, dt, tension = 0) => {
    if (!on) { if (tetherOn) { tetherOn = false; beam.visible = core.visible = anchorGlow.visible = false; } return; }
    if (!tetherOn) { tetherOn = true; tetherT = 0; }
    tetherT += dt; const k = Math.min(1, tetherT / 0.07);
    tA.copy(from).lerp(to, k); const len = from.distanceTo(tA);
    for (const m of [beam, core]) { m.visible = true; m.position.copy(from); m.lookAt(tA); }
    const wob = 1 + Math.sin(tetherT * 60) * 0.15 * (1 - k);
    beam.scale.set(0.12 * wob * (1 + tension * 0.5), 0.12 * wob, len); core.scale.set(0.035, 0.035, len);
    anchorGlow.visible = k >= 1; anchorGlow.position.copy(to); anchorGlow.scale.setScalar(0.8 + 0.3 * Math.sin(tetherT * 30));
    if (Math.random() < 0.5) emit(tv.copy(from).lerp(to, Math.random()), new THREE.Vector3((Math.random() - 0.5), (Math.random() - 0.5), (Math.random() - 0.5)), new THREE.Color(1.6, 1.1, 0.4), 0.12, 0.3);
  };

  // ---------------- shockwave rings + impact stars + beams
  const rings = [];
  const ringGeo = new THREE.RingGeometry(0.85, 1, 48);
  fx.ring = (p, color, maxR, life = 0.5, flat = true, normal) => {
    const m = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    m.position.copy(p); if (flat) m.rotation.x = -Math.PI / 2; else if (normal) m.lookAt(tv.copy(p).add(normal));
    scene.add(m); rings.push({ m, t: 0, life, maxR });
  };
  const starGeo = (() => { const s = new THREE.Shape(); const n = 8; for (let i = 0; i <= n * 2; i++) { const a = (i / (n * 2)) * Math.PI * 2, r = i % 2 ? 0.25 : 1; const x = Math.cos(a) * r, y = Math.sin(a) * r; i ? s.lineTo(x, y) : s.moveTo(x, y); } return new THREE.ShapeGeometry(s); })();
  const stars = [];
  fx.impact = (p, color, scale = 1.6, camera) => {
    const m = new THREE.Mesh(starGeo, new THREE.MeshBasicMaterial({ color, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    m.position.copy(p); if (camera) m.quaternion.copy(camera.quaternion); m.rotation.z = Math.random() * 6.28; scene.add(m); stars.push({ m, t: 0, scale });
  };
  const beams = [];
  fx.laser = (from, dir, len, width, color, life) => {
    const m = new THREE.Mesh(bgeo, new THREE.MeshBasicMaterial({ color, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
    m.position.copy(from); m.lookAt(tv.copy(from).add(dir)); m.scale.set(width, width, len); scene.add(m); beams.push({ m, t: 0, life, width });
    return m;
  };
  // boss beam (persistent while active)
  const bossBeam = new THREE.Mesh(bgeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 0.5, 1.6), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
  const bossBeamCore = new THREE.Mesh(bgeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(6, 4, 5) }));
  const tele = new THREE.Mesh(bgeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(2.5, 0.2, 0.5), transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false }));
  scene.add(bossBeam, bossBeamCore, tele); bossBeam.visible = bossBeamCore.visible = tele.visible = false;
  fx.bossBeam = (on, from, dir, t) => {
    bossBeam.visible = bossBeamCore.visible = on; if (!on) return;
    for (const m of [bossBeam, bossBeamCore]) { m.position.copy(from); m.lookAt(tv.copy(from).add(dir)); }
    const w = 1.6 + Math.sin(t * 50) * 0.25; bossBeam.scale.set(w, w, 140); bossBeamCore.scale.set(0.5, 0.5, 140);
    for (let k = 0; k < 3; k++) emit(tv.copy(from).addScaledVector(dir, Math.random() * 140), new THREE.Vector3((Math.random() - 0.5) * 6, Math.random() * 5, (Math.random() - 0.5) * 6), new THREE.Color(2, 0.4, 0.8), 0.5, 0.5, { grav: 8 });
  };
  fx.telegraph = (on, from, dir) => { tele.visible = on; if (!on) return; tele.position.copy(from); tele.lookAt(tv.copy(from).add(dir)); tele.scale.set(0.15, 0.15, 140); };

  // ---------------- speed trail ribbons from the hero (2 ribbons: hands/feet)
  const TR = 28;
  function ribbon(color) {
    const geo = new THREE.BufferGeometry(); const arr = new Float32Array(TR * 2 * 3); const a = new Float32Array(TR * 2);
    geo.setAttribute('position', new THREE.BufferAttribute(arr, 3).setUsage(THREE.DynamicDrawUsage)); geo.setAttribute('alpha', new THREE.BufferAttribute(a, 1));
    const idx = []; for (let i = 0; i < TR - 1; i++) { const q = i * 2; idx.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); } geo.setIndex(idx);
    for (let i = 0; i < TR; i++) a[i * 2] = a[i * 2 + 1] = 1 - i / TR;
    const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uC: { value: color }, uO: { value: 0 } },
      vertexShader: 'attribute float alpha; varying float vA; void main(){ vA = alpha; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0);} ',
      fragmentShader: 'uniform vec3 uC; uniform float uO; varying float vA; void main(){ gl_FragColor = vec4(uC*vA*vA*uO,1.0);} ' }));
    m.frustumCulled = false; scene.add(m);
    const pts = Array.from({ length: TR }, () => new THREE.Vector3());
    return { m, pts, init: false, push(p, width, side, opacity) {
      if (!this.init) { pts.forEach(q => q.copy(p)); this.init = true; }
      for (let i = TR - 1; i > 0; i--) pts[i].copy(pts[i - 1]); pts[0].copy(p);
      for (let i = 0; i < TR; i++) { const w = width * (1 - i / TR); arr.set([pts[i].x + side.x * w, pts[i].y + side.y * w, pts[i].z + side.z * w], i * 6); arr.set([pts[i].x - side.x * w, pts[i].y - side.y * w, pts[i].z - side.z * w], i * 6 + 3); }
      geo.attributes.position.needsUpdate = true; m.material.uniforms.uO.value = opacity;
    } };
  }
  const trailA = ribbon(new THREE.Color(1.6, 0.9, 0.4)), trailB = ribbon(new THREE.Color(0.4, 1.2, 1.8));
  fx.trail = (a, b, speed, camera) => {
    const o = Math.min(1, Math.max(0, (speed - 14) / 20));
    const side = tv.set(0, 0, 0); camera.getWorldDirection(side); side.cross(UP).normalize().cross(camera.getWorldDirection(new THREE.Vector3())).normalize();
    trailA.push(a, 0.18, side, o); trailB.push(b, 0.12, side, o * 0.8);
  };

  fx.burst = burst; fx.emit = emit;
  fx.explode = (p, big = false) => {
    const s = big ? 2.4 : 1;
    burst(p, 60 * s, new THREE.Color(3, 1.2, 0.4), 18 * s, 0.9 * s, 0.7, { drag: 3, grav: 6 });
    burst(p, 30 * s, new THREE.Color(4, 3.5, 3), 8 * s, 1.6 * s, 0.25, { drag: 6 });
    burst(p, 40 * s, new THREE.Color(1.5, 0.2, 0.7), 26 * s, 0.25, 1.2, { drag: 1.5, grav: 14 });
    fx.ring(p, new THREE.Color(3, 1.4, 0.6), 9 * s, 0.45, false, UP);
  };
  fx.dust = (p, n, speed) => burst(p, n, new THREE.Color(0.6, 0.55, 0.7), speed, 0.9, 0.7, { drag: 3, up: 0.3 });

  fx.update = (dt, camera) => {
    for (let i = 0; i < N; i++) {
      if (life[i] <= 0) { if (alpha[i] !== 0) { alpha[i] = 0; size[i] = 0; } continue; }
      life[i] -= dt; const k = Math.max(0, life[i] / maxLife[i]);
      const dr = Math.exp(-drag[i] * dt);
      vel[i * 3] *= dr; vel[i * 3 + 1] = vel[i * 3 + 1] * dr - grav[i] * dt; vel[i * 3 + 2] *= dr;
      pos[i * 3] += vel[i * 3] * dt; pos[i * 3 + 1] += vel[i * 3 + 1] * dt; pos[i * 3 + 2] += vel[i * 3 + 2] * dt;
      alpha[i] = k; size[i] = size0[i] * (0.4 + 0.6 * k);
    }
    for (const a of ['position', 'color', 'size', 'alpha']) g.attributes[a].needsUpdate = true;
    for (const r of rings) { r.t += dt; const k = r.t / r.life; r.m.scale.setScalar(0.5 + k * r.maxR); r.m.material.opacity = 1 - k; if (k >= 1) { scene.remove(r.m); r.m.material.dispose(); r.dead = true; } }
    for (const s of stars) { s.t += dt; const k = s.t / 0.16; s.m.scale.setScalar(s.scale * (0.6 + k * 0.8)); s.m.material.opacity = 1 - k; if (camera) s.m.quaternion.copy(camera.quaternion); if (k >= 1) { scene.remove(s.m); s.m.material.dispose(); s.dead = true; } }
    for (const b of beams) { b.t += dt; const k = b.t / b.life; b.m.scale.x = b.m.scale.y = b.width * (1 - k); if (k >= 1) { scene.remove(b.m); b.m.material.dispose(); b.dead = true; } }
    for (const arr of [rings, stars, beams]) for (let i = arr.length - 1; i >= 0; i--) if (arr[i].dead) arr.splice(i, 1);
  };
  fx.setScale = (h) => { pm.uniforms.uScale.value = h * 0.9; };
  return fx;
}
