당신은 과학·공학 사실 검토자입니다. 아래는 한국어 교육용 쇼츠 3편(선풍기, 4행정 엔진, 자동차 브레이크)의 제목·설명·화면 자막·출처입니다.
당신의 역할은 '사실 오류'만 찾는 것입니다. 문장 다듬기, 새 내용 추가, 계산 검토는 하지 마세요(다른 검토자가 맡습니다).
1. 틀린 사실이 있으면: 편 번호, 해당 문장, 무엇이 맞는지, 근거.
2. 너무 단순화해서 시청자가 잘못 알게 될 문장이 있으면 같은 형식으로.
3. 문제가 없으면 그 편은 "문제 없음".
답은 한국어로, 아래 JSON 하나만 출력하세요:
{"ep012-fan": {"errors": [], "misleading": []}, "ep013-engine": {...}, "ep014-brake": {...}}

## ep012-fan: 선풍기 원리
제목: 선풍기는 어떻게 바람을 만들까? 1/36 속도로 봤어요
설명:
선풍기 날개는 강풍에서 1분에 약 1,200바퀴, 1초에 약 20바퀴 돕니다. 1/36 속도로 늦춰 봤어요.
날개는 비스듬히 기울어 있어서 옆으로 지나가며 공기를 앞으로 밀어요. 공기가 날개를 뒤로 미는 힘이 반작용이에요.
날개를 돌리는 건 안쪽의 교류 모터. 코일 두 묶음 중 하나를 콘덴서가 늦춰 주면 자기장이 빙글 돌고, 알루미늄 막대가 박힌 회전자가 그 자기장을 따라 돌아요.
고개 돌리기는 모터 축 끝의 웜기어가 속도를 크게 줄이고, 크랭크와 연결봉이 머리를 좌우로 흔드는 방식이에요.

HOW A FAN WORKS
Tilted blades push air forward. A capacitor-run induction motor spins them; a worm gear and crank swing the head.

