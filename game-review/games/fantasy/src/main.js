// 잿빛 맹세 — Ashen Oath · 부팅, 루프, 화면 흐름(시작 → 런 → 맹세 → 보스 → 결과), 소리 연결, 동적 해상도
import * as THREE from 'three';
import { createRun, RUN } from './game/sim.js';
import { createView } from './game/view.js';
import { createPost } from './game/post.js';
import { createInput } from './game/input.js';
import { createHUD, svgIcon } from './game/hud.js';
import { BOON_BY_ID, RARITY } from './game/boons.js';

const $ = s => document.querySelector(s);
const errBox = $('#err');
addEventListener('error', e => { errBox.textContent = '오류: ' + (e.message || e.error); });
addEventListener('unhandledrejection', e => { errBox.textContent = '오류: ' + (e.reason && e.reason.message || e.reason); });

// ───────── 소리 (없으면 전부 무시) ─────────
let Audio = null; try { Audio = await import('./audio.js'); } catch (e) { Audio = null; }
let audio = null; try { audio = Audio && Audio.createAudio ? Audio.createAudio() : null; } catch (e) { audio = null; }
const A = {
  unlock() { try { audio && audio.unlock(); } catch (e) { } },
  play(n, o) { try { audio && audio.play(n, o || {}); } catch (e) { } },
  music(s) { try { audio && audio.music(s); } catch (e) { } },
  amb(s) { try { audio && audio.ambience && audio.ambience(s); } catch (e) { } },
  vol(o) { try { audio && audio.setVolume && audio.setVolume(o); } catch (e) { } },
  listener(x, z, yaw) { try { audio && audio.setListener && audio.setListener(x, z, yaw); } catch (e) { } },
  duck(a, b) { try { audio && audio.duck && audio.duck(a, b); } catch (e) { } },
};

// ───────── 저장 (막혀 있으면 무시) ─────────
const SAVE_KEY = 'ashen-oath-v1';
function loadSave() { try { return JSON.parse(localStorage.getItem(SAVE_KEY)) || {}; } catch (e) { return {}; } }
function writeSave(s) { try { localStorage.setItem(SAVE_KEY, JSON.stringify(s)); } catch (e) { } }
const save = Object.assign({ runs: 0, wins: 0, bestTime: 0, bestRoom: 0, vol: { master: 0.8, music: 0.7, sfx: 0.9 }, shake: true }, loadSave());

