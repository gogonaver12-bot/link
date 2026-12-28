// Actions 안에서만 돎. Claude가 조용하면 잠긴 할 일을 풀어 다른 AI에게 맡기고, 시험하고, 다른 AI가 검수한 뒤 결과를 다시 잠가 남긴다.
// 공개 로그라서 순번·AI 이름·상태만 찍는다. 내용·제목·오류 본문은 찍지 않는다.
const fs = require('fs'), os = require('os'), path = require('path');
const { spawnSync } = require('child_process');
const L = require('../game-studio/lib');
const { askChain } = require('../game-studio/run');
const E = process.env, D = E.HANDOFF_DIR || __dirname, say = s => console.log(s);
const SILENT_MIN = 90, MAX_TRIES = 3, MAX_JOBS = 8, BUDGET_MS = 30 * 60000, ROUNDS = 4;

// 역할별 순서(R15: 한 일은 한 AI만). 앞이 막히면 다음 AI가 같은 일을 이어받는다. 만든 AI는 검수를 못 한다.
const CHAIN = {
  code: ['chatgpt', 'gemini', 'geminiflash', 'nvidia', 'qwen', 'gptoss'],
  text: ['nvidia', 'qwen', 'geminiflash', 'gptoss'],
  review: ['gptoss', 'qwen', 'nvidia', 'geminiflash', 'gemini'],
};

// 사용량 90%를 넘기면 limit_until까지는 Claude가 아직 움직여도 다른 AI가 맡는다.
const RE_ISO = /^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:\d\d)$/;
function setLimit(state, v, now = Date.now()) {
  if (v === 'off') { delete state.limit_until; return; }
  const t = RE_ISO.test(v) ? Date.parse(v) : NaN;
  if (!(t > now && t < now + 8 * 864e5)) throw new Error('BAD_LIMIT_TIME');
  state.limit_until = new Date(t).toISOString();
}
function claudeAlive(state, gitBeat, now = Date.now()) {
  if (Date.parse(state.limit_until || 0) > now) return false;
  const last = Math.max(Date.parse(state.beat || 0) || 0, (Number(gitBeat) || 0) * 1000);
  return now - last < SILENT_MIN * 60000;
}
// PC나 Claude가 올린 한도 표시(signal.json). 시각만 들어 있다. 이상한 값이면 무시한다.
function readSignal(state, text, now = Date.now()) {
  try {
    const s = JSON.parse(text); if (!(Date.parse(s.at) > (Date.parse(state.signal_at) || 0))) return false;   // 이미 본 표시
    state.signal_at = new Date(Date.parse(s.at)).toISOString(); setLimit(state, s.limit_until, now); return true;
  } catch { return false; }
}
// 지금 할 수 있는 일. 기본은 넣자마자 시작(이 줄에 든 일은 이 AI들만 하므로 Claude와 안 겹침).
// wait: Claude가 멈췄을 때만. repeat: 다른 일이 다 떨어졌을 때 하는 '늘 있는 일'(남은 횟수). 대기열이 비어 그냥 끝나는 걸 막는다.
const ready = (state, ids, alive = false) => {
  const ok = ids.filter(id => { const j = state.jobs[id] || {}; return !['done', 'taken'].includes(j.status) && (j.tries || 0) < MAX_TRIES && !(alive && (j.wait || j.repeat)); });
  const once = ok.filter(id => !state.jobs[id]?.repeat); return once.length ? once : ok;
};

