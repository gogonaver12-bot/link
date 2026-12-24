// 잿빛 맹세 — 3D 화면: 방 교체·조명·그림자, 리그 동기화(시뮬레이션 → 애니메이터 리그), 투사체·보상 표시, 이벤트 → 효과
import * as THREE from 'three';
import { createHero } from '../hero_rig.js';
import { createEnemy } from '../enemy_rigs.js';
import { createRoom, ROOMS, makeSky } from '../env.js';
import { toon, glow, PAL } from '../toon.js';
import { HERO_META } from './clipdata.js';
import { createFX } from './fx.js';
import { createCamRig } from './camera.js';
import { skinMerge, findDynamicMeshes } from './merge.js';

const C3 = (r, g, b) => new THREE.Color(r, g, b);
const TRAIL_BASE = C3(0.45, 1.9, 2.4), TRAIL_HOT = C3(0.7, 2.4, 3.0);
const COL = { rune: C3(0.4, 1.8, 2.3), curse: C3(1.5, 0.35, 2.2), ember: C3(2.6, 0.9, 0.25), gold: C3(2.4, 1.6, 0.5), bone: C3(1.6, 1.5, 1.2), blood: C3(1.6, 0.15, 0.1), white: C3(2.5, 2.5, 2.5), frost: C3(0.6, 1.4, 2.4), dust: C3(0.45, 0.42, 0.4) };

// 툰 재질에 테두리광(프레넬) 주입 — 어두운 바닥에서 실루엣 읽힘
const rimDone = new WeakSet();
function addRim(root, color, power = 2.6, k = 0.55) {
  root.traverse(o => {
    const m = o.material; if (!m || Array.isArray(m) || !m.isMeshToonMaterial || rimDone.has(m) || m.side === THREE.BackSide) return; rimDone.add(m);
    const prev = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => { prev && prev.call(m, sh, r); sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `{ float rimF = pow(1.0 - clamp(dot(normalize(vViewPosition), normal), 0.0, 1.0), ${power.toFixed(1)}); outgoingLight += vec3(${color.r.toFixed(2)}, ${color.g.toFixed(2)}, ${color.b.toFixed(2)}) * rimF * ${k.toFixed(2)}; }\n#include <opaque_fragment>`); };
    m.customProgramCacheKey = () => 'rim' + power + k + color.getHexString();
    m.needsUpdate = true;
  });
}
function collectMeshes(root) { const out = []; root.traverse(o => { if (o.isMesh && o.name !== 'outline' && o.material && o.material.side !== THREE.BackSide) out.push({ m: o, orig: o.material }); }); return out; }

