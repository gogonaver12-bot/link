#!/usr/bin/env node
// Claude 세션이 쓰는 도구 (age, gh, git 필요). handoff 가지를 받은 폴더에서 실행. 평문은 저장소 밖에만 둔다.
//   node handoff/claude.js add <할일.json> <영어-이름> [wait|repeat=N]   할 일을 잠가 넣음. 바로 시작 / wait: Claude가 멈췄을 때만 / repeat: 할 일이 다 떨어졌을 때 N번까지
//   node handoff/claude.js context <인계글.md>          공통 규칙·현재 상태를 잠가 바꾸고 푸시
//   node handoff/claude.js beat                        "Claude 살아 있음" 표시
//   node handoff/claude.js go [개수]                    한도가 다 됐을 때 지금 바로 넘기기
//   node handoff/claude.js limit <풀리는 시각|off>       사용량 90% 넘음: 그 시각까지 매시간 다른 AI가 맡음
//   node handoff/claude.js status                      상태 보기
//   node handoff/claude.js pull <밖의 폴더>             다른 AI가 한 결과 받기 (원본은 안 건드림)
//   node handoff/claude.js take <폴더>                  장부(baton.py handover)가 부름: 지침·장부와 할 일 여러 개를 한 번에 잠가 넣음
//   node handoff/claude.js skills <스킬 폴더>           AI들이 골라 읽을 스킬 글을 잠가 바꿈
//   node handoff/claude.js school <폴더>             배울 것(lessons/종류.md)과 맡길 순서(route.json)를 잠가 바꿈
//   node handoff/claude.js taken <이름>                 Claude가 직접 할 일은 대기열에서 뺌
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const L = require('../game-studio/lib');
const REPO = 'gogonaver12-bot/link', BR = 'handoff', WF = 'handoff.yml', ROOT = fs.realpathSync(path.join(__dirname, '..'));
const [cmd, a, b, c] = process.argv.slice(2), die = m => { console.error(m); process.exit(1); };
const git = (...x) => execFileSync('git', ['-C', ROOT, ...x], { encoding: 'utf8' }), gh = (...x) => execFileSync('gh', ['api', ...x], { encoding: 'utf8', maxBuffer: 1 << 28 });
const sf = path.join(__dirname, 'state.json'), me = () => fs.readFileSync(path.join(ROOT, 'game-studio/recipient.txt'), 'utf8').trim();
const outside = p => { const r = path.resolve(p); if (r === ROOT || r.startsWith(ROOT + path.sep)) die('평문은 저장소 밖에 두세요'); return r; };
function save(msg, change) {
  for (let i = 0; i < 4; i++) {
    git('fetch', '-q', 'origin', BR); if (git('log', '--format=%h', 'FETCH_HEAD..HEAD')?.toString().trim()) throw new Error('안 올린 커밋이 있음. 먼저 git push'); git('reset', '-q', '--hard', 'FETCH_HEAD');
    const s = JSON.parse(fs.readFileSync(sf, 'utf8')); s.beat = new Date().toISOString(); change(s);
    fs.writeFileSync(sf, JSON.stringify(s, null, 1) + '\n'); git('add', 'handoff'); git('commit', '-qm', msg + '\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>');
    try { git('push', '-q', 'origin', 'HEAD:' + BR); return console.log('올림'); } catch { /* 그 사이 바뀜: 다시 */ }
  }
  die('푸시 실패');
}
const dispatch = i => gh('-X', 'POST', `repos/${REPO}/actions/workflows/${WF}/dispatches`, '-f', 'ref=' + BR, ...Object.entries(i).flatMap(([k, v]) => ['-f', `inputs[${k}]=${v}`]));
const sleep = s => new Promise(z => setTimeout(z, s * 1000));
(async () => {
  const lock = (f, o) => fs.writeFileSync(path.join(__dirname, f), L.lock(JSON.stringify(o), me()));
  const good = (j, b) => {
    if (j.exam && L.RE_NAME.test(b || '')) return j;
    if (!L.RE_NAME.test(b || '') || !j.title || !j.task || !j.outputs?.length || (j.check ? !j.check_files?.[j.check] : j.role !== 'text')) die('할 일에 title, task, outputs 가 필요. 코드는 check, check_files 도 필요. 이름은 영어 소문자');
    if ([...j.outputs, ...Object.keys(j.files || {}), ...Object.keys(j.check_files || {})].some(x => !/^[\w.-]+$/.test(x))) die('파일 이름은 영어·숫자·점·- 만. 폴더(/)는 안 됨');
    return j;
  };
  if (cmd === 'add') {
    const j = good(JSON.parse(fs.readFileSync(outside(a), 'utf8')), b);
    save('handoff: 할 일 추가', s => { fs.writeFileSync(path.join(__dirname, 'queue', b + '.age'), L.lock(JSON.stringify(j), me())); const n = Number((c || '').match(/^repeat=([1-9])$/)?.[1]); if (c && c !== 'wait' && !n) die('마지막 칸은 wait 또는 repeat=1~9'); s.jobs[b] = { tries: 0, status: 'todo', rev: Date.now(), ...(c === 'wait' && { wait: true }), ...(n && { repeat: n }) }; });
  } else if (cmd === 'context') save('handoff: 인계 글 갱신', () => fs.writeFileSync(path.join(__dirname, 'context.age'), L.lock(fs.readFileSync(outside(a)), me())));
  else if (cmd === 'take') {
    const d = outside(a), brain = JSON.parse(fs.readFileSync(path.join(d, 'brain.json'), 'utf8')), jobs = fs.readdirSync(d).filter(f => /^job-.+\.json$/.test(f)).map(f => [f.slice(4, -5), JSON.parse(fs.readFileSync(path.join(d, f), 'utf8'))]);
    if (!brain.guide || !brain.rules || !brain.now || !['writer', 'coder', 'review', 'split'].every(k => brain.roles?.[k])) die('지침이나 역할 글이 빠짐');
    jobs.forEach(([n, j]) => good(j, n));
    save('handoff: 인계 글과 할 일', s => { lock('brain.age', brain); for (const [n, j] of jobs) { lock(`queue/${n}.age`, j); s.jobs[n] = { tries: 0, status: 'todo', rev: Date.now() }; } });
  } else if (cmd === 'skills') {
    const o = {}, walk = d => fs.readdirSync(d, { withFileTypes: true }).forEach(e => { const p = path.join(d, e.name); if (e.isDirectory()) return walk(p); if (e.name !== 'SKILL.md') return;
      const t = fs.readFileSync(p, 'utf8'), m = /^---\n([\s\S]*?)\n---\n([\s\S]*)$/.exec(t); if (!m) return; o[path.basename(d)] = { desc: (/^description:\s*(.+)$/m.exec(m[1])?.[1] || '').replace(/^["']|["']$/g, ''), body: m[2].trim() }; });
    walk(outside(a)); if (!Object.keys(o).length) die('SKILL.md가 없음');
    save('handoff: 스킬 글', () => lock('skills.age', o)); console.log(Object.keys(o).length + '개');
  }
  else if (cmd === 'school') {
    const d = outside(a), route = JSON.parse(fs.readFileSync(path.join(d, 'route.json'), 'utf8')), lessons = {};
    for (const f of fs.readdirSync(path.join(d, 'lessons'))) if (f.endsWith('.md')) lessons[f.slice(0, -3)] = fs.readFileSync(path.join(d, 'lessons', f), 'utf8').trim();
    if (!Object.keys(lessons).length || !Object.values(route).every(Array.isArray)) die('lessons/*.md 와 route.json 이 필요');
    save('handoff: 배울 것', () => lock('school.age', { lessons, route })); console.log(Object.keys(lessons).join(', '));
  }
  else if (cmd === 'beat') save('handoff: beat', () => {});
  else if (cmd === 'taken') save('handoff: Claude가 가져감', s => { if (!s.jobs[a]) die('없는 이름'); s.jobs[a].status = 'taken'; });
  else if (cmd === 'go') { dispatch({ force: 'true', max: a || '3' }); console.log('넘겼음'); }
  else if (cmd === 'limit') { if (!a) die('limit 2026-12-25T03:50:00+09:00 또는 off'); dispatch({ limit_until: a }); console.log('표시했음'); }
  else if (cmd === 'status') { git('fetch', '-q', 'origin', BR); console.log(git('show', 'FETCH_HEAD:handoff/state.json')); }
  else if (cmd === 'pull') {
    const dir = outside(a), mine = L.run('age-keygen', []).toString().match(/AGE-SECRET-KEY-1[A-Z0-9]+/)[0], to = L.recipientOf(mine);
    dispatch({ reply_to: to }); let r;
    for (let i = 0; i < 240; i++) { await sleep(5); r = JSON.parse(gh(`repos/${REPO}/actions/workflows/${WF}/runs?event=workflow_dispatch&per_page=10`)).workflow_runs.find(x => x.display_title.includes(to.slice(-8))); if (r?.status === 'completed') break; }
    if (r?.status !== 'completed') die('시간 안에 안 끝남');
    const jid = JSON.parse(gh(`repos/${REPO}/actions/runs/${r.id}/jobs`)).jobs[0].id, log = gh(`repos/${REPO}/actions/jobs/${jid}/logs`).split(/\r?\n/).map(l => l.replace(/^\S+Z /, ''));
    const x = log.indexOf(L.HEAD), y = log.indexOf(L.TAIL); if (x < 0 || y < 0) die('답이 없음: 실행 ' + r.id);
    fs.mkdirSync(dir, { recursive: true }); const f = path.join(dir, 'reply.age'); fs.writeFileSync(f, log.slice(x, y + 1).join('\n') + '\n');
    for (const [n, o] of Object.entries(JSON.parse(L.unlockFile(f, mine)))) {
      if (n.endsWith('.carry')) { fs.writeFileSync(path.join(dir, n + '.json'), JSON.stringify(o, null, 1)); console.log(n, o.note?.did, '→ 다음:', o.note?.next); continue; }
      const d = path.join(dir, n); fs.mkdirSync(d, { recursive: true }); const { files = {}, ...meta } = o;
      for (const [k, c] of Object.entries(files)) fs.writeFileSync(path.join(d, path.basename(k)), c);
      fs.writeFileSync(path.join(d, '_result.json'), JSON.stringify(meta, null, 1)); console.log(n, meta.status, meta.ai, '→ 검수', meta.reviewer);
    }
    fs.unlinkSync(f);
  } else die('add / context / beat / go / status / pull / taken');
})().catch(e => die('실패: ' + (e.message || '').split('\n')[0].slice(0, 200)));
