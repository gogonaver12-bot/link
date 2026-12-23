// 잿빛 맹세 — 입력: 키보드+마우스, 게임패드(표준 배치), 모바일 터치(왼쪽 가상 스틱 + 오른쪽 버튼)
import * as THREE from 'three';

export function createInput(canvas, touchRoot) {
  const keys = new Set(); const edges = new Set();
  const mouse = { x: 0, y: 0, moved: false, l: false, r: false, lT: 0 };
  let aimMode = 'mouse', lastDevice = 'kb';
  const isTouch = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
  const KEYMAP = { Space: 'dodge', KeyQ: 'skill', KeyE: 'cast', KeyF: 'parry', ShiftLeft: 'parry', ShiftRight: 'parry', KeyJ: 'attack', KeyK: 'heavy', KeyL: 'dodge', Escape: 'pause', KeyP: 'pause', Enter: 'confirm', Digit1: 'pick1', Digit2: 'pick2', Digit3: 'pick3', ArrowLeft: 'left', ArrowRight: 'right', KeyA: 'left', KeyD: 'right' };
  addEventListener('keydown', e => {
    if (e.target && (e.target.tagName === 'INPUT' && e.target.type !== 'range')) return;
    if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault();
    if (e.repeat) return; keys.add(e.code); lastDevice = 'kb';
    const a = KEYMAP[e.code]; if (a) edges.add(a); if (e.code === 'KeyK') keys.add('heavyK');
    input.onAny && input.onAny();
  });
  addEventListener('keyup', e => { keys.delete(e.code); });
  addEventListener('blur', () => { keys.clear(); mouse.l = mouse.r = false; });
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; mouse.moved = true; aimMode = 'mouse'; lastDevice = 'kb'; });
  canvas.addEventListener('mousedown', e => {
    mouse.x = e.clientX; mouse.y = e.clientY; aimMode = 'mouse'; lastDevice = 'kb';
    if (e.button === 0) { mouse.l = true; edges.add('attack'); mouse.lT = performance.now(); }
    if (e.button === 2) { mouse.r = true; edges.add('heavy'); }
    input.onAny && input.onAny();
  });
  addEventListener('mouseup', e => { if (e.button === 0) mouse.l = false; if (e.button === 2) mouse.r = false; });

  // ───────── 터치 ─────────
  const stick = { id: null, ox: 0, oy: 0, x: 0, y: 0, el: null, knob: null };
  const held = new Set();
  if (touchRoot) {
    stick.el = touchRoot.querySelector('.stick'); stick.knob = touchRoot.querySelector('.knob');
    const zone = touchRoot.querySelector('.stick-zone');
    zone.addEventListener('touchstart', e => {
      e.preventDefault(); const t = e.changedTouches[0]; stick.id = t.identifier; stick.ox = t.clientX; stick.oy = t.clientY; stick.x = stick.y = 0;
      stick.el.style.left = t.clientX + 'px'; stick.el.style.top = t.clientY + 'px'; stick.el.classList.add('on'); aimMode = 'touch'; lastDevice = 'touch';
      input.onAny && input.onAny();
    }, { passive: false });
    const mv = e => { for (const t of e.changedTouches) if (t.identifier === stick.id) { e.preventDefault(); let dx = t.clientX - stick.ox, dy = t.clientY - stick.oy; const L = Math.hypot(dx, dy), M = 56; if (L > M) { dx *= M / L; dy *= M / L; } stick.x = dx / M; stick.y = dy / M; stick.knob.style.transform = `translate(${dx}px,${dy}px)`; } };
    const end = e => { for (const t of e.changedTouches) if (t.identifier === stick.id) { stick.id = null; stick.x = stick.y = 0; stick.knob.style.transform = ''; stick.el.classList.remove('on'); } };
    zone.addEventListener('touchmove', mv, { passive: false }); zone.addEventListener('touchend', end); zone.addEventListener('touchcancel', end);
    for (const b of touchRoot.querySelectorAll('[data-act]')) {
      const act = b.dataset.act;
      b.addEventListener('touchstart', e => { e.preventDefault(); edges.add(act); held.add(act); b.classList.add('down'); aimMode = 'touch'; lastDevice = 'touch'; input.onAny && input.onAny(); }, { passive: false });
      const up = e => { e.preventDefault(); held.delete(act); b.classList.remove('down'); };
      b.addEventListener('touchend', up, { passive: false }); b.addEventListener('touchcancel', up, { passive: false });
    }
  }

  // ───────── 게임패드 ─────────
  let padPrev = [];
  const PADMAP = { 2: 'attack', 7: 'attack', 3: 'heavy', 0: 'dodge', 1: 'parry', 6: 'parry', 5: 'skill', 4: 'cast', 9: 'pause', 14: 'left', 15: 'right', 12: 'up', 13: 'down' };
  function pollPad() {
    const pads = navigator.getGamepads ? navigator.getGamepads() : [];
    for (const p of pads) {
      if (!p || !p.connected) continue;
      const out = { lx: p.axes[0] || 0, ly: p.axes[1] || 0, rx: p.axes[2] || 0, ry: p.axes[3] || 0, heavy: !!(p.buttons[3] && p.buttons[3].pressed), atkHeld: !!((p.buttons[2] && p.buttons[2].pressed) || (p.buttons[7] && p.buttons[7].value > 0.5)) };
      p.buttons.forEach((b, i) => { const v = b.pressed || b.value > 0.5; if (v && !padPrev[i] && PADMAP[i]) { edges.add(PADMAP[i]); if (i === 0) edges.add('confirm'); lastDevice = 'pad'; input.onAny && input.onAny(); } padPrev[i] = v; });
      const dz = v => Math.abs(v) < 0.18 ? 0 : v;
      out.lx = dz(out.lx); out.ly = dz(out.ly); out.rx = dz(out.rx); out.ry = dz(out.ry);
      if (out.lx || out.ly || out.rx || out.ry) { lastDevice = 'pad'; if (out.rx || out.ry) aimMode = 'pad'; else if (aimMode === 'mouse') aimMode = 'move'; }
      return out;
    }
    return null;
  }

  const ray = new THREE.Raycaster(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -1), hitP = new THREE.Vector3(), ndc = new THREE.Vector2();
  let atkRepeat = 0;
  const input = {
    isTouch, onAny: null,
    get device() { return lastDevice; },
    clearEdges() { edges.clear(); },
    poll(camRig, camera, player, dt) {
      const pad = pollPad();
      const ax = camRig.axes();
      // 이동
      let sx = 0, sy = 0;
      if (keys.has('KeyW') || keys.has('ArrowUp')) sy += 1; if (keys.has('KeyS') || keys.has('ArrowDown')) sy -= 1;
      if (keys.has('KeyD') || keys.has('ArrowRight')) sx += 1; if (keys.has('KeyA') || keys.has('ArrowLeft')) sx -= 1;
      if (pad && (pad.lx || pad.ly)) { sx = pad.lx; sy = -pad.ly; }
      if (stick.id !== null) { sx = stick.x; sy = -stick.y; }
      let L = Math.hypot(sx, sy); if (L > 1) { sx /= L; sy /= L; L = 1; }
      const mx = ax.fx * sy + ax.rx * sx, mz = ax.fz * sy + ax.rz * sx;
      // 조준
      let aX = 0, aZ = 0;
      if (aimMode === 'mouse' && player) {
        ndc.set(mouse.x / innerWidth * 2 - 1, -(mouse.y / innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera);
        if (ray.ray.intersectPlane(plane, hitP)) { aX = hitP.x - player.x; aZ = hitP.z - player.z; if (Math.hypot(aX, aZ) < 0.3) { aX = aZ = 0; } }
      } else if (aimMode === 'pad' && pad && (pad.rx || pad.ry)) { aX = ax.fx * -pad.ry + ax.rx * pad.rx; aZ = ax.fz * -pad.ry + ax.rz * pad.rx; }
      // 왼쪽 버튼 누르고 있으면 연타
      let atk = edges.has('attack');
      const atkHeld = mouse.l || (pad && pad.atkHeld) || held.has('attack');
      if (atkHeld) { atkRepeat += dt; if (atkRepeat > 0.12) { atk = true; atkRepeat = 0; } } else atkRepeat = 0;
      const out = {
        mx, mz, ax: aX, az: aZ,
        attack: atk, heavy: edges.has('heavy'), heavyHeld: mouse.r || keys.has('KeyK') || (pad && pad.heavy) || held.has('heavy'),
        dodge: edges.has('dodge'), skill: edges.has('skill'), cast: edges.has('cast'), parry: edges.has('parry'),
        pause: edges.has('pause'), confirm: edges.has('confirm'), pick: edges.has('pick1') ? 0 : edges.has('pick2') ? 1 : edges.has('pick3') ? 2 : -1,
        left: edges.has('left'), right: edges.has('right'),
      };
      edges.clear();
      return out;
    },
  };
  return input;
}
