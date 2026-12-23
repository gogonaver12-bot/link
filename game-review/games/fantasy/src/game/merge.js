// 잿빛 맹세 — 드로우콜 줄이기: 애니메이터 리그(관절마다 메시)를 실행 중에 하나의 SkinnedMesh(재질별 그룹)로 합친다.
// 리그 파일은 건드리지 않음: 원래 메시는 숨기고, 메시마다 대리 뼈 하나 → 매 프레임 원래 메시의 matrixWorld를 복사.
// 관절 visible 끄기(바위·소멸)·파편(부서짐)·흔들리는 천도 그대로 따라감. 정점이 매 프레임 바뀌는 메시(망토 등)는 합치지 않음.
import * as THREE from 'three';

const ZERO = new THREE.Matrix4().makeScale(0, 0, 0);

// 몇 프레임 돌려서 정점이 바뀌는 메시 찾기
export function findDynamicMeshes(root, stepFn) {
  const snap = new Map();
  root.traverse(o => { if (o.isMesh && o.geometry && o.geometry.attributes.position) snap.set(o, o.geometry.attributes.position.array.slice(0, 600)); });
  stepFn();
  const dyn = new Set();
  for (const [o, a] of snap) { const b = o.geometry.attributes.position.array; if (b.length < a.length) { dyn.add(o); continue; } for (let i = 0; i < a.length; i += 3) if (Math.abs(a[i] - b[i]) > 1e-6 || Math.abs(a[i + 1] - b[i + 1]) > 1e-6) { dyn.add(o); break; } }
  return dyn;
}

export function skinMerge(root, opts = {}) {
  const skip = opts.skip || (() => false);
  root.updateMatrixWorld(true);
  const items = [];
  root.traverse(o => {
    if (!o.isMesh || o.isSkinnedMesh || o.isInstancedMesh || !o.geometry || !o.geometry.attributes.position) return;
    if (skip(o)) return;
    if (o.parent && skip(o.parent)) return; // 합치지 않는 메시의 외곽선은 그대로
    items.push(o);
  });
  if (!items.length) return null;
  const merged = new Set(items);
  // 재질별 모으기
  const mats = []; const matIndex = new Map(); const buckets = [];
  items.forEach((o, bi) => {
    const m = o.material; if (Array.isArray(m)) return;
    if (!matIndex.has(m)) { matIndex.set(m, mats.length); mats.push(m); buckets.push([]); }
    buckets[matIndex.get(m)].push({ o, bi });
  });
  const useColor = items.some(o => o.geometry.attributes.color && o.material.vertexColors);
  let total = 0;
  for (const b of buckets) for (const { o } of b) total += o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count;
  const P = new Float32Array(total * 3), N = new Float32Array(total * 3), SI = new Uint16Array(total * 4), SW = new Float32Array(total * 4), CC = useColor ? new Float32Array(total * 3) : null;
  const geo = new THREE.BufferGeometry();
  let w = 0;
  buckets.forEach((b, mi) => {
    const start = w;
    for (const { o, bi } of b) {
      const g = o.geometry, pos = g.attributes.position, nor = g.attributes.normal, col = g.attributes.color, idx = g.index;
      const n = idx ? idx.count : pos.count;
      for (let k = 0; k < n; k++) {
        const v = idx ? idx.getX(k) : k;
        P[w * 3] = pos.getX(v); P[w * 3 + 1] = pos.getY(v); P[w * 3 + 2] = pos.getZ(v);
        if (nor) { N[w * 3] = nor.getX(v); N[w * 3 + 1] = nor.getY(v); N[w * 3 + 2] = nor.getZ(v); } else N[w * 3 + 1] = 1;
        if (CC) { if (col) { CC[w * 3] = col.getX(v); CC[w * 3 + 1] = col.getY(v); CC[w * 3 + 2] = col.getZ(v); } else { CC[w * 3] = CC[w * 3 + 1] = CC[w * 3 + 2] = 1; } }
        SI[w * 4] = bi; SW[w * 4] = 1;
        w++;
      }
    }
    geo.addGroup(start, w - start, mi);
  });
  geo.setAttribute('position', new THREE.BufferAttribute(P, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(N, 3));
  if (CC) geo.setAttribute('color', new THREE.BufferAttribute(CC, 3));
  geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(SI, 4));
  geo.setAttribute('skinWeight', new THREE.BufferAttribute(SW, 4));
  const bones = items.map(() => { const b = new THREE.Bone(); b.matrixAutoUpdate = false; b.matrixWorldAutoUpdate = false; return b; });
  const skeleton = new THREE.Skeleton(bones, bones.map(() => new THREE.Matrix4()));
  const mesh = new THREE.SkinnedMesh(geo, mats.slice());
  mesh.bind(skeleton, new THREE.Matrix4());
  mesh.frustumCulled = false; mesh.castShadow = opts.castShadow !== false; mesh.receiveShadow = false; mesh.name = 'merged_' + root.name;
  mesh.matrixAutoUpdate = false;
  const outlineIdx = mats.map(m => m.side === THREE.BackSide);
  for (const o of items) o.visible = false;
  // 보이는지: 합쳐진 메시를 뺀 조상 사슬 검사
  const chains = items.map(o => { const c = []; let p = o.parent; while (p && p !== root) { if (!merged.has(p)) c.push(p); p = p.parent; } return c; });
  const api = {
    mesh, items, count: items.length, groups: mats.length,
    update() {
      root.updateMatrixWorld(true);
      for (let i = 0; i < items.length; i++) {
        let vis = root.visible; const c = chains[i]; for (let k = 0; vis && k < c.length; k++) if (!c[k].visible) vis = false;
        bones[i].matrixWorld.copy(vis ? items[i].matrixWorld : ZERO);
      }
      skeleton.update();
    },
    setOverride(mat) { for (let i = 0; i < mats.length; i++) mesh.material[i] = (mat && !outlineIdx[i]) ? mat : mats[i]; },
    dispose() { geo.dispose(); skeleton.dispose(); for (const o of items) o.visible = true; },
  };
  // SkinnedMesh가 렌더러의 skeleton.update 전에 최신 행렬을 쓰도록
  mesh.onBeforeRender = () => { };
  api.update();
  return api;
}
