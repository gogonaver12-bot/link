// ARCA — boot, input, camera, missions, HUD, game loop.
import * as THREE from 'three';
import { genCity, buildCityMeshes, makeSky, roofAt, raycast, SPIRE, HALF } from './world.js';
import { createPlayer, P, lerpAngle } from './player.js';
import { createCombat, RANKS } from './combat.js';
import { createFX } from './fx.js';
import { createPost } from './post.js';
import { createHero } from './hero.js';
import { SFX } from './audio.js';

const $ = (id) => document.getElementById(id);
const touch = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
if (touch) document.body.classList.add('touch');
const quality = touch ? 0 : 1;

// ---------------------------------------------------------------- renderer / scene
const canvas = $('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, touch ? 1.25 : 1.5));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.08;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0xa8708f, 0.0017);
const camera = new THREE.PerspectiveCamera(70, innerWidth / innerHeight, 0.2, 6000);

const sky = makeSky(scene);
const sunDir = new THREE.Vector3(-0.55, 0.16, -0.82).normalize();
scene.add(new THREE.HemisphereLight(0xb9c4ff, 0x5a3550, 1.5));
const sun = new THREE.DirectionalLight(0xffb27a, 2.6); sun.castShadow = true;
sun.shadow.mapSize.set(touch ? 1024 : 2048, touch ? 1024 : 2048);
Object.assign(sun.shadow.camera, { left: -70, right: 70, top: 70, bottom: -70, near: 1, far: 600 }); sun.shadow.bias = -0.0008; sun.shadow.normalBias = 0.6;
scene.add(sun, sun.target);
const rim = new THREE.DirectionalLight(0x6fd4ff, 0.9); rim.position.set(300, 200, 400); scene.add(rim);

// fresnel rim light injected into every toon material (anime edge glow)
const rimDone = new WeakSet();
function addRim(root, color = new THREE.Color(1.0, 0.72, 0.5), power = 3.0, k = 0.9) {
  root.traverse(o => { const m = o.material; if (!m || Array.isArray(m) || !m.isMeshToonMaterial || rimDone.has(m) || m.side === THREE.BackSide) return; rimDone.add(m);
    const prev = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { prev && prev.call(m, sh, r);
      sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `{ float rimF = pow(1.0 - clamp(dot(normalize(vViewPosition) * -1.0, normal), 0.0, 1.0), ${power.toFixed(1)}); outgoingLight += vec3(${color.r.toFixed(2)}, ${color.g.toFixed(2)}, ${color.b.toFixed(2)}) * rimF * ${k.toFixed(2)}; }\n#include <opaque_fragment>`); };
    m.needsUpdate = true; });
}
const city = genCity(7);
const cityMesh = buildCityMeshes(city, scene, quality);
const fx = createFX(scene);
const post = createPost(renderer, scene, camera, quality);
post.resize(innerWidth, innerHeight);

// ---------------------------------------------------------------- player / hero / combat
const START = new THREE.Vector3(-330, 0, -330); START.y = roofAt(city, START.x, START.z) + P.R + 0.1;
const pl = createPlayer(city, START.clone());
const hero = createHero(); scene.add(hero.root); addRim(hero.root);
const combat = createCombat(scene, city, pl);
scene.addEventListener?.('childadded', () => {});
let rimTick = 0;

// shards (collectibles)
const save = loadSave();
const shardGeo = new THREE.OctahedronGeometry(0.7, 0), shardMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 2.3, 0.7) });
const shardMesh = new THREE.InstancedMesh(shardGeo, shardMat, city.shards.length); scene.add(shardMesh);
const got = new Set(save.shards || []);
function placeShards(t) {
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(), p = new THREE.Vector3();
  city.shards.forEach((sh, i) => { const g = got.has(i); q.setFromEuler(e.set(0, t * 2 + i, 0)); s.setScalar(g ? 0 : 1); p.set(sh.x, sh.y + Math.sin(t * 2 + i) * 0.3, sh.z); m4.compose(p, q, s); shardMesh.setMatrixAt(i, m4); });
  shardMesh.instanceMatrix.needsUpdate = true;
}
function applyUpgrades() {
  const lv = Math.floor(got.size / 12);
  pl.maxDashes = 1 + Math.min(2, Math.floor((lv + 2) / 3)); pl.swingBoost = 1 + Math.min(0.25, Math.floor((lv + 1) / 3) * 0.06); pl.maxHp = 100 + Math.min(80, Math.floor(lv / 3) * 20);
  return lv;
}

// rings (mission waypoints)
const ringMeshes = [];
const ringMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 2.0, 0.6), transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false });
const ringGeo = new THREE.TorusGeometry(4.2, 0.28, 6, 40);
function setRings(list) {
  ringMeshes.forEach(r => scene.remove(r.m)); ringMeshes.length = 0;
  list.forEach((p, i) => { const m = new THREE.Mesh(ringGeo, ringMat.clone()); m.position.copy(p); scene.add(m); ringMeshes.push({ m, p, i, done: false }); });
  orientRings();
}
function orientRings() { ringMeshes.forEach((r, i) => { const nx = ringMeshes[i + 1] ? ringMeshes[i + 1].p : r.p.clone().add(new THREE.Vector3(0, 0, 1)); r.m.lookAt(nx); }); }
function routeRings(from, to, n, alt = 26) {
  const out = []; for (let i = 1; i <= n; i++) { const k = i / n; const x = THREE.MathUtils.lerp(from.x, to.x, k) + Math.sin(i * 1.7) * 18, z = THREE.MathUtils.lerp(from.z, to.z, k) + Math.cos(i * 1.3) * 18; const roof = roofAt(city, x, z); out.push(new THREE.Vector3(x, Math.max(roof + 8, alt + Math.sin(i) * 8), z)); }
  return out;
}

