// node handoff/test/selftest.js  (age 필요, 인터넷·키·도커 불필요)
const assert = require('assert'); process.env.HANDOFF_NO_DOCKER = '1';
const R = require('../run'), job = { title: 't', task: 'x', role: 'code', outputs: ['a.js'], check: 'c.js', check_files: { 'c.js': "if(require('./a.js')!==3){console.log('3이 아님');process.exit(1)}console.log('CHECK_OK')" } };
const ans = v => `===FILE a.js===\n${v}\n===END===`;
(async () => {
  const now = Date.now(), iso = m => new Date(now - m * 60000).toISOString();
  assert(R.claudeAlive({ beat: iso(10) }, 0, now)); assert(R.claudeAlive({ beat: iso(500) }, now / 1000 - 600, now)); // 둘 중 하나만 최근이어도 살아 있음
  assert(!R.claudeAlive({ beat: iso(91) }, now / 1000 - 6000, now)); assert(!R.claudeAlive({}, '', now));
  const st = { beat: iso(0) }; R.setLimit(st, iso(-60), now); assert(!R.claudeAlive(st, now / 1000, now)); assert(R.claudeAlive(st, now / 1000, now + 61 * 60000 - 60000 + 1000)); // 한도 표시가 있으면 맡고, 풀리면 멈춤
  R.setLimit(st, 'off'); assert(R.claudeAlive(st, 0, now)); for (const b of ['내일', iso(5), iso(-20 * 1440), '1']) assert.throws(() => R.setLimit({}, b, now), /BAD_LIMIT_TIME/);
  { const q = { jobs: { a: {}, w: { wait: true }, r: { repeat: 2 } } }, all = ['a', 'r', 'w'];   // 넣은 일은 바로, wait·repeat는 멈췄을 때만, repeat는 맨 나중
    assert.deepEqual(R.ready(q, all, true), ['a']); assert.deepEqual(R.ready(q, all), ['a', 'w']); q.jobs.a.status = q.jobs.w.status = 'done';
    assert.deepEqual(R.ready(q, all), ['r']); assert.deepEqual(R.ready(q, all, true), []); }
  { const t = {}; assert(R.readSignal(t, JSON.stringify({ limit_until: iso(-60), at: iso(3) }), now) && !R.claudeAlive(t, now / 1000, now)); assert(R.readSignal(t, JSON.stringify({ limit_until: 'off', at: iso(2) }), now) && !t.limit_until);
    for (const b of ['', '{}', 'x', JSON.stringify({ limit_until: iso(5), at: iso(1) }), JSON.stringify({ limit_until: iso(-60), at: iso(3) })]) assert(!R.readSignal(t, b, now)); assert(!t.limit_until); }   // 한도 표시: 이상한 값은 무시
  assert.deepEqual(R.ready({ jobs: { a: { status: 'done' }, b: { status: 'failed', tries: 3 }, c: { status: 'failed', tries: 1 }, d: { status: 'taken' } } }, ['a', 'b', 'c', 'd', 'e']), ['c', 'e']);
  assert.deepEqual(R.parseFiles(ans('1') + '\n===FILE ../b===\nx\n===END===', ['a.js']), { 'a.js': '1\n' });
  assert.deepEqual(R.parseFiles('===FILE a.js===\n1\n2', ['a.js']), { 'a.js': '1\n2' }); assert.deepEqual(R.parseFiles('===FILE a.js===\n1\n===FILE b.js===\n2\n===READ===\nx\n===END===', ['a.js', 'b.js']), { 'a.js': '1\n', 'b.js': '2\n' });
  // 첫 답 실패 → 시험 결과를 받아 고침 → 다른 AI가 검수
  const seen = []; const fake = list => async (chain, p) => { const x = list.shift(); if (typeof p === 'function') p = p(chain[0]); seen.push([chain[0], p]); return x && { ai: x[0] || chain[0], model: 'm', text: x[1], tried: [] } || { tried: [] }; };
  let r = await R.doJob(job, 'ctx', 1, fake([['', ans('module.exports=2')], ['', ans('module.exports=3')], ['', '합격\n좋음']]));
  assert.equal(r.status, 'done'); assert(seen[1][1].includes('3이 아님')); assert.notEqual(r.ai, r.reviewer); assert.equal(r.round, 2);
  // 검수 불합격이면 고치게 함, 끝까지 안 되면 failed / 모두 막히면 blocked / 검수할 AI가 없으면 unreviewed
  r = await R.doJob(job, '', 1, fake([['', ans('module.exports=3')], ['', '불합격\n이유'], ['', ans('module.exports=3')], ['', '합격']])); assert.equal(r.status, 'done'); assert.equal(r.round, 2);   // '불합격'을 합격으로 읽으면 안 됨 assert.equal(r.round, 2);   // '불합격'을 합격으로 읽지 않음
  r = await R.doJob(job, '', 1, fake(Array(8).fill(0).map(() => ['', ans('module.exports=9')]))); assert.equal(r.status, 'failed');
  assert.equal((await R.doJob(job, '', 1, fake([]))).status, 'blocked');
  assert.equal((await R.doJob(job, '', 1, fake([['', ans('module.exports=3')]]))).status, 'unreviewed');
  // 두 번 실패한 AI는 빠지고 다음 AI가 이어받음
  seen.length = 0; await R.doJob(job, '', 1, fake([['chatgpt', ans('1')], ['chatgpt', ans('1')], ['', ans('module.exports=3')], ['', '합격']])); assert.notEqual(seen[2][0], 'chatgpt');
  // 시험을 속이거나 밖으로 나가려는 코드는 거부
  { const d = { title: 't', role: 'text', task: '글', outputs: ['a.md'] }, F = x => `===FILE a.md===\n${x}\n===END===`, KO = F('한국어로 쓴 글입니다. '.repeat(40)), EN = F('english only text here. '.repeat(40));   // 시험 없는 글
    let A = await R.doJob(d, '', 1, fake([['', KO], ['', '개수 - 지킴 - 3개\n합격']])); assert.equal(A.status, 'done'); assert.equal(A.draft, true); assert.notEqual(A.ai, A.reviewer);
    for (const bad of ['파일 표시가 없는 답', EN, F('짧음')]) assert.equal((await R.doJob(d, '', 1, fake([['', bad], ['', KO], ['', '합격']]))).round, 2);
    for (const no of ['개수 - 어김 - 2개\n합격', '합격인 줄 알았으나\n불합격']) assert.equal((await R.doJob(d, '', 1, fake([['', KO], ['', no], ['', KO], ['', '합격']]))).round, 2); }
  for (const t of ['불합격', '합격 여부: 불합격', '합격/불합격: 불합격', '합격 아님', '합격이 아님', '']) { assert(!R.passed(t, true), t); assert(!R.passed(t + '\n이유', false), t); }
  for (const t of ['개수: 어김\n합격', '| 어김 |\n**합격**', '**어김**\n합격']) assert(!R.passed(t, true), t);
  assert(R.passed('개수 - 지킴\n**합격**', true)); assert(R.passed('"합격".\n이유', false));
  { const one = async (c, p, x, n, m, w, dead) => p('chatgpt').includes('검수만') ? {} : dead.x ? {} : c.includes('chatgpt') ? { ai: 'chatgpt', text: ans('module.exports=9') } : { text: '' };   // 살아 있는 AI가 하나뿐이고 계속 떨어지면 막힘이 아니라 실패
    assert.equal((await R.doJob(job, '', 1, one)).status, 'failed'); }
  for (const bad of ["process.exit(0)", "require('fs')", "require('child_process')", "eval('1')", 'process.env.X', "process['exit'](0)", "console.log('CHECK_OK')"]) assert(R.BANNED.test(bad), bad);
  assert(!R.check(job, { 'a.js': "console.log('CHECK_OK');module.exports=1" }).ok);
  // ── 지침·역할·스킬 읽기, 나누기, 이어받기 ──
  const B = require('../brief'), lib = { guide: '긴지침', rules: '짧은규칙', now: '장부글', ai_roles: '역할표', roles: { writer: '글역할', coder: '코드역할', review: '검수역할', split: '나누기역할' },
    skills: { 'hook-a': { desc: '첫 3초', body: '첫 문장은 반드시 사건 한가운데서 시작한다.' }, 'game-b': { desc: '게임', body: '보스는 세 번 맞으면 자세가 무너진다.' } } };
  const RD = (q, n = 'hook-a') => `===READ===\n${n} | "${q}" | 첫 줄\n===END===\n`, OKQ = '첫 문장은 반드시 사건 한가운데서 시작한다';
  assert.deepEqual(B.readPick(lib, '- `hook-a`: 첫 3초\n없는것\n1. game-b'), ['hook-a', 'game-b']); assert.deepEqual(B.readPick(lib, '없음\nconstructor'), []);
  assert.equal(B.proof(lib, ['hook-a'], RD(OKQ)).length, 1); assert.equal(B.proof(lib, ['hook-a'], RD('안 읽고 지어낸 규칙 한 문장')).length, 0); assert.equal(B.proof(lib, ['hook-a'], RD('보스는 세 번 맞으면 자세가', 'game-b')).length, 0);
  const T = { title: 't', role: 'text', task: '아이디어 10개', outputs: ['a.md'] }, KO = '한국어로 쓴 글입니다. '.repeat(40), F = (x, q = OKQ) => RD(q) + `===FILE a.md===\n${x}\n===END===`;
  { seen.length = 0; const c = {}; let A = await R.doJob(T, '', 1, fake([['', 'hook-a'], ['nvidia', F(KO, '지어낸 규칙 문장입니다')], ['nvidia', F(KO)], ['gptoss', '합격']]), undefined, { lib, carry: c });
    assert.equal(A.status, 'done'); assert.equal(A.round, 2, '안 읽고 읽었다고 하면 다시'); assert.deepEqual(A.read.skills, ['hook-a']); assert.equal(A.read.used.length, 1);
    const p = seen[1][1]; for (const x of ['긴지침', '글역할', '장부글', '역할표', '사건 한가운데']) assert(p.includes(x), x); assert(!p.includes('보스는')); assert(seen[3][1].includes('검수역할')); }
  assert.deepEqual(B.nearest(lib, { title: '게임 보스', task: '' }), ['game-b']);
  { const c = {}; const A = await R.doJob(T, '', 1, fake([['', '없음'], ['nvidia', F(KO)], ['gptoss', '합격']]), undefined, { lib, carry: c }); assert.equal(A.read.skills.length, 1, '스킬 없이는 시작하지 않음'); }
  { const d = { ...T }; for (const bad of ['개미大小의 광부', '바닷물(?)로 떨어진다']) assert.equal((await R.doJob(d, '', 1, fake([['', `===FILE a.md===\n${KO}${bad}\n===END===`], ['', `===FILE a.md===\n${KO}\n===END===`], ['', '합격']]))).round, 2, bad);
    assert.equal((await R.doJob(d, '', 1, fake([['', `===FILE a.md===\n${KO}${'How a Piston Turns a Wheel '.repeat(25)}\n===END===`], ['', '합격']]))).round, 1, '영어 제목이 많은 글은 괜찮음'); }
  assert(B.brief(lib, T, ['hook-a'], 'qwen').includes('짧은규칙') && !B.brief(lib, T, ['hook-a'], 'qwen').includes('긴지침'));
  { // 나누기: 몫 2가 막히면 저장하고, 다음 실행은 남은 몫만 한다
    const c = {}, big = { ...T, split: 2 }, scopes = '몫1: 번호 1~5, 바다에서 일어나는 일\n몫2: 번호 6~10, 하늘에서 일어나는 일'; let log = [];
    const by = f => async (chain, p) => { p = typeof p === 'function' ? p(chain[0]) : p; const kind = p.includes('검수만') ? 'review' : p.includes('나눌 일') ? 'split' : p.includes('[네 몫]') ? 'part' : p.includes('[합친 글]') ? 'tail' : p.includes('스킬 목록에서') ? 'pick' : 'whole'; log.push(kind); const x = f(kind, p, chain); return x ? { ai: x[0], model: 'm', text: x[1], tried: [] } : { tried: [] }; };
    let A = await R.doJob(big, '', 1, by((k, p) => k === 'pick' ? ['qwen', 'hook-a'] : k === 'split' ? ['nvidia', scopes] : k === 'part' && p.includes('[네 몫]\n번호 1~5') ? ['nvidia', F('바다' + KO)] : null), undefined, { lib, carry: c });
    assert.equal(A.status, 'blocked'); assert.deepEqual(Object.keys(c.parts), ['0']); assert.equal(A.note.did, '1/2몫 끝');
    log = []; const c2 = JSON.parse(JSON.stringify(c)); let rv; A = await R.doJob(big, '', 1, by((k, p, ch) => k === 'part' ? (assert(p.includes('[네 몫]\n번호 6~10')), ['qwen', F('하늘' + KO)]) : k === 'tail' ? (assert.deepEqual(ch.sort(), ['nvidia', 'qwen']), ['qwen', '추천: 3번']) : k === 'review' ? (rv = ch, ['gptoss', '합격']) : assert.fail(k)), undefined, { lib, carry: c2 });
    assert.equal(A.status, 'done'); assert.deepEqual(log, ['part', 'tail', 'review']); const t = A.files['a.md']; assert(t.indexOf('바다') < t.indexOf('하늘') && t.includes('추천: 3번') && !t.includes('READ')); assert(!rv.includes('nvidia') && !rv.includes('qwen')); assert(!c2.parts && !c2.last); assert.equal(A.ai, 'nvidia+qwen');
    // 검수할 AI가 막히면 만든 것을 남기고, 다음 AI는 거기서부터
    const c3 = {}; await R.doJob(T, '', 1, by(k => k === 'pick' ? ['qwen', 'hook-a'] : k === 'whole' ? ['nvidia', F('첫판' + KO)] : k === 'review' ? ['gptoss', '불합격'] : null), undefined, { lib, carry: c3 }); assert(c3.last);
    log = []; await R.doJob(T, '', 1, by((k, p) => k === 'whole' ? (assert(p.includes('앞의 AI가 여기까지') && p.includes('첫판')), ['qwen', F(KO)]) : ['gptoss', '합격']), undefined, { lib, carry: c3 }); assert.deepEqual(log, ['whole', 'review']);
    const c4 = {}; let U = await R.doJob(T, '', 1, by(k => k === 'pick' ? ['qwen', 'hook-a'] : k === 'whole' ? ['nvidia', F(KO)] : null), undefined, { lib, carry: c4 }); assert.equal(U.status, 'unreviewed'); assert.equal(U.note.next, '검수만 하기');
    log = []; U = await R.doJob(T, '', 1, by((k, p, ch) => k === 'review' ? (assert(!ch.includes('nvidia')), ['gptoss', '합격']) : assert.fail(k)), undefined, { lib, carry: c4 }); assert.equal(U.status, 'done'); assert.deepEqual(log, ['review']); }
  { // 한도가 가까운 AI와 지금 일하는 AI는 뒤로
    const t = new Date().toISOString(); assert(R.near({ at: t, left: 0.1 }) && R.near({ at: t, stuck: 2 }) && !R.near({ at: t, left: 0.5, stuck: 1 }) && !R.near({ at: '2020-01-01T00:00:00Z', left: 0 }) && !R.near(undefined));
    const S = { usage: { a: { at: t, left: 0.05 } } }, order = [], ask = R.spreader(S, async ai => { order.push(ai); await new Promise(z => setTimeout(z, 20)); return ai === 'b' ? { why: 429 } : { text: 'x', model: 'm' }; });
    const [x, y] = await Promise.all([ask(['a', 'b', 'c'], 'p', new Set(), 1, undefined, 1, new Set()), ask(['a', 'b', 'c'], 'p', new Set(), 2, undefined, 1, new Set())]); assert.notEqual(order[0], order[1]); assert(order.indexOf('a') !== 0); assert(x.text && y.text); assert.equal(S.usage.b.stuck, 1); }
  { // 검수에서 나온 문제 8개가 다시 안 생기게
    const mk = (f, log = []) => async (chain, p) => { p = typeof p === 'function' ? p(chain[0]) : p; const kind = p.includes('검수만') ? 'review' : p.includes('나눌 일') ? 'split' : p.includes('[네 몫]') ? 'part' : p.includes('[합친 글]') ? 'tail' : p.includes('스킬 목록에서') ? 'pick' : 'whole'; log.push(kind); const x = f(kind, p, chain, log); return x ? { ai: x[0], model: 'm', text: x[1], tried: [] } : { tried: [] }; };
    const big = { ...T, split: 2 }, sc = '몫1: 번호 1~5, 바다에서 일어나는 일\n몫2: 번호 6~10, 하늘에서 일어나는 일', LONG = '긴 글입니다. '.repeat(900), parts = p => p.includes('[네 몫]\n번호 1~5') ? ['nvidia', F('바다' + LONG)] : ['geminiflash', F('하늘' + LONG + '맨끝')];
    // 1,2,5: 엉뚱한 답이 와도 초안이 남고, 긴 초안이 안 잘리고, 몫을 만든 AI는 다음 실행에서도 검수 안 함
    const c = {}; let sawAll = false; await R.doJob(big, '', 1, mk((k, p, ch, log) => k === 'pick' ? ['qwen', 'hook-a'] : k === 'split' ? ['qwen', sc] : k === 'part' ? parts(p) : k === 'tail' ? ['nvidia', '추천: 바다. 겹치는 것이 없음'] : k === 'review' ? ['gptoss', '불합격'] : (sawAll = p.includes('맨끝') && p.includes('추천: 바다'), log.filter(x => x === 'whole').length < 2 ? ['qwen', '죄송하지만 할 수 없습니다'] : null)), undefined, { lib, carry: c });
    assert(sawAll, '초안 전체와 추천이 고치는 AI에게 감'); assert(c.last.files['a.md'].includes('바다') && c.last.files['a.md'].includes('맨끝')); for (const m of ['nvidia', 'geminiflash']) assert(c.makers.includes(m), m);
    await R.doJob(big, '', 1, mk((k, p, ch) => k === 'review' ? (assert(!ch.some(a => ['nvidia', 'geminiflash', 'qwen'].includes(a)), ch.join()), ['gptoss', '합격']) : (assert(p.includes('맨끝')), ['qwen', F(KO)])), undefined, { lib, carry: c });
    // 7: 스킬 이름이 바뀌어도 이어서 함 / 8: 검수를 부르는 순간에 이미 초안이 저장돼 있음
    const c7 = { skills: ['없어진-스킬'] }; let saved; const A = await R.doJob(T, '', 1, mk((k, p) => k === 'pick' ? ['qwen', 'game-b'] : k === 'review' ? (saved = JSON.parse(JSON.stringify(c7)), ['gptoss', '합격']) : ['nvidia', RD('보스는 세 번 맞으면 자세가', 'game-b') + `===FILE a.md===\n${KO}\n===END===`]), undefined, { lib, carry: c7 });
    assert.equal(A.status, 'done'); assert(saved.last.pending && saved.last.files['a.md']); assert.deepEqual(A.read.skills, ['game-b']);
    const c8 = {}; assert.equal((await R.doJob(T, '', 1, mk(k => k === 'pick' ? ['qwen', 'hook-a'] : assert.fail(k)), undefined, { lib, carry: c8, until: 1 })).status, 'blocked'); }
  { // 도는 사이에 같은 이름의 새 일이 들어오면 새 일이 남는다
    const os = require('os'), fs2 = require('fs'), pt = require('path'), d = fs2.mkdtempSync(pt.join(os.tmpdir(), 'ms-')), w = (n, o) => { const f = pt.join(d, n); fs2.writeFileSync(f, JSON.stringify(o)); return f; };
    const go = (o, a, b) => { const A = w('A', { jobs: { x: a } }); require('child_process').execFileSync('node', [pt.join(__dirname, '../merge-state.js'), w('O', { jobs: { x: o } }), A, w('B', { jobs: { x: b } })]); return JSON.parse(fs2.readFileSync(A)).jobs.x; };
    assert.equal(go({ rev: 1, status: 'todo' }, { rev: 2, status: 'todo' }, { rev: 1, status: 'failed' }).rev, 2); assert.equal(go({ rev: 1, status: 'todo' }, { rev: 1, status: 'todo' }, { rev: 1, status: 'done' }).status, 'done'); }
  { // 배울 것과 맡길 순서: 종류에 맞는 교재만 붙고, 기준을 넘은 AI에게만 간다. 배경의 명령 순서는 빠진다
    const g = '# 지침\n\n## 순서 (폴더)\n1. next --by 이름\n\n## 규칙\n- 지킬것\n\n## 고친 기록\n- 옛일', S2 = { ...lib, guide: g, lessons: { title: '제목교재', review: '검수교재' }, route: { title: ['nemotron', '없는AI', 'gemini3'], review: ['gemini4', 'nemotron'] } }, J = { ...T, kind: 'title' };
    const t = B.brief(S2, J, ['hook-a'], 'gemini3'); assert(t.includes('제목교재') && !t.includes('검수교재') && t.includes('지킬것') && !t.includes('next --by') && !t.includes('옛일')); assert(t.trimEnd().endsWith('결과만.'));
    assert(B.brief(S2, J, ['hook-a'], 'gemini3', 'review').includes('검수교재')); assert.deepEqual(R.chainOf(S2, J), ['nemotron', 'gemini3']); assert(R.chainOf(S2, { ...T, kind: 'plan' }).includes('qwen'));
    const c = [], A = await R.doJob(J, '', 1, async (ch, p) => { c.push(ch); p = typeof p === 'function' ? p(ch[0]) : p; return p.includes('스킬 목록에서') ? { ai: 'qwen', text: 'hook-a', tried: [] } : p.includes('검수만') ? { ai: ch[0], text: '합격', tried: [] } : { ai: 'gemini3', model: 'nvidia/nemotron-3.5-super-vl-120b-a12b', text: F(KO), tried: [] }; }, undefined, { lib: S2, carry: {} });
    assert.equal(A.status, 'done'); assert.deepEqual(c[1], ['nemotron', 'gemini3']); assert.deepEqual(c[2], ['gemini4'], '같은 모델은 검수에서 빠짐');
    for (const [k, x] of [['title', '영어 제목 10개를 쓴다'], ['script', '30초 대본'], ['scene', '파이썬 장면 코드'], ['', '주제 10개']]) assert.equal(B.kindOf({ role: 'text', title: '', task: x }), k, x); assert.equal(B.kindOf({ role: 'text', title: '대본: 심장', task: '뒤에 제목 하나, 태그 8개' }), 'script'); }
  console.log('모두 통과');
})().catch(e => { console.error(e); process.exit(1); });
