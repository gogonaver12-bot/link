// 지도 → RGBA 픽셀. 실루엣 둘레에 자동 외곽선(어두운 색), 위쪽 가장자리엔 살짝 밝은 테.
(function (root) {
'use strict';
function hex(c) { const n = parseInt(c.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
function build(map, pal, opt = {}) {
  const h = map.length, w = Math.max(...map.map(r => r.length)); const pad = 1;
  const W = w + pad * 2, H = h + pad * 2; const px = new Uint8ClampedArray(W * H * 4); const solid = new Uint8Array(W * H);
  for (let y = 0; y < h; y++) for (let x = 0; x < map[y].length; x++) {
    const ch = map[y][x]; if (ch === '.' || ch === ' ' || !pal[ch]) continue;
    const [r, g, b] = hex(pal[ch]); const i = ((y + pad) * W + x + pad); px.set([r, g, b, 255], i * 4); solid[i] = 1;
  }
  // 자동 명암: 위·왼쪽 가장자리는 밝게, 아래·오른쪽은 어둡게 (빛이 왼쪽 위에서)
  if (opt.shade !== false) { const src = px.slice(); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * W + x; if (!solid[i]) continue; const up = y > 0 && solid[i - W], lf = x > 0 && solid[i - 1], dn = y < H - 1 && solid[i + W], rt = x < W - 1 && solid[i + 1]; let k = 1; if (!up || !lf) k = 1.16; else if (!dn || !rt) k = 0.8; if (k !== 1) for (let c = 0; c < 3; c++) px[i * 4 + c] = Math.min(255, src[i * 4 + c] * k); } }
  const oc = hex(opt.outline || '#140c1c');
  if (opt.outline !== false) for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x; if (solid[i]) continue;
    let n = 0; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const xx = x + dx, yy = y + dy; if (xx >= 0 && yy >= 0 && xx < W && yy < H && solid[yy * W + xx] === 1) n++; }
    if (n) { px.set([oc[0], oc[1], oc[2], 255], i * 4); solid[i] = 2; }
  }
  return { w: W, h: H, px };
}
const api = { build, hex };
if (typeof module !== 'undefined') module.exports = api; else root.SpriteKit = api;
})(this);