// ---------------------------------------------------------------- missions
const M = [
  { id: 'swing', t: '첫 비행', h: touch ? '스윙 버튼을 누르고 있으면 빛줄로 날아요. 링을 통과하세요' : 'Shift 또는 오른쪽 클릭을 누르고 있으면 빛줄 스윙. 링을 통과하세요',
    start() { setRings(routeRings(pl.p, new THREE.Vector3(-170, 0, -200), 7, 30)); }, done: () => ringMeshes.every(r => r.done) },
  { id: 'perfect', t: '완벽 놓기', h: '몸이 위로 솟을 때 스윙을 떼면 가속! 3번 성공하기', start() { mstate.perfect = 0; }, prog: () => `${mstate.perfect}/3`, done: () => mstate.perfect >= 3 },
  { id: 'climb', t: '벽 달리기', h: touch ? '벽에 닿은 채 위로 밀면 벽을 달려 올라가요. 표시된 옥상까지' : '벽에 닿은 채 W를 누르면 벽을 달려 올라가요. 표시된 옥상까지',
    start() { const b = tallestNear(pl.p, 160); mstate.target = new THREE.Vector3((b.minX + b.maxX) / 2, b.maxY + 1, (b.minZ + b.maxZ) / 2); }, done: () => mstate.target && pl.p.distanceTo(mstate.target) < 9 },
  { id: 'zip', t: '빛줄 도약', h: touch ? '조준점에 집 버튼: 그 지점으로 순식간에 날아가요. 3번' : '조준점을 보고 E: 그 지점으로 순식간에 날아가요. 3번', start() { mstate.zips = 0; }, prog: () => `${mstate.zips}/3`, done: () => mstate.zips >= 3 },
  { id: 'fight1', t: '드론 습격', h: touch ? '공격 버튼: 가장 가까운 드론에게 날아차기. 공중에서 이어 차기!' : '왼쪽 클릭: 조준한 드론에게 날아차기. 공중에서 이어 차기!',
    start() { combat.spawnWave(pl.p, 5, 0, 26); }, prog: () => `남은 적 ${combat.aliveCount()}`, done: () => combat.aliveCount() === 0 },
  { id: 'fight2', t: '잿빛 기계단', h: touch ? '파동 버튼으로 주변을 날리고, 궁이 차면 궁 버튼!' : 'Q 섬광 파동, 궁극기가 차면 R. 탄은 대시로 피하면 섬광 회피!',
    start() { combat.spawnWave(pl.p, 7, 1, 30); sentriesNear(pl.p, 2); }, prog: () => `남은 적 ${combat.aliveCount()}`, done: () => combat.aliveCount() === 0 },
  { id: 'race', t: '빛 레이스', h: '70초 안에 첨탑 아래까지 링을 따라가요', start() { mstate.timer = 70; setRings(routeRings(pl.p, new THREE.Vector3(30, 0, -60), 10, 40)); },
    prog: () => `${Math.max(0, mstate.timer).toFixed(1)}초`, done: () => ringMeshes.every(r => r.done), fail: () => mstate.timer <= 0 },
  { id: 'ascend', t: '첨탑 정상으로', h: '벽을 달리고 빛줄로 300m 첨탑 꼭대기까지', start() { mstate.target = new THREE.Vector3(0, SPIRE.h + 1, -20); }, done: () => pl.p.y > SPIRE.h - 1 && Math.abs(pl.p.x) < 30 && Math.abs(pl.p.z) < 30 },
  { id: 'boss', t: '바실리스크', h: '레이저를 피하고, 열린 배기구(빨간 빛)를 날아차기!', start() { mstate.target = null; combat.spawnBoss(); SFX.music('boss'); }, done: () => combat.boss && !combat.boss.alive },
  { id: 'free', t: '자유 비행', h: '빛 조각을 모아 강해지세요. 드론 순찰대가 돌아다녀요', start() { mstate.target = null; }, done: () => false },
];
const LINES = ['카엘: 배송 하나 남았다. 첨탑까지… 빛줄이면 3분이면 가지.', '카엘: 올라갈 때 놓는다. 그게 제일 빠르지.', '카엘: 벽도 길이다. 멈추지 마.', '카엘: 보이는 데까지는 다 내 구역이야.', '??? : 최적화 대상 발견. 잿빛 기계단, 출동.', '카엘: 이 동네 배송 지연은 너희 때문이었구나.', '카엘: 늦으면 배송비 환불이야. 그건 못 참지.', '카엘: 첨탑 꼭대기… 저 위에 뭔가 있어.', '회색 지휘자: 완벽한 정적까지 남은 변수, 하나.', '카엘: 오늘 배송 끝. 이제부터는 자유 비행이다.'];
let mi = Math.min(save.mission || 0, M.length - 1); const mstate = {};
function startMission(i, announce = true) {
  mi = i; const m = M[mi]; setRings([]); mstate.checkpoint = pl.p.clone(); m.start();
  if (announce) banner(m.t, LINES[mi] || m.h); writeSave();
}
function tallestNear(p, r) { let best = null; for (const b of city.boxes) { const d = Math.hypot((b.minX + b.maxX) / 2 - p.x, (b.minZ + b.maxZ) / 2 - p.z); if (d < r && d > 20 && b.maxY < 200 && (!best || b.maxY > best.maxY)) best = b; } return best || city.boxes[0]; }
function sentriesNear(p, n) { const roofs = city.boxes.filter(b => b.kind === 'tower' && Math.hypot((b.minX + b.maxX) / 2 - p.x, (b.minZ + b.maxZ) / 2 - p.z) < 90).slice(0, n); for (const b of roofs) combat.spawn('sentry', new THREE.Vector3((b.minX + b.maxX) / 2, b.maxY, (b.minZ + b.maxZ) / 2)); }

