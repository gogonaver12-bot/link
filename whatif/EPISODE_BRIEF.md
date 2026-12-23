# 만약에(What If) 편 만들기 지시서 — 작업자용

목표: 도트(8비트) 과학 시뮬 쇼츠 한 편 = 영어판(Beat Science 채널, 외국인 대상) + 한국어판(비트 머신 채널). 퀄리티 최상, 사람이 만든 도트처럼. 모든 숫자는 계산·출처로 확인.

## 파일
- 엔진: `/mnt/project-files/new-formats/whatif/whatif_core.py` (읽기만, 고치지 말 것 — 여러 작업자가 같이 씀). 맨 위 설명에 편 모듈 규칙이 있음.
- 그림 도구: whatif_core에서 `from whatif_core import *` 로 globe, space_bg, moon, sun, asteroid, rocket, arrow, rect, disc, draw_person, draw_car, city(render_whatif 것), bars, flash, ease, eob, put, c, ramp, 팔레트(OCEAN LANDR DES ICER SEABED NIGHT HOT MOONR SUNR ROCKR), THR(디더 행렬), W=180, H=320 가 있음. 필요한 새 그림 도구는 **자기 편 모듈 안에** 만들 것.
- 기준 예시: `episodes/ep02_moon.py` (꼭 먼저 읽기). #1은 `render_whatif.py`(지구가 멈추면).
- 편 모듈: `episodes/epNN_짧은이름.py`, 결과: `out/whatifNN/` (video_en.mp4, video.mp4, upload_en.txt, upload.txt, thumb.png, check.json).

## 명령 (작업 폴더 /mnt/project-files/new-formats/whatif)
- 장면 한 장: `python3 whatif_core.py epNN_이름 still en 12.5 /tmp/x.png` (ko도 확인)
- 완성: `python3 whatif_core.py epNN_이름 package /mnt/project-files/new-formats/whatif/out/whatifNN`
- 결과 check.json의 en·ko growth.pass_all 이 둘 다 true여야 통과. title_score 70 이상.

## 틀 (엔진이 자동으로 함)
0~4초 훅(hook_art + h1/h2/b1/b2 글자) · 4~29초 내 SCENES · 18~20.5초 오른쪽 아래 구독 알약 · 29~31.4초 다음 편(TX['next']) + 구독 버튼(cta_art 있으면 그것, 없으면 hook_art) · 31.4초~끝 다시 훅(반복 이음새). 120bpm, 1마디 2초.

## 꼭 지킬 것 (지난 편에서 배운 것)
1. 글자 폭: 1배 줄 영문 33자/한글 16자, 2배(scale=2) 영문 16자/한글 8자, 3배 영문 11자/한글 5자 **이내**. 넘으면 화면 밖으로 잘림. 공백·기호도 1칸. TX['next']는 2배로 나오니 영문 16자/한글 8자 이내.
2. 글자 위치(ctx.text의 y, 글자층 270x480 기준): 위 제목 30~130, 아래 설명 370~432. **436~475는 비워 둘 것**(구독 알약·버튼 자리). 그림의 핵심(지구 등)은 화면 가운데(그림 y 110~250).
3. 정지 화면 금지: 모든 장면이 계속 움직여야 함(돌기, 흐름, 반짝임, 숫자 올라감, 입자). 멈춘 프레임 15개 넘으면 검사 탈락.
4. 장면은 4개 정도, 박자(2초 마디)에 맞춰 바꾸기. 장면 시작은 4, 10, 16, 22초 같이 짝수 초. 중요한 등장·충돌은 박 위치(0.5초 단위)에. SFX로 쾅/쉭 넣기.
5. 디더 체크무늬로 넓은 띠나 면을 칠하지 말 것(지저분해 보임). 디더는 공·구 명암에만. 대신 점 별·입자·단색 면·외곽선.
6. 그림은 알아보게: 물체마다 외곽선·명암 2~4단계, 이름표 글자. 작은 것은 2x2 도트 이상.
7. 영어판: 미국 기준 단위(mph, miles, °F 쓸 땐 °C도) — ctx.spd(kmh), ctx.dist(km) 사용. 한국어판: km/h, km, °C. 영어 문장은 자연스러운 원어민 표현으로 짧게.
8. 숫자는 코드로 계산(FACTS에 넣기), 확실한 출처(NASA, NOAA, USGS, 논문, 위키 원문)로 확인. 불확실하면 '약', 'could', 'about' 쓰기. CHECKS에 계산 문장(영어)을 남길 것 — 다른 AI가 계산을 검사함. 과장·틀린 단순화 금지.
9. META: ep02처럼 en은 channel 'beatscience', lang 'en'; ko는 channel 'whatif_ko'. title은 숫자 하나 포함, 영어 60자·한글 40자 이내, 질문형 좋음. next는 'What If #N+1: ...' / '만약에 #N+1 ...' 로 다음 편 제목(아래 표). sources 3개 이상, body 3~5줄 끝은 단순화 고지 문장.
10. 정지 이미지·외부 그림 파일 금지. 모든 그림은 코드로.
11. 만든 뒤 장면마다 still 4~6장(en·ko 둘 다) 직접 열어 보고, 글자 잘림·겹침·빈 화면·어색한 그림이 없을 때까지 고칠 것. 마지막에 package.
12. mcp__hearthbot__ 도구는 쓰지 말 것. 업로드·게시 금지. 다른 사람 편 파일은 건드리지 말 것.

