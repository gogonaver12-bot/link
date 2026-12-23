// 잿빛 맹세 — HUD(DOM): 체력(잔상), 회피 칸, 스킬·시전 쿨다운, 연격·스타일, 맹세 줄, 방 번호, 보스 바, 피해 숫자, 안내, 배너
import { RUN } from './data.js';
import { BOON_BY_ID, RARITY } from './boons.js';
import { dodgeMax } from './player.js';
import { PLAYER } from './data.js';
import { ENEMY_RIG_INFO } from './clipdata.js';

const $ = s => document.querySelector(s);
export function svgIcon(path, cls = '') { return `<svg class="ico ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`; }
export const ICON = {
  skill: 'M12 12 m-2 0 a2 2 0 1 1 4 0 a5 5 0 1 1 -10 0 a8 8 0 1 1 16 0',
  cast: 'M4 20 L13 11 M13 11 L11 5 L19 3 L17 11 Z',
  heavy: 'M12 2 V16 M8 6 L12 2 L16 6 M7 20 H17',
  parry: 'M12 3 L19 6 V12 C19 16 16 19 12 21 C8 19 5 16 5 12 V6 Z',
};

export function createHUD(isTouch) {
  const H = {};
  const hud = $('#hud'), dmgLayer = $('#dmg');
  const hpFill = $('#hp .fill'), hpGhost = $('#hp .ghost'), hpText = $('#hptext'), pips = $('#pips');
  const abSkill = $('#ab-skill'), abCast = $('#ab-cast');
  abSkill.innerHTML = svgIcon(ICON.skill) + '<i class="cd"></i><b>' + (isTouch ? '' : 'Q') + '</b>';
  abCast.innerHTML = svgIcon(ICON.cast) + '<i class="cd"></i><b>' + (isTouch ? '' : 'E') + '</b>';
  const roomName = $('#roomname'), roomCount = $('#roomcount'), wave = $('#wave');
  const boonRow = $('#boons'), combo = $('#combo'), comboN = $('#combo .n'), comboW = $('#combo .w');
  const boss = $('#boss'), bossFill = $('#boss .fill'), bossGhost = $('#boss .ghost'), bossName = $('#boss .name');
  const hint = $('#hint'), banner = $('#banner'), bannerBig = $('#banner .big'), bannerSmall = $('#banner .small');
  let ghost = 1, ghostHold = 0, bossGhostV = 1, lastHp = 0, comboShow = 0, comboVal = 0, bannerT = 0, hintT = 0, hintQueue = [];
  // 피해 숫자 풀
  const nums = [];
  for (let i = 0; i < 48; i++) { const d = document.createElement('div'); d.className = 'num'; dmgLayer.appendChild(d); nums.push({ d, t: 9, x: 0, y: 0, z: 0, vx: 0, life: 0.9 }); }
  let numHead = 0;
  // 적 체력 막대 풀
  const bars = [];
  for (let i = 0; i < 14; i++) { const d = document.createElement('div'); d.className = 'ebar'; d.innerHTML = '<i></i>'; dmgLayer.appendChild(d); bars.push({ d, fill: d.firstChild, id: -1 }); }
  const sp = { x: 0, y: 0, vis: true };
  H.number = (x, y, z, text, cls, life = 0.9) => {
    const n = nums[numHead]; numHead = (numHead + 1) % nums.length;
    n.d.textContent = text; n.d.className = 'num ' + cls; n.t = 0; n.x = x; n.y = y; n.z = z; n.vx = (Math.random() - 0.5) * 40; n.life = life;
  };
  H.banner = (big, small = '', dur = 2.4, cls = '') => { bannerBig.textContent = big; bannerSmall.textContent = small; banner.className = 'show ' + cls; bannerT = dur; };
  H.hint = (text, dur = 5) => { hintQueue.push([text, dur]); };
  H.clearHints = () => { hintQueue = []; hintT = 0; hint.classList.remove('show'); };
  function renderBoons(owned) {
    const counts = new Map();
    for (const o of owned) { const c = counts.get(o.id) || { n: 0, rar: 'common' }; c.n++; if (RARITY.findIndex(r => r.id === o.rarity) > RARITY.findIndex(r => r.id === c.rar)) c.rar = o.rarity; counts.set(o.id, c); }
    boonRow.innerHTML = [...counts].map(([id, c]) => { const b = BOON_BY_ID[id]; const col = RARITY.find(r => r.id === c.rar).color; return `<div class="boon" style="--c:${col}" title="${b.name}">${svgIcon(b.icon)}${c.n > 1 ? `<span>${c.n}</span>` : ''}</div>`; }).join('');
  }
  H.reset = () => { boonRow.innerHTML = ''; boss.classList.remove('show'); combo.classList.remove('show'); ghost = 1; H.clearHints(); banner.className = ''; };
  H.onEvent = (ev, W) => {
    switch (ev.type) {
      case 'hit': {
        const cls = ev.blocked ? 'blk' : ev.weak ? 'weak' : ev.crit ? 'crit' : ev.kind === 'riposte' ? 'crit' : '';
        H.number(ev.x, ev.y + 0.4, ev.z, ev.blocked ? `막음 ${ev.dmg}` : ev.weak ? `약점 ${ev.dmg}` : String(ev.dmg), cls, ev.crit || ev.weak ? 1.1 : 0.85);
        break;
      }
      case 'playerHurt': H.number(ev.x, 2.2, ev.z, '-' + ev.dmg, 'hurt', 1.0); break;
      case 'heal': H.number(ev.x, 2.3, ev.z, '+' + ev.amount, 'heal', 1.0); break;
      case 'parry': H.number(ev.x, 2.5, ev.z, '완벽한 막기', 'parry', 1.1); break;
      case 'dodged': break;
      case 'ward': H.number(ev.x, 2.4, ev.z, '결계', 'heal', 0.9); break;
      case 'stagger': if (ev.boss) H.number(ev.x, 5, ev.z, '핵 노출!', 'weak', 1.6); else H.number(ev.x, 2.4, ev.z, '경직', 'stag', 0.8); break;
      case 'style': comboW.textContent = ev.word; combo.classList.remove('pop'); void combo.offsetWidth; combo.classList.add('pop'); break;
      case 'roomLoaded': {
        const def = RUN[ev.index];
        roomName.textContent = ev.name; roomCount.textContent = `${ev.index + 1} / ${RUN.length}`; wave.textContent = '';
        if (!ev.boss) H.banner(ev.name, ev.fountain ? '달빛이 상처를 씻어낸다' : `${ev.index + 1}번째 방`, 2.2);
        if (ev.fountain) H.hint('빛기둥으로 걸어가 샘의 힘을 받으세요', 5);
        if (ev.tutorial) {
          H.hint(isTouch ? '왼쪽 엄지로 이동 · 공격 버튼으로 3연격' : 'WASD 이동 · 마우스 조준 · 왼쪽 클릭 3연격 (3타는 내려찍기)', 6);
          H.hint(isTouch ? '바닥의 붉은 예고가 차오르면 — 회피!' : '바닥의 붉은 예고가 차오르면 — Space 회피! (무적 순간 있음)', 6);
        }
        if (ev.index === 1 && !isTouch) H.hint('공격이 닿기 직전 F(또는 Shift) — 완벽한 막기로 반격', 6);
        if (ev.index === 1 && isTouch) H.hint('공격이 닿기 직전 막기 버튼 — 완벽한 막기로 반격', 6);
        if (ev.index === 2) H.hint(isTouch ? '회오리 · 룬탄 · 강공(길게)으로 무리를 정리하세요' : 'Q 룬 회오리 · E 룬탄 · 오른쪽 클릭 길게 눌러 충전 강공', 6);
        boss.classList.remove('show');
        break;
      }
      case 'waveStart': wave.textContent = ev.total > 1 ? `물결 ${ev.n} / ${ev.total}` : ''; if (ev.n > 1) H.banner(`물결 ${ev.n}`, '', 1.2, 'mini'); break;
      case 'roomClear': H.banner('정화 완료', '', 1.6, 'gold'); wave.textContent = ''; break;
      case 'reward': H.hint('빛나는 맹세의 불씨를 주우세요', 4); break;
      case 'doorsOpen': H.hint('빛기둥이 선 문으로 나아가세요', 3.5); break;
      case 'boonTaken': renderBoons(W.owned); break;
      case 'spawn': if (ev.elite) H.banner('정예 출현', '금빛 기운을 두른 적 — 더 단단하고 사납다', 1.8, 'gold mini'); if (ev.boss) { bossName.textContent = '잿돌 수호자'; boss.classList.add('show'); bossGhostV = 1; H.banner('잿돌 수호자', '용광로를 지키는 마지막 맹세', 3.2, 'boss'); } break;
      case 'bossPhase2': H.banner('분노', '수호자의 핵이 끓어오른다', 2, 'boss mini'); break;
      case 'bossDead': H.banner('잿돌 수호자 쓰러짐', '', 3, 'gold'); boss.classList.remove('show'); break;
      case 'fountain': H.banner('달빛 샘', `체력 ${ev.amount} 회복`, 2, 'gold mini'); break;
    }
  };
  H.update = (W, dt, view) => {
    const P = W.player;
    // 체력
    const f = Math.max(0, P.hp / P.maxHp);
    if (P.hp < lastHp) ghostHold = 0.45;
    ghostHold -= dt;
    if (f < ghost && ghostHold <= 0) ghost = Math.max(f, ghost - dt * 0.7); if (f > ghost) ghost = f;
    lastHp = P.hp;
    hpFill.style.transform = `scaleX(${f})`; hpGhost.style.transform = `scaleX(${ghost})`;
    hpText.textContent = `${Math.ceil(P.hp)} / ${P.maxHp}`;
    $('#hp').classList.toggle('low', f < 0.3);
    // 회피 칸
    const dm = dodgeMax(W.mods);
    if (pips.childElementCount !== dm) pips.innerHTML = '<i></i>'.repeat(dm);
    const need = PLAYER.dodgeRecharge * W.mods.dodgeRecharge;
    [...pips.children].forEach((el, i) => { el.className = i < P.dodgeN ? 'on' : i === P.dodgeN ? 'chg' : ''; if (i === P.dodgeN) el.style.setProperty('--k', (P.dodgeT / need).toFixed(2)); });
    // 쿨다운
    const cd = (el, v, max) => { el.querySelector('.cd').style.setProperty('--k', (v / max).toFixed(3)); el.classList.toggle('ready', v <= 0); };
    cd(abSkill, P.skillCd, PLAYER.skillCd); cd(abCast, P.castCd, PLAYER.castCd);
    // 연격
    if (W.combo >= 3) { comboVal = W.combo; comboShow = 1.2; }
    comboShow -= dt;
    combo.classList.toggle('show', comboShow > 0);
    comboN.textContent = comboVal;
    if (W.combo < 5 && W.combo >= 3) comboW.textContent = '';
    // 보스
    if (W.boss && boss.classList.contains('show')) {
      const b = Math.max(0, W.boss.hp / W.boss.maxHp);
      if (b < bossGhostV) bossGhostV = Math.max(b, bossGhostV - dt * 0.35);
      bossFill.style.transform = `scaleX(${b})`; bossGhost.style.transform = `scaleX(${bossGhostV})`;
      boss.classList.toggle('p2', W.boss.phase === 2);
      boss.classList.toggle('stag', W.boss.state === 'stagger');
    }
    // 배너·안내
    if (bannerT > 0) { bannerT -= dt; if (bannerT <= 0) banner.className = ''; }
    if (hintT > 0) { hintT -= dt; if (hintT <= 0) hint.classList.remove('show'); }
    else if (hintQueue.length) { const [t, d] = hintQueue.shift(); hint.textContent = t; hint.classList.add('show'); hintT = d; }
    // 적 체력 막대
    let bi = 0;
    for (const e of W.enemies) {
      if (bi >= bars.length) break;
      if (!e.alive || e.boss || e.state === 'spawn' || (e.hp >= e.maxHp && !e.elite)) continue;
      const b = bars[bi++]; const h = ENEMY_RIG_INFO[e.type] ? ENEMY_RIG_INFO[e.type].height : 2;
      view.worldToScreen(e.x, h + 0.35, e.z, sp);
      b.d.style.display = sp.vis ? 'block' : 'none';
      b.d.style.transform = `translate(${sp.x.toFixed(0)}px, ${sp.y.toFixed(0)}px) translate(-50%,-50%)`;
      b.fill.style.transform = `scaleX(${Math.max(0, e.hp / e.maxHp).toFixed(3)})`;
      const cls = 'ebar' + (e.elite ? ' elite' : '') + (e.armorT > 0 ? ' armor' : '') + (e.slowT > 0 ? ' slow' : '');
      if (b.d.className !== cls) b.d.className = cls;
    }
    for (; bi < bars.length; bi++) if (bars[bi].d.style.display !== 'none') bars[bi].d.style.display = 'none';
    // 피해 숫자
    for (const n of nums) {
      if (n.t >= n.life) { if (n.d.style.opacity !== '0') n.d.style.opacity = '0'; continue; }
      n.t += dt; const k = n.t / n.life;
      view.worldToScreen(n.x, n.y, n.z, sp);
      const rise = 30 * (1 - Math.pow(1 - Math.min(1, k * 1.6), 3));
      const pop = k < 0.12 ? 1.35 - k * 2.5 : 1;
      n.d.style.opacity = sp.vis ? String(Math.min(1, (1 - k) * 2.2)) : '0';
      n.d.style.transform = `translate(${(sp.x + n.vx * k).toFixed(1)}px, ${(sp.y - rise).toFixed(1)}px) translate(-50%,-50%) scale(${pop.toFixed(2)})`;
    }
  };
  H.show = on => hud.classList.toggle('on', on);
  // 맹세 선택 카드
  H.showBoons = (choices, onPick) => {
    const el = $('#boon'), cards = $('#boon .cards');
    cards.innerHTML = choices.map((c, i) => `<button class="card r-${c.rarity}" data-i="${i}" style="--c:${c.color}">
      <div class="rar">${c.rarityName}</div><div class="icon">${svgIcon(c.icon)}</div><div class="nm">${c.name}</div><div class="ds">${c.desc}</div>
      <div class="st">${c.stack ? `이미 ${c.stack}개 — 겹쳐짐` : '새 맹세'}</div><div class="key">${isTouch ? '' : i + 1}</div></button>`).join('');
    el.classList.add('show');
    let sel = 0; const setSel = i => { sel = (i + choices.length) % choices.length; [...cards.children].forEach((c, k) => c.classList.toggle('sel', k === sel)); };
    setSel(0);
    const pick = i => { el.classList.remove('show'); H._boonNav = null; try { document.activeElement && document.activeElement.blur && document.activeElement.blur(); } catch (e) { } onPick(i); };
    [...cards.children].forEach(c => { c.onclick = () => pick(+c.dataset.i); c.onmouseenter = () => setSel(+c.dataset.i); });
    H._boonNav = (inp) => { if (inp.left) setSel(sel - 1); if (inp.right) setSel(sel + 1); if (inp.pick >= 0) pick(inp.pick); else if (inp.confirm) pick(sel); };
  };
  return H;
}