// ---------------------------------------------------------------- input
const keys = new Set(); const edge = {};
const inp = { mx: 0, mz: 0, mag: 0, camFwd: new THREE.Vector3(), camDir: new THREE.Vector3(), swing: false, jump: false, dash: false, zip: false, dashEdge: false };
let look = { yaw: Math.PI * 0.25 + Math.PI, pitch: -0.2, idle: 0 }; let mouseSwing = false;
addEventListener('keydown', (e) => { if (e.repeat) return; keys.add(e.code); const map = { Space: 'jump', KeyE: 'zip', KeyC: 'dash', ControlLeft: 'dash', KeyQ: 'skill', KeyR: 'ult', KeyF: 'attack' }; if (map[e.code]) edge[map[e.code]] = true; if (e.code === 'Escape' || e.code === 'KeyP') togglePause(); unlockAudio(); });
addEventListener('keyup', (e) => keys.delete(e.code));
canvas.addEventListener('mousedown', (e) => { unlockAudio(); if (state !== 'play') return; if (!touch && document.pointerLockElement !== canvas) { canvas.requestPointerLock?.()?.catch?.(() => {}); } if (e.button === 0) edge.attack = true; if (e.button === 2) mouseSwing = true; });
addEventListener('mouseup', (e) => { if (e.button === 2) mouseSwing = false; });
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
addEventListener('mousemove', (e) => { if (document.pointerLockElement === canvas) { look.yaw -= e.movementX * 0.0024; look.pitch = THREE.MathUtils.clamp(look.pitch - e.movementY * 0.0022, -1.2, 0.7); look.idle = 0; } });
// touch controls
const tstate = { stickId: null, sx: 0, sy: 0, mx: 0, my: 0, lookId: null, lx: 0, ly: 0, swing: false };
if (touch) {
  $('touch').hidden = false;
  const stick = $('stick'), knob = $('knob');
  stick.addEventListener('pointerdown', (e) => { tstate.stickId = e.pointerId; const r = stick.getBoundingClientRect(); tstate.sx = r.left + r.width / 2; tstate.sy = r.top + r.height / 2; stick.setPointerCapture(e.pointerId); moveStick(e); unlockAudio(); });
  stick.addEventListener('pointermove', (e) => { if (e.pointerId === tstate.stickId) moveStick(e); });
  const endStick = (e) => { if (e.pointerId === tstate.stickId) { tstate.stickId = null; tstate.mx = tstate.my = 0; knob.style.transform = ''; } };
  stick.addEventListener('pointerup', endStick); stick.addEventListener('pointercancel', endStick);
  function moveStick(e) { let dx = e.clientX - tstate.sx, dy = e.clientY - tstate.sy; const l = Math.hypot(dx, dy), m = 56; if (l > m) { dx *= m / l; dy *= m / l; } tstate.mx = dx / m; tstate.my = dy / m; knob.style.transform = `translate(${dx}px,${dy}px)`; }
  canvas.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse' && tstate.lookId === null) { tstate.lookId = e.pointerId; tstate.lx = e.clientX; tstate.ly = e.clientY; } unlockAudio(); });
  addEventListener('pointermove', (e) => { if (e.pointerId === tstate.lookId) { look.yaw -= (e.clientX - tstate.lx) * 0.006; look.pitch = THREE.MathUtils.clamp(look.pitch - (e.clientY - tstate.ly) * 0.005, -1.2, 0.7); tstate.lx = e.clientX; tstate.ly = e.clientY; look.idle = 0; } });
  addEventListener('pointerup', (e) => { if (e.pointerId === tstate.lookId) tstate.lookId = null; });
  const btn = (id, down, up) => { const b = $(id); b.addEventListener('pointerdown', (e) => { e.stopPropagation(); b.classList.add('on'); down(); unlockAudio(); }); const u = () => { b.classList.remove('on'); up && up(); }; b.addEventListener('pointerup', u); b.addEventListener('pointercancel', u); b.addEventListener('pointerleave', u); };
  btn('bSwing', () => tstate.swing = true, () => tstate.swing = false);
  btn('bJump', () => edge.jump = true); btn('bAtk', () => edge.attack = true); btn('bDash', () => edge.dash = true);
  btn('bZip', () => edge.zip = true); btn('bSkill', () => edge.skill = true); btn('bUlt', () => edge.ult = true);
  $('bPause').addEventListener('click', () => togglePause());
}
function readInput() {
  let fx_ = 0, fz = 0;
  if (keys.has('KeyW') || keys.has('ArrowUp')) fz += 1; if (keys.has('KeyS') || keys.has('ArrowDown')) fz -= 1;
  if (keys.has('KeyA') || keys.has('ArrowLeft')) fx_ -= 1; if (keys.has('KeyD') || keys.has('ArrowRight')) fx_ += 1;
  if (touch && tstate.stickId !== null) { fx_ = tstate.mx; fz = -tstate.my; }
  const fwd = new THREE.Vector3(Math.sin(look.yaw), 0, Math.cos(look.yaw)); const right = new THREE.Vector3(-fwd.z, 0, fwd.x);
  const w = fwd.clone().multiplyScalar(fz).addScaledVector(right, fx_);
  // camera forward is -(sin,cos) of camera yaw? camera sits behind player along -fwd, so fwd is the view direction
  inp.mag = Math.min(1, w.length()); if (inp.mag > 0.01) w.normalize();
  inp.mx = w.x; inp.mz = w.z; inp.camFwd.copy(fwd); camera.getWorldDirection(inp.camDir);
  inp.swing = keys.has('ShiftLeft') || keys.has('ShiftRight') || mouseSwing || tstate.swing;
  inp.jump = !!edge.jump; inp.dash = !!edge.dash; inp.dashEdge = inp.dash; inp.zip = !!edge.zip;
  if (bot.on) bot.drive(inp);
}

