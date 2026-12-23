# What If #32~#45 — STYLE v2 작업자 지시서 (2026-12-23)

먼저 읽기: `EPISODE_BRIEF.md`(전체, 특히 '꼭 지킬 것'·'새 편 기본 화면 규칙'), `whatif_core.py` 안의 `STYLE v2` 설명 블록, 그리고 **v2 기준 예시 `episodes/ep31_rings.py`** (꼭 먼저 읽고 같은 구조로).

## v2에서 달라진 것 (엔진이 해 줌 — 엔진 파일은 고치지 말 것, 필요하면 보고)
- 위 고정 제목: `TX[lang]['t1']`(작은 줄, 영문 ≤ 32자, 한글 ≤ 15자 정도: lint의 too_wide가 비어야 함), `t2`(큰 주황 줄, `{n}` 자리에 첫 1.6초 카운트업, 영문 16칸/한글 8자). `HOOK_NUM = {'en': (값, 소수자리), 'ko': (값, 소수자리)}`.
- 자막: `CAPS = {'en': [(시작, 끝, '문장'), ...], 'ko': [...]}` 0.2~28.6초를 빈틈없이. 엔진이 2~4단어 덩어리로 자르고 숫자는 주황으로 따로 보여 줌. 한 줄 문장은 3초 창에 영어 6~10단어가 알맞음(lint_v2의 bad_chunks가 비어야 함: 덩어리 0.3~1.6초).
  첫 줄(0.2~2.0초) = 그 숫자가 왜 대단한지 한 줄. 2인칭(you) 좋음. 마지막 줄 = 분명한 답(농담·질문으로 끝내지 않기).
- 그림 핵심: 그림 좌표 y 80~179(가운데 띠). 그림 y 208 아래는 엔진이 어둡게 눌러 비움. 장면 안 글자(ctx.text)는 글자층 y 120~262 안, 짧은 이름표만(설명 문장은 자막으로).
- 장면 바뀜 페이드·확대, 끝 3초 'Subscribe + Comment' 주황 알약, 다음 편 제목은 엔진이 그림. 중간 구독 알약은 v2에서 없음.
- 장면: 4개(4–10, 10–16, 16–22, 22–29). **장면 전환 너무 빠르지 않게**(민님). 대신 장면 안에서 계속 움직임(줌·돌기·입자·숫자 증가). 정지 프레임 15개 넘으면 탈락.
- 첫 3초는 빠른 움직임. 끝 장면(cta_art)과 hook_art는 같은 구도로 이어지게(다시보기 루프).
- 영어판: 한국어 글자 0. 단위 mph/miles/ft/°F(필요하면 °C 같이). 한국어판: km/h, km, m, °C.

## 사실·숫자
- 아래 '출발점' 숫자를 그대로 믿지 말고 **WebSearch/WebFetch로 원문(NASA, USGS, NOAA, 논문, 공식 기관)을 열어 확인**. 숫자는 코드로 계산해 FACTS에 넣고, CHECKS에 영어 계산 문장(다른 AI가 검사함).
- 불확실하면 'about/could/up to', 범위로. 과장 금지.
- 각 편 out 폴더에 `factcheck.json` (형식: out/whatif30/factcheck.json 참고: ep, status, checked_at '2026-12-23', claims[{claim, value, source, url, ok, note}]). 화면·자막·업로드 글에 나오는 숫자는 전부 claims에.

## 제목·태그 (알고리즘·검색)
- 영어 제목: 영어권 사람이 실제로 검색할 말을 앞에(앞 40자 안에 주제가 다 보이게), 질문형, 숫자 하나. 예: 'What if Earth had rings like Saturn? 17,988 miles wide'. 60자 이내. 과장·낚시 금지(VAGUE 단어 금지).
- META['en']['extra_tags']: 실제 검색어 8~10개(예 'what if earth had rings', 'saturn rings', 'roche limit', 'astronomy'). 첫 2개가 해시태그가 되니 가장 중요한 것 먼저.
- META body: 3~5줄. 첫 줄은 숫자 결론(META hook), body 안에 짧은 [소제목] 묶음 가능, 마지막 줄은 'Simplified for a short video; visuals made with code for explanation.'(ko: '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.')
- sources 3개 이상, next는 아래 표의 다음 편.
- package 결과 title_score 70 이상.

## 명령 (작업 폴더 /mnt/project-files/new-formats/whatif)
- 장면 한 장: `python3 whatif_core.py epNN_name still en 12.5 /tmp/x.png` (ko도). 여러 장 붙여 한 번에 보기 권장.
- lint: `python3 -c "import sys;sys.path[:0]=['episodes','.'];import whatif_core as w,importlib;w.EP=importlib.import_module('epNN_name');print(w.lint_v2('en'),w.lint_v2('ko'))"`
- 한국어 검사: `python3 scan_lang.py epNN_name en` → 한글 0이어야 함.
- 완성: `python3 whatif_core.py epNN_name package /mnt/project-files/new-formats/whatif/out/whatifNN` → check.json의 en·ko growth.pass_all true, title_score ≥ 70.
- 렌더는 CPU 4개를 다른 작업자와 나눠 씀: package는 편이 다 고쳐진 뒤 한 번만.

