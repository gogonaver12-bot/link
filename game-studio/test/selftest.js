// node game-studio/test/selftest.js  (age 필요, 인터넷·키 불필요)
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path');
const { spawnSync } = require('child_process');
const L = require('../lib'), { askChain, AI } = require('../run'), R = require('../roles.json');
const S = 'TESTSEED-'.repeat(6), SECRET = '평문표시-ZEBRA-7391', dir = fs.mkdtempSync(path.join(os.tmpdir(), 'gs-'));
(async () => {
  // 열쇠: 같은 시크릿이면 항상 같고, 다르면 다르고, 짧으면 거부
  const id = L.deriveIdentity(S), me = L.recipientOf(id);
  assert(L.RE_RECIPIENT.test(me)); assert.equal(me, L.recipientOf(L.deriveIdentity(S))); assert.notEqual(id, L.deriveIdentity(S + 'x'));
  assert.throws(() => L.deriveIdentity('short'));
  // 잠그고 풀기, 다른 열쇠와 고친 글은 거부
  const c = L.lock(SECRET, me), f = path.join(dir, 'a.age'); fs.writeFileSync(f, c);
  assert(L.isLocked(c) && !c.includes('ZEBRA')); assert.equal(L.unlockFile(f, id), SECRET);
  assert.throws(() => L.unlockFile(f, L.deriveIdentity(S + 'x')), /^Error: AGE_FAILED$/);
  assert(!L.isLocked(SECRET) && !L.isLocked(L.HEAD + '\n' + SECRET + '\n' + L.TAIL));
  // 역할: 첫 담당 AI가 서로 다르고, 이름이 실제로 있고, 지시문 파일이 있음
  const first = R.order.map(r => R.roles[r].ai[0]); assert.equal(new Set(first).size, first.length);
  for (const r of R.order) { R.roles[r].ai.forEach(a => assert(AI[a], a)); assert(fs.existsSync(path.join(__dirname, '../roles', r + '.md'))); }
  // 한도에 걸리면 다음 AI로, 이미 일한 AI는 뒤로
  const used = new Set(['b']), seen = [];
  const r = await askChain(['a', 'b', 'c'], 'x', used, 1, async a => (seen.push(a), a === 'a' ? { why: 429 } : { text: 'ok', model: 'm' }), 0);
  assert.deepEqual(seen, ['a', 'c']); assert.equal(r.ai, 'c');
  let n = 0; const r2 = await askChain(['a'], 'x', new Set(), 1, async () => (n++ ? { text: 'ok', model: 'm' } : { why: 429 }), 0); assert(r2.text);
  assert(!(await askChain(['a'], 'x', new Set(), 1, async () => ({ why: 401 }), 0)).text);
  // 실제 run.js를 돌려도 화면에 평문·열쇠가 없음 (AI 키가 없으니 전부 실패하는 경우)
  const mine = L.deriveIdentity(S + 'reply');
  const job = j => { const e = path.join(dir, 'ev.json'); fs.writeFileSync(e, JSON.stringify({ inputs: { job: j } })); return spawnSync('node', [path.join(__dirname, '../run.js')], { env: { PATH: process.env.PATH, LOCK_SEED: S, SELFTEST: '1', GITHUB_EVENT_PATH: e } }); };
  const b64 = o => Buffer.from(L.lock(JSON.stringify(o), me)).toString('base64');
  for (const [o, code] of [[b64({ id: 'j1', kind: 'ask', roles: ['motion'], task: SECRET, reply_to: L.recipientOf(mine) }), 1], [b64({ id: 'j1', kind: 'ask', roles: ['motion'], task: SECRET, reply_to: SECRET }), 1], [b64({ id: 'j1', kind: 'ask', roles: ['motion'], plans: ['../' + SECRET], task: SECRET, reply_to: L.recipientOf(mine) }), 1], ['쓰레기', 1], ['', 0]]) {
    const p = job(o), all = p.stdout.toString() + p.stderr; assert.equal(p.status, code, all);
    for (const bad of ['ZEBRA', '평문표시', S, id, 'motion', '모션']) assert(!all.includes(bad), '새어 나감');
  }
  // 민님용 해제 묶음: 화면에는 잠긴 글만, 열쇠 파일로 열리고 다른 열쇠로는 안 열림
  const { build, openJwe } = require('../kit'), k = build({ 'a.md': SECRET }), k2 = build({ 'a.md': 'x' });
  assert(!k.html.includes('ZEBRA') && !k.html.includes(k.txt.match(/KEY=(\S+)/)[1])); assert.equal(await openJwe(k.data['a.md'], k.txt), SECRET);
  await assert.rejects(openJwe(k.data['a.md'], k2.txt));
  // 저장소의 locked/ 에는 잠긴 파일만
  for (const x of fs.readdirSync(path.join(__dirname, '../locked'))) if (x !== '.gitignore') assert(L.isLocked(fs.readFileSync(path.join(__dirname, '../locked', x), 'utf8')), x);
  fs.rmSync(dir, { recursive: true }); console.log('모두 통과');
})().catch(e => { console.error(e); process.exit(1); });
