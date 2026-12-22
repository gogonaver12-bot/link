// 봇 시험 플레이: greedy(가장 좋은 수), human(사람 수준: 가끔 놓침), random
const B = require('./engine.js');
function bestMove(g, policy, R) {
  const gs = g.groups().filter(x => x.cells.length >= 3);
  const cands = gs.map(x => ({ t: x.t, path: g.longestPath(x.cells, policy === 'human' ? 300 : 3000) })).filter(c => c.path.length >= 3);
  if (!cands.length) return null;
  const score = c => {
    const len = c.path.length; const hpPct = g.hp / g.maxHp;
    if (c.t === 'heart') return hpPct < 0.45 ? 50 + len * 6 : len * (1 - hpPct) * 10;
    if (c.t === 'shield') return hpPct < 0.6 ? 12 + len * 3 : len * 2;
    const heroes = g.party.filter(h => h.color === c.t).length;
    const danger = g.foes.some(f => f.hp > 0 && f.cd <= 1 && /heavy|breath/.test(g.intentOf(f)));
    if (c.t === 'shield' && danger) return 30 + len * 4;
    if (c.t === 'heart' || c.t === 'shield') return len >= 4 ? 25 + len * 3 : 0; // 4칸 이상은 빠른 행동
    const tgt = g.foes.filter(f => f.hp > 0).sort((a, b) => a.cd - b.cd)[0]; const B2 = require('./engine.js').BEATS;
    const wk = tgt && B2[c.t] === tgt.el ? 1.5 : tgt && B2[tgt.el] === c.t ? 0.75 : 1;
    if (!heroes) return (len >= 5 ? 14 : len >= 4 ? 9 : 5) * (c.t === 'sword' ? 1 : 0.6) * wk;
    return heroes * (len >= 5 ? 40 + len * 6 : len >= 4 ? 22 : 9) * wk;
  };
  if (policy !== 'greedy') { /* 사람·무작위는 상성·의도를 덜 봄 */ }
  if (policy === 'random') { const c = cands[Math.floor(R() * cands.length)]; return { path: c.path.slice(0, 3 + Math.floor(R() * (c.path.length - 2))) }; }
  let pool = cands;
  if (policy === 'human') { // 사람: 판의 60%만 훑어봄, 가끔 경로를 덜 이음
    pool = cands.filter(() => R() < 0.6); if (!pool.length) pool = cands;
  }
  pool.sort((a, b) => score(b) - score(a));
  let path = pool[0].path; if (policy === 'human' && R() < 0.25 && path.length > 3) path = path.slice(0, path.length - 1);
  // 대상: 카운트 가장 작은 적, 같으면 체력 낮은 적
  const foes = g.foes.map((f, i) => [f, i]).filter(x => x[0].hp > 0).sort((a, b) => a[0].cd - b[0].cd || a[0].hp - b[0].hp);
  return { path, target: foes.length ? foes[0][1] : 0 };
}
function run(policy, seed, party) {
  const g = B.createGame({ seed, party }); const R = B.rng(seed * 7 + 1); let guard = 0;
  while (!g.over && guard++ < 2000) {
    if (g.betweenStages) { const o = g.offer; const pref = ['heroDmg', 'awake', 'maxhp', 'heroAwake', 'long', 'crit', 'heart', 'glow', 'startShield']; o.sort((a, b) => pref.indexOf(a.id) - pref.indexOf(b.id)); g.choose(policy === 'random' ? o[Math.floor(R() * o.length)] : o[0]); continue; }
    const m = bestMove(g, policy, R); if (!m) break; g.play(m.path, m.target); g.events.length = 0;
  }
  return { win: g.over === 1, stage: g.stage + (g.over === 1 ? 1 : 0), turns: g.stats.turns, chains: g.stats.chains };
}
module.exports = { run, bestMove };
if (require.main === module) {
  const N = +process.argv[2] || 200; const parties = [['adel', 'luka', 'fin'], ['elis', 'zero', 'kai'], ['bron', 'seryl', 'morgan'], ['mora', 'luka', 'kai'], ['adel', 'elis', 'luka'], ['fin', 'mora', 'zero']];
  for (const pol of ['greedy', 'human', 'random']) {
    let w = 0, st = 0, t = 0; const ch = new Array(37).fill(0); const reach = new Array(10).fill(0);
    for (let i = 0; i < N; i++) { const p = parties[i % parties.length]; const r = run(pol, 1000 + i, p); w += r.win; st += r.stage; t += r.turns; r.chains.forEach((v, k) => ch[k] += v); reach[r.stage]++; }
    const tot = ch.reduce((a, b) => a + b, 0); const pct = k => (100 * ch[k] / tot).toFixed(0);
    const p5 = (100 * ch.slice(5).reduce((a, b) => a + b, 0) / tot).toFixed(0);
    console.log(`${pol.padEnd(6)} 클리어 ${(100 * w / N).toFixed(0)}%  평균 도달 ${(st / N).toFixed(1)}/9  판당 턴 ${(t / N).toFixed(0)}  이은 칸: 3칸 ${pct(3)}% 4칸 ${pct(4)}% 5칸+ ${p5}%  멈춘 곳 ${reach.join(',')}`);
  }
  // 파티별 (greedy)
  for (const p of parties) { let w = 0; for (let i = 0; i < 60; i++) w += run('human', 5000 + i, p).win; console.log('human', p.join('+'), (100 * w / 60).toFixed(0) + '%'); }
}
