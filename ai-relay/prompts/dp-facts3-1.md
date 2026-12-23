당신은 과학·공학·의학 사실 검토자입니다. 아래는 한국어 교육용 쇼츠의 제목·설명·화면 자막·사실 목록입니다.
역할은 '사실 오류'만 찾기입니다. 문장 다듬기·새 내용 추가는 하지 마세요. 계산식은 값만 확인하세요.
1. 틀린 사실: 편 id, 해당 문장, 무엇이 맞는지, 근거.
2. 너무 단순화해서 시청자가 잘못 알게 될 문장도 같은 형식으로.
3. 문제 없으면 빈 목록.
답은 한국어로, JSON 하나만: {"<편 id>": {"errors": [], "misleading": []}, ...}

## ep020-lungs: 숨은 어떻게 들어올까? (숨쉬기·폐 원리)
제목: 숨은 어떻게 들어올까? 폐는 스스로 못 부푼다 | 원리 #15
설명:
다음 편: 에스컬레이터 계단은 어디로 사라질까? (원리 #16)
숨을 들이쉴 때 일하는 건 폐가 아니라 가슴입니다. 가슴 바닥의 둥근 근육 '횡격막'이 수축하면 아래로 내려가며 납작해지고, 갈비사이근이 갈비뼈를 위·앞으로 들어 올려 가슴 속 공간이 커져요.
폐는 가슴막(흉막)으로 가슴벽에 붙어 있어서 같이 끌려 커지고, 부피가 커지면 압력이 내려갑니다(보일의 법칙). 폐 속 압력이 바깥 공기보다 낮아지면 공기가 코·입 → 기관 → 기관지 → 세기관지를 지나 허파꽈리까지 밀려 들어와요.
허파꽈리는 약 4억 8천만 개, 다 펼치면 약 70m²나 됩니다. 쉴 때 한 번에 들어오는 공기는 약 500mL예요.
쉴 때 내쉬는 숨은 근육을 거의 쓰지 않아요. 근육이 힘을 빼면 늘어났던 폐가 고무줄처럼 오므라들며(탄성 반동) 공기가 나갑니다.
(기관지에는 굵기를 조절하는 민무늬근이 있지만, 폐를 부풀리는 근육은 폐 안에 없어요.)
HOW DO WE BREATHE?
The diaphragm contracts and flattens while the intercostal muscles lift the ribs, so the chest gets bigger. The lungs, held to the chest wall by the pleura, are pulled open; their pressure drops below the air outside (Boyle's law) and air flows in through the trachea, bronchi and bronchioles to about 480 million alveoli. At rest, breathing out is mostly passive elastic recoil.
이해를 돕기 위해 단순화한 그림입니다(횡격막 움직임은 잘 보이게 조금 키움). 의학적 조언이 아닙니다. Simplified visuals for education, not medical advice.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 쉴 때 숨 1번 약 4초] 숨은 어떻게 들어올까?
- [가슴 속 구조 앞에서 자른 모습 · 실제 비율(cm)] 갈비뼈 우리 안에 폐 두 개
- [가슴 속 구조 앞에서 자른 모습 · 실제 비율(cm)] 바닥엔 둥근 근육 횡격막
- [들숨 오른쪽 폐 세로 단면 · 화면 1.4배 빠르게] 횡격막이 수축해 아래로 납작!
- [들숨 오른쪽 폐 세로 단면 · 화면 1.4배 빠르게] 갈비뼈는 위·앞으로 가슴이 커진다
- [반전 폐 스스로는 못 움직인다] 반전! 폐에는 부풀릴 근육이 없다
- [반전 폐 스스로는 못 움직인다] 가슴벽에 붙어서 끌려 커질 뿐
- [보일의 법칙 부피 ↑ → 압력 ↓] 가슴이 커지면 폐 속 압력 ↓
- [보일의 법칙 부피 ↑ → 압력 ↓] 바깥보다 낮아서 공기가 밀려 들어옴
- [확대 기관 → 기관지 → 세기관지 → 허파꽈리] 기관이 둘로, 또 둘로 나뭇가지처럼 갈라져
- [확대 기관 → 기관지 → 세기관지 → 허파꽈리] 끝엔 허파꽈리 약 4억 8천만 개!
- [확대 기관 → 기관지 → 세기관지 → 허파꽈리] 다 펼치면 약 70m²
- [날숨 쉴 때는 근육 힘 OFF] 내쉴 땐 힘만 빼면 폐가 알아서 오므라듦
- [날숨 쉴 때는 근육 힘 OFF] 숨 쉬는 주인공은 폐가 아니라 가슴!
사실 목록:
- 쉴 때 어른의 숨 쉬는 횟수는 1분에 12~20번 (출처: https://www.lung.org/blog/respiratory-rate-vital-signs; 계산: None)
- 하루 약 2만 번 숨 쉰다(1분 14번 기준, 12~20번이면 약 1.7만~2.9만 번) (출처: 계산; 계산: 14*60*24)
- 실제 속도 구간: 숨 1번 4초 = 1분 15번 (출처: 계산; 계산: 60/4)
- 설명 구간: 숨 1번 = 1마디(84bpm) 2.86초 → 실제(4초)보다 화면 1.4배 빠르게 (출처: 계산; 계산: 4/(60/84*4))
- 들숨: 횡격막이 수축해 아래로 내려가고 바깥갈비사이근도 가슴을 키워, 가슴 속 압력이 내려가 공기가 들어온다 (출처: https://en.wikipedia.org/wiki/Thoracic_diaphragm; 계산: None)
- 보일의 법칙: 닫힌 공간에서 압력과 부피는 반비례 → 가슴이 커지면 압력이 바깥보다 낮아져 공기가 밀려 들어옴 (출처: https://openstax.org/books/biology-ap-courses-2e/pages/30-3-breathing; 계산: None)
- 폐는 가슴막으로 가슴벽에 붙어 가슴벽이 움직이면 따라 움직이고, 쉴 때 날숨은 폐 탄성으로 저절로(수동적) 일어난다 (출처: https://pressbooks.lib.vt.edu/pulmonaryphysiology/?p=27; 계산: None)
- 쉴 때 날숨은 수동적이며 내쉬려고 수축하는 근육이 없다(탄성 반동) (출처: https://openstax.org/books/biology-2e/pages/39-3-breathing; 계산: None)
- 허파꽈리 약 4억 8천만 개(Ochs 2004, 어른 6명 범위 2.74억~7.9억) (출처: https://pmc.ncbi.nlm.nih.gov/articles/PMC3386788; 계산: None)
- 허파꽈리 가스 교환 면적 약 70~80m², 허파꽈리 지름 약 0.2~0.5mm (출처: https://en.wikipedia.org/wiki/Pulmonary_alveolus; 계산: None)
- 쉴 때 한 번 숨에 약 500mL(1회 호흡량) (출처: https://en.wikipedia.org/wiki/Tidal_volume; 계산: None)
- 쉴 때 1분에 들고 나는 공기 약 7.5L(1분 15번 × 500mL) (출처: 계산; 계산: 15*0.5)
- 오른쪽 폐는 3엽, 왼쪽 폐는 2엽(심장 자리) (출처: https://en.wikipedia.org/wiki/Lung; 계산: None)

## ep021-escalator: 에스컬레이터 원리
제목: 에스컬레이터 계단은 어디로 사라질까? | 원리 #16
설명:
다음 원리: 차단기는 왜 '탁' 내려갈까?
에스컬레이터 계단은 사라지지 않습니다. 계단 53개가 사슬(스텝 체인) 고리 하나에 줄줄이 붙어 있어요.
꼭대기 기계실의 모터가 구동 스프로킷(톱니바퀴)을 돌려 체인을 감습니다. 속도는 보통 1초에 0.5m.
계단마다 바퀴가 2쌍입니다. 앞바퀴(체인 롤러)는 체인에 붙어 끌려가고, 뒷바퀴는 따로 놓인 둘째 선로를 탑니다. 두 선로의 높이 차가 계단을 늘 수평으로 지켜요.
위층에 다다르면 뒷바퀴 선로가 내려가 계단이 납작한 바닥이 되고, 콤 플레이트 밑으로 들어간 뒤 스프로킷을 돌며 통째로 뒤집혀 바닥 밑을 거꾸로 달려 내려갑니다.
손잡이도 같은 모터로 돌아 계단과 같은 속도로 움직입니다.
HOW AN ESCALATOR WORKS
53 steps ride one loop chain pulled by a sprocket at the top. Two wheel pairs on two tracks keep each step level; at the landings the trailing track drops, the steps flatten, slide under the comb plate, flip around the sprocket and ride back upside down.
이해를 돕기 위해 단순화한 그림입니다(층 높이 3m 예시, 계단 옆 프레임 단순화). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 0.5m/s · 30° · 폭 1m] 계단은 어디로 사라질까?
- [1/1.4 속도 절개도 · 층 높이 3m] 계단 53개가 사슬 고리에 줄줄이
- [1/1.4 속도 절개도 · 층 높이 3m] 꼭대기 모터가 톱니바퀴로 감는다
- [1/2.8 속도 계단 바퀴 확대] 계단마다 바퀴 2쌍 선로도 2줄
- [1/2.8 속도 계단 바퀴 확대] 두 선로 높이 차가 계단을 수평으로
- [1/2.8 속도 위층 도착 구간] 꼭대기에선 뒷바퀴 선로가 쑥 내려가
- [1/2.8 속도 위층 도착 구간] 계단이 납작한 바닥으로 변신!
- [1/1.4 속도 바닥 밑 · 스프로킷] 반전! 계단은 통째로 뒤집혀
- [1/1.4 속도 바닥 밑 · 스프로킷] 바닥 밑으로 거꾸로 돌아간다
- [1/1.4 속도 손잡이 · 같은 모터] 손잡이도 같은 모터 계단과 같은 속도
- [1/1.4 속도 손잡이 · 같은 모터] 폭 1m면 1시간에 6,000명을 나른다
- [1/1.4 속도 보이는 계단 vs 숨은 계단] 계단 53개 중 31개는 늘 숨어 있다
사실 목록:
- 에스컬레이터 경사 27.3°·30°·35°, 속도 0.5·0.65·0.75m/s, 폭 600·800·1000mm, 평평한 계단 2~4개, 꺾임 반지름 위·아래 1.0m(0.5m/s) (출처: https://www.kone.co.uk/Images/Escalator%20planning%20guide%20GBIR_tcm45-86614.pdf; 계산: None)
- 폭 1000mm, 0.5m/s면 1시간에 6,000명 (출처: https://www.kone.co.uk/Images/Escalator%20planning%20guide%20GBIR_tcm45-86614.pdf; 계산: None)
- 계단 깊이 400mm가 보통 (출처: https://elevatorworld.com/?p=32784; 계산: None)
- 트러스 깊이 1050mm, 꺾임 반지름 1050mm(평평한 계단 2개), 체인 롤러 지름 75mm (출처: https://www.tkelevator.com/media/usa_canada/products_4/product_brochures/escalator_movingwalk_planningguide.pdf; 계산: None)
- 모터가 꼭대기 구동 기어로 체인 고리를 돌리고, 계단마다 바퀴 2쌍이 다른 선로를 타 늘 수평, 끝에서 납작해짐, 손잡이도 같은 모터·같은 속도 (출처: https://science.howstuffworks.com/transport/engines-equipment/escalator1.htm; 계산: None)
- 계단 한 칸(400mm)이 지나가는 시간(0.5m/s) (출처: 계산; 계산: 0.4/0.5)
- 30° 경사에서 단 높이(체인 400mm × sin30°) (출처: 계산; 계산: 400*0.5)
- 경사에서 뒷바퀴 선로가 체인 선로보다 높은 정도(그림: 뒷바퀴는 체인 롤러에서 뒤로 280mm·아래로 100mm, tan30°=1/√3) (출처: 계산; 계산: 280/3**0.5-100)
- 구동 스프로킷 반지름(16이빨, 체인 피치 400/3mm) (출처: 계산; 계산: 16*(400/3)/(2*3.14159265))
- 고리 하나의 계단 수(그림: 층 높이 3m, 고리 길이 21,200mm) (출처: 계산; 계산: 21200/400)
- 보이는 계단 수(아래 콤~위 콤 8,677mm) (출처: 계산; 계산: 8677/400)
- 바닥 밑에 숨은 계단 수(약 31개) (출처: 계산; 계산: 53-8677/400)
- 느린 화면 1/1.4 속도(한 칸 = 2박, 108bpm) (출처: 계산; 계산: (2*60/108)/0.8)
- 느린 화면 1/2.8 속도(한 칸 = 4박, 108bpm) (출처: 계산; 계산: (4*60/108)/0.8)

## ep008-breaker: 배선용 차단기(MCB)·누전차단기 원리
제목: 차단기는 왜 '탁' 내려갈까? 8.3ms의 비밀 | 원리 #17
설명:
다음 원리: 전자레인지 가운데는 왜 차가울까?
배선용 차단기(MCB) 속에는 전기를 끊는 장치가 두 개 있어요.
과부하(전기를 너무 많이 오래 씀): 전류가 바이메탈을 데우면, 잘 늘어나는 금속과 덜 늘어나는 금속이 붙어 있어 천천히 휩니다. 휜 끝이 트립 바를 밀어 걸쇠가 풀리면 스프링이 접점을 '탁' 엽니다. 규격상 정격의 1.45배가 흐르면 1시간 안에 끊어야 해요.
단락(합선): 전류가 순식간에 커지면 코일이 자석이 되어 플런저를 끌어당기고, 핀이 접점을 쳐서 바로 엽니다. C형은 정격의 5~10배, B형은 3~5배에서 순간 동작.
반전: 접점이 떨어져도 전기는 불꽃(아크)으로 계속 흐릅니다. 소호실 철판 10장이 아크를 작은 불꽃 11개로 쪼개 식히고, 첫 반 주기(60Hz면 8.3ms)가 끝나기 전에 전류를 0으로 만듭니다. 손잡이는 그다음에 내려가요.
누전차단기는 영상변류기(ZCT)로 들어간 전류와 나온 전류의 차이를 봅니다. 감전 방지용은 30mA 이하, 0.03초 이내에 끊는 고감도 고속형을 씁니다.
HOW A CIRCUIT BREAKER WORKS
Overload: a bimetal strip heats, bends and releases the latch. Short circuit: a coil yanks a plunger that knocks the contacts open; splitter plates chop and cool the arc before the first half-cycle ends (8.3 ms at 60 Hz). RCD: a core-balance CT trips on a 30 mA difference.
이해를 돕기 위해 단순화한 그림입니다(부품 배치는 제조사마다 다르고, 전류 곡선은 모양 예시). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 배선용 차단기 · 폭 18mm] 합선 땐 8.3ms '탁!' 왜 내려갈까?
- [반으로 자르면 절개도 · 실제 비율(88 x 69mm)] 반으로 잘라 보면 전기 길은 딱 한 줄
- [반으로 자르면 절개도 · 실제 비율(88 x 69mm)] 길 위에 지키는 장치가 세 개
- [최대 1,100배 빠르게 과부하 · 1시간을 3초로] 과부하: 전기를 너무 많이 오래 쓰면
- [최대 1,100배 빠르게 과부하 · 1시간을 3초로] 바이메탈이 데워져 휘다가 '탁!'
- [ 단락(합선) · 0~4.2ms] 합선! 전류 폭증 코일이 자석이 된다
- [ 단락(합선) · 0~4.2ms] 반전! 떨어져도 불꽃으로 흐른다
- [ 소호실 · 4.2~8.3ms] 소호실 철판이 불꽃을 잘게 쪼갠다
- [ 소호실 · 4.2~8.3ms] 8.3ms 전에 0A, 손잡이는 그다음 '탁'
- [누전차단기 영상변류기(ZCT) · 들어간 전류 vs 나온 전류] 누전차단기는 들어간 = 나온 전류?
- [누전차단기 영상변류기(ZCT) · 들어간 전류 vs 나온 전류] 30mA만 새도 0.03초 안에 끊는다
- [정리 과부하 · 단락 · 누전] 과부하는 열로 합선은 자석으로
- [정리 과부하 · 단락 · 누전] 누전은 차이로 그래서 '탁!'
사실 목록:
- 차단기 1모듈 폭 18mm(17.5 + 0.5mm) (출처: https://support.industry.siemens.com/cs/attachments/109482304/MiniatureCircuitBreakers_primer_EN_201601250852395217.pdf; 계산: None)
- 1극 차단기 치수 예: 폭 17.5 x 높이 88 x 깊이 69mm(ABB S201) (출처: https://onninen.fi/en/abb-dvargbrytare-s201-c16/p/ABY027; 계산: None)
- 과부하는 바이메탈(느림), 단락은 코일·솔레노이드(빠름)가 끊음. 순간 트립 B 3~5배, C 5~10배, D 10~20배 (출처: https://library.e.abb.com/public/b5acf03b2a1f42e3b08ed2fc27672c30/What%20you%20need%20to%20know%20about%20MCB%20trip%20curves.pdf; 계산: None)
- IEC 60898-1: 1.13배는 1시간 동안 안 끊김, 1.45배는 1시간 안에 끊김 (출처: https://www.se.com/us/en/faqs/FA369327; 계산: None)
- 한류형 차단기는 첫 반파의 0점 전에 전류를 끊고, 아크는 소호실에서 여러 작은 아크로 나뉘어 아크 전압이 커짐(전체 몇 ms) (출처: https://support.industry.siemens.com/cs/attachments/109482304/MiniatureCircuitBreakers_primer_EN_201601250852395217.pdf; 계산: None)
- 60Hz 반 주기 = 8.33ms (출처: 계산; 계산: 1000/(2*60))
- 단락 화면 1/1,047 속도(반 주기 8.33ms를 16박에, 110bpm) (출처: 계산; 계산: (16*60/110)/(1/120))
- 과부하 화면: 최대 1시간을 6박(3.27초)에 → 최대 1,100배 빠르게 (출처: 계산; 계산: 3600/(6*60/110))
- 철판 10장이 아크를 11조각으로 나눔 (출처: 계산; 계산: 10+1)
- 누전차단기: 영상변류기가 전류 불평형을 감지, 감전 방지용은 정격감도전류 30mA 이하·동작시간 0.03초 이내(고감도 고속형) (출처: https://www.itwiki.kr/w/%EB%88%84%EC%A0%84%EC%B0%A8%EB%8B%A8%EA%B8%B0; 계산: None)
- 화면 예시: 20A 중 30mA가 새면 나오는 전류 19.97A (출처: 계산; 계산: 20-0.03)

## ep022-microwave: 전자레인지 가운데는 왜 차가울까? (마그네트론·유전 가열·정지파 원리)
제목: 전자레인지 가운데는 왜 차가울까? 1초 24.5억 번 | 원리 #18
설명:
다음 편: 지퍼는 어떻게 맞물릴까? (원리 #19)
전자레인지 옆칸의 마그네트론이 2.45GHz 전파를 만들고, 금속 통로(도파관)가 그 전파를 금속 상자(조리실) 안으로 보냅니다.
전기장은 1초에 24.5억 번 방향을 왕복해요. 물 분자는 한쪽이 -, 한쪽이 + 인 막대(극성 분자)라서 전기장을 따라 계속 돌려지고, 이웃 분자와 비비며 열이 납니다. 이것을 유전 가열이라고 해요. 흔히 말하는 '물의 공명'이 아닙니다.
벽에 튕긴 전파가 겹치면 제자리에서 출렁이는 정지파가 생겨, 약 6cm(파장 12.2cm의 절반)마다 뜨거운 곳과 차가운 곳이 생깁니다. 접시를 멈추고 초콜릿을 넣으면 녹은 자국 간격으로 볼 수 있어요. 그래서 회전 접시가 음식을 돌려 골고루 데웁니다.
문 창의 금속 그물 구멍은 약 1mm라 12cm 전파는 빠져나가지 못하고, 훨씬 작은 빛은 통과해서 안이 보입니다.
전파는 음식 겉에서 몇 cm 안에서 대부분 흡수돼요(물은 약 1.4cm, USDA는 음식에 따라 2.5~3.8cm). 가운데는 겉의 열이 번져 와야 데워지기 때문에 차갑게 남기 쉽습니다. 중간에 저어 주고, 꺼낸 뒤 3분쯤 기다리세요.
WHY IS THE MIDDLE OF MICROWAVED FOOD COLD?
A magnetron makes 2.45 GHz waves; a waveguide feeds them into the metal box. The field flips 2.45 billion times a second and drags polar water molecules around: dielectric heating, not resonance. Reflections form standing waves with hot spots about 6 cm apart, so the turntable moves the food through them. The 1 mm door holes block 12 cm waves but let light through. Waves are absorbed within about a centimetre or two of the surface, so the center heats only by conduction: stir and let it stand.
이해를 돕기 위해 단순화한 그림입니다(비율은 실제 크기 기준 근사, 정지파는 한 줄로 단순화). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 2.45GHz · 전자레인지 절개도] 1초에 24.5억 번 물을 흔든다
- [실제 속도 2.45GHz · 전자레인지 절개도] 그런데 가운데는 왜 차가울까?
- [구조 모서리를 잘라 본 모습 · 실제 비율] 핵심 부품 넷 전파·길·상자·접시
- [1/28억 속도 2.45GHz를 느리게 · 한 박 = 반 주기] 마그네트론이 2.45GHz 전파 발사
- [1/28억 속도 2.45GHz를 느리게 · 한 박 = 반 주기] 도파관을 따라 상자 안으로 쏙
- [1/28억 속도 음식 속 물 분자 확대] 물 분자는 한쪽 -, 한쪽 + 인 막대
- [1/28억 속도 음식 속 물 분자 확대] 전기장이 뒤집히면 분자도 휙 돈다
- [1/28억 속도 음식 속 물 분자 확대] 반전! 공명이 아니라 흔들어 비비는 열
- [접시 멈추면? 초콜릿 실험 · 벽에 튕긴 전파가 겹침] 튕긴 전파가 겹쳐 멈춘 물결이 된다
- [접시 멈추면? 초콜릿 실험 · 벽에 튕긴 전파가 겹침] 6cm마다 뜨겁고 그 사이는 차갑다
- [회전 접시 뜨거운 곳은 그대로, 음식이 돈다] 그래서 접시가 돈다 뜨거운 곳 골고루
- [문 그물망 문을 옆에서 자른 모습] 문 구멍은 약 1mm 12cm 전파는 막힘
- [문 그물망 문을 옆에서 자른 모습] 빛은 아주 작아서 통과! 안이 보인다
- [가운데는? 밥 한 공기 단면 · 온도] 전파는 겉 약 1.4cm까지만
- [가운데는? 밥 한 공기 단면 · 온도] 가운데는 열이 번져 와야 데워짐
- [가운데는? 밥 한 공기 단면 · 온도] 그래서 저어 주고 3분 기다리기!
사실 목록:
- 가정용 전자레인지는 2,450MHz(2.45GHz)로 동작 → 전기장이 1초에 24.5억 번 왕복 (출처: https://hyperphysics.gsu.edu/hbase/Waves/mwoven.html; 계산: 2.45e9/1e8)
- 2.45GHz의 파장 약 12.2cm (빛의 속도 ÷ 주파수) (출처: https://edisciplinas.usp.br/pluginfile.php/4638836/mod_resource/content/1/Michael_Vollmer_2004_Phys._Educ._39_006.pdf; 계산: 299792458/2.45e9*100)
- 느린 화면: 한 주기(1/2.45GHz = 0.41ns)를 2박(1.154초)으로 → 약 1/28억 속도 (출처: 계산; 계산: (2*60/104)/(1/2.45e9))
- 전자레인지 가열의 주된 원리는 유전 가열: 물 분자의 쌍극자가 전기장 따라 방향을 바꾸는 데 에너지가 쓰임 (출처: https://hyperphysics.gsu.edu/hbase/Waves/mwoven.html; 계산: None)
- 물의 흡수(ε2) 최대는 약 20GHz 근처. 2.45GHz는 공명이 아니라 음식 전체에서 흡수되도록 고른 낮은 주파수 (출처: https://edisciplinas.usp.br/pluginfile.php/4638836/mod_resource/content/1/Michael_Vollmer_2004_Phys._Educ._39_006.pdf; 계산: None)
- 정지파의 배(antinode)·마디(node) 때문에 어떤 곳은 타고 어떤 곳은 차가움, 회전 접시가 음식을 뜨거운 곳 안팎으로 옮김 (출처: https://edisciplinas.usp.br/pluginfile.php/4638836/mod_resource/content/1/Michael_Vollmer_2004_Phys._Educ._39_006.pdf; 계산: None)
- 뜨거운 곳 간격 = 반 파장 약 6.1cm (출처: 계산; 계산: 299792458/2.45e9*100/2)
- 문 금속 그물 구멍 지름 약 1mm (그물 구멍은 전파 파장보다 훨씬 작음) (출처: https://hyperphysics.gsu.edu/hbase/Waves/mwoven.html; 계산: None)
- 전파 12.2cm는 구멍 1mm보다 약 122배 큼 (출처: 계산; 계산: 122/1)
- 보이는 빛의 파장은 약 400~700nm(0.0004~0.0007mm)라 구멍을 통과 (출처: https://en.wikipedia.org/wiki/Light; 계산: None)
- 25°C 물에서 2.45GHz 전파의 침투 깊이 약 1.4cm (출처: https://hyperphysics.gsu.edu/hbase/Waves/mwoven.html; 계산: None)
- USDA: 전파는 음식 속 1~1.5인치(약 2.5~3.8cm)까지 들어가고, 두꺼운 음식의 가운데는 바깥 열의 전도로 익음. 저어 주고 최소 3분 기다리기 (출처: https://www.fsis.usda.gov/es/node/3532; 계산: 1*2.54)
- 전자레인지 조리실 크기 조사: 28~35 x 27~33 x 17~21cm. 그림은 29 x 29.5 x 19cm(약 16L) (출처: https://edisciplinas.usp.br/pluginfile.php/4638836/mod_resource/content/1/Michael_Vollmer_2004_Phys._Educ._39_006.pdf; 계산: 29*29.5*19/1000)
- 도파관 WR-340 안쪽 86.36 x 43.18mm, 2.45GHz에서 관 속 파장 약 17.3cm (출처: https://everythingrf.com/tech-resources/waveguides-sizes/wr340; 계산: 12.24/(1-(12.24/17.272)**2)**0.5)
- 회전 접시: 영상 27.7초 동안 2바퀴(약 4.3rpm)로 그림 (출처: 계산; 계산: 2/(12*4*60/104)*60)

## ep023-zipper: 지퍼 원리
제목: 지퍼는 어떻게 맞물릴까? 혹이 홈에 쏙 | 원리 #19
설명:
다음 원리: 펌프 한 번에 비누가 나오는 원리
지퍼 이빨은 그냥 붙어 있는 게 아닙니다. 이빨마다 위쪽에 볼록한 혹, 아래쪽에 오목한 홈이 있어요.
양쪽 테이프의 이빨은 서로 엇갈려 있고, 슬라이더 속 Y자 통로가 두 줄을 비스듬히 모아 줍니다.
비스듬히 벌어진 틈으로 혹이 반대쪽 '윗 이빨'의 홈에 쏙 들어가고, 줄이 곧게 펴지면 꽉 물려 옆으로 당겨도 안 빠집니다.
슬라이더를 내리면 가운데 쐐기(다이아몬드)가 이빨 사이를 파고들어 하나씩 쪼갭니다. 위 멈춤쇠 2개, 아래 멈춤쇠 1개가 슬라이더가 빠지지 않게 막아요.
지퍼가 벌어지는 가장 흔한 원인은 닳거나 벌어진 슬라이더 — 이빨을 충분히 눌러 주지 못해서예요.
기디언 선드백이 1917년 특허(미국 1,219,881)로 낸 이 모양이 지금도 그대로 쓰입니다.
HOW A ZIPPER WORKS
Every tooth has a bump on top and a hollow underneath. The slider's Y-channel brings the two staggered rows together at an angle so each bump nests into the hollow of the tooth above; straightened, they lock. Pulling down, the wedge pries them apart.
이해를 돕기 위해 단순화한 그림입니다(#5 금속 지퍼, 이빨 간격 3mm·당기는 속도 1초에 25cm는 그림 가정). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 #5 금속 지퍼 · 폭 6mm] 지퍼는 어떻게 맞물릴까?
- [확대 · 이빨 1개 황동 이빨 · 3mm 간격] 테이프 2줄에 이빨이 엇갈려 박힘
- [확대 · 이빨 1개 황동 이빨 · 3mm 간격] 이빨마다 위엔 혹 아래엔 오목한 홈
- [ 슬라이더 앞판을 잘라낸 그림] Y자 통로가 두 줄을 비스듬히
- [ 슬라이더 앞판을 잘라낸 그림] 박마다 하나씩 딱! 딱! 맞물림
- [ 맞물리는 곳 크게] 혹이 윗 이빨의 홈 속으로 쏙!
- [ 맞물리는 곳 크게] 곧게 펴지면 옆으로 안 빠진다
- [반전 양옆으로 잡아당기면?] 옆으로 당기면 절대 안 열린다
- [반전 양옆으로 잡아당기면?] 여는 건 딱 하나 슬라이더 쐐기
- [ 슬라이더를 내리면] 내리면 쐐기가 이빨을 쪼갠다
- [실제 속도 끝까지 올리고 내리면] 위엔 멈춤쇠 2개 아래엔 1개
- [ 고장 원인 1위] 슬라이더가 벌어지면 덜 눌려서 쩍!
- [ 고장 원인 1위] 고장 원인 1위 닳은 슬라이더
- [1917 → 지금 선드백 특허 1,219,881] 1917년 선드백 특허 지금도 같은 원리
- [1917 → 지금 선드백 특허 1,219,881] YKK는 1초에 지퍼 약 222개
사실 목록:
- 선드백의 'Separable fastener' 미국 특허 1,219,881, 1917년 3월 20일 등록 (출처: https://en.wikipedia.org/wiki/Zipper; 계산: None)
- 이빨마다 돌기(혹)와 오목한 홈이 있어 혹이 옆 이빨 홈에 들어가 물림, 슬라이더의 Y자 통로가 이빨을 맞물리거나 떼어 냄 (출처: https://en.wikipedia.org/wiki/Zipper; 계산: None)
- 위 멈춤쇠 2개는 슬라이더가 빠지는 것을, 아래 멈춤쇠 1개는 두 쪽이 더 갈라지는 것을 막음 (출처: https://en.wikipedia.org/wiki/Zipper; 계산: None)
- 닳거나 휜 슬라이더가 이빨을 충분히 누르지 못하는 것이 안 닫히는 가장 흔한 원인 (출처: https://en.wikipedia.org/wiki/Zipper; 계산: None)
- #5 지퍼는 맞물린 체인 폭 5.5~7.0mm 등급(JIS Medium) → 그림은 6.0mm (출처: https://ykkamericas.com/wp-content/uploads/2021/10/FasteningCatalogue_update20220120.pdf; 계산: None)
- YKK는 1년에 지퍼 약 70억 개를 만든다 (출처: https://www.smithsonianmag.com/smart-news/one-japanese-company-makes-half-worlds-zippers-180956482/; 계산: None)
- YKK는 1초에 지퍼 약 222개(1년 70억 개 ÷ 1년의 초) (출처: 계산; 계산: 7e9/(365*24*3600))
- 1초에 25cm로 당기면(가정) 1.5mm마다 한 번 물림 = 한 번에 0.006초 (출처: 계산; 계산: 1.5/250)
- 1초에 25cm면 이빨 약 167번 물림 (출처: 계산; 계산: 250/1.5)
- 느린 화면 1/89 속도(물림 4번 = 4박, 112bpm) (출처: 계산; 계산: (4*60/112)/(4*1.5/250))
- 그림 지퍼 45mm에 이빨 30개(한 줄 3mm 간격 × 2줄) (출처: 계산; 계산: 2*45/3)

## ep024-soap-pump: 펌프 한 번에 비누가 나오는 원리 (로션·물비누 디스펜서 펌프)
제목: 비누 펌프는 어떻게 짜낼까? 한 번에 약 2mL | 원리 #20
설명:
다음 편: 재봉틀은 실을 어떻게 묶을까? (원리 #21)
로션·물비누 펌프 속은 작은 주사기예요. 펌프 머리 아래로 속 빈 줄기(스템)가 내려가고, 그 끝에 피스톤과 스프링이 들어 있는 원통(하우징)이 있습니다. 문(밸브)은 두 개: 원통 바닥의 구슬 밸브, 그리고 피스톤과 줄기 머리 사이의 위 문이에요.
누르면 아래 구슬이 바닥 구멍을 꽉 막고, 위 문이 열리면서 방 속 비누가 줄기를 타고 노즐로 밀려 나갑니다. 피스톤 지름 12mm, 행정 16mm라면 한 번에 약 1.8mL예요.
손을 떼면 스프링이 피스톤을 밀어 올리고 위 문은 닫혀요. 방이 넓어지며 압력이 낮아지니 구슬이 들리고, 빨대(딥튜브)로 새 비누가 빨려 올라와 방을 채웁니다. 반전: 비누는 누를 때가 아니라 뗄 때 들어와요.
구슬이 없으면 누를 때 비누가 빨대로 도로 내려가 버려요. 지름 4mm 구슬 하나가 길을 한 방향으로 만듭니다. 새 펌프는 처음에 방에 공기만 있어서 몇 번 눌러야(마중 펌핑) 비누가 나오고, 비누가 빨대 끝보다 낮아지면 공기만 쉭쉭 빨아들여요.
HOW DOES A SOAP PUMP WORK?
Pressing seals the bottom ball valve and opens the stem valve, so the chamber pushes about 1.8 mL out of the nozzle. Releasing, the spring lifts the piston, the stem valve closes, and the low pressure lifts the ball and sucks new soap up the dip tube.
이해를 돕기 위해 단순화한 그림입니다(비율은 실제 크기 기준 근사). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 로션 펌프 절개도 · 실제 비율] 펌프 한 번에 약 2mL 쭉!
- [구조 반으로 자른 펌프] 속은 작은 주사기 + 문이 두 개
- [1/5 속도 누를 때 · 행정 16mm] 누르면 아래 구슬이 쾅! 문을 닫고
- [1/5 속도 누를 때 · 행정 16mm] 방 속 비누가 노즐로 밀려 나감
- [1/5 속도 손을 뗄 때] 손을 떼면 스프링이 탁!
- [1/5 속도 손을 뗄 때] 빈 방이 비누를 쭉 빨아올린다
- [확대 문 두 개 · 박마다 번갈아] 누를 땐 위 문만 열린다
- [확대 문 두 개 · 박마다 번갈아] 뗄 땐 아래 구슬만 들린다
- [반전 구슬을 빼 보면] 반전! 구슬이 없으면 비누가 도로 내려감
- [반전 구슬을 빼 보면] 4mm 구슬 하나가 길을 한쪽으로!
- [새 펌프 처음엔 방에 공기만] 새 펌프는 처음에 공기만 푹
- [새 펌프 처음엔 방에 공기만] 두세 번 눌러야 비누가 꽉 찬다
- [양 계산 피스톤 지름 12mm · 행정 16mm] 원기둥 부피 = 약 1.8mL
- [양 계산 피스톤 지름 12mm · 행정 16mm] 250mL 한 통이면 약 138번 펌프
- [끝물 병 바닥 확대] 비누가 빨대 끝보다 낮아지면 쉭쉭!
- [끝물 병 바닥 확대] 그래서 빨대는 바닥까지 닿게
- [정리 한 번 = 밀기 + 빨기] 누를 땐 밀어내고 뗄 땐 빨아올린다
- [정리 한 번 = 밀기 + 빨기] 구슬 하나로 한 방향 길!
사실 목록:
- 로션 펌프는 펌프 머리, 뚜껑, 하우징, 스템·피스톤·스프링·구슬, 딥튜브로 이루어지고, 놓으면 스프링이 피스톤을 되돌리며 구슬이 들려 비누가 딥튜브로 올라오고, 구슬이 다시 앉아 역류를 막는다. 큰 펌프는 마중 펌핑이 여러 번 필요 (출처: https://www.oberk.com/packaging-crash-course/whats-inside-a-lotion-pump; 계산: None)
- 일반 로션 펌프 토출량은 한 번에 0.5~4mL (출처: https://www.oberk.com/packaging-crash-course/pump-output-consistency; 계산: None)
- 시판 로션 펌프 도면: 구슬 지름 4.0mm, 딥튜브 바깥 5.3mm(두께 0.7mm) (출처: https://cdn.shopify.com/s/files/1/0010/1502/1627/files/Stock_White_Lotion_Pump_for_Aluminum_Bottles_Technical_Drawing.pdf; 계산: None)
- 그림의 펌프: 피스톤 지름 12mm, 행정 16mm → 한 번 약 1.8mL(28-410 표준 펌프의 1.8~2mL급) (출처: 계산; 계산: 3.1416*6**2*16/1000)
- 250mL 한 통 ÷ 1.81mL ≈ 138번 (출처: 계산; 계산: 250/1.81)
- 실제 누름 약 0.5초를 4박(2.5초)으로 보여 줌 → 1/5 속도 (출처: 계산; 계산: (4*60/96)/0.5)
- 그림의 병 안지름 49mm, 몸통 약 125mm → 약 236mL (출처: 계산; 계산: 3.1416*24.5**2*125/1000)