// ---------------------------------------------------------------- camera
const cam = { dist: 6, fovKick: 0, trauma: 0, roll: 0, pos: new THREE.Vector3(), target: new THREE.Vector3() };
function updateCamera(dt) {
  const sp = pl.v.length(); look.idle += dt;
  if (look.idle > 1.1 && sp > 5 && pl.mode !== 'wall') { const vy = Math.atan2(pl.v.x, pl.v.z); look.yaw = lerpAngle(look.yaw, vy, Math.min(1, dt * 1.8 * Math.min(1, sp / 20))); look.pitch += (-0.16 - look.pitch) * Math.min(1, dt * 1.2); }
  if (look.idle > 1.1 && pl.mode === 'wall' && pl.wallUp) look.pitch += (0.35 - look.pitch) * Math.min(1, dt * 2);
  const want = 5.2 + Math.min(4.5, sp * 0.075) + (combat.boss && combat.boss.alive ? 4 : 0);
  cam.dist += (want - cam.dist) * Math.min(1, dt * 3);
  cam.target.lerp(new THREE.Vector3(pl.p.x, pl.p.y + 1.1, pl.p.z), Math.min(1, dt * 18));
  const dir = new THREE.Vector3(Math.sin(look.yaw) * Math.cos(look.pitch), Math.sin(look.pitch), Math.cos(look.yaw) * Math.cos(look.pitch));
  let d = cam.dist; const back = dir.clone().negate();
  const hit = raycast(city, cam.target, back, d + 0.5); if (hit) d = Math.max(1.2, hit.t - 0.5);
  cam.pos.copy(cam.target).addScaledVector(back, d);
  if (cam.pos.y < 0.6) cam.pos.y = 0.6;
  cam.trauma = Math.max(0, cam.trauma - dt * 1.6); const sh = cam.trauma * cam.trauma;
  camera.position.copy(cam.pos).add(new THREE.Vector3((Math.random() - 0.5) * sh, (Math.random() - 0.5) * sh, (Math.random() - 0.5) * sh));
  camera.lookAt(cam.target.clone().addScaledVector(dir, 4));
  const turn = pl.mode === 'swing' ? THREE.MathUtils.clamp(new THREE.Vector3().crossVectors(pl.v, dir).y * 0.004, -0.12, 0.12) : 0;
  cam.roll += (turn - cam.roll) * Math.min(1, dt * 3); camera.rotateZ(cam.roll);
  cam.fovKick += (0 - cam.fovKick) * Math.min(1, dt * 6);
  camera.fov = 70 + THREE.MathUtils.clamp((sp - 12) * 0.55, 0, 24) + cam.fovKick; camera.updateProjectionMatrix();
}