export function createView(renderer, scene, camera, hooks = {}) {
  const V = { scene, camera, room: null, roomKey: null, hooks };
  const fx = createFX(scene); V.fx = fx;
  const cam = createCamRig(camera); V.cam = cam;
  // ───────── 조명 ─────────
  const hemi = new THREE.HemisphereLight(0x6a5c8c, 0x1c1622, 1.3); scene.add(hemi);
  const moon = new THREE.DirectionalLight(0x93a4ff, 1.2); moon.castShadow = true;
  moon.shadow.mapSize.set(2048, 2048); const S = 14;
  Object.assign(moon.shadow.camera, { left: -S, right: S, top: S, bottom: -S, near: 1, far: 70 }); moon.shadow.bias = -0.0006; moon.shadow.normalBias = 0.04; moon.shadow.radius = 2.5;
  scene.add(moon, moon.target);
  const sunDir = new THREE.Vector3(-0.46, 0.84, -0.29).normalize();
  const heroLight = new THREE.PointLight(0x5ff0ff, 2.2, 7, 1.6); scene.add(heroLight);
  const pkLight = new THREE.PointLight(0xffb050, 0, 9, 1.5); scene.add(pkLight); // 보상·샘 빛 (항상 존재, 세기만 바꿈)
  let sky = null;
  scene.fog = new THREE.Fog(0x1b1426, 20, 62);
  scene.background = new THREE.Color(0x0c0912);

  // ───────── 방 ─────────
  function disposeGroup(g) {
    g.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { const ms = Array.isArray(o.material) ? o.material : [o.material]; for (const m of ms) if (!m.isMeshToonMaterial) m.dispose(); } });
  }
  V.getLayout = (key) => {
    if (V.room) { scene.remove(V.room.group); disposeGroup(V.room.group); }
    if (sky) { scene.remove(sky); sky.geometry.dispose(); sky.material.dispose(); sky = null; }
    const room = createRoom(ROOMS[key]); V.room = room; V.roomKey = key;
    room.group.traverse(o => { if (o.isMesh && o.name === 'floor') o.receiveShadow = true; });
    scene.add(room.group);
    sky = makeSky(scene, room.theme);
    scene.fog.color.setHex(room.fog.color); scene.fog.near = room.fog.near + 4; scene.fog.far = room.fog.far + 10; scene.background.setHex(room.fog.color).multiplyScalar(0.6);
    hemi.color.setHex(room.ambient.sky); hemi.groundColor.setHex(room.ambient.ground); hemi.intensity = room.ambient.intensity * 0.85;
    moon.color.setHex(room.sun.color); moon.intensity = room.sun.intensity * 1.25; sunDir.copy(room.sun.dir);
    cam.bounds = room.size / 2;
    for (const [id, ev] of enemyViews) releaseEnemy(ev); enemyViews.clear();
    for (const [, pv] of projViews) pv.obj.visible = false; projViews.clear();
    for (const pk of pickupViews) pk.group.visible = false;
    for (const b of doorBeams) b.visible = false;
    fx.clearTelegraphs(); fx.trailReset();
    return room;
  };

  // ───────── 주인공 ─────────
  const hero = createHero({ rootMotion: false }); V.hero = hero;
  scene.add(hero.root); addRim(hero.root, new THREE.Color(0.55, 0.75, 1.0), 2.8, 0.5);
  hero.root.traverse(o => { if (o.isMesh && o.name !== 'outline') o.castShadow = true; });
  const heroMeshes = collectMeshes(hero.root);
  // 관절 메시들을 SkinnedMesh 하나로(드로우콜 ~160 → ~30). 망토처럼 정점이 바뀌는 메시는 그대로.
  let heroMerge = null;
  try {
    const dyn = findDynamicMeshes(hero.root, () => { hero.play('dodge'); for (let i = 0; i < 20; i++) hero.update(1 / 60); hero.setLocomotion(6); for (let i = 0; i < 20; i++) hero.update(1 / 60); hero.setLocomotion(0); hero.play('idle', { fade: 0.02 }); for (let i = 0; i < 30; i++) hero.update(1 / 60); });
    heroMerge = skinMerge(hero.root, { skip: o => dyn.has(o) }); if (heroMerge) scene.add(heroMerge.mesh);
  } catch (e) { heroMerge = null; hero.root.traverse(o => { if (o.isMesh) o.visible = true; }); }
  V.heroMerge = heroMerge;
  const setHeroMat = mat => { if (heroMerge) { heroMerge.setOverride(mat); for (const mm of heroMeshes) if (!heroMerge.items.includes(mm.m)) mm.m.material = mat || mm.orig; } else for (const mm of heroMeshes) mm.m.material = mat || mm.orig; };
  const hurtMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 0.25, 0.2), toneMapped: false });
  const flashMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 3.0, 2.8), toneMapped: false });
  const parryMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 2.0, 0.8), toneMapped: false });
  let heroSerial = -1, heroFlash = 0, heroFlashMat = hurtMat;
  hero.onEvent(ev => { if (ev.type === 'footstep' && hooks.step) hooks.step(ev); if (ev.type === 'footstep' && V.sim) { const P = V.sim.player; if (P.loco > 4) fx.burst(tv.set(P.x, 0.08, P.z), 3, COL.dust, 1.2, 0.35, 0.5, { up: 0.6, drag: 4 }); } });
  const tv = new THREE.Vector3(), tv2 = new THREE.Vector3(), tip = new THREE.Vector3(), base = new THREE.Vector3();

  // ───────── 적 리그 풀 ─────────
  const pool = { skeleton: [], brute: [], wraith: [], golem: [] };
  const enemyViews = new Map();
  function takeEnemy(type) {
    let rig = pool[type].pop();
    if (!rig) {
      rig = createEnemy(type); rig._meshes = collectMeshes(rig.root);
      rig.root.traverse(o => { if (o.isMesh && o.name !== 'outline') o.castShadow = true; });
      addRim(rig.root, type === 'golem' ? new THREE.Color(1.0, 0.5, 0.25) : new THREE.Color(0.75, 0.55, 1.0), 2.6, 0.45);
      try {
        const dyn = findDynamicMeshes(rig.root, () => { const c = Object.keys(rig.clips).find(n => n !== 'idle' && n !== 'walk'); rig.play(c); for (let i = 0; i < 12; i++) rig.update(1 / 60); rig.play('idle', { fade: 0 }); rig.update(0.016); });
        rig._merge = skinMerge(rig.root, { skip: o => dyn.has(o) });
      } catch (e) { rig._merge = null; rig.root.traverse(o => { if (o.isMesh) o.visible = true; }); }
      rig.onEvent(ev => { const v = rig._view; if (!v) return; if (ev.type === 'footstep' && (type === 'brute' || type === 'golem') && hooks.enemyStep) hooks.enemyStep(type, v.e); });
    }
    rig.play('idle', { fade: 0 }); rig.setGlow(1); scene.add(rig.root); rig.root.visible = true;
    if (rig._merge) scene.add(rig._merge.mesh);
    return rig;
  }
  function releaseEnemy(v) {
    const rig = v.rig; scene.remove(rig.root); rig._view = null;
    if (rig._merge) { scene.remove(rig._merge.mesh); rig._merge.setOverride(null); }
    for (const mm of rig._meshes) mm.m.material = mm.orig;
    try { rig.play('idle', { fade: 0 }); rig.update(0); } catch (e) { }
    pool[v.type].push(rig);
  }
  // 투사체 표시
  const projViews = new Map(); const projPool = { bolt: [], rune: [], rock: [], reflect: [] };
  const boltGeo = new THREE.SphereGeometry(0.26, 12, 8), runeGeo = new THREE.CapsuleGeometry(0.13, 0.7, 4, 8); runeGeo.rotateX(Math.PI / 2);
  const rockGeo = new THREE.IcosahedronGeometry(0.85, 0);
  function makeProj(kind) {
    let obj;
    if (kind === 'rock') { obj = new THREE.Group(); const m = new THREE.Mesh(rockGeo, toon(0x3a302c)); m.castShadow = true; obj.add(m); const c = new THREE.Mesh(new THREE.IcosahedronGeometry(0.55, 0), glow(PAL.ember, 2.6)); obj.add(c); obj.userData.spin = m; }
    else obj = new THREE.Mesh(kind === 'bolt' ? boltGeo : runeGeo, glow(kind === 'bolt' ? PAL.curse : kind === 'reflect' ? 0xffd070 : PAL.rune, 3.2));
    scene.add(obj); return obj;
  }
  // 보상·샘·출구 표시
  const pickupViews = [];
  function pickupView(kind) {
    let pv = pickupViews.find(p => !p.group.visible && p.kind === kind);
    if (pv) return pv;
    const group = new THREE.Group();
    if (kind === 'boon') {
      const core = new THREE.Mesh(new THREE.OctahedronGeometry(0.42, 0), glow(0xffc860, 3.2)); core.position.y = 1.3; group.add(core);
      const shell = new THREE.Mesh(new THREE.OctahedronGeometry(0.7, 0), new THREE.MeshBasicMaterial({ color: C3(1.2, 0.7, 0.2), transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false, wireframe: true })); shell.position.y = 1.3; group.add(shell);
      const base0 = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.15, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: C3(1.6, 1.0, 0.3), transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false })); base0.position.y = 0.05; group.add(base0);
      group.userData = { core, shell, base0 };
    } else {
      const col = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 1.2, 6, 24, 1, true).translate(0, 3, 0), new THREE.MeshBasicMaterial({ color: C3(0.3, 1.0, 1.4), transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })); group.add(col);
      const ring = new THREE.Mesh(new THREE.RingGeometry(1.2, 1.5, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: C3(0.5, 1.6, 2.0), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); ring.position.y = 0.05; group.add(ring);
      group.userData = { col, ring };
    }
    scene.add(group); pv = { kind, group, pk: null }; pickupViews.push(pv); return pv;
  }
  const doorBeams = [];
  function doorBeam(i) {
    if (!doorBeams[i]) { const m = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.6, 7, 20, 1, true).translate(0, 3.5, 0), new THREE.MeshBasicMaterial({ color: C3(1.3, 0.85, 0.3), transparent: true, opacity: 0.3, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })); m.visible = false; scene.add(m); doorBeams[i] = m; }
    return doorBeams[i];
  }

  // ───────── 프레임 동기화 ─────────
  let time = 0;
  V.sync = (W, dt, input) => {
    V.sim = W; time += dt;
    const P = W.player;
    // 주인공
    if (P.actSerial !== heroSerial) {
      heroSerial = P.actSerial;
      if (P.act) { try { hero.play(P.act.name, P.act.name === 'heavy' ? { charge: 1.0 } : {}); } catch (e) { } }
      else { try { hero.play('idle', { fade: 0.12 }); } catch (e) { } }
    }
    if (P.act && P.act.name === 'heavy' && P.act.released && !P.act._sent) { P.act._sent = true; try { const a = hero._debug && hero._debug().action; if (a && a.name === 'heavy') a.charge = Math.min(a.charge, a.held); } catch (e) { } }
    hero.setLocomotion(P.act ? 0 : P.loco);
    hero.root.position.set(P.x, 0, P.z); hero.root.rotation.y = P.yaw;
    hero.update(P.animAcc); P.animAcc = 0;
    if (heroMerge) heroMerge.update();
    if (hero.model && hero.model.runeMats && W.mods.bladeGlow > 0) for (const m of hero.model.runeMats) m.color.multiplyScalar(1 + W.mods.bladeGlow * 0.35);
    // 칼 궤적
    hero.swordBase(base); hero.swordTip(tip);
    const sw = W.sword || (W.sword = { bx: 0, bz: 0, tx: 0, tz: 0, ptx: 0, ptz: 0 });
    sw.ptx = sw.tx || tip.x; sw.ptz = sw.tz || tip.z; sw.bx = base.x; sw.bz = base.z; sw.tx = tip.x; sw.tz = tip.z;
    let trailOn = false;
    if (P.act) { const m = HERO_META[P.act.name]; if (m && m.hit && P.act.t >= m.hit[0] - 0.05 && P.act.t <= m.hit[1] + 0.05) trailOn = true; }
    fx.trail(base, tip, trailOn, dt, W.mods.frost > 0 ? COL.frost : W.mods.bladeGlow > 0 ? TRAIL_HOT : TRAIL_BASE);
    heroLight.position.set(P.x + 0.6, 3.4, P.z + 0.6); heroLight.intensity = 0.9 + (trailOn ? 1.6 : 0) + W.mods.bladeGlow;
    // 피격·막기 번쩍임
    if (heroFlash > 0) { heroFlash -= dt; setHeroMat(heroFlash > 0 ? heroFlashMat : null); }
    // 회피 잔상 입자
    if (P.act && P.act.name === 'dodge' && P.act.t < 0.38) fx.burst(tv.set(P.x, 0.9, P.z), 2, COL.rune, 0.6, 0.5, 0.35, { spread: 0.6, drag: 3 });
    if (P.act && P.act.name === 'heavy' && !P.act.released && P.act.t >= 0.3) { const k = P.act.held; fx.burst(tip, 1 + Math.round(k * 2), COL.rune, 1.5 + k * 2, 0.25 + k * 0.2, 0.3, { drag: 2 }); }

    // 적
    const seen = new Set();
    for (const e of W.enemies) {
      seen.add(e.id);
      let v = enemyViews.get(e.id);
      if (!v) { v = { e, type: e.type, rig: takeEnemy(e.type), serial: -1, flashOn: false }; v.rig._view = v; enemyViews.set(e.id, v); }
      v.e = e;
      const rig = v.rig;
      if (e.serial !== v.serial) { v.serial = e.serial; try { rig.play(e.clip); } catch (err) { } }
      if (e.clip === 'idle') rig.setLocomotion(e.loco);
      rig.consumeRootMotion();
      let y = 0;
      if (e.state === 'spawn') y = -1.8 * Math.pow(1 - Math.min(1, e.st), 2);
      if (!e.alive) { const dd = rig.clips.death ? rig.clips.death.dur : 2.5; y = -Math.min(2.5, Math.max(0, e.deathT - dd - 0.2) * (e.boss ? 0.8 : 1.6)); }
      let jx = 0, jz = 0; if (e.hitShake > 0 && W.hitstop > 0) { jx = (Math.random() - 0.5) * 0.12; jz = (Math.random() - 0.5) * 0.12; }
      rig.root.position.set(e.x + jx, y, e.z + jz); rig.root.rotation.y = e.yaw;
      const wind = e.state === 'attack' && e.atk && e.atk.m.hit && e.t < e.atk.m.hit[0];
      const windP = wind ? e.t / e.atk.m.hit[0] : 0;
      rig.setGlow(e.glow * (wind ? 1 + windP * 1.6 : 1) * (e.armorT > 0 ? 1.4 : 1));
      rig.update(e.animAcc); e.animAcc = 0;
      if (rig._merge) rig._merge.update();
      // 흰 번쩍임
      const fl = e.flash > 0;
      if (fl !== v.flashOn) { v.flashOn = fl; if (rig._merge) rig._merge.setOverride(fl ? flashMat : null); for (const mm of rig._meshes) if (!rig._merge || !rig._merge.items.includes(mm.m)) mm.m.material = fl ? flashMat : mm.orig; }
      if (e.slowT > 0 && Math.random() < dt * 10) fx.burst(tv.set(e.x, 1.2, e.z), 1, COL.frost, 0.6, 0.35, 0.6, { spread: e.r * 1.6, up: 0.6 });
      if (e.elite && e.alive && Math.random() < dt * 14) fx.burst(tv.set(e.x, 0.3, e.z), 1, COL.gold, 0.8, 0.35, 0.8, { spread: e.r * 2, up: 1.6, drag: 1 });
      if (e.armorT > 0 && Math.random() < dt * 12) fx.burst(tv.set(e.x, 1.4, e.z), 1, COL.curse, 0.8, 0.4, 0.4, { spread: e.r * 1.5, up: 0.8 });
      if (e.boss && e.alive && e.phase === 2 && Math.random() < dt * 30) fx.burst(tv.set(e.x + (Math.random() - 0.5) * 3, 2 + Math.random() * 4, e.z + (Math.random() - 0.5) * 3), 1, COL.ember, 1.2, 0.5, 0.9, { up: 1.4, drag: 1 });
    }
    for (const [id, v] of enemyViews) if (!seen.has(id)) { releaseEnemy(v); enemyViews.delete(id); }
    // 투사체
    const pseen = new Set();
    for (const p of W.projectiles) {
      pseen.add(p.id);
      let pv = projViews.get(p.id);
      const kind = p.kind;
      if (pv && pv.kind !== kind) { pv.obj.visible = false; projPool[pv.kind].push(pv.obj); projViews.delete(p.id); pv = null; }
      if (!pv) { const obj = projPool[kind].pop() || makeProj(kind); obj.visible = true; pv = { obj, kind }; projViews.set(p.id, pv); }
      pv.obj.position.set(p.x, p.y, p.z);
      if (kind !== 'rock') pv.obj.rotation.y = Math.atan2(p.vx, p.vz);
      else pv.obj.userData.spin.rotation.x += dt * 5;
      const c = kind === 'bolt' ? COL.curse : kind === 'rock' ? COL.ember : kind === 'reflect' ? COL.gold : COL.rune;
      fx.burst(pv.obj.position, kind === 'rock' ? 2 : 2, c, 0.5, kind === 'rock' ? 0.6 : 0.32, 0.3, { drag: 3 });
    }
    for (const [id, pv] of projViews) if (!pseen.has(id)) { pv.obj.visible = false; projPool[pv.kind].push(pv.obj); projViews.delete(id); }
    // 보상
    for (const pv of pickupViews) if (pv.pk && (pv.pk.used || !W.pickups.includes(pv.pk))) { if (pv.group.visible) { fx.burst(tv.set(pv.pk.x, 1.3, pv.pk.z), 40, pv.kind === 'boon' ? COL.gold : COL.rune, 6, 0.7, 0.8, { up: 0.5, drag: 2 }); fx.ring(pv.pk.x, pv.pk.z, 4, pv.kind === 'boon' ? COL.gold : COL.rune, 0.6); } pv.group.visible = false; pv.pk = null; }
    let pkOn = false;
    for (const pk of W.pickups) {
      if (pk.used) continue;
      if (!pkOn) { pkOn = true; pkLight.position.set(pk.x, 1.6, pk.z); pkLight.color.setHex(pk.kind === 'boon' ? 0xffb050 : 0x60e0ff); pkLight.intensity += (3.2 - pkLight.intensity) * Math.min(1, dt * 3); }
      let pv = pickupViews.find(p => p.pk === pk);
      if (!pv) { pv = pickupView(pk.kind); pv.pk = pk; pv.group.visible = true; pv.group.position.set(pk.x, 0, pk.z); }
      const u = pv.group.userData;
      if (pk.kind === 'boon') { u.core.rotation.y += dt * 2; u.shell.rotation.y -= dt * 0.8; u.shell.rotation.x += dt * 0.5; u.core.position.y = u.shell.position.y = 1.3 + Math.sin(time * 2.4) * 0.15; u.base0.scale.setScalar(1 + Math.sin(time * 3) * 0.08); if (Math.random() < dt * 20) fx.burst(tv.set(pk.x, 0.2, pk.z), 1, COL.gold, 0.8, 0.4, 1.2, { spread: 1.6, up: 2.5, drag: 0.5 }); }
      else { u.col.material.opacity = 0.25 + Math.sin(time * 2) * 0.08; u.ring.scale.setScalar(1 + Math.sin(time * 2.5) * 0.06); if (Math.random() < dt * 16) fx.burst(tv.set(pk.x, 0.2, pk.z), 1, COL.rune, 0.6, 0.45, 1.6, { spread: 1.8, up: 2.2, drag: 0.4 }); }
    }
    if (!pkOn) pkLight.intensity = Math.max(0, pkLight.intensity - dt * 6);
    // 출구 빛기둥
    if (W.layout && W.room) {
      let k = 0;
      for (const d of W.layout.doors) { if (d === W.room.entry) continue; const b = doorBeam(k++); b.visible = !!d.isOpen && W.room.doorsOpen; if (b.visible) { const inX = -Math.sign(d.x) * 1.2, inZ = -Math.sign(d.z) * 1.2; b.position.set(d.x + inX, 0, d.z + inZ); b.material.opacity = 0.22 + Math.sin(time * 3) * 0.08; if (Math.random() < dt * 10) fx.burst(tv.set(b.position.x, 0.3, b.position.z), 1, COL.gold, 0.6, 0.4, 1.4, { spread: 2, up: 2.4, drag: 0.4 }); } }
      for (; k < doorBeams.length; k++) doorBeams[k].visible = false;
    }
    // 예고
    fx.telegraphs(W.telegraphs, dt, time);
    // 방 갱신
    if (V.room) V.room.update(dt, time);
    // 카메라
    let lx = 0, lz = 0;
    if (input && (input.ax || input.az)) { const L = Math.hypot(input.ax, input.az); const k = Math.min(1, L / 6) * 1.6; lx = input.ax / L * k; lz = input.az / L * k; }
    lx += P.vx * 0.18; lz += P.vz * 0.18;
    // 보스전: 더 멀리 + 보스 쪽으로 살짝 당겨 둘 다 보이게
    const B = W.boss && W.boss.alive ? W.boss : null;
    let bd = 0; if (B) { lx += (B.x - P.x) * 0.38; lz += (B.z - P.z) * 0.38; bd = Math.hypot(B.x - P.x, B.z - P.z); }
    cam.dist += ((B ? 24 + Math.min(5, bd * 0.35) : 16.5) - cam.dist) * Math.min(1, dt * 2.5);
    cam.update(dt, P.x, P.z, lx, lz, camera.aspect);
    // 그림자 카메라: 플레이어 따라가기(텍셀 맞춤)
    const tex = (2 * S) / 2048; const sx = Math.round(cam.cur.x / tex) * tex, sz = Math.round(cam.cur.z / tex) * tex;
    moon.target.position.set(sx, 0, sz); moon.position.set(sx + sunDir.x * 30, sunDir.y * 30, sz + sunDir.z * 30);
    fx.update(dt, camera);
  };

  // ───────── 이벤트 → 효과 ─────────
  const bodyPos = (id, out, y = 1.2) => { const v = enemyViews.get(id); if (v) out.set(v.e.x, y, v.e.z); return out; };
  V.onEvent = (ev, post, Wn) => {
    if (Wn) V.sim = Wn;
    const W = V.sim; const P = W ? W.player : null;
    switch (ev.type) {
      case 'hit': {
        tv.set(ev.x, ev.y, ev.z);
        const big = ev.kind === 'finisher' || ev.kind === 'heavy' || ev.kind === 'riposte' || ev.crit;
        const dir = tv2.set(ev.dirX, 0.3, ev.dirZ).normalize();
        const c = ev.blocked ? COL.white : ev.weak ? COL.ember : ev.crit ? COL.gold : COL.rune;
        fx.burst(tv, big ? 26 : 12, c, big ? 9 : 6, big ? 0.32 : 0.22, 0.35, { dir, dirK: 0.9, drag: 4, grav: 6 });
        fx.burst(tv, big ? 10 : 4, ev.enemyType === 'skeleton' ? COL.bone : ev.enemyType === 'golem' ? COL.ember : ev.enemyType === 'wraith' ? COL.curse : COL.blood, 4, 0.3, 0.5, { dir, dirK: 0.6, grav: 9, drag: 1.5 });
        fx.star(tv, ev.crit ? COL.gold : ev.weak ? COL.ember : COL.white, big ? 1.3 : 0.75);
        cam.shake(big ? 0.38 : ev.kind === 'skill' ? 0.08 : 0.14);
        if (big) { cam.zoomPunch(0.6); post.kick({ ca: ev.kind === 'riposte' ? 1 : 0.6 }); }
        if (ev.kind === 'finisher' || ev.kind === 'heavy') fx.ring(ev.x, ev.z, 2.6, COL.rune, 0.3);
        break;
      }
      case 'slamFx': fx.ring(ev.x, ev.z, ev.r + 0.6, COL.rune, 0.35); fx.burst(tv.set(ev.x, 0.15, ev.z), 24, COL.dust, 5, 0.6, 0.6, { flat: true, drag: 4 }); fx.burst(tv, 16, COL.rune, 6, 0.25, 0.4, { up: 0.6, drag: 3, grav: 5 }); cam.shake(0.25); break;
      case 'enemyDie': {
        tv.set(ev.x, 1.0, ev.z);
        const c = ev.enemyType === 'wraith' ? COL.curse : ev.enemyType === 'golem' ? COL.ember : COL.bone;
        fx.burst(tv, ev.boss ? 160 : 34, c, ev.boss ? 14 : 6, 0.4, ev.boss ? 1.6 : 0.8, { up: 0.6, drag: 2, grav: 4 });
        fx.burst(tv, ev.boss ? 60 : 12, COL.curse, 2, 0.5, 1.6, { up: 2.5, drag: 0.6, spread: 1 });
        fx.ring(ev.x, ev.z, ev.boss ? 12 : 3.2, ev.boss ? COL.ember : COL.curse, ev.boss ? 1.2 : 0.5);
        cam.shake(ev.boss ? 1.0 : 0.22); if (ev.boss) { cam.zoomPunch(1); post.kick({ flash: 0.9, ca: 1.5, color: 0xffe0b0 }); cam.showcase(ev.x, ev.z, 3.2, 0.7); }
        break;
      }
      case 'stagger': tv.set(ev.x, ev.boss ? 3.5 : 1.6, ev.z); fx.burst(tv, ev.boss ? 50 : 18, COL.gold, ev.boss ? 8 : 5, 0.35, 0.6, { up: 0.5, drag: 3 }); fx.ring(ev.x, ev.z, ev.boss ? 6 : 2.5, COL.gold, 0.45); cam.shake(ev.boss ? 0.5 : 0.2); if (ev.boss) post.kick({ flash: 0.25, color: 0xffd080 }); break;
      case 'block': tv.set(ev.x, 1.3, ev.z); fx.burst(tv, 10, COL.white, 5, 0.22, 0.25, { drag: 5 }); fx.star(tv, COL.white, 0.7); break;
      case 'armor': tv.set(ev.x, 1.4, ev.z); fx.ring(ev.x, ev.z, 1.8, COL.curse, 0.35); break;
      case 'parry': {
        tv.set(ev.x, 1.3, ev.z);
        fx.burst(tv, 40, COL.gold, 9, 0.35, 0.5, { drag: 3 }); fx.star(tv, COL.gold, 1.8); fx.ring(ev.x, ev.z, 4.5, COL.gold, 0.4);
        cam.shake(0.45); cam.zoomPunch(0.9); post.kick({ flash: 0.55, ca: 1.2, color: 0xffe6a0 });
        heroFlash = 0.08; heroFlashMat = parryMat;
        break;
      }
      case 'reflect': fx.star(tv.set(ev.x, 1.4, ev.z), COL.gold, 1); break;
      case 'playerHurt': tv.set(ev.x, 1.2, ev.z); fx.burst(tv, 20, COL.blood, 5, 0.3, 0.5, { grav: 8, drag: 2 }); cam.shake(ev.big ? 0.55 : 0.35); post.kick({ hurt: 1, ca: 0.8 }); heroFlash = 0.1; heroFlashMat = hurtMat; break;
      case 'ward': tv.set(ev.x, 1.2, ev.z); fx.ring(ev.x, ev.z, 2.2, COL.rune, 0.4); fx.burst(tv, 20, COL.rune, 5, 0.3, 0.4); break;
      case 'dodge': fx.ring(ev.x, ev.z, 1.6, COL.rune, 0.25, 0.4); fx.burst(tv.set(ev.x, 0.1, ev.z), 10, COL.dust, 3, 0.5, 0.5, { flat: true, drag: 4 }); break;
      case 'dodged': fx.burst(tv.set(ev.x, 1.0, ev.z), 8, COL.white, 2.5, 0.3, 0.3); break;
      case 'skill': fx.ring(ev.x, ev.z, ev.r, COL.rune, 0.55); fx.ring(ev.x, ev.z, ev.r * 0.7, COL.white, 0.4); break;
      case 'cast': if (P) { fx.burst(tv.set(P.x + Math.sin(P.yaw) * 0.7, 1.3, P.z + Math.cos(P.yaw) * 0.7), 14, COL.rune, 4, 0.3, 0.3, { drag: 4 }); } break;
      case 'projHit': fx.burst(tv.set(ev.x, 1.2, ev.z), 14, ev.owner === 'enemy' ? COL.curse : COL.rune, 5, 0.3, 0.35, { drag: 4 }); break;
      case 'shockwave': fx.ring(ev.x, ev.z, ev.r, ev.kind === 'ember' ? COL.ember : COL.rune, 0.4); fx.burst(tv.set(ev.x, 0.6, ev.z), ev.kind === 'ember' ? 30 : 18, ev.kind === 'ember' ? COL.ember : COL.rune, 7, 0.35, 0.5, { flat: true, drag: 3, up: 0.2 }); cam.shake(0.15); break;
      case 'enemyImpact': {
        const big = ev.boss; fx.ring(ev.x, ev.z, ev.r + 0.4, big ? COL.ember : C3(1.6, 0.6, 0.3), big ? 0.55 : 0.4);
        fx.burst(tv.set(ev.x, 0.15, ev.z), big ? 40 : 18, COL.dust, big ? 8 : 5, big ? 0.9 : 0.6, 0.8, { flat: true, drag: 3 });
        if (big) fx.burst(tv, 30, COL.ember, 7, 0.3, 0.7, { up: 1, grav: 9, drag: 1.5 });
        if (P) { const d = Math.hypot(P.x - ev.x, P.z - ev.z); cam.shake((big ? 0.75 : 0.35) * Math.max(0.25, 1 - d / 20)); if (big) cam.zoomPunch(0.35); }
        break;
      }
      case 'roar': fx.ring(ev.x, ev.z, ev.r + 1, COL.ember, 0.8); fx.ring(ev.x, ev.z, ev.r * 0.6, COL.white, 0.6); cam.shake(0.9); post.kick({ ca: 2, flash: 0.3, color: 0xff7040 }); break;
      case 'bossRoarStart': cam.showcase(ev.x, ev.z, 3.2, 0.8); break;
      case 'spawn': fx.pillar(ev.x, ev.z, ev.boss ? COL.ember : ev.elite ? COL.gold : COL.curse, ev.boss ? 9 : 4.5, ev.boss ? 2 : 1.1, ev.boss ? 3 : 1); fx.burst(tv.set(ev.x, 0.2, ev.z), ev.boss ? 60 : 20, ev.elite ? COL.gold : COL.curse, 3, 0.45, 1.0, { up: 2, spread: 1.2, drag: 1.5 }); break;
      case 'blinkStart': fx.burst(tv.set(ev.x, 1.2, ev.z), 16, COL.curse, 3, 0.4, 0.6, { up: 0.5 }); break;
      case 'blink': fx.burst(tv.set(ev.x, 1.2, ev.z), 24, COL.curse, 4, 0.4, 0.6); fx.burst(tv.set(ev.tx, 1.2, ev.tz), 24, COL.curse, 4, 0.4, 0.6); fx.ring(ev.tx, ev.tz, 2, COL.curse, 0.4); break;
      case 'enemyAttack': if (ev.boss && ev.clip === 'charge') cam.shake(0.15); break;
      case 'heal': if (P) fx.burst(tv.set(P.x, 1.0, P.z), 10, C3(0.6, 2.0, 0.8), 2, 0.35, 0.7, { up: 1.5, spread: 0.6 }); break;
      case 'fountain': fx.burst(tv.set(ev.x, 0.5, ev.z), 80, COL.rune, 6, 0.5, 1.2, { up: 1.6, drag: 1.5 }); post.kick({ flash: 0.3, color: 0x80f0ff }); break;
      case 'boonTaken': if (P) { fx.burst(tv.set(P.x, 1.2, P.z), 50, COL.gold, 6, 0.4, 0.8, { up: 0.8, drag: 2 }); fx.ring(P.x, P.z, 3.5, COL.gold, 0.5); fx.pillar(P.x, P.z, COL.gold, 5, 0.9, 0.9); } break;
      case 'roomLoaded': if (P) { cam.snap(P.x, P.z); V.resetHero(P.x, P.z, P.yaw); } break;
      case 'bossFight': break;
      case 'heavyRelease': break;
    }
  };
  // 시작 화면용: 영웅을 방 가운데 세우고 천천히 도는 카메라
  V.titleFrame = (dt) => {
    time += dt;
    hero.setLocomotion(0); hero.update(dt); if (heroMerge) heroMerge.update();
    hero.swordBase(base); hero.swordTip(tip); fx.trail(base, tip, false, dt);
    if (V.room) V.room.update(dt, time);
    cam.yaw = (45 + Math.sin(time * 0.12) * 22) * Math.PI / 180;
    const d = cam.dist, pt = cam.pitch; cam.dist = 9.5; cam.pitch = 38 * Math.PI / 180; const ax = cam.axes(); const wide = camera.aspect > 1 ? 1 : 0; const sx = 2.4 * wide, sy = wide ? 0.6 : -1.2; cam.update(dt, hero.root.position.x + ax.rx * sx + ax.fx * sy, hero.root.position.z + ax.rz * sx + ax.fz * sy, 0, 0, camera.aspect); cam.dist = d; cam.pitch = pt;
    heroLight.position.set(hero.root.position.x + 0.6, 3.4, hero.root.position.z + 0.6);
    moon.target.position.copy(hero.root.position); moon.position.copy(hero.root.position).addScaledVector(sunDir, 30);
    if (Math.random() < dt * 20) fx.burst(tv.set(hero.root.position.x + (Math.random() - 0.5) * 8, 0.1, hero.root.position.z + (Math.random() - 0.5) * 8), 1, COL.ember, 0.5, 0.3, 3, { up: 3, drag: 0.3 });
    fx.update(dt, camera);
  };
  // 셰이더 미리 컴파일: 적 4종·효과 풀을 잠깐 보이게 하고 compile → 첫 등장 때 멈칫 없음
  V.prewarm = (renderer) => {
    const tmp = [];
    for (const t of ['skeleton', 'brute', 'wraith', 'golem']) { const rig = takeEnemy(t); rig.root.position.set(0, -50, 0); if (rig._merge) rig._merge.update(); tmp.push({ rig, type: t }); }
    const hidden = []; scene.traverse(o => { if ((o.isMesh || o.isPoints) && !o.visible && o.parent === scene) { hidden.push(o); o.visible = true; } });
    for (const k of ['bolt', 'rune', 'rock', 'reflect']) { const o = makeProj(k); o.position.y = -50; projPool[k].push(o); o.visible = false; hidden.push(o); o.visible = true; }
    pickupView('boon').group.visible = true; pickupView('fountain').group.visible = true;
    try { renderer.compile(scene, camera); } catch (e) { }
    for (const o of hidden) o.visible = false;
    for (const pv of pickupViews) pv.group.visible = false;
    for (const v of tmp) releaseEnemy(v);
  };
  // 죽음·승리 자세에서 되살리고 발 위치를 새 자리로 (방 이동·재시작)
  V.resetHero = (x, z, yaw) => {
    heroSerial = V.sim ? V.sim.player.actSerial : -1;
    try { hero.play('parry', { fade: 0.02 }); hero.root.position.set(x, 0, z); hero.root.rotation.y = yaw; hero.update(0.016); hero.play('idle', { fade: 0.02 }); hero.update(0.016); hero.update(0.016); if (heroMerge) heroMerge.update(); } catch (e) { }
    fx.trailReset();
  };
  V.resetCam = () => { cam.yaw = 45 * Math.PI / 180; cam.dist = 16.5; };
  V.worldToScreen = (x, y, z, out) => { tv.set(x, y, z).project(camera); out.x = (tv.x * 0.5 + 0.5) * innerWidth; out.y = (-tv.y * 0.5 + 0.5) * innerHeight; out.vis = tv.z < 1; return out; };
  return V;
}
