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
  // 첫 답 실패 → 시험 결과를 받아 고침 → 다른 AI가 검수
  const seen = []; const fake = list => async (chain, p) => { const x = list.shift(); seen.push([chain[0], p]); return x && { ai: x[0] || chain[0], model: 'm', text: x[1], tried: [] } || { tried: [] }; };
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
  { const one = async (c, p, x, n, m, w, dead) => p.includes('검수만') ? {} : dead.x ? {} : c.includes('chatgpt') ? { ai: 'chatgpt', text: ans('module.exports=9') } : { text: '' };   // 살아 있는 AI가 하나뿐이고 계속 떨어지면 막힘이 아니라 실패
    assert.equal((await R.doJob(job, '', 1, one)).status, 'failed'); }
  for (const bad of ["process.exit(0)", "require('fs')", "require('child_process')", "eval('1')", 'process.env.X', "process['exit'](0)", "console.log('CHECK_OK')"]) assert(R.BANNED.test(bad), bad);
  assert(!R.check(job, { 'a.js': "console.log('CHECK_OK');module.exports=1" }).ok);
  console.log('모두 통과');
})().catch(e => { console.error(e); process.exit(1); });