// ---------------------------------------------------------------- HUD helpers
let toastT = 0; function toast(s) { const el = $('toast'); el.textContent = s; el.classList.remove('show'); void el.offsetWidth; el.classList.add('show'); toastT = 0; }
let bannerT = 99; function banner(t, s) { const b = $('banner'); b.querySelector('b').textContent = t; b.querySelector('span').textContent = s; b.hidden = false; bannerT = 0; }
function renderKeys(el) {
  const rows = touch ? [['스윙', '누르고 있기'], ['완벽 놓기', '올라갈 때 떼기'], ['공격', '날아차기'], ['집', '조준점으로 도약'], ['대시', '탄 피하면 섬광 회피'], ['화면', '오른쪽 끌기']]
    : [['Shift', '스윙(누르고 있기)'], ['WASD', '이동 · 벽 오르기'], ['Space', '점프'], ['클릭', '날아차기 · 연타'], ['E', '조준점으로 도약'], ['C', '대시 · 회피'], ['Q', '섬광 파동'], ['R', '궁극기'], ['마우스', '시점']];
  el.innerHTML = rows.map(([k, v]) => `<div><kbd>${k}</kbd>${v}</div>`).join('');
}
renderKeys($('keys')); renderKeys($('keys2'));
const dashesEl = $('dashes');
function updateHUD(dt) {
  const m = M[mi]; $('objT').textContent = m.t; $('objH').textContent = m.h; $('objX').textContent = m.prog ? m.prog() : (m.id === 'free' ? `처치 ${combat.kills}` : '');
  const lv = applyUpgrades(); $('shards').textContent = `◆ ${got.size} / ${city.shards.length}`; $('lvl').textContent = `빛줄 Lv.${lv + 1}  다음 강화까지 ${12 - (got.size % 12)}`;
  $('hpFill').style.width = `${Math.max(0, pl.hp / pl.maxHp) * 100}%`;
  dashesEl.innerHTML = Array.from({ length: pl.maxDashes }, (_, i) => `<i class="${i < pl.dashes ? '' : 'off'}"></i>`).join('');
  $('spd').textContent = `${Math.round(pl.v.length() * 3.6)} km/h`;
  $('ultArc').style.strokeDashoffset = 170 * (1 - combat.ultG / 100); $('ultRing').classList.toggle('ready', combat.ultG >= 100);
  $('skillCd').querySelector('span').style.transform = `scaleY(${combat.skillCd / 7})`; $('skillCd').querySelector('b').textContent = touch ? '파' : 'Q';
  const r = RANKS[combat.styleRank]; const rk = $('rank'); rk.classList.toggle('on', combat.style > 20);
  $('rankK').textContent = r.k; $('rankN').textContent = r.name; $('combo').textContent = combat.combo > 1 ? `${combat.combo} 콤보` : '';
  const next = RANKS[combat.styleRank + 1]; $('rankBar').firstChild.style.width = next ? `${((combat.style - r.need) / (next.need - r.need)) * 100}%` : '100%';
  const B = combat.boss; $('boss').hidden = !(B && B.alive);
  if (B && B.alive) { const frac = (B.hp - 1 + (B.vent >= 0 ? B.ventHp / 110 : 1)) / 3; $('bossFill').style.width = `${Math.max(0, frac) * 100}%`; $('vents').textContent = B.vent >= 0 ? '배기구가 열렸다! 날아차기!' : B.state === 'charge' ? '레이저 충전! 피해요' : `남은 핵 ${B.hp}`; }
  // reticle
  const tgt = combat.pickTarget(inp.camDir); const ret = $('reticle'); ret.classList.toggle('lock', !!tgt);
  // objective marker
  const mk = $('marker'); let mp = mstate.target; if (!mp) { const nr = ringMeshes.find(x => !x.done); if (nr) mp = nr.p; }
  if (mp) { const v = mp.clone().project(camera); const behind = v.z > 1; let x = (v.x * 0.5 + 0.5) * innerWidth, y = (-v.y * 0.5 + 0.5) * innerHeight; if (behind) { x = innerWidth - x; y = innerHeight - 40; } x = THREE.MathUtils.clamp(x, 30, innerWidth - 30); y = THREE.MathUtils.clamp(y, 60, innerHeight - 40); mk.style.display = 'block'; mk.style.left = x + 'px'; mk.style.top = y + 'px'; mk.querySelector('span').textContent = `${Math.round(mp.distanceTo(pl.p))}m`; } else mk.style.display = 'none';
  bannerT += dt; if (bannerT > 2.6) $('banner').hidden = true;
  $('objH').style.display = (bannerT < 9 || touch === false) ? '' : 'none';
}

