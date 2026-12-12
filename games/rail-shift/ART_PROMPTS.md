# 레일 시프트 — 최종 도트 아트 프롬프트 팩 (Gemini·이미지 AI용, 복붙)

공통 규칙: 기존 게임 캐릭터·그림 모방 금지. 아래 스타일 문장을 모든 프롬프트 앞에 붙인다.

**스타일 문장**
> Original top-down 3/4 pixel art, 16-bit steampunk fantasy, limited 32-color palette (stone greys, moss green, warm brass, ember orange, cyan magic), 1px dark outline, no anti-aliasing, no gradients, transparent background, sprite sheet on a strict grid, consistent light from top-left.

## 1. 열차 (각 32×24px 셀, 4방향 × 2프레임 = 8칸 가로 시트)
- 기관차: brass steam locomotive with red front lamp, smoke stack, riveted iron.
- 기관총 칸: armored flatcar with twin gatling turret. · 화염 칸: red tank car with flame nozzle.
- 냉각 칸: blue cryo cannon with frost vents. · 테슬라 칸: purple coil car with three glowing tesla coils.
- 박격포 칸: open-top mortar car with heavy barrel. · 자석/증폭 칸: gold dish antenna car with magnetic glow.

## 2. 적 (각 24×24px 셀, 걷기 4프레임 + 피격 1 + 사망 3 = 8칸)
- 고블린 러너(작고 빠름, 녹색 피부, 가죽 옷) · 분열 슬라임(청록, 반투명) · 소형 슬라임(절반 크기)
- 중장갑 오크(회색 판금, 큰 방패) · 폭탄 박쥐(보라 날개, 배에 폭탄, 날갯짓 4프레임)
- 보스 태엽 공성 골렘(48×48px, 놋쇠 몸통 가운데 빛나는 태엽 심장, 걷기 4 + 선로 내려치기 6 + 얼음 숨결 6)

## 3. 타일 (16×16px, 이어붙임 가능)
- 석재 바닥 4종, 이끼 낀 바닥 2종, 성벽 상단·측면·모서리, 모서리 탑(32×32, 화로 4프레임), 성문(열림·닫힘)
- 선로: 가로·세로·교차점, 분기기 받침, 특수 레일 3종(시안 가속 화살표·앰버 룬·보라 번개, 각 4프레임 빛남)
- 장식: 나무 상자·통·짐수레, 크리스탈 코어(32×40, 회전 8프레임)

## 4. UI (9-slice 패널)
- 놋쇠 테두리 패널 48×48(9-slice 16px), 하트·골드·불꽃·해골 아이콘 16×16, 카드 틀 3희귀도(파랑·보라·금) 96×128

## 교체 방법
- 시트를 `games/rail-shift/art/`에 넣고 `CAR_ART`·`EN_ART`·`CORE_ART`를 `drawImage(시트, 셀x, 셀y, …)`로 교체. 셀 크기가 지금 코드 스프라이트(열차 16~20×12, 적 7~20px)보다 크면 내부 해상도를 640×360으로 올린다.
