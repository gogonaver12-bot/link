import sys
p = sys.argv[1]; s = open(p).read()
def R(old, new):
    global s
    assert s.count(old) == 1, ('anchor', old[:90], s.count(old))
    s = s.replace(old, new)
R("const LW = 240, LH = 432, CELL = 32, BX = 24, BY = 228;", "const LW = 240, LH = 432, CELL = 32, BX = 24, BY = 228; const RES = 2; // 화면 버퍼 2배: 새 그림은 2배 촘촘한 도트")
R("low.width = LW; low.height = LH;", "low.width = LW * RES; low.height = LH * RES;")
R("tmp1.width = LW; tmp1.height = LH;", "tmp1.width = LW * RES; tmp1.height = LH * RES;")
R("tmp2.width = LW; tmp2.height = LH;", "tmp2.width = LW * RES; tmp2.height = LH * RES;")
R("lc.setTransform(1, 0, 0, 1, 0, 0); lc.imageSmoothingEnabled = false;", "lc.setTransform(RES, 0, 0, RES, 0, 0); lc.imageSmoothingEnabled = false;")
R("t1.clearRect(0, 0, LW, LH); t1.drawImage(low, 0, 0); t1.globalCompositeOperation = 'multiply'; t1.fillStyle = '#ff0000'; t1.fillRect(0, 0, LW, LH);", "t1.clearRect(0, 0, tmp1.width, tmp1.height); t1.drawImage(low, 0, 0); t1.globalCompositeOperation = 'multiply'; t1.fillStyle = '#ff0000'; t1.fillRect(0, 0, tmp1.width, tmp1.height);")
R("t2.clearRect(0, 0, LW, LH); t2.drawImage(low, 0, 0); t2.globalCompositeOperation = 'multiply'; t2.fillStyle = '#00ffff'; t2.fillRect(0, 0, LW, LH);", "t2.clearRect(0, 0, tmp2.width, tmp2.height); t2.drawImage(low, 0, 0); t2.globalCompositeOperation = 'multiply'; t2.fillStyle = '#00ffff'; t2.fillRect(0, 0, tmp2.width, tmp2.height);")
R("const SPR = { hero: {}, heroW: {}, heroAw: {}, heroAw2: {}, weap: {}, foe: {}, foeW: {}, rune: {} };", """const SPR = { hero: {}, heroW: {}, heroAw: {}, heroAw2: {}, weap: {}, foe: {}, foeW: {}, rune: {}, face: {} };
// 새 그림(제미나이 원화를 도트로 줄인 것): 캔버스에 hd=2 표시, 논리 크기는 절반
const hdOf = cv => cv.hd || 1, sw = cv => cv.width / hdOf(cv), sh = cv => cv.height / hdOf(cv), rr = v => Math.round(v * RES) / RES;
function dI(c, cv, x, y, k = 1) { c.drawImage(cv, x, y, sw(cv) * k, sh(cv) * k); }
function dFoot(c, cv, x, y, k = 1) { dI(c, cv, rr(x - sw(cv) * k / 2), rr(y - sh(cv) * k), k); }
const HIC = { hero: {}, aura: {}, cut: {}, foe: {}, bg: {} };
function loadHI(done) {
  const H = typeof HI !== 'undefined' ? HI : null; if (!H || typeof Image === 'undefined') { done(); return; }
  const jobs = []; for (const g of Object.keys(HIC)) for (const [id, url] of Object.entries(H[g] || {})) jobs.push(new Promise(ok => { const im = new Image(); im.onload = () => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').drawImage(im, 0, 0); c.hd = 2; HIC[g][id] = c; ok(); }; im.onerror = () => ok(); im.src = url; }));
  Promise.all(jobs).then(done);
}
function tintHi(cv, col) { const c = document.createElement('canvas'); c.width = cv.width; c.height = cv.height; const x = c.getContext('2d'); x.drawImage(cv, 0, 0); x.globalCompositeOperation = 'source-in'; x.fillStyle = col; x.fillRect(0, 0, c.width, c.height); c.hd = cv.hd; return c; }
function glowHi(cv, col) { const sil = tintHi(cv, col); const c = document.createElement('canvas'); c.width = cv.width + 8; c.height = cv.height + 8; const x = c.getContext('2d');
  x.globalAlpha = 0.45; for (const [dx, dy] of [[0, 4], [8, 4], [4, 0], [4, 8], [1, 1], [7, 1], [1, 7], [7, 7]]) x.drawImage(sil, dx, dy); x.globalAlpha = 1; for (const [dx, dy] of [[2, 4], [6, 4], [4, 2], [4, 6]]) x.drawImage(sil, dx, dy); x.drawImage(cv, 4, 4); c.hd = cv.hd; return c; }
function faceOf(cv) { // 얼굴 부분만 (머리 위쪽 무게중심)
  const w = cv.width, h = cv.height, d = cv.getContext('2d').getImageData(0, 0, w, h).data; let sx = 0, n = 0; const y0 = Math.round(h * 0.08), y1 = Math.round(h * 0.36);
  for (let y = y0; y < y1; y++) for (let x = 0; x < w; x++) if (d[(y * w + x) * 4 + 3] > 0) { sx += x; n++; }
  const cx = n ? sx / n : w / 2, side = Math.round(h * 0.4); const c = document.createElement('canvas'); c.width = 32; c.height = 24; const x = c.getContext('2d'); x.imageSmoothingEnabled = false;
  x.drawImage(cv, Math.round(cx - side / 2), Math.round(h * 0.04), side, Math.round(side * 0.75), 0, 0, 32, 24); c.hd = 2; return c; }""")