// ───────── 렌더러 ─────────
const isTouch = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
if (isTouch) document.body.classList.add('touch');
const canvas = $('#c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false });
const maxPR = Math.min(devicePixelRatio || 1, isTouch ? 1.5 : 1.75);
let pr = Math.min(maxPR, isTouch ? 1.25 : 1.5);
renderer.setPixelRatio(pr);
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.12;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(32, innerWidth / innerHeight, 0.5, 400);

const view = createView(renderer, scene, camera, {
  step: () => A.play('step', { vol: 0.25 }),
  enemyStep: (type, e) => { if (type === 'golem') A.play('stomp', { vol: 0.25, x: e.x, z: e.z }); },
});
const post = createPost(renderer, scene, camera);
const input = createInput(canvas, $('#touch'));
const hud = createHUD(isTouch);
function resize() {
  renderer.setPixelRatio(pr); renderer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  post.setSize(innerWidth, innerHeight, pr); view.fx.setViewport(innerHeight * pr);
}
addEventListener('resize', resize); resize();

// ───────── 설명 문구 ─────────
$('#controls').innerHTML = isTouch
  ? '<b>왼쪽 엄지</b> 이동 · <b>공격</b> 3연격 · <b>회피</b> 무적 대시 · <b>막기</b> 닿기 직전 누르면 반격 · <b>강공</b> 길게 눌러 충전'
  : '<b>WASD</b> 이동 · <b>마우스</b> 조준 · <b>왼쪽 클릭</b> 3연격 · <b>오른쪽 클릭(길게)</b> 충전 강공 · <b>Space</b> 회피 · <b>F / Shift</b> 막기 · <b>Q</b> 룬 회오리 · <b>E</b> 룬탄 · <b>Esc</b> 멈춤<br>게임패드: 왼스틱 이동 · 오른스틱 조준 · X 공격 · Y 강공 · A 회피 · B 막기 · RB 회오리 · LB 룬탄';
$('#pausekeys').innerHTML = $('#controls').innerHTML;
function showRecord() {
  const r = save.runs ? `도전 ${save.runs}회 · 승리 ${save.wins}회` + (save.bestTime ? ` · 최단 클리어 ${fmtTime(save.bestTime)}` : save.bestRoom ? ` · 최고 기록 ${save.bestRoom}번째 방` : '') : '';
  $('#record').textContent = r;
}
const fmtTime = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
showRecord();

// ───────── 상태 ─────────
let mode = 'title'; // title | game | paused | end
let run = null, lastInput = null, endShown = false, musicState = '';
view.getLayout('crypt_entry');
view.resetHero(0, 1.5, 0.5);
A.music('title'); A.amb('crypt');
try { view.prewarm(renderer); } catch (e) { }

function setMusic(s) { if (s !== musicState) { musicState = s; A.music(s); } }
function blurUI() { try { document.activeElement && document.activeElement.blur && document.activeElement.blur(); } catch (e) { } }
function startRun() {
  if (startRun.busy) return; startRun.busy = true; setTimeout(() => { startRun.busy = false; }, 900);
  blurUI(); A.unlock(); A.play('uiClick');
  $('#title').classList.remove('show'); $('#end').classList.remove('show');
  $('#fade').classList.add('on');
  setTimeout(() => {
    view.resetCam(); hud.reset();
    run = createRun({ seed: (Math.random() * 1e9) | 0, getLayout: (key) => view.getLayout(key) });
    run.start(0); endShown = false; save.runs++; writeSave(save);
    mode = 'game'; document.body.classList.add('playing'); hud.show(true);
    handleEvents(run.drain());
    setTimeout(() => $('#fade').classList.remove('on'), 80);
  }, 450);
}
function toTitle() {
  blurUI(); A.play('uiClick');
  $('#fade').classList.add('on'); $('#pause').classList.remove('show'); $('#end').classList.remove('show');
  setTimeout(() => {
    mode = 'title'; run = null; hud.show(false); document.body.classList.remove('playing');
    view.getLayout('crypt_entry'); view.resetHero(0, 1.5, 0.5);
    $('#title').classList.add('show'); showRecord(); setMusic('title'); A.amb('crypt');
    setTimeout(() => $('#fade').classList.remove('on'), 80);
  }, 450);
}
function setPaused(on) {
  if (on && mode === 'game') { mode = 'paused'; $('#pause').classList.add('show'); A.duck(0.5, 0.3); }
  else if (!on && mode === 'paused') { mode = 'game'; $('#pause').classList.remove('show'); input.clearEdges(); blurUI(); }
}
$('#start').onclick = startRun; $('#retry').onclick = startRun; $('#totitle').onclick = toTitle; $('#quit').onclick = toTitle;
$('#resume').onclick = () => setPaused(false); $('#pausebtn').onclick = () => setPaused(true);
for (const k of ['master', 'music', 'sfx']) { const el = $('#vol-' + k); el.value = save.vol[k]; el.oninput = () => { save.vol[k] = +el.value; A.vol({ ...save.vol }); writeSave(save); }; }
const shakeBox = $('#opt-shake'); shakeBox.checked = save.shake !== false; shakeBox.onchange = () => { save.shake = shakeBox.checked; writeSave(save); };
A.vol({ ...save.vol });
document.addEventListener('visibilitychange', () => { if (document.hidden) setPaused(true); });
input.onAny = () => A.unlock();
addEventListener('pointerdown', () => A.unlock());

// ───────── 이벤트 → 소리·화면 흐름 ─────────
function handleEvents(evs) {
  const W = run.W;
  for (const ev of evs) {
    view.onEvent(ev, post, W); hud.onEvent(ev, W);
    const at = { x: ev.x, z: ev.z };
    switch (ev.type) {
      case 'swing': A.play('swing', { combo: ev.step - 1 }); break;
      case 'heavyRelease': A.play('swing', { combo: 2, vol: 1.2 }); break;
      case 'hit': A.play(ev.crit || ev.weak ? 'crit' : 'hit', { ...at, vol: ev.kind === 'skill' ? 0.55 : 1 }); A.play('enemyHit', { ...at, type: ev.enemyType, vol: 0.6 }); break;
      case 'parry': A.play('perfectParry', at); A.duck(0.5, 0.5); break;
      case 'parryStart': A.play('parry', { vol: 0.5 }); break;
      case 'dodge': A.play('dodge'); break;
      case 'skill': A.play('skill'); break;
      case 'cast': A.play('cast'); break;
      case 'enemyShoot': A.play(ev.kind === 'rock' ? 'rockThrow' : 'bolt', at); break;
      case 'projHit': if (ev.owner === 'player') A.play('boltHit', at); break;
      case 'enemyDie': A.play('enemyDie', { ...at, type: ev.enemyType, boss: ev.boss }); break;
      case 'enemyImpact': A.play(ev.ring ? 'stomp' : 'slam', { ...at, vol: ev.boss ? 1.2 : 0.8 }); break;
      case 'enemyAttack':
        if (ev.enemyType === 'wraith' && ev.clip === 'castNova') A.play('nova', at);
        else if (ev.enemyType === 'wraith') A.play('wraithShriek', { ...at, vol: 0.5 });
        else if (ev.enemyType === 'brute') A.play('bruteRoar', { ...at, vol: 0.6 });
        else if (ev.boss && ev.clip === 'charge') A.play('charge', at);
        break;
      case 'roar': case 'bossRoarStart': A.play('roar', at); break;
      case 'playerHurt': A.play('hurt', { vol: ev.big ? 1.2 : 1 }); break;
      case 'playerDead': A.play('death'); setMusic('death'); break;
      case 'boonChoice': A.play('boon', { vol: 0.6 }); hud.showBoons(ev.choices, i => { A.play('uiClick'); run.chooseBoon(i); handleEvents(run.drain()); }); break;
      case 'boonTaken': A.play('boon'); $('#boon').classList.remove('show'); hud._boonNav = null; break;
      case 'doorsOpen': A.play('door'); break;
      case 'fountain': A.play('boon', { vol: 0.8 }); break;
      case 'exit': $('#fade').classList.add('on'); A.play('door', { vol: 0.6 }); break;
      case 'roomLoaded': {
        setTimeout(() => $('#fade').classList.remove('on'), 120);
        A.amb(RUN[ev.index].key.split('_')[0]);
        if (ev.boss) { setMusic('boss'); const L = run.W.layout; const b = L.spawns.find(s => s.boss) || { x: 0, z: 0 }; view.cam.showcase(b.x, b.z, 3.6, 0.72); }
        else setMusic(ev.fountain ? 'explore' : 'combat');
        save.bestRoom = Math.max(save.bestRoom, ev.index + 1); writeSave(save);
        break;
      }
      case 'roomClear': if (!run.W.roomDef.boss) setMusic('explore'); break;
      case 'waveStart': if (!run.W.roomDef.boss) setMusic('combat'); break;
      case 'bossPhase2': setMusic('boss2'); break;
      case 'bossDead': A.duck(0.3, 2.5); break;
      case 'runOver': setTimeout(() => showEnd(ev.win), ev.win ? 300 : 200); if (ev.win) { setMusic('victory'); A.play('victory'); } break;
    }
  }
}
function showEnd(win) {
  if (endShown || !run) return; endShown = true; mode = 'end';
  const W = run.W, S = W.stats;
  if (win) { save.wins++; if (!save.bestTime || S.time < save.bestTime) save.bestTime = S.time; }
  writeSave(save);
  $('#end').className = 'modal show ' + (win ? 'win' : 'lose');
  $('#endttl').textContent = win ? '맹세를 지켰다' : '쓰러졌다';
  $('#endsub').textContent = win ? '잿돌 수호자가 무너지고 용광로가 식었다' : `${W.roomIndex + 1}번째 방 · ${RUN[W.roomIndex].name}에서 ${S.deathBy || '알 수 없는 적'}에게`;
  const owned = W.owned.map(o => { const b = BOON_BY_ID[o.id]; const c = RARITY.find(r => r.id === o.rarity).color; return `<div class="boon" style="--c:${c}" title="${b.name}">${svgIcon(b.icon)}</div>`; }).join('');
  const rows = [['시간', fmtTime(S.time)], ['쓰러뜨린 적', S.kills], ['최대 연격', S.maxCombo], ['완벽한 막기', S.perfectParries], ['회피', S.dodges], ['준 피해', S.dmgDealt], ['받은 피해', S.dmgTaken]];
  if (win) rows.push(['보스전', fmtTime(S.bossTime)]);
  $('#endstats').innerHTML = rows.map(([a, b]) => `<span>${a}</span><span>${b}</span>`).join('') + (owned ? `<div class="boonline">${owned}</div>` : '');
  document.body.classList.remove('playing');
}

// ───────── 루프 ─────────
let last = performance.now(), t = 0, ftAvg = 16, resTimer = 0;
$('#loading').classList.add('hide');
setTimeout(() => $('#fade').classList.remove('on'), 100);
function frame(now) {
  requestAnimationFrame(frame);
  const raw = Math.min(0.1, (now - last) / 1000); last = now;
  const dt = Math.min(raw, 1 / 20); t += dt;
  // 동적 해상도: 프레임 22ms 넘으면 낮추고, 여유 있으면 천천히 올림
  ftAvg += (raw * 1000 - ftAvg) * 0.05; resTimer += raw;
  if (resTimer > 1.0) { if (ftAvg > 22 && pr > 0.6) { pr = Math.max(0.6, pr - 0.15); resize(); resTimer = 0; } else if (ftAvg < 13 && pr < maxPR && resTimer > 4) { pr = Math.min(maxPR, pr + 0.1); resize(); resTimer = 0; } else if (resTimer > 4) resTimer = 1; }
  if (!save.shake) { view.cam.trauma = 0; }
  if (mode === 'title') {
    view.titleFrame(dt);
    const i = input.poll(view.cam, camera, null, dt); if (i.confirm) startRun();
    post.render(dt, t, false, 0);
    return;
  }
  if (!run) { post.render(dt, t, false, 0); return; }
  const W = run.W;
  let inp = input.poll(view.cam, camera, W.player, dt);
  if (window.__botInput && mode === 'game') inp = window.__botInput(run); // 자동 검사용 훅
  if (inp.pause && mode !== 'end') { setPaused(mode === 'game'); }
  if (mode === 'end') { run.step(dt); handleEvents(run.drain()); }
  if (mode === 'game') {
    if (W.state === 'boon') { hud._boonNav && hud._boonNav(inp); }
    // 고정 간격 하위 단계(최대 1/60초)
    let rest = dt; let first = true;
    while (rest > 1e-5) { const h = Math.min(rest, 1 / 60); run.step(h, first ? inp : { ...inp, attack: false, heavy: false, dodge: false, skill: false, cast: false, parry: false }); first = false; rest -= h; }
    handleEvents(run.drain());
    lastInput = inp;
  }
  view.sync(W, mode === 'paused' ? 0 : dt, lastInput);
  hud.update(W, dt, view);
  const P = W.player;
  A.listener(P.x, P.z, view.cam.yaw);
  const low = !P.dead && P.hp / P.maxHp < 0.3;
  if (low !== frame.low) { frame.low = low; A.play('lowHp', { on: low }); }
  if (W.state === 'dead' || W.state === 'victory') { if (!endShown && mode === 'game') { /* runOver 이벤트가 처리 */ } }
  post.render(mode === 'paused' ? 0.0001 : dt, t, W.slowT > 0, low ? 0.5 + 0.5 * Math.sin(t * 6) : 0);
}
requestAnimationFrame(frame);
window.__game = { get run() { return run; }, view, post, renderer, start: startRun };
