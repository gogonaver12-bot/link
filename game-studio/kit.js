#!/usr/bin/env node
// 완성 무렵에만 씀: 민님이 직접 여는 묶음 만들기 (지금은 만들지 않음)
//   node box.js export --out <밖의 폴더>  →  node kit.js <풀린 폴더> <나갈 폴더>
// 나오는 것: open.html(잠긴 기획이 든 화면) + unlock.txt(여는 열쇠, 메모장 파일)
// 여는 법: 윈도우에서 open.html 더블클릭 → unlock.txt 고르기. 설치·인터넷 필요 없음.
// 잠금은 표준 JWE(RFC 7516, dir + A256GCM), 풀기는 브라우저에 들어 있는 WebCrypto.
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const b = x => Buffer.from(x).toString('base64url');
function jwe(text, key) {
  const h = b('{"alg":"dir","enc":"A256GCM"}'), iv = crypto.randomBytes(12), c = crypto.createCipheriv('aes-256-gcm', key, iv);
  c.setAAD(Buffer.from(h)); const ct = Buffer.concat([c.update(text, 'utf8'), c.final()]);
  return [h, '', b(iv), b(ct), b(c.getAuthTag())].join('.');
}
// 브라우저에서 그대로 도는 함수 (화면에 글자로 넣음)
async function openJwe(token, keyText) {
  const u = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
  const m = keyText.match(/KEY=([A-Za-z0-9_-]{43})/); if (!m) throw new Error('no key');
  const [h, , iv, ct, tag] = token.split('.'), a = u(ct), t = u(tag), all = new Uint8Array(a.length + t.length);
  all.set(a); all.set(t, a.length);
  const k = await crypto.subtle.importKey('raw', u(m[1]), 'AES-GCM', false, ['decrypt']);
  return new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: u(iv), additionalData: new TextEncoder().encode(h) }, k, all));
}
function build(files) {                                   // { 이름: 글 }
  const key = crypto.randomBytes(32), data = Object.fromEntries(Object.entries(files).map(([n, t]) => [n, jwe(t, key)]));
  const html = `<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>기획 열기</title>
<style>body{font:16px/1.7 "Malgun Gothic",sans-serif;max-width:760px;margin:40px auto;padding:0 20px;color:#222;background:#fff}pre{white-space:pre-wrap;font:inherit;border-top:1px solid #ccc;padding-top:16px}input{font:inherit}</style>
<h1>기획 열기</h1><p>unlock.txt 파일을 골라 주세요. 이 컴퓨터 안에서만 열려요.</p><input type="file" accept=".txt" id="f"><p id="s"></p><div id="o"></div>
<script>const D=${JSON.stringify(data)};${openJwe}
f.onchange=async()=>{o.textContent='';s.textContent='';try{const k=await f.files[0].text();for(const n in D){const p=document.createElement('pre');p.textContent=n+'\\n\\n'+await openJwe(D[n],k);o.append(p)}}catch(e){o.textContent='';s.textContent='열쇠가 맞지 않아요. unlock.txt가 맞는지 확인해 주세요.'}}</script></html>\n`;
  const txt = `기획을 여는 열쇠예요. 다른 사람에게 보내지 마세요.\r\nopen.html을 더블클릭하고 이 파일을 고르면 열려요.\r\n\r\nKEY=${b(key)}\r\n`;
  return { html, txt, data };
}
module.exports = { build, openJwe };
if (require.main === module) {
  const [src, out] = process.argv.slice(2).map(p => p && path.resolve(p)), root = path.join(__dirname, '..');
  if (!src || !out || [src, out].some(p => (fs.existsSync(p) ? fs.realpathSync(p) : p).startsWith(fs.realpathSync(root)))) { console.error('kit.js <풀린 폴더> <나갈 폴더>  (둘 다 저장소 밖)'); process.exit(1); }
  const k = build(Object.fromEntries(fs.readdirSync(src).filter(f => f.endsWith('.md')).map(f => [f, fs.readFileSync(path.join(src, f), 'utf8')])));
  fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(path.join(out, 'open.html'), k.html); fs.writeFileSync(path.join(out, 'unlock.txt'), '\ufeff' + k.txt, { mode: 0o600 });
}
