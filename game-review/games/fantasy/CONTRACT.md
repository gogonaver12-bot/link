# 공통 규약 (모든 팀원)
- three.js r188 ES 모듈, `import * as THREE from 'three'` (import map). Node 검사: `cd /mnt/project-files/fantasy3d && node test/x.mjs` (node_modules/three 있음). WebGL 없음 → 렌더러 만들지 말 것.
- 단위 미터, Y 위, 캐릭터 정면 +Z, 원점 발바닥. 게임 카메라: 쿼터뷰(위 55도, 거리 14~18m, 원근).
- 화풍: 오리지널 다크 판타지 + 애니풍 셀셰이딩. MeshToonMaterial + 3단 램프 [0.38,0.72,1.0](DataTexture 3x1 NearestFilter) + 인버티드 헐 외곽선 #0d0a14(BackSide) + 발광부는 색값 >1(블룸). 다른 게임 캐릭터·이름·디자인 금지.
- 팔레트: 주인공 은청색 갑옷 #9fb3c8, 진홍 망토 #b3263a, 룬 검 청록 발광 #5ff0ff, 피부 #f2d3bf / 적: 뼈 #e8dcc0, 녹슨 철 #6b5a4a, 저주 보라 발광 #c040ff / 환경: 이끼 돌 #6a7268 #4d5550, 따뜻한 횃불 #ffb35c, 하늘 노을.
- 하위 에이전트: mcp__hearthbot 도구 금지, 가입·결제·공개·git 금지, 소유 파일만 수정.
