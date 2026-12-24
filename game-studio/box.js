#!/usr/bin/env node
// 우리 쪽(클로드 세션)에서 쓰는 도구. 평문은 저장소 밖에서만 다룬다. 필요: age, gh
//   node box.js lock <원본.md> <이름>                      기획을 잠가 locked/<이름>.age 로
//   node box.js ask <할일.md> --roles planning,modeling [--plans a,b] [--skip gemini] [--ref main] [--out 폴더]
//   node box.js export --out 폴더 [--ref main]              잠긴 기획 전부를 풀어서 돌려받기
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const { execFileSync } = require('child_process');
const L = require('./lib');
const REPO = 'gogonaver12-bot/link', WF = 'game-studio.yml', ROOT = fs.realpathSync(path.join(__dirname, '..'));
const [cmd, ...rest] = process.argv.slice(2), pos = [], opt = {};
for (let i = 0; i < rest.length; i++) rest[i].startsWith('--') ? opt[rest[i].slice(2)] = rest[++i] : pos.push(rest[i]);
const die = m => { console.error(m); process.exit(1); };
const gh = (...a) => execFileSync('gh', ['api', ...a], { maxBuffer: 1 << 28 }).toString();
const list = s => (s || '').split(',').filter(Boolean);
const sleep = s => new Promise(z => setTimeout(z, s * 1000));
const recipient = () => fs.readFileSync(path.join(__dirname, 'recipient.txt'), 'utf8').trim();
function outside(p) {                                    // 평문이 저장소 안에 생기지 않게 막음
  const abs = path.resolve(p); let d = abs; while (!fs.existsSync(d)) d = path.dirname(d);
  const real = path.join(fs.realpathSync(d), path.relative(d, abs));
  if (real === ROOT || real.startsWith(ROOT + path.sep)) die('평문은 저장소 밖에 두세요: ' + p);
  return abs;
}

async function send(job, outDir) {
  outside(outDir);
  const id = 'j' + crypto.randomBytes(6).toString('hex');
  const mine = L.run('age-keygen', []).toString().match(/AGE-SECRET-KEY-1[A-Z0-9]+/)[0]; // 이번 답 전용 열쇠. 메모리에만 있고 끝나면 사라짐
  const locked = L.lock(JSON.stringify({ ...job, id, reply_to: L.recipientOf(mine) }), recipient());
  const input = Buffer.from(locked).toString('base64');
  if (input.length > 60000) die('할 일이 너무 깁니다. 긴 자료는 lock 으로 올리고 --plans 로 부르세요.');
  const ref = opt.ref || 'main';
  gh('-X', 'POST', `repos/${REPO}/actions/workflows/${WF}/dispatches`, '-f', 'ref=' + ref, '-f', 'inputs[id]=' + id, '-f', 'inputs[job]=' + input);
  let run;
  for (let i = 0; i < 180; i++) {
    await sleep(5);
    run = JSON.parse(gh(`repos/${REPO}/actions/workflows/${WF}/runs?event=workflow_dispatch&per_page=20`)).workflow_runs.find(r => r.display_title.includes(id));
    if (run && run.status === 'completed') break;
    if (run && ['action_required', 'waiting'].includes(run.status)) die('GitHub 승인 대기로 멈춤: 실행 ' + run.id);
  }
  if (!run || run.status !== 'completed') die('시간 안에 안 끝남');
  const jid = JSON.parse(gh(`repos/${REPO}/actions/runs/${run.id}/jobs`)).jobs[0].id;
  const log = gh(`repos/${REPO}/actions/jobs/${jid}/logs`).split(/\r?\n/).map(l => l.replace(/^\S+Z /, ''));
  log.filter(l => /^\d+번: |^##\[(error|warning)\]/.test(l)).forEach(l => console.log(l));
  const a = log.indexOf(L.HEAD), b = log.indexOf(L.TAIL);
  if (a < 0 || b < 0) die('답이 없음: 실행 ' + run.id);
  const dir = path.join(outDir, id); fs.mkdirSync(dir, { recursive: true });
  const enc = path.join(dir, 'reply.age'); fs.writeFileSync(enc, log.slice(a, b + 1).join('\n') + '\n');
  const r = JSON.parse(L.unlockFile(enc, mine));
  if (r.id !== id) die('다른 요청의 답');
  for (const x of r.answers) fs.writeFileSync(path.join(dir, x.role + '.md'), x.text ? `<!-- ${x.ai} / ${x.model} -->\n${x.text}\n` : '모든 AI가 막힘\n');
  for (const [n, t] of Object.entries(r.plans || {})) fs.writeFileSync(path.join(dir, n + '.md'), t);
  console.log(`실행 ${run.id} → ${dir}`);
}

(async () => {
  if (cmd === 'lock') {
    const [src, name] = pos; if (!src || !L.RE_NAME.test(name || '')) die('lock <원본> <영어-이름>');
    outside(src);
    const f = path.join(__dirname, 'locked', name + '.age');
    fs.writeFileSync(f, L.lock(fs.readFileSync(src), recipient())); console.log(f);
  } else if (cmd === 'ask') {
    if (!pos[0] || !opt.roles) die('ask <할일.md> --roles 역할');
    await send({ kind: 'ask', roles: list(opt.roles), plans: list(opt.plans), skip: list(opt.skip), task: fs.readFileSync(outside(pos[0]), 'utf8') }, opt.out || '/mnt/project-files/game-studio/answers');
  } else if (cmd === 'export') {
    const names = fs.readdirSync(path.join(__dirname, 'locked')).filter(f => f.endsWith('.age')).map(f => f.slice(0, -4));
    if (!names.length || !opt.out) die('잠긴 기획이 없거나 --out 이 없음');
    await send({ kind: 'export', plans: names }, opt.out);
  } else die('lock / ask / export');
})().catch(e => die('실패: ' + (e.message || '').split('\n')[0].slice(0, 200)));