// ---------------------------------------------------------------- events -> fx / audio / camera
const hand = new THREE.Vector3(), foot = new THREE.Vector3();
let animOverride = null, animT = 0;
function setAnim(m, dur) { animOverride = { m, dur }; animT = 0; }
function handleEvents() {
  for (const e of pl.events) {
    switch (e.type) {
      case 'tether': SFX.play('tether_fire'); setTimeout(() => SFX.play('tether_attach'), 70); if (e.zip) cam.fovKick += 4; break;
      case 'release': SFX.play('release', { pitch: e.perfect ? 1.25 : 1 }); if (e.perfect) { SFX.play('perfect'); toast('완벽 놓기!'); cam.fovKick += 7; mstate.perfect = (mstate.perfect || 0) + 1; combat.ultG = Math.min(100, combat.ultG + 4); fx.burst(pl.p, 24, new THREE.Color(2.4, 1.8, 0.7), 10, 0.5, 0.5); } break;
      case 'jump': SFX.play('jump'); break;
      case 'walljump': SFX.play('jump', { pitch: 1.15 }); break;
      case 'land': if (e.impact > 18) { SFX.play('land_hard'); cam.trauma = Math.min(1, cam.trauma + 0.45); fx.dust(foot.copy(pl.p).setY(pl.p.y - 0.6), 40, 10); fx.ring(foot, new THREE.Color(1.4, 1.2, 1.6), 6, 0.4); } else if (e.impact > 6) { SFX.play('land'); fx.dust(foot.copy(pl.p).setY(pl.p.y - 0.6), 12, 5); } break;
      case 'dash': SFX.play('dash'); fx.burst(pl.p, 16, new THREE.Color(0.6, 1.6, 2.2), 6, 0.6, 0.35); cam.fovKick += 5; break;
      case 'wall': SFX.play('wallrun_step'); break;
      case 'vault': SFX.play('jump', { pitch: 1.3 }); break;
      case 'zipArrive': mstate.zips = (mstate.zips || 0) + 1; SFX.play('kick_whoosh'); break;
      case 'nofire': break;
    }
  }
  pl.events.length = 0;
  for (const e of combat.events) {
    switch (e.type) {
      case 'hit': SFX.play(e.crit ? 'hit_crit' : 'hit', { pitch: 0.9 + Math.random() * 0.2 }); fx.impact(e.p, e.crit ? new THREE.Color(4, 2, 3.5) : new THREE.Color(4, 3, 1.4), e.crit ? 2.6 : 1.7, camera); fx.burst(e.p, e.crit ? 30 : 16, new THREE.Color(3, 2.2, 0.8), 14, 0.35, 0.35, { drag: 4 }); cam.trauma = Math.min(1, cam.trauma + (e.crit ? 0.35 : 0.2)); cam.fovKick -= 3; if (e.type === 'kick') {} break;
      case 'kill': SFX.play('explode', { pitch: 0.9 + Math.random() * 0.2 }); fx.explode(e.p, e.kind === 'gunship'); break;
      case 'kickStart': SFX.play('tether_fire'); SFX.play('kick_whoosh'); setAnim('zip', 0.5); break;
      case 'kickHit': setAnim('kick', 0.32); break;
      case 'melee': setAnim('attack' + e.step, 0.38); SFX.play('kick_whoosh', { pitch: 1 + e.step * 0.1 }); break;
      case 'skill': SFX.play('skill'); setAnim('skill', 0.55); fx.ring(e.p, new THREE.Color(1, 2.4, 3.2), 26, 0.5); fx.ring(e.p, new THREE.Color(1, 2.4, 3.2), 26, 0.5, false, camera.position.clone().sub(e.p)); fx.burst(e.p, 70, new THREE.Color(0.8, 2.2, 3), 22, 0.5, 0.5); cam.trauma += 0.3; break;
      case 'ult': SFX.play('ult_charge'); setAnim('ult', 1.2); toast('빛줄 폭풍!'); break;
      case 'ultBlast': SFX.play('ult'); fx.explode(e.p, true); fx.ring(e.p, new THREE.Color(4, 3, 1), 60, 0.8); cam.trauma = 1; post.grade.uFlash.value = 0.6; break;
      case 'flash': toast('섬광 회피!'); SFX.play('perfect'); post.grade.uFlash.value = 0.25; break;
      case 'hurt': SFX.play('player_hurt'); setAnim('hurt', 0.3); hero.flash(0xff4060); cam.trauma = Math.min(1, cam.trauma + 0.4); break;
      case 'shot': SFX.play('enemy_shot', { vol: 0.5 }); break;
      case 'charge': SFX.play('enemy_charge', { vol: 0.6 }); break;
      case 'boltPop': fx.burst(e.p, 6, new THREE.Color(3, 0.5, 1.4), 4, 0.3, 0.25); break;
      case 'whiz': SFX.play('kick_whoosh', { vol: 0.4, pitch: 1.6 }); break;
      case 'roar': SFX.play('boss_roar'); cam.trauma = 0.7; break;
      case 'boss': if (e.stage === 'intro') banner('바실리스크', '첨탑을 점령한 거미 전차'); if (e.stage === 'phase') toast('핵 파괴!'); break;
      case 'bossCharge': SFX.play('enemy_charge'); break;
      case 'beam': SFX.play('beam'); break;
      case 'vent': toast('배기구 열림! 날아차기!'); break;
      case 'stomp': SFX.play('boss_step'); fx.ring(e.p.clone().setY(SPIRE.h + 0.2), new THREE.Color(3, 0.6, 1), 14, 0.5); cam.trauma = 0.6; break;
      case 'bossDead': SFX.play('explode_big'); fx.explode(e.p, true); fx.explode(e.p.clone().add(new THREE.Vector3(4, 2, 0)), true); cam.trauma = 1; post.grade.uFlash.value = 0.8; break;
      case 'dead': die(); break;
    }
  }
  combat.events.length = 0;
}

// ---------------------------------------------------------------- flow / state
let state = 'title'; let audioOn = false;
function unlockAudio() { if (!audioOn) { audioOn = SFX.init() !== false; SFX.music(state === 'play' ? 'roam' : 'title'); } else SFX.resume(); }
function togglePause() {
  if (state === 'play') { state = 'pause'; $('pause').hidden = false; document.exitPointerLock?.(); SFX.suspend(); }
  else if (state === 'pause') { state = 'play'; $('pause').hidden = true; SFX.resume(); }
}
$('resume').onclick = () => togglePause();
$('restartM').onclick = () => { togglePause(); respawn(); };
$('vol').oninput = (e) => SFX.setVolume(e.target.value / 100, 0.6, 0.9);
function begin(fromSave) {
  unlockAudio(); $('title').hidden = true; $('hud').hidden = false; state = 'play'; SFX.music('roam');
  if (!fromSave) { mi = 0; got.clear(); }
  pl.p.copy(START); pl.v.set(0, 0, 0);
  startMission(mi);
}
$('start').onclick = () => begin(false);
if (save.mission > 0 || (save.shards && save.shards.length)) { $('cont').hidden = false; $('cont').onclick = () => begin(true); }
function respawn() {
  const cp = mstate.checkpoint || START; $('fade').style.opacity = 1;
  setTimeout(() => { pl.p.copy(cp); pl.v.set(0, 0, 0); pl.hp = pl.maxHp; pl.setMode('air'); combat.enemies.forEach(e => { e.alive = false; e.art.root.removeFromParent(); }); combat.enemies.length = 0; if (combat.boss) { combat.boss.art.root.removeFromParent(); combat.boss = null; } startMission(mi, false); $('fade').style.opacity = 0; }, 450);
}
function die() { toast('쓰러졌다…'); SFX.play('fail'); setTimeout(respawn, 900); }