## 검수 (package 전에)
장면마다 still 5~6장(en·ko) 직접 열어 보기: 글자 잘림·겹침, 빈 화면, 알아보기 힘든 그림, 그림이 위 제목(그림 y 44~76)이나 자막 자리(그림 y 176~204)를 가리는지. 사람이 만든 도트처럼 외곽선·명암 2~4단계.

## 금지
mcp__hearthbot__ 도구 쓰지 말 것. 업로드·게시·git push 금지. 다른 편 파일·엔진(whatif_core.py)·growth/ 파일 수정 금지(필요하면 보고). 외부 그림·영상 파일 금지(전부 코드).

## 편 목록 (N · 영어 제목 아이디어 · ko · TX next en / ko · 출발점 숫자)
| N | en | ko | next en / ko |
|---|---|---|---|
| 32 | What if you fell into Jupiter? | 목성에 빠지면? | Supervolcano? / 슈퍼화산? |
| 33 | What if Yellowstone erupted? | 옐로스톤이 터지면? | Deepest dive? / 심해 압력? |
| 34 | What if you dove to the deepest ocean point? | 가장 깊은 바다에 내려가면? | Betelgeuse boom? / 베텔게우스? |
| 35 | What if Betelgeuse exploded? | 베텔게우스가 폭발하면? | Poles flip? / 자기장 역전? |
| 36 | What if Earth's magnetic poles flipped? | 지구 자기장이 뒤집히면? | Live on Titan? / 타이탄 생활? |
| 37 | What if you lived on Titan? | 타이탄에서 살면? | Penny drop? / 동전 낙하? |
| 38 | What if you dropped a penny from the Empire State Building? | 엠파이어 스테이트 빌딩에서 동전을 떨어뜨리면? | To Proxima? / 프록시마로? |
| 39 | What if we flew to the nearest star with our fastest probe? | 가장 빠른 탐사선으로 가장 가까운 별에 가면? | Weigh all ants? / 개미 무게? |
| 40 | What if all the ants on Earth stood on a scale? | 지구의 개미를 다 저울에 올리면? | Climb Olympus? / 올림푸스산? |
| 41 | What if you climbed Olympus Mons on Mars? | 화성 올림푸스산에 오르면? | Cat 5 hurricane? / 허리케인 속? |
| 42 | What if you stood in a Category 5 hurricane? | 5등급 허리케인 속에 서 있으면? | Feather drop? / 깃털과 망치? |
| 43 | What if you dropped a hammer and a feather on the Moon? | 달에서 망치와 깃털을 떨어뜨리면? | Solar storm? / 태양 폭풍? |
| 44 | What if the 1859 solar storm hit today? | 1859년 태양 폭풍이 오늘 오면? | Saturn in a tub? / 토성을 물에? |
| 45 | What if you dropped Saturn in a bathtub? | 토성을 욕조에 넣으면? | Two moons? / 달이 두 개? |

