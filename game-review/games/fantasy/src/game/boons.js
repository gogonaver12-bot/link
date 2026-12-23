// 맹세(부운) — 방을 깰 때마다 3개 중 1개. 모두 실제 효과 + 겹치기 가능.
export const RARITY = [
  { id: 'common', name: '일반', mul: 1, w: 64, color: '#c9c3b6' },
  { id: 'rare', name: '희귀', mul: 1.5, w: 28, color: '#5fe0f0' },
  { id: 'epic', name: '전설', mul: 2, w: 8, color: '#e8b54a' },
];
const r1 = v => Math.round(v);
// icon: 24x24 SVG path (stroke) — 이모지 금지
export const BOONS = [
  { id: 'rune_blade', name: '룬 칼날', icon: 'M5 19 L17 7 M14 5 L19 10 M7 15 L9 17 M17 7 L19 5', desc: m => `모든 공격 피해 +${r1(20 * m)}%. 칼날이 더 밝게 타오른다.`, apply: (S, m) => { S.atkMul += 0.2 * m; S.bladeGlow += 0.6; } },
  { id: 'gale', name: '질풍', icon: 'M3 9 H15 A3 3 0 1 0 12 6 M3 14 H19 A3 3 0 1 1 16 17 M3 19 H10', desc: m => `회피 횟수 +1${m > 1 ? `, 회피 충전 ${r1(15 * (m - 1) / 0.5)}% 빨라짐` : ''}.`, apply: (S, m) => { S.dodgeCharges += 1; S.dodgeRecharge *= 1 - 0.15 * (m - 1) / 0.5; } },
  { id: 'vamp', name: '흡혈 맹세', icon: 'M12 3 C8 9 6 12 6 15 A6 6 0 0 0 18 15 C18 12 16 9 12 3 Z', desc: m => `적을 쓰러뜨릴 때마다 체력 ${r1(4 * m)} 회복.`, apply: (S, m) => { S.healOnKill += 4 * m; } },
  { id: 'echo', name: '메아리 베기', icon: 'M12 12 m-3 0 a3 3 0 1 0 6 0 a3 3 0 1 0 -6 0 M12 12 m-7 0 a7 7 0 1 0 14 0 M12 12 m-10 0 a10 10 0 0 1 20 0', desc: m => `연격 3타가 충격파를 일으켜 주변에 ${r1(22 * m)} 피해.`, apply: (S, m) => { S.echo += 22 * m; } },
  { id: 'frost', name: '서리 룬', icon: 'M12 2 V22 M3 7 L21 17 M3 17 L21 7 M9 4 L12 7 L15 4 M9 20 L12 17 L15 20', desc: m => `적중한 적이 2초간 ${r1(Math.min(60, 30 * m))}% 느려진다.`, apply: (S, m) => { S.frost = Math.min(0.6, S.frost + 0.3 * m); } },
  { id: 'ember', name: '불씨 폭발', icon: 'M12 3 C14 8 18 9 18 14 A6 6 0 0 1 6 14 C6 11 8 10 9 7 C10 10 11 10 12 3 Z', desc: m => `쓰러진 적이 폭발해 주변에 ${r1(20 * m)} 피해.`, apply: (S, m) => { S.ember += 20 * m; } },
  { id: 'iron', name: '강철 의지', icon: 'M12 3 L20 6 V12 C20 17 16 20 12 21 C8 20 4 17 4 12 V6 Z', desc: m => `최대 체력 +${r1(30 * m)}, 즉시 그만큼 회복.`, apply: (S, m, P) => { const v = r1(30 * m); S.maxHpAdd += v; if (P) { P.maxHp += v; P.hp += v; } } },
  { id: 'riposte', name: '반격의 맹세', icon: 'M4 20 L14 10 M10 6 L18 14 M14 4 L20 10 L16 14', desc: m => `완벽한 막기의 반격 피해 ${r1(100 + 200 * m)}%.`, apply: (S, m) => { S.riposteMul += 2 * m; } },
  { id: 'starfall', name: '별똥 시전', icon: 'M12 2 L14 9 L21 9 L15 13 L17 21 L12 16 L7 21 L9 13 L3 9 L10 9 Z', desc: m => `룬탄이 ${m >= 2 ? 5 : 3}갈래로 퍼져 날아간다.`, apply: (S, m) => { S.castBolts += m >= 2 ? 4 : 2; } },
  { id: 'cyclone', name: '회오리 증폭', icon: 'M12 12 m-2 0 a2 2 0 1 1 4 0 a5 5 0 1 1 -10 0 a8 8 0 1 1 16 0', desc: m => `회오리 범위 +${r1(40 * m)}%, 적을 안으로 끌어당긴다.`, apply: (S, m) => { S.cyclone += 0.4 * m; } },
  { id: 'crit', name: '처형자의 눈', icon: 'M2 12 C6 6 18 6 22 12 C18 18 6 18 2 12 Z M12 9 V15 M9 12 H15', desc: m => `치명타 확률 +${r1(12 * m)}%.`, apply: (S, m) => { S.crit += 0.12 * m; } },
  { id: 'ward', name: '수호 결계', icon: 'M12 2 L21 7 V17 L12 22 L3 17 V7 Z M12 7 V17 M7 12 H17', desc: m => `방마다 첫 ${m >= 2 ? '두' : '한'} 번의 피해를 막는다.`, apply: (S, m) => { S.ward += m >= 2 ? 2 : 1; } },
];
export const BOON_BY_ID = Object.fromEntries(BOONS.map(b => [b.id, b]));
export function baseStats() {
  return { atkMul: 1, bladeGlow: 0, dodgeCharges: 0, dodgeRecharge: 1, healOnKill: 0, echo: 0, frost: 0, ember: 0, maxHpAdd: 0, riposteMul: 1, castBolts: 0, cyclone: 0, crit: 0, ward: 0 };
}
// 이미 가진 맹세 목록 → 합산 능력치
export function statsFrom(owned) { const S = baseStats(); for (const o of owned) BOON_BY_ID[o.id].apply(S, RARITY.find(r => r.id === o.rarity).mul, null); return S; }
export function rollChoices(R, owned, n = 3) {
  const pool = BOONS.filter(b => !(b.id === 'gale' && owned.filter(o => o.id === 'gale').length >= 2) && !(b.id === 'starfall' && owned.some(o => o.id === 'starfall')));
  const out = [];
  while (out.length < n && pool.length) {
    const i = R.int(pool.length); const b = pool.splice(i, 1)[0];
    let x = R.next() * 100, rar = RARITY[0]; for (const r of RARITY) { if (x < r.w) { rar = r; break; } x -= r.w; }
    out.push({ id: b.id, rarity: rar.id, name: b.name, desc: b.desc(rar.mul), icon: b.icon, color: rar.color, rarityName: rar.name, stack: owned.filter(o => o.id === b.id).length });
  }
  return out;
}