function parseFiles(text, allowed) {
  const out = {}; const re = /^===FILE ([^\n=]+?)===\s*\n([\s\S]*?)^===END===\s*$/gm; let m;
  while ((m = re.exec(text))) if (allowed.includes(m[1].trim())) out[m[1].trim()] = m[2].replace(/^```\w*\n|^```\s*$/gm, '');
  return out;
}
const BANNED = /\bprocess\b|CHECK_OK|globalThis|child_process|require\(\s*['"](?:node:)?(fs|net|http|https|os|vm|worker_threads)['"]|\beval\s*\(|new Function|import\s*\(/;

// 시험이 없는 글: 한국어로 쓰라는데 영어로 쓴 것, 너무 짧은 것은 기계가 먼저 거른다. lang: 'en'이면 한국어 검사는 뺀다.
function checkText(job, out) {
  const t = Object.values(out).join('\n'), ko = (t.match(/[가-힣]/g) || []).length, en = (t.match(/[A-Za-z]/g) || []).length;
  if (t.trim().length < (job.min_chars || 300)) return { ok: false, log: '너무 짧음' };
  if (job.lang !== 'en' && ko < en) return { ok: false, log: '한국어로 써야 할 칸을 영어로 씀. 영어를 내라고 한 칸만 영어로' };
  return { ok: true, log: '자동 시험 없음(초안)' };
}

// AI가 쓴 코드는 인터넷·키가 없는 상자 안에서만 돌린다.
function check(job, files) {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'ho-'));
  for (const [n, c] of Object.entries({ ...files, ...(job.files || {}), ...(job.check_files || {}) })) {
    if (!/^[\w.-]+$/.test(n)) throw new Error('BAD_FILE_NAME'); fs.writeFileSync(path.join(d, n), c);
  }
  fs.chmodSync(d, 0o755);
  const box = E.HANDOFF_NO_DOCKER ? ['timeout', ['60', 'node', job.check], { cwd: d, env: { PATH: E.PATH } }]
    : ['timeout', ['90', 'docker', 'run', '--rm', '--network', 'none', '--memory', '512m', '--cpus', '1', '--pids-limit', '64', '--read-only', '--user', '65534', '-v', d + ':/w:ro', '-w', '/w', 'node:22-alpine', 'node', job.check], { env: { PATH: E.PATH, HOME: os.tmpdir() } }];
  const r = spawnSync(box[0], box[1], { ...box[2], encoding: 'utf8', maxBuffer: 1 << 24 });
  return { ok: r.status === 0 && /CHECK_OK\s*$/.test(r.stdout || ''), log: ((r.stdout || '') + (r.stderr || '')).slice(-2500) };
}

// 판정 줄에 '합격' 두 글자 말고 다른 말이 섞이면 불합격으로 본다. 글은 조건표에 '어김'이 하나라도 있으면 불합격.
const passed = (review, text) => { const l = review.trim().split('\n'); return /^[^가-힣A-Za-z]*합격[^가-힣A-Za-z]*$/.test(text ? l.pop() : l[0]) && !(text && /어김/.test(review)); };