// ---------------------------------------------------------------- save
function loadSave() { try { return JSON.parse(localStorage.getItem('arca-save') || '{}'); } catch { return {}; } }
function writeSave() { const s = { mission: mi, shards: [...got] }; try { localStorage.setItem('arca-save', JSON.stringify(s)); } catch {} }
window.claude?.hot?.snapshot?.(() => ({ mission: mi, shards: [...got] }));

// ---------------------------------------------------------------- bot (QA autoplay)
const bot = { on: false, t: 0, drive(i) {
  this.t += 1 / 60; const m = M[mi]; let tgt = mstate.target || (ringMeshes.find(r => !r.done) || {}).p;
  const enemy = combat.enemies.find(e => e.alive);
  if (enemy) tgt = enemy.p; if (combat.boss && combat.boss.vent >= 0) tgt = combat.boss.art.weakPoints[combat.boss.vent].mesh.getWorldPosition(new THREE.Vector3());
  if (!tgt) tgt = new THREE.Vector3(200, 0, 200);
  const to = tgt.clone().sub(pl.p); const h = to.clone().setY(0); const dist = h.length(); h.normalize();
  i.mx = h.x; i.mz = h.z; i.mag = dist > 3 ? 1 : 0; look.yaw = lerpAngle(look.yaw, Math.atan2(h.x, h.z), 0.1); look.idle = 0;
  const sp = pl.v.length(); i.swing = !(enemy && to.length() < 30) && !(pl.mode === 'swing' && pl.v.y > 0 && sp > 8 && pl.v.y / sp > 0.3) && dist > 15;
  i.jump = pl.mode === 'ground' && Math.random() < 0.05; i.camDir.copy(to.normalize());
  if (m.id === 'zip' && Math.random() < 0.02) i.zip = true;
  if ((enemy || (combat.boss && combat.boss.vent >= 0)) && Math.random() < 0.15) edge.attack = true;
  if (combat.ultG >= 100) edge.ult = true; if (combat.aliveCount() > 3 && Math.random() < 0.02) edge.skill = true;
} };
window.__arca = {
  get state() { return { mission: M[mi].id, mode: pl.mode, p: pl.p.toArray(), speed: pl.v.length(), hp: pl.hp, alive: combat.aliveCount(), rank: RANKS[combat.styleRank].k, boss: combat.boss ? { hp: combat.boss.hp, state: combat.boss.state, alive: combat.boss.alive } : null, shards: got.size }; },
  bot(on = true) { bot.on = on; }, start() { begin(false); }, mission(i) { startMission(i); },
  teleport(x, y, z) { pl.p.set(x, y, z); pl.v.set(0, 0, 0); }, look, renderer, combat, pl,
};