출발점(반드시 원문 확인):
- 32 목성: 단단한 땅 없음. 중력 24.79 m/s²(2.5배). 멀리서 떨어지면 탈출속도 약 59.5 km/s(약 133,000 mph)로 진입. 갈릴레오 탐사선(1995) 진입 약 47 km/s, 약 58분 버티며 약 22~23 bar·약 150°C에서 신호 끊김. 깊이 들어가면 수소가 액체 금속.
- 33 옐로스톤: 마지막 초대형 분화 약 63만 1천 년 전(라바 크릭, 약 1,000 km³). 약 208만 년 전 허클베리 리지 약 2,450 km³ 안팎. 1980 세인트헬렌스 약 1 km³. 1년 확률 약 73만분의 1(USGS). 화산재 모델(USGS 2014). 공포 조장 말고 사실 위주.
- 34 챌린저 해연: 약 10,935 m, 압력 약 1,086 bar ≈ 약 16,000 psi(손톱만 한 넓이에 차 한 대 무게 같은 비교는 계산해서), 빛은 약 1,000 m 아래 없음. 트리에스테(1960), 캐머런(2012).
- 35 베텔게우스: 거리 약 550~700광년(최근 추정 약 548광년, 범위로). 초신성이 되면 낮에도 보일 만큼 밝음(최대 밝기 반달~보름달 정도 추정, 출처 범위 그대로). 50광년보다 멀어 지구는 안전. 언제 터질지는 약 10만 년 안 어느 때.
- 36 자기장 역전: 마지막 완전 역전 약 78만 년 전(브루네스–마쓰야마). 역전 중 자기장이 약해짐(일부 추정 약 10%까지), 걸리는 시간 수천 년 안팎(범위). 나침반이 남쪽을 가리킴, 오로라가 낮은 위도에서, 위성·전력망에 부담. 생물 대멸종과 연결되지 않음(출처 확인).
- 37 타이탄: 중력 1.352 m/s²(지구의 약 14%), 지표 기압 약 1.5 bar, 공기 밀도 지구의 약 4배, 기온 약 -179°C(-290°F), 메탄·에탄 호수(크라켄 해). 날개를 달면 팔로 날 수 있을 정도라는 말은 '이론상' 표현으로.
- 38 동전: 엠파이어 스테이트 빌딩 지붕 약 381 m(1,250 ft), 86층 전망대 약 320 m(1,050 ft). 공기 없으면 v=√(2gh) 계산. 실제로는 1센트 동전(약 2.5 g)이 펄럭이며 종단속도 약 25~50 mph 안팎(물리학자 측정, 출처 확인)이라 사람을 죽이지 못함. 바람에 건물로 다시 날려 오기도 함.
- 39 프록시마: 파커 태양 탐사선 최고 약 191.7 km/s(2024-12, 약 430,000 mph). 프록시마 켄타우리 약 4.25광년 → 계산하면 약 6,600년. 보이저 1호 약 17 km/s면 약 7만 5천 년(보이저는 그쪽으로 가는 게 아님을 정확히).
- 40 개미: Schultheiss et al. 2022 PNAS — 약 2경(2×10^16) 마리, 탄소 약 1,200만 톤(12 Mt C) = 야생 조류+야생 포유류 합보다 많음(Bar-On 2018 값으로 확인). 사람 1명당 약 250만 마리(인구로 계산).
- 41 올림푸스산: 높이 약 21.9 km(에베레스트 8,849 m의 약 2.5배), 너비 약 600 km(미국 애리조나 크기 비유는 NASA 출처 있을 때), 평균 경사 완만(약 5%), 칼데라 약 80 km. 너무 넓어 꼭대기가 지평선 너머라는 말은 출처 확인 후.
- 42 허리케인: 5등급 = 풍속 157 mph(252 km/h) 이상(사피어-심프슨, NOAA). NOAA AOML FAQ: 구름·비로 내는 열 에너지 하루 약 5.2×10^19 J(세계 발전 용량의 약 200배), 바람 운동 에너지 약 세계 발전 용량의 절반. 눈(eye)은 조용함.
- 43 망치와 깃털: 아폴로 15호(1971) 데이비드 스콧이 달에서 실제로 실험, 동시에 떨어짐. 달 중력 1.62 m/s². 약 1.6 m 높이면 t=√(2h/g) 계산. 지구는 공기 때문에 깃털이 느림.
- 44 캐링턴 사건: 1859-09-01 플레어, CME 약 17.6시간 만에 도착, 오로라가 카리브해·쿠바 근처까지, 전신기 불꽃·배터리 없이 작동. 오늘 일어나면 미국 피해 약 0.6~2.6조 달러(로이즈 2013 추정). 2024년 5월 강한 폭풍 오로라(실제 사례) 언급 가능.
- 45 토성 욕조: 토성 평균 밀도 약 0.687 g/cm³ < 물 1.0 → 이론상 뜸(약 69%가 잠김: 밀도 비). 지름 약 116,460 km(지구의 약 9.1배), 지구 약 764개가 들어감(NASA 부피). '그만한 욕조는 없다'는 단서 포함.

## 보고(마지막 메시지)
편마다 한 줄: 번호, en/ko pass_all, title_score, lint 결과, 확신 못 한 숫자, 고친 주요 문제. 실패하면 이유.

## 정지 검사 주의 (ep31에서 배운 것)
v2는 아래 35%가 비어 있어 화면 전체 평균 움직임이 작아짐 → 구름 몇 개만 천천히 가는 장면은 '정지'로 걸림(ep31 땅 장면 23프레임 탈락). 장면마다 그림 띠의 넓은 부분이 계속 움직이게: 천천히 카메라 이동(물체 위치가 1초에 2~5 px 바뀜), 돌기, 흐르는 입자 여러 개, 반짝임. package 뒤 check.json의 longest_still_frames ≤ 15 확인, 넘으면 그 시각 장면을 고쳐 다시 package.
오디오 끝 피크는 엔진이 리미터로 처리함(qa_no_clip). qa_cut_pace·qa_cut_on_line은 v2에선 일부러 장면을 천천히 바꾸므로 false여도 됨(pass_all만 true면 통과).