async function doJob(job, context, no, ask = askChain, runCheck = check) {
  const files = Object.entries(job.files || {}).map(([n, c]) => `\n\n[파일 ${n}]\n${c}`).join('');
  const base = `${context}\n\n너는 멈춘 Claude 대신 아래 일 하나만 이어서 한다. 기획·숫자·범위는 바꾸지 않는다. 더 나은 생각은 맨 끝 "제안:" 한 줄로만.\n\n[할 일]\n${job.task}${files}\n\n[답 형식] 설명 없이 파일마다 정확히:\n===FILE 이름===\n(파일 전체 내용)\n===END===\n낼 파일: ${job.outputs.join(', ')}`;
  const makers = new Set(), dead = new Set(), tried = []; let fb = '', last = null, chain = CHAIN[job.role] || CHAIN.code;
  for (let round = 1; round <= ROUNDS; round++) {
    // 같은 AI가 두 번 실패하면 그 AI는 빼고 다음 AI가 이어받음
    if (round === 3 && last) chain = chain.filter(a => a !== last.ai);
    const a = await ask(chain, base + fb, new Set(), no, undefined, 30000, dead);
    tried.push(...(a.tried || []));
    if (!a.text) return last ? { status: 'failed', ...last, tried } : { status: 'blocked', tried };   // 만들어 봤다가 떨어진 건 실패로 센다
    makers.add(a.ai);
    const out = parseFiles(a.text, job.outputs), miss = job.outputs.filter(n => !out[n]);
    let c = { ok: false, log: '' };
    if (miss.length) c.log = '빠진 파일: ' + miss.join(', ');
    else if (Object.entries(out).some(([n, s]) => /\.(c|m)?js$/.test(n) && BANNED.test(s))) c.log = '금지된 기능(파일·인터넷·프로세스)을 썼음';
    else if (!job.check) c = checkText(job, out);   // 글 초안은 검수만. 확정은 Claude나 민님이
    else c = runCheck(job, out);
    say(`${no}번: ${round}회째 ${a.ai} → 시험 ${c.ok ? (job.check ? '통과' : '없음(초안)') : '실패'}`);
    last = { ai: a.ai, model: a.model, files: out, log: c.log, checked: c.ok, round };
    if (!c.ok) { fb = `\n\n[직전 답이 시험에서 떨어짐. 고쳐서 파일 전체를 다시]\n${Object.entries(out).map(([n, s]) => `--- ${n}\n${s}`).join('\n').slice(0, 9000)}\n[시험 결과]\n${c.log}`; continue; }
    const rv = await ask(CHAIN.review.filter(x => !makers.has(x)), `너는 검수만 한다. 새로 만들지 않는다. 아래 결과가 할 일의 조건을 지켰는지 본다. ${job.check ? '자동 시험은 통과했다. 시험을 속이는 코드인지, 할 일과 어긋난 곳이 있는지 본다.' : '글 초안이라 자동 시험이 없다. 할 일의 조건(개수, 칸, 언어, 길이, 금지)을 하나씩 결과와 맞춰 본다. 하나라도 어겼거나, 틀린 사실을 맞다고 썼거나, 서로 비슷한 항목이 있거나, 이야기의 앞뒤가 안 맞으면 불합격.'} 취향 문제로 떨어뜨리지 않는다.\n${job.check ? '첫 줄에 "합격" 또는 "불합격"만 쓰고, 다음 줄부터 이유를 3줄 안으로.' : '먼저 조건마다 "조건 - 지킴/어김 - 근거"를 한 줄씩 쓰고, 맨 마지막 줄에 "합격" 또는 "불합격"만 쓴다.'}\n\n[할 일]\n${job.task}\n\n[결과]\n${Object.entries(out).map(([n, s]) => `--- ${n}\n${s}`).join('\n')}`, new Set(), no, undefined, 30000, dead);
    last.reviewer = rv.ai || null; last.review = rv.text || '검수할 AI가 모두 막힘';
    const pass = passed(last.review, !job.check);
    last.draft = !job.check;
    say(`${no}번: 검수 ${rv.ai || '없음'} → ${rv.text ? (pass ? '합격' : '불합격') : '못 함'}`);
    if (pass) return { status: 'done', ...last, tried };
    if (!rv.text) return { status: 'unreviewed', ...last, tried };
    fb = `\n\n[직전 답은 시험을 통과했지만 검수에서 떨어짐. 고쳐서 파일 전체를 다시]\n${Object.entries(out).map(([n, s]) => `--- ${n}\n${s}`).join('\n').slice(0, 9000)}\n[검수 의견]\n${last.review.slice(0, 1500)}`;
  }
  return { status: 'failed', ...last, tried };
}

