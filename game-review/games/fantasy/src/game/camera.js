// 잿빛 맹세 — 쿼터뷰 카메라: 부드러운 추적 + 조준 쪽 앞서 보기, 방 경계 고정, 트라우마 흔들림, 줌 펀치, 보스 등장 연출
import * as THREE from 'three';
const D = Math.PI / 180;
export function createCamRig(camera) {
  const C = {
    yaw: 45 * D, pitch: 55 * D, dist: 16.5, fov: 32,
    target: new THREE.Vector3(), cur: new THREE.Vector3(), trauma: 0, punch: 0, t: 0,
    focus: null, focusT: 0, focusDur: 0, focusZoom: 1, bounds: null, roll: 0,
  };
  const off = new THREE.Vector3(), look = new THREE.Vector3();
  function noise(t, s) { return Math.sin(t * 37.1 + s) * 0.5 + Math.sin(t * 61.7 + s * 2.3) * 0.3 + Math.sin(t * 13.3 + s * 4.1) * 0.2; }
  C.snap = (x, z) => { C.target.set(x, 0, z); C.cur.copy(C.target); };
  C.shake = a => { C.trauma = Math.min(1, C.trauma + a); };
  C.zoomPunch = a => { C.punch = Math.max(C.punch, a); };
  C.showcase = (x, z, dur, zoom = 0.75) => { C.focus = new THREE.Vector3(x, 0, z); C.focusT = 0; C.focusDur = dur; C.focusZoom = zoom; };
  C.update = (dt, px, pz, leadX, leadZ, aspect) => {
    C.t += dt;
    const H = C.bounds;
    let tx = px + leadX, tz = pz + leadZ;
    if (H) { const m = Math.max(0, H - 6.5 * C.dist / 16.5); tx = Math.max(-m, Math.min(m, tx)); tz = Math.max(-m - 1.5, Math.min(m + 2.5, tz)); }
    let zoom = 1;
    if (C.focus) {
      C.focusT += dt; const k = C.focusT / C.focusDur;
      const w = k < 0.2 ? smooth(k / 0.2) : k > 0.8 ? smooth((1 - k) / 0.2) : 1;
      tx += (C.focus.x - tx) * w; tz += (C.focus.z - tz) * w; zoom = 1 + (C.focusZoom - 1) * w;
      if (k >= 1) C.focus = null;
    }
    C.target.set(tx, 0, tz);
    C.cur.lerp(C.target, 1 - Math.exp(-dt * 6.5));
    C.punch = Math.max(0, C.punch - dt * 2.5);
    const dist = C.dist * zoom * (1 - C.punch * 0.12) * (aspect < 0.8 ? 1.25 : 1);
    off.set(Math.sin(C.yaw) * Math.cos(C.pitch), Math.sin(C.pitch), Math.cos(C.yaw) * Math.cos(C.pitch)).multiplyScalar(dist);
    C.trauma = Math.max(0, C.trauma - dt * 1.7);
    const s = C.trauma * C.trauma;
    camera.position.copy(C.cur).add(off);
    camera.position.x += noise(C.t, 1) * s * 0.55; camera.position.y += noise(C.t, 2) * s * 0.35; camera.position.z += noise(C.t, 3) * s * 0.55;
    look.copy(C.cur); look.y += 0.9;
    camera.lookAt(look);
    camera.rotateZ(noise(C.t, 4) * s * 0.035);
    const fov = C.fov * (1 - C.punch * 0.06);
    if (Math.abs(camera.fov - fov) > 0.01) { camera.fov = fov; camera.updateProjectionMatrix(); }
  };
  // 화면 기준 이동축(월드 XZ): 위 = 카메라 반대쪽
  C.axes = () => { const fx = -Math.sin(C.yaw), fz = -Math.cos(C.yaw); return { fx, fz, rx: -fz, rz: fx }; };
  return C;
}
const smooth = t => t * t * (3 - 2 * t);