R("    SPR.hero[h.id] = canvasOf(s); SPR.heroW[h.id] = canvasOf(s, '#ffffff');",
  "    if (HIC.hero[h.id]) { const hi = HIC.hero[h.id]; SPR.hero[h.id] = hi; SPR.heroW[h.id] = tintHi(hi, '#ffffff'); SPR.heroAw[h.id] = glowHi(hi, COLOR_HEX[h.color]); SPR.heroAw2[h.id] = glowHi(hi, '#ffffff'); SPR.weap[h.id] = null; SPR.face[h.id] = faceOf(hi); continue; }\n    SPR.hero[h.id] = canvasOf(s); SPR.heroW[h.id] = canvasOf(s, '#ffffff');")
R("function drawHeroAt(c, h, spr, W, x, y, swing) { const base = SPR.hero[h.id];",
  "function drawHeroAt(c, h, spr, W, x, y, swing) { const base = SPR.hero[h.id];\n  if (base.hd) { const p = spr.width > base.width ? 2 : 0; const lean = h.lunge > 0 ? Math.sin(h.lunge * Math.PI) * 0.1 : (h.cast ? 0.03 : 0); c.save(); c.translate(rr(x), rr(y)); if (lean) c.rotate(lean); dI(c, spr, rr(-sw(base) / 2) - p, -sh(base) - p); c.restore(); return; }\n ")
R("c.drawImage(SPR.hero[h.id], 0, 0, 20, 14, x - 1, 203, 18, 12.6);", "if (SPR.face[h.id]) dI(c, SPR.face[h.id], x, 202, 0.5); else c.drawImage(SPR.hero[h.id], 0, 0, 20, 14, x - 1, 203, 18, 12.6);")
R("c.drawImage(SPR.hero[h.id], Math.round(x - 10), Math.round(y - 26)); });", "{ const s = SPR.hero[h.id]; if (s.hd) dFoot(c, s, x, y, 0.42); else c.drawImage(s, Math.round(x - 10), Math.round(y - 26)); } });")
R("const spr = on ? SPR.heroAw[h.id] : SPR.hero[h.id]; const b = on ? Math.round(Math.sin(D.t * 6) * 1) : 0; shadow(c, x + 20, y + 41, 14); c.drawImage(spr, Math.round(x + 20 - spr.width / 2), Math.round(y + 40 - spr.height + b));",
  "const spr = on && !SPR.hero[h.id].hd ? SPR.heroAw[h.id] : SPR.hero[h.id]; const b = on ? Math.round(Math.sin(D.t * 6) * 1) : 0; shadow(c, x + 20, y + 41, 14); if (spr.hd) dFoot(c, spr, x + 20, y + 41 + b, Math.min(0.72, 40 / sw(spr))); else c.drawImage(spr, Math.round(x + 20 - spr.width / 2), Math.round(y + 40 - spr.height + b));")
R("c.drawImage(SPR.heroAw[h.id], 14, 190,", "if (HIC.aura[h.id]) { const A = HIC.aura[h.id]; dI(c, A, rr(35 - sw(A) / 2), rr(262 - sh(A) / 2)); } else c.drawImage(SPR.heroAw[h.id], 14, 190,")
R("sel.forEach((id, i) => { c.drawImage(SPR.hero[id], 70 + i * 34, 344); });", "sel.forEach((id, i) => { const s = SPR.hero[id]; if (s.hd) dFoot(c, s, 80 + i * 34, 372, 0.5); else c.drawImage(s, 70 + i * 34, 344); });")
R("if (hh) c.drawImage(SPR.heroAw[hh.id], x + 10, y + 22);", "if (hh) { const s = SPR.heroAw[hh.id]; if (s.hd) dFoot(c, s, x + 24, y + 56, 0.55); else c.drawImage(s, x + 10, y + 22); }")
R("c.drawImage(spr, 70 + i * 36, 250 + (D.victory > 0 ? Math.round(Math.abs(Math.sin(D.t * 5 + i)) * -4) : 4)); });", "const by = 250 + (D.victory > 0 ? Math.round(Math.abs(Math.sin(D.t * 5 + i)) * -4) : 4); if (spr.hd) dFoot(c, spr, 80 + i * 40, by + 28, 0.7); else c.drawImage(spr, 70 + i * 36, by); });")
R("if (e.spr && SPR.heroAw[e.spr]) {", "if (e.spr && HIC.cut[e.spr]) { const A = HIC.cut[e.spr], aw = sw(A), ah = sh(A); const sx = rr(-aw + (aw + 26) * ease.out(Math.min(1, t * 5)) + t * 12); c.save(); c.beginPath(); c.rect(0, y, LW, h); c.clip(); dI(c, A, sx, rr(y + h / 2 - ah * 0.36)); c.fillStyle = RAMPS[e.ramp][1]; c.fillRect(sx + aw, y, 1, h); c.fillStyle = '#140c1c'; c.fillRect(sx + aw + 1, y, 1, h); c.restore(); }\n  else if (e.spr && SPR.heroAw[e.spr]) {")
R("const spr = SPR.heroW.morgan; const S2 = SS;", "const spr = SPR.heroW.morgan; const S2 = spr.hd ? 1 / spr.hd : SS;")
R("const swing = h.lunge > 0 && !W.w.noSwing ?", "const swing = W && h.lunge > 0 && !W.w.noSwing ?")
R("const HERO_POS = [[30, 172], [58, 190], [88, 176]];", "const HERO_POS = [[24, 170], [64, 191], [104, 175]];")
R("buildArt(); buildBG(); fit(); requestAnimationFrame(frame);", "loadHI(() => { buildArt(); buildBG(); fit(); requestAnimationFrame(frame); });")
open(p, 'w').write(s); print('patched')
