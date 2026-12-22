// 파일들을 한 장의 index.html로 묶음
const fs = require('fs'), path = require('path'); const d = __dirname; const rd = f => fs.readFileSync(path.join(d, f), 'utf8');
let h = rd('index.template.html');
h = h; const SK = rd('skills2.js');
for (const [k, f] of [['HI', 'hiart.js'], ['ENGINE', 'engine.js'], ['ART', 'art.js'], ['KIT', 'spritekit.js'], ['FX', 'fx.js'], ['GAME', 'game.js']]) h = h.replace(`/*${k}*/`, () => rd(f));
h = h.replace('/*SKILLS2*/', () => SK); fs.mkdirSync(path.join(d, 'dist'), { recursive: true }); fs.writeFileSync(path.join(d, 'dist', 'index.html'), h); console.log('built', (h.length / 1024).toFixed(0) + 'KB');