async function main() {
  const id = L.deriveIdentity(E.LOCK_SEED), me = L.recipientOf(id);
  if (fs.readFileSync(path.join(__dirname, '../game-studio/recipient.txt'), 'utf8').trim() !== me) throw new Error('LOCK_KEY_CHANGED');
  const sf = path.join(D, 'state.json'), state = JSON.parse(fs.readFileSync(sf, 'utf8'));
  const names = d => fs.readdirSync(path.join(D, d)).filter(f => f.endsWith('.age')).map(f => f.slice(0, -4)).sort();
  const input = JSON.parse(fs.readFileSync(E.GITHUB_EVENT_PATH, 'utf8')).inputs || {};
  if (input.reply_to) {                       // Claude가 돌아와 결과를 받아 감: 새 열쇠로 다시 잠가 내보냄
    if (!L.RE_RECIPIENT.test(input.reply_to)) throw new Error('BAD_REPLY_TO');
    const out = {}; for (const n of names('out')) out[n] = JSON.parse(L.unlockFile(path.join(D, 'out', n + '.age'), id));
    const s = L.lock(JSON.stringify(out), input.reply_to); if (!L.isLocked(s)) throw new Error('NOT_LOCKED');
    return say(s.trim());
  }
  if (input.limit_until) { setLimit(state, input.limit_until); fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n'); say('한도 표시: ' + (state.limit_until || '풀림')); if (!state.limit_until) return; }
  // 표시는 어떤 실행이든 읽는다: 밀려서 취소된 실행이 있어도 다음 실행이 본다.
  const gf = path.join(D, 'signal.json');
  if (fs.existsSync(gf) && readSignal(state, fs.readFileSync(gf, 'utf8'))) { fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n'); say('한도 표시 받음: ' + (state.limit_until || '풀림')); }
  const force = String(input.force) === 'true', chain = Number(input.chain) || 0;
  const alive = !force && claudeAlive(state, E.GIT_BEAT);
  if (!ready(state, names('queue'), alive).length) return say(alive ? 'Claude가 일하는 중이고 맡은 일도 없음' : '남은 할 일 없음');
  say(force ? 'Claude가 직접 넘김' : alive ? '맡은 일 하기' : Date.parse(state.limit_until || 0) > Date.now() ? '한도 표시가 있어 이어받음' : 'Claude가 조용해서 이어받음');
  const context = fs.existsSync(path.join(D, 'context.age')) ? L.unlockFile(path.join(D, 'context.age'), id) : '';
  // 저장 단계의 rebase에서 state.json이 겹치면 두 쪽을 합친다 (그 사이 Claude가 할 일을 더 넣은 경우)
  for (const [k, v] of [['merge.hostate.driver', 'node handoff/merge-state.js %O %A %B'], ['user.name', 'handoff-bot'], ['user.email', 'actions@users.noreply.github.com']]) spawnSync('git', ['-C', path.join(__dirname, '..'), 'config', k, v]);
  const t0 = Date.now(); let n = 0;
  const seen = new Set(); let moved = 0;
  for (;;) {
    const q = ready(state, names('queue').filter(x => !seen.has(x)), alive)[0];
    if (!q || n >= (Number(input.max) || MAX_JOBS) || Date.now() - t0 > BUDGET_MS) break;
    seen.add(q);
    const s = state.jobs[q] = state.jobs[q] || { tries: 0 }; let job, r;
    try {
    job = JSON.parse(L.unlockFile(path.join(D, 'queue', q + '.age'), id));
    if (s.repeat) {                             // 되풀이하는 일: 앞에 나온 것과 겹치지 않게 보여 준다
      const old = names('out').filter(x => x.startsWith(q + '.v')).slice(-3).map(x => Object.values(JSON.parse(L.unlockFile(path.join(D, 'out', x + '.age'), id)).files || {}).join('\n')).join('\n').slice(-7000);
      if (old) job.task += `\n\n[이미 나온 것 — 겹치면 불합격. 전혀 다른 것으로]\n${old}`;
    }
    r = await doJob(job, context, ++n);
    } catch { s.tries = MAX_TRIES; s.status = 'broken'; moved++; fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n'); say('망가진 할 일 하나를 건너뜀'); continue; }   // 하나가 망가져도 뒤의 일은 한다
    if (r.status !== 'blocked') { s.tries++; moved++; }    // 모두 한도에 걸린 건 횟수로 안 침: 다음 시간에 다시
    Object.assign(s, { status: r.status, ai: r.ai || null, reviewer: r.reviewer || null, at: new Date().toISOString() });
    if (r.status === 'blocked') { s.status = s.tries ? 'failed' : 'todo'; fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n'); say(`${n}번: 모두 막힘, 다음에 다시`); continue; }   // 앞서 만든 결과를 덮지 않음
    const locked = L.lock(JSON.stringify({ title: job.title, ...r }), me); if (!L.isLocked(locked)) throw new Error('NOT_LOCKED');
    const v = 1 + Math.max(0, ...names('out').filter(n => n.startsWith(q + '.v')).map(n => +n.slice(q.length + 2) || 0));
    fs.writeFileSync(path.join(D, 'out', `${q}.v${v}.age`), locked);   // 판마다 따로 남김. 옛 판을 덮지 않음
    fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n');
    if (r.status === 'done' && s.repeat) { s.repeat--; if (s.repeat) Object.assign(s, { status: 'todo', tries: 0 }); else delete s.repeat; fs.writeFileSync(sf, JSON.stringify(state, null, 1) + '\n'); }
    say(`${n}번: 끝 (${r.status})`);
  }
  // 남았으면 다음 실행을 스스로 부른다. 모두 막혔으면 10분 쉬고 최대 3번. 그래도 막히면 예약이 다시 본다.
  const left = ready(state, names('queue'), alive).length, next = moved ? 0 : chain + 1;
  if (left && next <= 3 && E.GITHUB_ENV) { fs.appendFileSync(E.GITHUB_ENV, `CHAIN=${next}\nCHAIN_WAIT=${moved ? 0 : 600}\nCHAIN_FORCE=${force}\n`); say(`남은 일 ${left}개: 이어서 계속`); }
}
module.exports = { passed, claudeAlive, setLimit, readSignal, ready, parseFiles, doJob, check, BANNED };
if (require.main === module) main().catch(e => { say('::error::실패 ' + (/^[A-Z_]+$/.test(e.message) ? e.message : e.name)); process.exit(1); });