// ---------------------------------------------------------------- main loop
const clock = new THREE.Clock(); let acc = 0, time = 0, prevGrounded = true;
const STEP = 1 / 120;
function frame() {
  requestAnimationFrame(frame);
  const dtReal = Math.min(0.05, clock.getDelta()); time += dtReal;
  if (state === 'play') {
    readInput();
    const ts = combat.hitstop > 0 ? 0.05 : pl.perfectT < 0.14 ? 0.35 : 1;
    combat.hitstop = Math.max(0, combat.hitstop - dtReal);
    acc += dtReal * ts; let first = true;
    if (edge.attack) combat.attack(inp.camDir); if (edge.skill) combat.skill(); if (edge.ult) combat.ult();
    while (acc >= STEP) {
      pl.step(STEP, inp); combat.update(STEP, inp); acc -= STEP;
      if (first) { inp.jump = inp.dash = inp.zip = inp.dashEdge = false; first = false; }
    }
    for (const k in edge) edge[k] = false;
    // missions
    const m = M[mi];
    if (m.id === 'race') mstate.timer -= dtReal;
    for (const r of ringMeshes) if (!r.done && r.p.distanceTo(pl.p) < 6) { r.done = true; r.m.visible = false; SFX.play('ring', { pitch: 1 + ringMeshes.filter(x => x.done).length * 0.06 }); fx.burst(r.p, 40, new THREE.Color(3, 2, 0.6), 12, 0.5, 0.5); combat.ultG = Math.min(100, combat.ultG + 3); if (mi === 6) mstate.timer += 2; break; }
    if (m.id === 'boss' && pl.p.y < SPIRE.h - 30 && !mstate.recovering) { mstate.recovering = true; $('fade').style.opacity = 1; setTimeout(() => { pl.p.set(0, SPIRE.h + 1.5, -26); pl.v.set(0, 0, 0); pl.setMode('air'); $('fade').style.opacity = 0; mstate.recovering = false; }, 400); }
    if (m.fail && m.fail()) { toast('시간 초과'); SFX.play('fail'); respawn(); }
    else if (m.done()) { SFX.play('mission_complete'); toast('미션 완료!'); combat.ultG = Math.min(100, combat.ultG + 25); startMission(Math.min(M.length - 1, mi + 1)); }
    // shards
    city.shards.forEach((s, i) => { if (!got.has(i) && Math.abs(s.x - pl.p.x) < 3 && Math.abs(s.z - pl.p.z) < 3 && Math.abs(s.y - pl.p.y) < 3) { got.add(i); SFX.play('shard'); fx.burst(new THREE.Vector3(s.x, s.y, s.z), 24, new THREE.Color(3, 2.3, 0.7), 8, 0.4, 0.5); if (got.size % 12 === 0) { toast('빛줄 강화!'); SFX.play('combo'); } writeSave(); } });
    // free roam patrols
    if (M[mi].id === 'free' && combat.aliveCount() < 3 && Math.random() < dtReal * 0.08) combat.spawnWave(pl.p.clone().add(new THREE.Vector3((Math.random() - 0.5) * 120, 10, (Math.random() - 0.5) * 120)), 3, Math.random() < 0.3 ? 1 : 0, 12);
    // music
    if (M[mi].id !== 'boss') SFX.music(combat.aliveCount() > 0 ? 'combat' : 'roam');
    SFX.wind(Math.min(1, pl.v.length() / 45), pl.grounded ? 0 : 1);
    if (pl.mode === 'swing') SFX.tether(true, Math.min(1, pl.v.length() / 40)); else SFX.tether(false);
  }
  // hero animation
  const as = pl.animState();
  if (animOverride) { animT += dtReal; if (animT > animOverride.dur && !(animOverride.m === 'zip' && pl.mode === 'kick')) animOverride = null; }
  const mode = animOverride ? animOverride.m : as.mode;
  hero.root.position.set(pl.p.x, pl.p.y - P.R, pl.p.z); hero.root.rotation.y = pl.yaw; hero.root.updateMatrixWorld(true);
  hero.handWorld(hand);
  const ropeDir = pl.mode === 'swing' ? pl.anchor.clone().sub(hand).normalize() : pl.mode === 'zip' ? pl.zipTarget.clone().sub(hand).normalize() : (pl.mode === 'kick' && combat.kickTarget) ? combat.kickTarget.pos.clone().sub(hand).normalize() : null;
  hero.setState({ mode, speed: as.speed, vel: pl.v, ropeDir, wallSide: as.wallSide, grounded: as.grounded, t: animOverride ? animT : pl.modeT });
  hero.update(state === 'play' ? dtReal : dtReal * 0.6);
  hero.setGlow(combat.ultG >= 100 ? 2.5 : 1);
  hero.handWorld(hand);
  // tether visual
  const tetherTo = pl.mode === 'swing' ? pl.anchor : pl.mode === 'zip' ? pl.zipTarget : (pl.mode === 'kick' && combat.kickTarget) ? combat.kickTarget.pos : null;
  fx.tether(!!tetherTo, hand, tetherTo || hand, dtReal, Math.min(1, pl.v.length() / 40));
  fx.trail(hand, foot.copy(pl.p).setY(pl.p.y - 0.5), pl.v.length(), camera);
  // boss beam visuals
  const B = combat.boss; fx.bossBeam(!!(B && B.beamOn), B && B.beamOrigin || hand, B && B.beamDir || new THREE.Vector3(0, 0, 1), time);
  if (B && B.state === 'charge') { const mz = B.art.muzzleWorld(new THREE.Vector3(), 0); fx.telegraph(true, mz, pl.p.clone().sub(mz).normalize()); } else fx.telegraph(false);

  if (state === 'title') { look.yaw += dtReal * 0.05; look.pitch = -0.05; }
  updateCamera(dtReal);
  sun.position.copy(pl.p).addScaledVector(sunDir, 300); sun.target.position.copy(pl.p);
  cityMesh.update(time, dtReal); placeShards(time); fx.update(dtReal, camera);
  sky.mat.uniforms.uTime.value = time;
  // post uniforms
  const sp = pl.v.length();
  post.grade.uTime.value = time; post.grade.uSpeed.value += (THREE.MathUtils.clamp((sp - 22) / 22, 0, 1) - post.grade.uSpeed.value) * Math.min(1, dtReal * 4);
  post.grade.uHurt.value = Math.max(0, 1 - combat.hurtT * 2.2) + (pl.hp < 30 ? 0.25 + 0.1 * Math.sin(time * 6) : 0);
  post.grade.uSlow.value += ((combat.flashTime > 0 ? 1 : 0) - post.grade.uSlow.value) * Math.min(1, dtReal * 8);
  post.grade.uPerfect.value = Math.max(0, 1 - pl.perfectT * 3);
  post.grade.uFlash.value *= Math.pow(0.02, dtReal);
  if (state === 'play') updateHUD(dtReal);
  if ((rimTick += dtReal) > 0.5) { rimTick = 0; for (const e of combat.enemies) addRim(e.art.root, new THREE.Color(1, 0.5, 0.75), 3.0, 0.7); if (combat.boss) addRim(combat.boss.art.root, new THREE.Color(1, 0.45, 0.7), 3.0, 0.7); }
  post.render();
}
addEventListener('resize', () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); post.resize(innerWidth, innerHeight); fx.setScale(innerHeight); });
fx.setScale(innerHeight);
// title camera: start looking at the spire from the start rooftop
look.yaw = Math.atan2(-START.x, -START.z);
$('load').style.opacity = 0; setTimeout(() => $('load').remove(), 700);
frame();
