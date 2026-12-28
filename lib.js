// 잠금 공용 함수. 암호는 표준 도구 age(https://age-encryption.org)만 쓰고 직접 만들지 않는다.
// 여기서 직접 하는 건 32바이트 열쇠를 age가 읽는 글자(bech32)로 적는 것뿐이다.
const crypto = require('crypto');
const { spawnSync } = require('child_process');

const CS = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l';
function polymod(v) {
  const G = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3];
  let c = 1;
  for (const x of v) { const b = c >>> 25; c = ((c & 0x1ffffff) << 5) ^ x; for (let i = 0; i < 5; i++) if ((b >>> i) & 1) c ^= G[i]; }
  return c >>> 0;
}
function bech32(hrp, bytes) {
  const d = []; let acc = 0, bits = 0;
  for (const b of bytes) { acc = (acc << 8) | b; bits += 8; while (bits >= 5) { bits -= 5; d.push((acc >>> bits) & 31); } acc &= (1 << bits) - 1; }
  if (bits) d.push((acc << (5 - bits)) & 31);
  const h = [...hrp].map(c => c.charCodeAt(0));
  const pre = [...h.map(c => c >> 5), 0, ...h.map(c => c & 31)];
  const p = polymod([...pre, ...d, 0, 0, 0, 0, 0, 0]) ^ 1;
  for (let i = 0; i < 6; i++) d.push((p >>> (5 * (5 - i))) & 31);
  return hrp + '1' + d.map(x => CS[x]).join('');
}

// Actions 시크릿 하나에서 늘 같은 열쇠를 뽑는다(HKDF-SHA256, RFC 5869). 어디에도 저장하지 않는다.
function deriveIdentity(seed) {
  if (!seed || seed.trim().length < 32) throw new Error('SEED_MISSING');
  const raw = Buffer.from(crypto.hkdfSync('sha256', Buffer.from(seed.trim()), Buffer.from('link/game-studio'), Buffer.from('age-x25519-identity-v1'), 32));
  return bech32('age-secret-key-', raw).toUpperCase();
}

// 오류가 나도 도구의 출력은 버린다(내용이 섞일 수 있음).
function run(cmd, args, input) {
  const r = spawnSync(cmd, args, { input, maxBuffer: 64 * 1024 * 1024, stdio: ['pipe', 'pipe', 'pipe'] });
  if (r.error || r.status !== 0) throw new Error('AGE_FAILED');
  return r.stdout;
}
const recipientOf = id => run('age-keygen', ['-y'], id + '\n').toString().trim();
const RE_RECIPIENT = /^age1[02-9ac-hj-np-z]{58}$/;
function lock(plain, recipient) {
  if (!RE_RECIPIENT.test(recipient)) throw new Error('BAD_RECIPIENT');
  return run('age', ['-a', '-r', recipient], plain).toString();
}
const unlockFile = (file, id) => run('age', ['-d', '-i', '-', file], id + '\n').toString('utf8'); // 열쇠는 표준입력으로만
const HEAD = '-----BEGIN AGE ENCRYPTED FILE-----', TAIL = '-----END AGE ENCRYPTED FILE-----';
const isLocked = s => { const t = s.trim(); return t.startsWith(HEAD) && t.endsWith(TAIL) && t.split(/\r?\n/).slice(1, -1).every(l => /^[A-Za-z0-9+/=]+$/.test(l)); };
const RE_NAME = /^[a-z0-9][a-z0-9-]{0,39}$/;

module.exports = { deriveIdentity, recipientOf, lock, unlockFile, isLocked, HEAD, TAIL, RE_NAME, RE_RECIPIENT, run };