## 새 편 기본 화면 규칙 (12-23 민님이 고른 정보 릴스를 재서 정함 · growth/rules.json common.ref_reel_infocard)
새로 만드는 편(#31부터)은 모듈에 `STYLE = 'v2'`를 넣고 아래를 지킨다. 이미 만든 1~30편은 그대로 둔다.
- 위 고정 제목: 영상 내내 글자층 y 77~106(화면 16~22%)에 2줄. 작은 줄 = 질문 주제, 큰 줄 = 핵심 숫자(주황 #FF8A2A).
- 그림 띠: 중요한 그림·카드·지도는 y 120~269(25~56%) 안에만. 양옆 여백 7%.
- 자막: 말 덩어리 2~4단어씩, 0.3~0.8초마다 바뀜, y≈278(58%), 진한 반투명 둥근 상자 + 흰 굵은 글자. 숫자 덩어리는 주황으로 따로.
  한국어판(비트 머신)은 바로 아래 y≈302에 작은 영어 한 줄. 영어판은 영어만(한국어 0자 유지).
- 아래 35%(y 312 아래)는 비워 둠. 워터마크(엔진이 최종 해상도로 아주 흐리게 얹음)만 예외.
- 첫 1.5~2초: 핵심 숫자 카운트업(0 → 값, ease-out) + 왜 대단한지 한 줄. 첫 프레임부터 소리·움직임.
- 장면 바뀜: 0.2~0.3초 페이드 + 살짝 커지기. 목록·막대는 한 줄씩 0.06~0.1초 간격으로.
- 색: 짙은 남색 바탕 + 흰 글자 + 주황 강조 + 노랑 꼬리표 칩. 3색 이하.
- 끝 3초: 주황 알약 'Subscribe + Comment'(ko '구독 + 댓글') + 보상 한 줄('Comment NEXT — I'll pin the full source list'). DM 약속 금지.
- 업로드 글: 첫 줄 숫자 결론 → [소제목] 묶음 → 용어 풀기 → 알아 둘 것 → 출처(확인 날짜) → 'Visuals made with code for explanation' → 다음 편 예고.

## 편 목록 (번호 · 영어 제목 · 한국어 제목 · TX['next']로 쓸 다음 편 짧은 제목 en / ko)
| N | en | ko | 이 편의 TX['next'] (= N+1 짧은 제목) |
|---|---|---|---|
| 3 | What if the Sun vanished? | 태양이 사라지면? | Fall thru Earth? / 지구 관통 터널? |
| 4 | What if you fell through a tunnel through Earth? | 지구를 관통하는 터널에 떨어지면? | Jump on Pluto? / 다른 행성 점프? |
| 5 | What if you jumped on other planets? | 다른 행성에서 점프하면? | Star in a spoon? / 중성자별 한 스푼? |
| 6 | What if you had a teaspoon of neutron star? | 중성자별을 한 스푼 뜨면? | Everyone jumps? / 다 같이 점프? |
| 7 | What if everyone on Earth jumped at once? | 모든 사람이 동시에 점프하면? | Earth falls in? / 지구가 태양으로? |
| 8 | What if Earth stopped orbiting the Sun? | 지구가 공전을 멈추면? | All ice melts? / 얼음이 다 녹으면? |
| 9 | What if all the ice melted? | 얼음이 다 녹으면? | At light speed? / 빛의 속도로? |
| 10 | What if you traveled at light speed? | 빛의 속도로 여행하면? | Space elevator? / 우주 엘리베이터? |
| 11 | What if we built a space elevator? | 우주 엘리베이터를 타면? | Black hole Sun? / 태양이 블랙홀? |
| 12 | What if the Sun became a black hole? | 태양이 블랙홀로 바뀌면? | Dig to the core? / 중심까지 파면? |
| 13 | What if you dug to Earth's core? | 지구 중심까지 땅을 파면? | All 8B together? / 인류가 한곳에? |
| 14 | What if all 8 billion people stood together? | 80억 명이 한곳에 모이면? | Dino rock hits? / 공룡 소행성이? |
| 15 | What if the dinosaur asteroid hit today? | 공룡을 끝낸 소행성이 오늘 떨어지면? | Day on Venus? / 금성의 하루? |
| 16 | What if you lived on Venus? | 금성에서 살면? | Earth spins 2x? / 자전이 2배면? |
| 17 | What if Earth spun twice as fast? | 지구가 2배 빨리 돌면? | Oceans drained? / 바다가 빠지면? |
| 18 | What if the oceans drained? | 바닷물이 다 빠지면? | Living on Mars? / 화성에 살면? |
| 19 | What if you lived on Mars? | 화성에서 살면? | Marble Earth? / 구슬만 한 지구? |
| 20 | What if Earth were crushed to a marble? | 지구를 구슬만 하게 누르면? | Basketball Sun? / 태양이 농구공? |
| 21 | What if the Sun were a basketball? | 태양이 농구공만 하면? | No atmosphere? / 공기가 없으면? |
| 22 | What if Earth lost its atmosphere? | 지구에 공기가 없으면? | Jump from space? / 우주에서 점프? |
| 23 | What if you jumped from space? | 우주에서 뛰어내리면? | Catch lightning? / 번개를 담으면? |
| 24 | What if you could bottle lightning? | 번개를 병에 담으면? | Moon 2x closer? / 달이 가까우면? |
| 25 | What if the Moon were twice as close? | 달이 2배 가까우면? | No seasons? / 계절이 없으면? |
| 26 | What if Earth had no tilt? | 지구 자전축이 똑바로 서면? | Drive on Mars? / 화성 원격 운전? |
| 27 | What if you drove a Mars rover live? | 화성 탐사차를 실시간으로 운전하면? | 25-hour day? / 하루가 25시간? |
| 28 | What if a day were 25 hours? | 하루가 25시간이면? | Live on the ISS? / 우주정거장 생활? |
| 29 | What if you lived on the ISS? | 우주정거장에서 살면? | Ice sinks? / 가라앉는 얼음? |
| 30 | What if ice sank instead of floating? | 얼음이 물에 가라앉으면? | Earth had rings? / 지구에 고리가? |

## 편별 핵심 숫자(출발점 — 반드시 다시 확인하고 계산)
- 3 태양: 빛이 오는 데 8분 20초(1 AU 149,597,871 km ÷ 299,792 km/s = 499 s). 지구는 공전 속도 약 29.8 km/s(약 107,000 km/h)로 직선으로 날아감. 달은 계속 지구를 돎. 광합성 멈춤. 온도 숫자는 출처 확실할 때만.
- 4 터널: 지름 12,742 km. 실제 지구 밀도로 약 38분(Klotz 2015, Am. J. Phys.), 균일 밀도 교과서 답 42분. 중심 온도 약 5,200~5,400°C(출처 확인). 반대편에서 멈췄다 다시 떨어짐(왕복 반복).
- 5 점프: 같은 힘이면 높이 ∝ 1/g. 지구 0.5 m 기준 g: 지구 9.81, 달 1.62, 화성 3.71, 목성 24.79, 명왕성 0.62 (NASA fact sheet) → 높이 계산.
- 6 중성자별: 밀도 약 4×10^17 kg/m³ 정도(범위 확인), 찻숟가락 5 mL → 약 20억 톤. 비교는 계산 가능한 것(예: 에베레스트 아님, 엠파이어 스테이트 빌딩 약 33만 톤 → 약 6천 채).
- 7 점프: 인구 약 81억 × 평균 약 62 kg, 0.5 m 점프 → 지구 이동 = m/M×0.5 m (M=5.97×10^24 kg) ≈ 10^-14 m (원자 지름 약 10^-10 m보다 훨씬 작음). 다 같이 착지하면 지진처럼 크게 안 됨.
- 8 공전 멈춤: 태양으로 약 64.5일 만에 떨어짐(자유낙하 시간 = 공전주기/(4√2)). 계산해서 확인.
- 9 얼음: 다 녹으면 해수면 약 70 m 상승(USGS) / National Geographic 약 66 m(216 ft). 범위로 '약 70 m(약 230 ft)'.
- 10 빛: 달 1.28초, 태양 8분 20초, 해왕성 약 4시간 10분(평균 30.07 AU), 프록시마 켄타우리 4.24광년, 우리 은하 지름 약 10만 광년.
- 11 엘리베이터: 정지궤도 높이 35,786 km. 시속 200 km면 약 179시간 = 7.5일.
- 12 블랙홀 태양: 같은 질량이면 지구 궤도 그대로. 사건의 지평선 반지름 약 2.95 km(2GM/c²). 빛·열이 사라져 어둡고 추워짐.
- 13 땅 파기: 가장 깊은 구멍 콜라 시추공 12,262 m = 지구 반지름 6,371 km의 0.19%.
- 14 인류: 약 81억 명, 1㎡에 2명이면 약 4,050 km² → 한 변 약 64 km 정사각형. 영어 비교는 Rhode Island(총면적 약 4,000 km²), 한국어 비교는 서울(605 km²)의 약 6.7배.
- 15 소행성: 지름 약 10 km, 속도 약 20 km/s, 칙술루브 충돌구 약 180 km, 에너지 약 10^23~10^24 J(TNT 1억 메가톤 안팎) — 차르 봄바 50 메가톤의 약 200만 배. 출처 범위 그대로 표기.
- 16 금성: 자전(항성일) 243일 > 1년 225일, 해가 서쪽에서 뜸(역자전). 표면 약 465°C, 기압 약 92배.
- 17 자전 2배: 하루 12시간, 적도 속도 약 3,349 km/h. 원심 가속도 0.0339 m/s² ×4 = 0.136 → 적도에서 몸무게 약 1.4% 가벼워짐(지금 약 0.35%).
- 18 바다: 평균 깊이 약 3,688 m, 가장 깊은 곳 챌린저 해연 약 10,935 m, 바닷물 약 13.35억 km³.
- 19 화성: 중력 38%(70 kg → 약 26.5 kg처럼), 하루(솔) 24시간 39분 35초, 1년 687일, 기압 지구의 약 0.6%.
- 20 구슬 지구: 지구 슈바르츠실트 반지름 약 8.9 mm(지름 약 1.8 cm, 구슬 크기).
- 21 농구공 태양(지름 24 cm): 지구 약 2.2 mm 알갱이가 약 25.8 m 거리, 해왕성 약 776 m, 프록시마는 약 6,900 km(계산 확인).
- 22 공기 없음: 하늘이 검음, 평균기온 약 +15°C → 약 -18°C(온실 효과 33°C), 소리 없음.
- 23 우주 점프: 펠릭스 바움가르트너 2012년 고도 약 39 km(38,969 m), 최고 시속 1,357.6 km(마하 약 1.25). 국제 우주 경계 100 km(카르만 선).
- 24 번개: 온도 약 30,000 K(태양 표면 약 5,800 K의 약 5배), 한 번 에너지 약 10억 J(범위 1~5 GJ) → 100 W 전구 약 116일.
- 25 달 2배 가까이(약 192,200 km): 조석력 ∝ 1/r³ → 8배, 하늘에서 지름 2배(넓이 4배).
- 26 기울기 0: 지금 23.4°, 계절 거의 없음, 극지방 해가 늘 지평선에.
- 27 화성 운전: 빛 신호 편도 약 3분(5,460만 km) ~ 22분(4억 km). 왕복은 2배.
- 28 25시간: 하루는 100년에 약 2.3 ms(1.8~2.3, 출처 확인)씩 길어짐 → 1시간 늘려면 약 1.5~2억 년. 계산해서 범위로.
- 29 ISS: 고도 약 400 km, 속도 약 7.66 km/s(약 27,600 km/h), 한 바퀴 약 92~93분 → 하루 해돋이 약 16번.
- 30 얼음: 얼음 밀도 약 0.917 g/cm³ < 물 1.0 → 떠서 위를 덮어 아래 물을 지킴. 가라앉으면 호수가 바닥부터 꽁꽁 얼 수 있음.

## 보고(마지막 메시지)
편마다 한 줄: 번호, 통과 여부(en/ko pass_all, title_score), 고친 주요 문제, 확신 못 한 숫자. 실패한 편이 있으면 이유.

## AI 역할(12-24)
ai-relay/roles.json. 사실 점검=role:facts, 계산=role:calc, 화면 평가=role:visual, 완성 영상 평가=role:video, 영어 다듬기=role:polish, 제목·태그=role:meta. 한 역할엔 한 AI만, 한도면 다음 AI로 자동.
