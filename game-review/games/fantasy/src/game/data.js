// 잿빛 맹세 — 숫자표 (밸런스는 test/game_sim.mjs 봇 결과로 맞춤)
export const PLAYER = {
  hp: 100, r: 0.45, speed: 6.0, accel: 16, turn: 20,
  dodgeCharges: 2, dodgeRecharge: 1.0, skillCd: 5.0, castCd: 2.2, parryWhiffCd: 0.45,
  buffer: 0.15, comboGrace: 0.45, hurtInvuln: 0.7, critChance: 0.1, critMul: 1.6,
};
// 플레이어 공격 판정 (애니메이터 hit 구간 동안 검사)
export const ATTACKS = {
  attack1: { shape: 'arc', range: 2.55, angle: 150, dmg: 12, poise: 9, knock: 1.4, stop: 0.055, kind: 'light' },
  attack2: { shape: 'arc', range: 2.55, angle: 150, dmg: 14, poise: 10, knock: 1.6, stop: 0.06, kind: 'light' },
  attack3: { shape: 'circle', offset: 1.0, r: 2.1, dmg: 30, poise: 34, knock: 5.0, stop: 0.13, kind: 'finisher' },
  heavy: { shape: 'sweep', width: 1.6, reach: 1.7, dmg: 26, chargeDmg: 50, poise: 50, knock: 6.0, stop: 0.14, kind: 'heavy' },
  skill: { shape: 'radial', r: 2.8, tick: 0.1, dmg: 8, poise: 7, knock: 0.7, stop: 0.03, kind: 'skill' },
};
export const BOLT = { speed: 22, range: 17, dmg: 20, r: 0.45, poise: 10 };
export const RIPOSTE = { dmg: 25, poise: 999 };
export const HEAVY_MAX_CHARGE = 1.0;

// 적 능력치. dmg는 동작별, cd는 다시 쓰기까지 [최소, 최대] 초
export const ENEMIES = {
  skeleton: { name: '해골 병사', hp: 60, poise: 26, speed: 2.7, r: 0.5, mass: 1, flinch: true,
    dmg: { attack: 14, shieldBash: 11 }, knock: { attack: 2, shieldBash: 5 }, engage: 2.1, rest: [0.6, 1.3] },
  brute: { name: '녹슨 거한', hp: 210, poise: 85, speed: 1.9, r: 0.85, mass: 3, flinch: false,
    dmg: { slam: 24, sweep: 19, charge: 21 }, knock: { slam: 6, sweep: 5, charge: 8 }, engage: 3.0, rest: [1.0, 1.8] },
  wraith: { name: '저주 망령', hp: 70, poise: 28, speed: 2.4, r: 0.55, mass: 1, flinch: true,
    dmg: { castBolt: 14, castNova: 18 }, knock: { castBolt: 2, castNova: 6 }, engage: 7, rest: [1.2, 2.0] },
  golem: { name: '잿돌 수호자', hp: 2800, poise: 300, speed: 1.45, r: 2.3, mass: 99, flinch: false, boss: true,
    dmg: { slam: 31, sweep: 25, stomp: 20, rockThrow: 24, charge: 28, roar: 8 }, knock: { slam: 8, sweep: 7, stomp: 5, rockThrow: 6, charge: 10, roar: 9 }, engage: 4.5, rest: [0.7, 1.2] },
};
export const ELITE = { hp: 2.0, dmg: 1.3, speed: 1.15, poise: 1.6, anim: 1.12 };
export const MAX_ATTACKERS = 2;

// 런 구성: 방 순서와 웨이브 (s=해골, b=거한, w=망령, E=정예 접두)
export const RUN = [
  { key: 'crypt_entry', name: '망자의 회랑', tutorial: true, waves: [['s', 's'], ['s', 's', 's']] },
  { key: 'crypt_ossuary', name: '뼈의 납골당', waves: [['s', 's', 's'], ['s', 's', 'w', 'w']] },
  { key: 'garden_cloister', name: '시든 수도원', waves: [['b', 's', 's'], ['w', 'w', 's', 's'], ['b', 's', 'w']] },
  { key: 'garden_pool', name: '달빛 샘', fountain: true, waves: [] },
  { key: 'crypt_ritual', name: '의식의 방', attackers: 3, waves: [['s', 's', 's', 's', 'w'], ['b', 'w', 's', 's'], ['Eb', 's', 's', 'w']] },
  { key: 'garden_tree', name: '고목의 정원', attackers: 3, waves: [['w', 'w', 's', 's', 's'], ['b', 'b', 'w'], ['Es', 'b', 'w', 'w', 's']] },
  { key: 'forge_boss', name: '잿불 용광로', attackers: 2, boss: true, waves: [['golem']] },
];
export const TYPE_CODE = { s: 'skeleton', b: 'brute', w: 'wraith', golem: 'golem' };
export const STYLE_WORDS = [[5, '날카롭게'], [10, '격렬'], [20, '잔혹'], [35, '무쌍'], [55, '전설']];