이해를 돕기 위해 단순화한 그림입니다(모터는 2극으로 단순화). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [real / 실제 속도 / 약 1,200rpm · 강풍] 선풍기 날개는 1초에 20바퀴 (About 20 turns a second)
- [blades / (자동 속도표) / 1,200rpm을 느리게] 날개 3장이 돌며 공기를 앞으로 민다 (3 blades push air forward)
- [blades / (자동 속도표) / 1,200rpm을 느리게] 한 장 지날 때마다 바람이 훅! (Each blade: one puff)
- [blades / (자동 속도표) / 1,200rpm을 느리게] 날개가 비틀려 있어 바깥까지 고르게 (Twisted for even push)
- [side / (자동 속도표) / 날개를 옆에서 자른 단면] 날개는 비스듬히 기울어져 있다 (The blade is tilted)
- [side / (자동 속도표) / 날개를 옆에서 자른 단면] 공기를 앞으로 밀면 날개는 뒤로 밀린다 (Action and reaction)
- [side / (자동 속도표) / 날개를 옆에서 자른 단면] 뒤에서 들어온 공기가 앞으로 빨라져 나감 (Air speeds up forward)
- [motor / 1/144 속도 / 모터 단면 · 60Hz 교류] 날개를 돌리는 건 안쪽 모터 (An AC motor inside)
- [motor / 1/144 속도 / 모터 단면 · 60Hz 교류] 코일 전기가 바뀌며 자기장이 빙글 (The field rotates)
- [motor / 1/144 속도 / 모터 단면 · 60Hz 교류] 회전자가 자기장을 따라 돈다 (The rotor follows)
- [motor / 1/144 속도 / 모터 단면 · 60Hz 교류] 콘덴서가 한 코일을 살짝 늦춘다 (Capacitor shifts phase)
- [motor / 1/144 속도 / 모터 단면 · 60Hz 교류] 회전자는 자기장보다 조금 느리게 돈다 (Rotor lags the field)
- [swing / 고개 돌리기 / 위에서 본 모습] 모터 축 끝 웜기어가 아주 느리게 줄여서 (Worm gear slows it down)
- [swing / 고개 돌리기 / 위에서 본 모습] 크랭크와 연결봉이 고개를 좌우로 (Crank swings the head)
- [swing / 고개 돌리기 / 위에서 본 모습] 웜휠 한 바퀴에 고개 한 번 왕복 (One turn, one sweep)
사실·출처:
- 가정용 스탠드 선풍기 날개 3장, 약 900~1,300rpm(3단 예: 900·1,100·1,300rpm) (https://docs.rs-online.com/8d02/A700000015830679.pdf)
- 400mm 선풍기 1,350rpm 예(파나소닉) (https://lsin.panasonic.com/fan-and-vantillation/product/fancy-1)
- 약 1,200rpm = 1초에 20바퀴 (계산)
- 날개 3장: 한 장이 다음 자리로 가는 시간(초) (계산)
- 1/36 속도(한 박 0.6초에 날개 한 칸) (계산)
- 날개는 비틀려 있고, 공기를 가속하면 그 반작용으로 힘이 생김(뉴턴 제3법칙) (https://www.grc.nasa.gov/WWW/K-12/airplane/propeller.html)
- 한국 전기 220V 60Hz (https://english.visitkorea.or.kr/svc/contents/contentsView.do?vcontsId=140048)
- 고정자 교류가 자기장을 돌리고, 콘덴서가 두 번째 코일 전류를 90° 늦춤, 회전자는 자기장보다 조금 느리게 돔 (https://en.wikipedia.org/wiki/Induction_motor)
- 선풍기용 모터 예: 콘덴서형(PSC) 단상 유도 모터 (https://witmermotor.com/products/10372200-leeson-1-2hp-pedestal-fan-electric-motor-1200rpm)
- 농형 회전자: 얇은 철판 철심 + 알루미늄(또는 구리) 막대 + 양 끝 고리 (https://en.wikipedia.org/wiki/Squirrel-cage_rotor)
- 모터 그림 1/144 속도(2극 그림: 자기장 한 바퀴 = 교류 1주기 1/60초 → 4박 2.4초) (계산)
- 고개 돌리기: 모터 축 → 웜기어 → 감속 기어 → 링크(크랭크·연결봉)가 머리를 흔듦 (https://cloud.wikis.utexas.edu/wiki/spaces/RMD/pages/51053780/1+SolidWorks+Model)

## ep013-engine: 자동차 엔진(4행정) 원리
제목: 엔진 속 '쾅'을 느리게 보면? 4행정 엔진 원리
설명:
가솔린 엔진은 흡입 → 압축 → 폭발 → 배기, 네 박자로 돕니다.
밸브가 열려 공기와 연료가 들어오고, 피스톤이 눌러 압축한 뒤 점화플러그 불꽃으로 터뜨려요.
그 힘으로 피스톤이 내려가고, 크랭크축이 위아래 움직임을 회전으로 바꿔 바퀴로 보냅니다.
힘을 내는 건 네 번 중 한 번뿐이라, 4기통은 1-3-4-2 순서로 번갈아 터져 부드럽게 돌아요.

HOW A 4-STROKE ENGINE WORKS
Intake, compression, power, exhaust: two crank turns per cycle. A 4-cylinder fires 1-3-4-2.

이해를 돕기 위해 단순화한 그림입니다. Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [real / 실제 속도 / 2,000rpm · 실린더 1개] 자동차 엔진은 연료를 터뜨려 돈다 (Fuel burns, crank turns)
- [slow / (자동 속도표) / 2,000rpm을 느리게] 밸브 열리고 내려가며 공기+연료를 빨아들임 (Intake)
- [slow / (자동 속도표) / 2,000rpm을 느리게] 피스톤이 올라가며 꽉 눌러 압축 (Compression)
- [slow / (자동 속도표) / 2,000rpm을 느리게] 점화플러그 불꽃! 쾅, 피스톤을 민다 (Power: the bang)
- [slow / (자동 속도표) / 2,000rpm을 느리게] 다시 올라가며 탄 가스를 밀어냄 (Exhaust)
- [slow / (자동 속도표) / 2,000rpm을 느리게] 네 박자가 한 세트, 크랭크는 두 바퀴 (4 strokes = 2 turns)
- [slow / (자동 속도표) / 2,000rpm을 느리게] 밸브는 캠축이 눌러 제때 열고 닫는다 (Cams time the valves)
- [crank / (자동 속도표) / 크랭크축 확대] 위아래 움직임을 크랭크가 회전으로 (Up-down to round)
- [crank / (자동 속도표) / 크랭크축 확대] 힘은 네 번 중 한 번 나머지는 관성으로 (1 power stroke in 4)
- [four / (자동 속도표) / 실린더 4개 · 1-3-4-2 순서] 4기통은 박자마다 하나씩 차례로 쾅 (Firing order 1-3-4-2)
- [four / (자동 속도표) / 실린더 4개 · 1-3-4-2 순서] 쉬지 않고 번갈아 힘이 끊기지 않는다 (Smooth, steady power)
사실·출처:
- 4행정: 흡입·압축·폭발(동력)·배기, 크랭크 2바퀴에 한 사이클 (https://en.wikipedia.org/wiki/Four-stroke_engine)
- 2,000rpm에서 한 사이클 0.06초 (계산)
- 느린 화면 1/61 (한 행정 2박, 132bpm) (계산)
- 4기통 화면 1/30 (한 행정 1박, 132bpm) (계산)
- 캠축은 크랭크축의 절반 속도로 돈다 (https://en.wikipedia.org/wiki/Camshaft)
- 직렬 4기통 점화 순서 1-3-4-2가 흔함 (https://en.wikipedia.org/wiki/Firing_order)

## ep014-brake: 자동차 브레이크 원리
제목: 브레이크는 어떻게 차를 멈출까? 디스크가 빨갛게 달아오르는 이유
설명:
페달을 밟으면 마스터 실린더가 브레이크액을 누르고, 그 압력이 관을 따라 바퀴의 캘리퍼까지 똑같이 전해져요.
압력은 액체 어디서나 같아서(파스칼의 원리), 면적이 4배인 피스톤은 힘도 4배. 10N으로 밀면 40N이 돼요.
캘리퍼 피스톤이 패드로 디스크 양쪽을 꽉 집으면, 바퀴의 움직임이 마찰로 열이 돼요. 그래서 디스크가 달아오르고, 가운데 날개로 식혀요.
ABS는 바퀴가 잠기려 하면 1초에 15번까지 압력을 풀었다 잡았다 해서, 미끄러지지 않고 핸들로 피할 수 있게 해 줘요.

HOW CAR BRAKES WORK
Pedal pressure travels through brake fluid to the caliper (Pascal's law), pads squeeze the disc and friction turns motion into heat. ABS pulses up to 15 times a second so the wheel keeps gripping.

이해를 돕기 위해 단순화한 그림입니다(패드 틈·움직임은 잘 보이게 크게 그림). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다. Visuals and music are made with code.
화면 자막:
- [real / 실제 속도 / 밟으면 바퀴가 멈춤] 달리는 차를 무엇이 멈출까? (What stops a car?)
- [flow / 압력 전달 / 실제론 순식간] 페달을 밟으면 액체가 압력을 전달 (Pedal pushes the fluid)
- [flow / 압력 전달 / 실제론 순식간] 압력이 캘리퍼까지 패드가 디스크를 꽉 (Pressure clamps the pads)
- [flow / 압력 전달 / 실제론 순식간] 발을 떼면 압력이 빠지고 패드가 풀림 (Release: pads let go)
- [pascal / 원리 확대 / 파스칼의 원리] 작게 밀어도 면적 4배면 힘 4배 (Area x4 = force x4)
- [pascal / 원리 확대 / 파스칼의 원리] 압력은 액체 어디나 똑같이 퍼지니까 (Pascal's law)
- [pascal / 원리 확대 / 파스칼의 원리] 대신 큰 피스톤은 조금만 움직인다 (Big piston moves less)
- [clamp / 확대 · 느리게 / 패드와 디스크] 패드가 디스크를 잡아 움직임을 열로 바꿈 (Friction: motion to heat)
- [clamp / 확대 · 느리게 / 패드와 디스크] 디스크가 달아오르고 날개·구멍으로 식힘 (Vents cool the disc)
- [lock / ABS 없으면 / 바퀴가 잠김] ABS 없으면 바퀴 잠김 미끄러져 조향 불가 (Locked wheel skids)
- [abs / (자동 속도표) / ABS · 1박 = 1번] ABS가 1초에 15번까지 풀었다 잡았다 (Up to 15 pulses a second)
- [abs / (자동 속도표) / ABS · 1박 = 1번] 바퀴가 계속 굴러서 핸들로 피할 수 있다 (Wheel grips, you steer)
사실·출처:
- 브레이크액은 압축되지 않는 액체여야 하고, 두 실린더 넓이 차이로 힘이 커짐(예: 마스터 10N → 캘리퍼 40N) (https://en.wikipedia.org/wiki/Hydraulic_brake)
- 넓이 4배 피스톤이면 힘 4배: 10N → 40N (계산)
- 작은 피스톤이 16칸 내려가면 넓이 4배인 큰 피스톤은 4칸 올라감(부피 같음) (계산)
- 압력 변화는 액체 전체에 똑같이 전해짐(파스칼의 원리), 자동차 브레이크의 힘 증폭에 쓰임 (https://en.wikipedia.org/wiki/Pascal%27s_law)
- 페달은 지렛대로 발 힘을 키움(위키 예: 3배), 그림의 페달도 발판 30칸·푸시로드 10칸 (https://en.wikipedia.org/wiki/Hydraulic_brake)
- 대부분의 사륜 차량은 진공 부스터(배력 장치)를 씀 (https://en.wikipedia.org/wiki/Hydraulic_brake)
- 캘리퍼는 패드와 피스톤을 담은 부품, 플로팅 캘리퍼는 옆으로 미끄러져 바깥 패드도 디스크에 붙임 (https://en.wikipedia.org/wiki/Disc_brake)
- 디스크는 보통 주철, 두 면 사이에 날개(벤트)가 있거나 구멍이 뚫린 것도 있음 (https://en.wikipedia.org/wiki/Disc_brake)
- 움직임 에너지가 열로 바뀌고, 쓰는 중 디스크가 빨갛게 달아오르는 일도 드물지 않음 (https://en.wikipedia.org/wiki/Disc_brake)
- ABS는 1초에 15번까지 압력을 풀었다 잡을 수 있음, 바퀴 속도 센서로 바퀴마다 회전을 잼, 급제동 중에도 조향 가능 (https://en.wikipedia.org/wiki/Anti-lock_braking_system)
- ABS 장면: 112BPM에서 1박 = 1번이면 실제(초당 15번)의 약 1/8 속도 (계산)
- 첫 장면(실제 속도) 가정: 시속 60km에서 약 1.8초 만에 멈춤 = 약 0.95g 감속 (계산)