당신은 과학·공학·의학 사실 검토자입니다. 아래는 한국어 교육용 쇼츠의 제목·설명·화면 자막·사실 목록입니다.
역할은 '사실 오류'만 찾기입니다. 문장 다듬기·새 내용 추가는 하지 마세요. 계산식은 값만 확인하세요.
1. 틀린 사실: 편 id, 해당 문장, 무엇이 맞는지, 근거.
2. 너무 단순화해서 시청자가 잘못 알게 될 문장도 같은 형식으로.
3. 문제 없으면 빈 목록.
답은 한국어로, JSON 하나만: {"<편 id>": {"errors": [], "misleading": []}, ...}

## ep025-sewing: 재봉틀(본봉) 원리
제목: 재봉틀은 실을 어떻게 묶을까? 1초에 14땀 | 원리 #21
설명:
다음 원리: 제트엔진은 어떻게 비행기를 밀까?
가정용 재봉틀은 1분에 약 850땀, 1초에 14번 꿰맵니다(Brother NV180 최고 속도).
바늘이 윗실을 천 아래로 데려가고, 살짝 올라올 때 바늘 옆에 실 고리가 부풉니다.
그 순간 아래의 회전 고리 끝이 실 고리를 낚아채 밑실 북(보빈) 둘레를 통째로 한 바퀴 돌립니다.
실채기가 윗실을 당기면 윗실이 밑실을 감싼 채 올라와, 두 실이 천 한가운데서 엇걸립니다. 그래서 이름이 본봉(록스티치)이에요.
바늘이 천 밖에 있을 때 톱니(피드 독)가 올라와 천을 한 땀(그림은 2.5mm)만큼 밀고, 노루발이 위에서 눌러 줍니다.
반전: 바늘은 매듭을 묶지 않아요. 고리가 실을 북째로 한 바퀴 돌릴 뿐입니다. 고리는 한 땀에 2바퀴 돕니다.
HOW A SEWING MACHINE WORKS
The needle carries the top thread down; as it rises a loop forms. The rotary hook catches that loop and swings it around the whole bobbin, then the take-up pulls the two threads into a lock in the middle of the cloth. The needle never ties a knot.
이해를 돕기 위해 단순화한 그림입니다(수평 회전 고리 방식, 바늘 오르내림 25mm·고리 지름 약 25mm·땀 길이 2.5mm는 그림 가정). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 가정용 재봉틀 · 1분 850땀] 재봉틀은 1초에 14번 꿰맨다
- [ 바늘 · 회전 고리 · 북 절개도] 바늘이 윗실을 천 아래로 데려감
- [ 바늘 · 회전 고리 · 북 절개도] 바늘이 살짝 오르면 실이 고리로 부푼다
- [ 바늘 · 회전 고리 · 북 절개도] 회전 고리 끝이 그 고리를 낚아챔
- [ 바늘 · 회전 고리 · 북 절개도] 실채기가 당기면 두 실이 천 속에서 꽉
- [ 침판을 걷어 낸 회전 고리] 고리 끝이 실 고리를 걸어서
- [ 침판을 걷어 낸 회전 고리] 밑실 북 둘레를 빙 돌려 감는다
- [반전 매듭은 누가 묶을까?] 바늘은 매듭을 절대 안 묶는다
- [반전 매듭은 누가 묶을까?] 고리가 실을 북째로 한 바퀴!
- [ 천 단면 확대 · 천 2겹] 윗실과 밑실이 천 한가운데서 엇걸림
- [ 천 단면 확대 · 천 2겹] 그래서 이름이 본봉(록스티치)
- [ 톱니(피드 독) · 땀 길이 2.5mm] 톱니가 올라와 천을 2.5mm 민다
- [ 톱니(피드 독) · 땀 길이 2.5mm] 노루발이 위에서 천을 꾹 누른다
- [ 고리 1바퀴 = 2박] 바늘이 1번 오갈 때 고리는 2바퀴
사실 목록:
- Brother Innov-is NV180 최고 바느질 속도 850땀/분 (출처: https://www.brother.com.au/en/products/all-sewing-machines/sewing-machines/innov-is-nv180; 계산: None)
- Singer Heavy Duty 4423은 최고 1,100땀/분(가정용 범위 약 850~1,100) (출처: https://www.singer.com/heavy-duty-4423-sewing-machine; 계산: None)
- 850땀/분 = 1초에 약 14땀 (출처: 계산; 계산: 850/60)
- 한 땀에 0.0706초 (출처: 계산; 계산: 60/850)
- 느린 화면 1/26 속도(한 땀 = 4박, 132bpm) (출처: 계산; 계산: (4*60/132)/(60/850))
- 고리 근접 1/52 속도(한 땀 = 8박) (출처: 계산; 계산: (8*60/132)/(60/850))
- 실제 속도 화면은 한 마디에 26땀 = 약 858땀/분(반복 이음새용) (출처: 계산; 계산: 26/(4*60/132)*60)
- 본봉: 바늘이 윗실을 천 아래로 내리고, 고리(북)가 그 실을 잡고, 실채기가 당겨 윗실과 밑실이 천 한가운데서 엇걸림 (출처: https://en.wikipedia.org/wiki/Lockstitch; 계산: None)
- 회전 고리는 바늘 한 번 오르내릴 때 2바퀴 돌고 그중 한 번만 실 고리를 잡음 (출처: https://www.firgelliauto.com/blogs/mechanisms/sewing-machine-rotary-hook; 계산: None)
- 850땀/분이면 고리는 1분에 1,700바퀴 (출처: 계산; 계산: 2*850)
- 바늘 #80 = 지름 0.80mm(미터 번호 = 지름 1/100mm) (출처: https://en.wikipedia.org/wiki/Sewing_machine_needle; 계산: None)
- 15종 밑실 북: 지름 약 20.3~20.6mm, 폭 약 11.1~11.7mm → 그림은 20.5 x 11.2mm (출처: https://www.magnetichoop.com/blogs/news/are-all-bobbins-the-same-size-the-ultimate-guide-to-bobbin-compatibility; 계산: None)

## ep026-jet: 제트엔진(고바이패스 터보팬)은 어떻게 비행기를 밀까
제목: 제트엔진 팬은 1초에 65바퀴? 힘 80%는 바람 | 원리 #22
설명:
다음 원리: 사진은 빛을 어떻게 붙잡을까? (하늘 속 · 원리 #22)
여객기 제트엔진(고바이패스 터보팬)을 반으로 잘라 봤어요. 기준은 A320neo에 달리는 CFM LEAP-1A: 팬 지름 1.98m, 팬 날개 18장, 길이 약 3.3m.
① 흡입: 앞의 큰 팬이 공기를 빨아들여요. 팬은 최대 3,894rpm, 1초에 약 65바퀴. 이 영상은 1/115~1/458 속도로 늦췄어요.
② 압축: 팬 뒤에서 공기가 갈라져요. 12덩이 중 11덩이(바이패스비 11:1)는 엔진 바깥 통로로 가고, 1덩이만 엔진 속으로 들어가 저압 압축기 3단 + 고압 압축기 10단을 지나며 처음보다 약 40배로 눌립니다.
③ 연소: 눌린 공기에 연료 노즐 19개가 연료를 뿌려 계속 태워요.
④ 배기: 뜨거운 가스가 고압 터빈 2단과 저압 터빈 7단을 돌리고 노즐로 빠져나가요. 고압 터빈은 바깥 축으로 고압 압축기를(약 19,391rpm, 팬의 약 5배), 저압 터빈은 그 속을 지나는 안쪽 축으로 팬을 돌립니다.
반전: 비행기를 미는 힘의 최대 80%는 불이 아니라 팬이 뒤로 밀어낸 바깥 바람이에요. 불의 힘은 대부분 팬을 돌리는 데 쓰여요. 팬 날개 끝은 초속 약 404m로, 소리(약 340m/s)보다 빠릅니다.
흡입·압축·연소·배기, 피스톤 엔진과 같은 4박자지만 제트엔진은 멈추지 않고 동시에 계속 돌아가요.
HOW A TURBOFAN JET ENGINE WORKS
Suck, squeeze, bang, blow. The big fan swallows air; 11 parts go around the core (bypass ratio 11:1), 1 part is squeezed about 40x by 13 compressor rows, burned with fuel from 19 nozzles, and spins 2 + 7 turbine stages on two concentric shafts. Up to 80% of the thrust is the cool bypass air pushed by the fan.
CFM LEAP-1A 공개 치수로 실제 비율에 맞춰 그렸지만, 날개 수·모양은 이해를 돕기 위해 단순화했습니다. Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 3,894rpm · CFM LEAP-1A] 제트엔진 팬은 1초에 65바퀴!
- [ 반으로 자르면 · 길이 3.3m] 반으로 잘라 보면 팬·압축기·불·터빈
- [ 반으로 자르면 · 길이 3.3m] 축 두 개가 겹쳐서 돈다
- [ ① 흡입 · 팬 지름 1.98m] 팬이 공기를 통째로 빨아들인다
- [ ① 흡입 · 팬 지름 1.98m] 12덩이 중 11개는 엔진 바깥으로!
- [ ② 압축 · 날개 13줄] 날개 13줄이 공기를 꾹꾹 누른다
- [ ② 압축 · 날개 13줄] 처음보다 40배로 압축!
- [ ③ 연소 · 연료 노즐 19개] 눌린 공기에 연료를 뿌려 불!
- [ ③ 연소 · 연료 노즐 19개] 불꽃은 쉬지 않고 계속 탄다
- [ ④ 배기 · 터빈 2단 + 7단] 뜨거운 가스가 터빈을 돌린다
- [ ④ 배기 · 터빈 2단 + 7단] 안쪽 축은 팬, 바깥 축은 압축기
- [ 비행기를 미는 힘은 어디서?] 반전! 미는 힘 80%는 바깥 바람
- [ 비행기를 미는 힘은 어디서?] 불의 힘 대부분은 팬을 돌리는 데
- [ 비행기를 미는 힘은 어디서?] 팬 끝은 초속 404m 소리보다 빠르다!
- [다시 실제 속도 흡입 → 압축 → 연소 → 배기] 피스톤과 같은 4박자, 멈추지 않을 뿐!
사실 목록:
- CFM LEAP-1A: 팬 지름 78인치(198cm), 바이패스비 11:1, 전체 압력비 40:1, 저압 압축기 3단·고압 압축기 10단, 고압 터빈 2단·저압 터빈 7단, 길이 3.328m, 최대 회전 저압축 3,894rpm·고압축 19,391rpm (출처: https://en.wikipedia.org/wiki/CFM_LEAP; 계산: None)
- LEAP-1A 팬 지름 78인치, 3D 직조 복합재 팬 날개 (출처: https://www.safran-group.com/products-services/leap-1a-new-generation-engine-single-aisle-commercial-jets; 계산: None)
- LEAP 팬 날개는 탄소섬유 복합재 18장 (출처: https://compositesworld.com/articles/3-d-preformed-composites-the-leap-into-leap; 계산: None)
- LEAP에는 3D 프린팅 연료 노즐 19개가 들어간다 (출처: https://www.ge.com/news/reports/jet-engines-with-3d-printed-parts-power-next-gen; 계산: None)
- 바이패스 공기가 전체 추력의 최대 80%를 만든다 (출처: https://www.flyingmag.com/how-it-works-turbofan-engine; 계산: None)
- 터보팬: 일부 공기는 팬을 지나 엔진 바깥으로 돌아가고(바이패스), 코어 공기는 압축기 → 연소실 → 터빈 → 노즐. 팬 축은 코어 축 속을 지난다(두 축) (출처: https://www.nasa.gov/aeronautics/aeronautics-stem/bga/turbofan-engine/; 계산: None)
- 3,894rpm이면 1초에 약 65바퀴 (출처: 계산; 계산: 3894/60)
- 바이패스비 11:1이면 12덩이 중 11덩이(약 92%)가 바깥으로 (출처: 계산; 계산: 11/12*100)
- 팬 날개 끝 속도: 지름 1.98m × π × 1초에 64.9바퀴 ≈ 404m/s (출처: 계산; 계산: 3.14159*1.98*3894/60)
- 소리 속도(15°C 해수면) 약 340m/s (출처: 계산; 계산: 331.3*(1+15/273.15)**0.5)
- 고압축은 팬(저압축)의 약 5배 빠르기 (출처: 계산; 계산: 19391/3894)
- 느린 화면 1/115 속도(팬 한 바퀴 = 136bpm 한 마디) (출처: 계산; 계산: (4*60/136)/(60/3894))
- 흡입·배기 화면 1/229 속도(팬 한 바퀴 = 두 마디) (출처: 계산; 계산: (8*60/136)/(60/3894))
- 압축·연소 화면 1/458 속도(팬 한 바퀴 = 네 마디) (출처: 계산; 계산: (16*60/136)/(60/3894))
- 압력 계기는 압축기 8박 동안 40배까지 같은 비율로(박마다 40^(1/8) ≈ 1.59배) (출처: 계산; 계산: 40**(1/8))

## ep011-camera: 카메라는 빛을 어떻게 붙잡을까? (포컬플레인 셔터·이미지 센서·베이어 필터·롤링 셔터)
제목: 카메라 셔터 1/1000초의 정체? 6mm 틈 | 원리 #23
설명:
다음 편: 체중계는 몸무게를 어떻게 잴까? (원리 #24)
카메라 센서 바로 앞에는 커튼(막)이 2장 있습니다. 찰칵 하면 앞막이 내려가며 센서를 열고, 정해진 시간 뒤 뒷막이 따라 내려와 닫아요. 이것이 포컬플레인 셔터입니다.
느린 셔터(1/125초)에서는 센서 전체가 한꺼번에 열리지만, 빠른 셔터에서는 앞막이 다 내려가기도 전에 뒷막이 출발합니다. 그래서 두 막 사이의 좁은 틈이 센서를 훑고 지나가요. 막이 24mm를 약 4ms에 지나간다면 1/1000초의 틈은 약 6mm입니다(계산).
풀프레임 센서(36 x 24mm)에는 2,400만 화소 기준으로 약 6µm짜리 빛 통(포토다이오드)이 촘촘히 깔려 있어요. 빛 알갱이(광자)가 닿으면 전자가 생기고, 전자가 많을수록 밝은 픽셀이 됩니다(실제 효율은 100%보다 낮아요).
반전: 픽셀은 색을 못 봅니다. 위에 빨·초·초·파(RGGB) 색 필터가 한 칸에 하나씩 얹혀 있어서 각 칸은 한 가지 색의 밝기만 재요. 초록이 절반인 건 사람 눈을 닮게 하려는 것. 나머지 두 색은 이웃 칸을 섞어 계산(디모자이킹)으로 채웁니다.
전자식 셔터는 센서를 위에서부터 한 줄씩 읽는 롤링 셔터가 많아서, 아주 빨리 도는 날개는 휘어 찍혀요. 모든 줄을 한 번에 담는 글로벌 셔터는 똑바로 찍힙니다.
HOW DOES A CAMERA CATCH LIGHT?
A focal-plane shutter uses two curtains. At fast speeds the second curtain starts before the first finishes, so a slit sweeps the sensor: with a ~4 ms curtain travel, 1/1000 s means a ~6 mm slit. Under it, millions of photodiodes turn photons into electrons. Each pixel sits under one red, green or blue filter (Bayer RGGB, half green), so the other two colors are computed. Rolling shutters read rows one by one; global shutters capture all rows at once.
이해를 돕기 위해 단순화한 그림입니다(셔터 막 이동 시간 4ms는 1/250초 동기 카메라 기준 가정, 장전 동작은 단순화). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 미러리스 절개도 · 박마다 찰칵] 찰칵 1/1000초 빛을 어떻게 잡지?
- [1/170 속도 셔터 정면 · 1/125초 · 1박 = 4ms] 센서 앞에 커튼 2장 앞막이 내려가 열고
- [1/170 속도 셔터 정면 · 1/125초 · 1박 = 4ms] 뒷막이 따라 내려와 닫으면 찰칵 끝
- [1/545 속도 1/1000초 · 1박 = 1.25ms] 1/1000초는 다르다 뒷막이 바로 출발
- [1/545 속도 1/1000초 · 1박 = 1.25ms] 6mm 틈이 4ms 만에 센서를 훑는다
- [센서 확대 픽셀 하나 6µm · 2,400만 화소] 센서엔 빛 통이 2,400만 개
- [센서 확대 픽셀 하나 6µm · 2,400만 화소] 렌즈 · 색 필터 · 포토다이오드
- [센서 확대 빛 알갱이(광자) → 전자] 빛 알갱이가 닿으면 전자가 생긴다
- [센서 확대 빛 알갱이(광자) → 전자] 전자가 많을수록 밝은 픽셀
- [반전 색 필터 배열(베이어) · 24 x 24칸 확대] 빨 초 초 파 필터 초록이 절반
- [반전 색 필터 배열(베이어) · 24 x 24칸 확대] 반전! 픽셀은 색을 못 본다
- [색 계산 이웃 칸을 섞어 색 채우기] 이웃 칸을 섞어 색을 계산한다
- [색 계산 이웃 칸을 섞어 색 채우기] 색의 2/3는 계산으로 채운 것
- [롤링 셔터 위에서부터 한 줄씩 읽기] 4,000줄을 위에서 한 줄씩 읽는다
- [롤링 셔터 위에서부터 한 줄씩 읽기] 빨리 도는 날개는 휘어 찍힌다
- [글로벌 셔터 모든 줄을 한 번에] 글로벌 셔터는 모든 줄을 한 번에
- [글로벌 셔터 모든 줄을 한 번에] 찰칵 한 번 = 2,400만 번의 측정
사실 목록:
- 풀프레임 센서 크기 36 x 24mm (출처: https://en.wikipedia.org/wiki/Full-frame_DSLR; 계산: None)
- 포컬플레인 셔터는 두 막을 쓰고, 빠른 셔터는 앞막이 다 열리기 전에 뒷막이 닫히기 시작해 이루어짐 (출처: https://en.wikipedia.org/wiki/Focal-plane_shutter; 계산: None)
- 동기 속도 = 두 막이 틈을 만들지 않고 활짝 열리는 가장 빠른 셔터(후지 X 시리즈 대부분 1/180 또는 1/250초) (출처: https://www.fujifilm-x.com/en-us/stories/beginner-month-8-using-flash-30-what-is-sync-speed/; 계산: None)
- 막 이동 시간 약 4ms로 가정(1/250초 동기 카메라) (출처: 계산; 계산: 1/250*1000)
- 1/1000초에서 두 막 사이 틈 = 24mm x 1ms / 4ms = 6mm (출처: 계산; 계산: 24*(1/1000)/(1/250))
- 1/8000초(가장 빠른 기계식 셔터 수준)라면 틈은 약 0.75mm (출처: 계산; 계산: 24*(1/8000)/(1/250))
- 느린 화면(1/125초 구간): 1박 0.682초 = 4ms → 약 1/170 (출처: 계산; 계산: (60/88)/0.004)
- 느린 화면(1/1000초 구간): 1박 = 1.25ms → 약 1/545 (출처: 계산; 계산: (60/88)/0.00125)
- Copal Square 셔터는 24mm 높이를 7ms에 지남(옛 세로 주행 셔터의 예) (출처: https://en.wikipedia.org/wiki/Focal-plane_shutter; 계산: None)
- E마운트 플랜지 거리 18mm, 안지름 46.1mm(그림 비율 기준) (출처: https://en.wikipedia.org/wiki/Sony_E-mount; 계산: None)
- 2,400만 화소(6000 x 4000) 풀프레임 픽셀 간격 약 6µm (출처: 계산; 계산: 36/6000*1000)
- 2,400만 화소 = 6000 x 4000, 행 4,000줄 (출처: 계산; 계산: 6000*4000)
- 베이어 필터: 절반 초록, 4분의 1 빨강, 4분의 1 파랑(사람 눈을 닮게) (출처: https://en.wikipedia.org/wiki/Bayer_filter; 계산: None)
- 각 픽셀은 한 색만 재므로 나머지 두 색(2/3)은 디모자이킹으로 계산 (출처: https://en.wikipedia.org/wiki/Bayer_filter; 계산: 2/3)
- 롤링 셔터는 장면을 빠르게 훑어 찍고, 글로벌 셔터는 전체 프레임을 같은 순간에 찍음 (출처: https://en.wikipedia.org/wiki/Rolling_shutter; 계산: None)
- 전자식 셔터는 센서를 한 줄(또는 몇 줄)씩 차례로 읽음, 글로벌 셔터는 전체를 한 번에 읽음 (출처: https://www.canon-europe.com/pro/infobank/electronic-vs-mechanical-shutter/; 계산: None)
- 이미지 센서의 포토다이오드는 빛(광자)을 전하(전자)로 바꿈 (출처: https://en.wikipedia.org/wiki/Image_sensor; 계산: None)

## ep004-scale: 체중계(기계식·디지털) 원리
제목: 체중계는 몸무게를 어떻게 잴까? 0.6옴의 비밀 | 원리 #24
설명:
다음 편: 전기 요금은 어떻게 셀까? (원리 #25)
바늘 체중계 속에는 레버 4개가 X자로 겹쳐 있어요. 발판 힘은 받침 바로 옆(17mm)에 걸리고 레버 끝은 207mm 떨어져 있어서, 끝에서는 힘이 약 1/12로 줄어 스프링 하나에 모입니다.
스프링은 무게에 비례해서 늘어나고(훅의 법칙), 꺾인 지렛대가 그 움직임을 옆으로 돌려 톱니 막대를 밀면 작은 톱니가 눈금판(바늘)을 돌려요.
반전: 60kg이 올라가도 스프링이 받는 건 약 5kg. 나머지 55kg은 레버 받침이 바닥으로 넘깁니다.
디지털 체중계는 스프링 대신 네 귀퉁이의 로드셀(금속 막대)이 아주 살짝 휩니다. 휘는 곳에 붙은 지그재그 전선(스트레인 게이지)이 늘어나면 저항이 커지고, 줄어들면 작아져요.
60kg이면 귀퉁이마다 15kg, 1,000옴 중 약 0.6옴(0.06%)만 변합니다. 휘트스톤 브리지가 이 차이를 약 1mV로 바꾸고, 칩이 128배 키워 24비트 숫자로 바꾼 뒤 1초에 10번 재서 60.0kg을 보여줍니다.
HOW A BATHROOM SCALE WORKS
Needle scale: four levers cut the load about 12:1 onto one spring; its stretch is proportional to weight and a rack and pinion turns the dial. Digital scale: four load cells bend slightly, strain gauges change resistance by ~0.06%, a Wheatstone bridge outputs ~1 mV, amplified 128x and read 10 times a second.
이해를 돕기 위해 단순화한 그림입니다(스프링 세기·크기는 설명용 가정, 휨은 과장). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 유리 체중계 · 쇳덩이 60kg] 0.6옴 차이로 몸무게를 잰다?
- [ 바늘 체중계 · 덮개를 열면] 바늘 체중계는 레버 4개가 힘을 모은다
- [ 바늘 체중계 · 덮개를 열면] 끝은 받침에서 12배 먼 곳
- [훅의 법칙 스프링 · 15kg씩 올리면 (세기는 가정)] 스프링은 무게만큼 똑같이 늘어난다
- [훅의 법칙 스프링 · 15kg씩 올리면 (세기는 가정)] 2배 무거우면 2배 늘어난다
- [ 꺾인 지렛대 · 톱니 막대 · 작은 톱니] 늘어난 만큼 톱니 막대가 밀리고
- [ 꺾인 지렛대 · 톱니 막대 · 작은 톱니] 작은 톱니가 눈금판을 돌린다
- [반전 레버 하나를 옆에서 · 지렛대 원리] 반전! 60kg인데 스프링은 5kg만
- [반전 레버 하나를 옆에서 · 지렛대 원리] 나머지 55kg은 받침이 바닥으로
- [디지털 체중계 네 귀퉁이 · 로드셀 34mm] 디지털은 스프링 대신 귀퉁이 금속 4개
- [디지털 체중계 네 귀퉁이 · 로드셀 34mm] 올라서면 금속이 아주 살짝 휜다
- [로드셀 단면 휨은 200배 과장해서 그림] 휘는 곳에 붙은 지그재그 전선
- [로드셀 단면 휨은 200배 과장해서 그림] 늘어나면 길고 가늘어져 저항이 커진다
- [휘트스톤 브리지 저항 4개 다리 회로 · 3.3V] 60kg이면 1,000옴 중 고작 0.6옴 변화
- [휘트스톤 브리지 저항 4개 다리 회로 · 3.3V] 다리 회로가 그 차이를 약 1mV로 바꾼다
- [1초에 10번 증폭 128배 → 24비트 숫자] 1mV를 128배 키워 숫자로 바꾸고
- [1초에 10번 증폭 128배 → 24비트 숫자] 1초에 10번 재서 60.0kg!
사실 목록:
- 바늘 체중계: 레버 4개가 무게를 한 스프링에 모음, 그림 예시 레버 비 1:12, 스프링 판의 위아래 움직임을 꺾인 받침이 옆 움직임으로 바꿔 랙과 피니언이 눈금판을 돌림 (출처: https://home.howstuffworks.com/inside-scale.htm; 계산: None)
- 레버 하중점 17mm, 길이 207mm → 비 약 1:12 (출처: 계산; 계산: 207/17)
- 60kg이 올라가도 스프링에 걸리는 힘 약 5kg (출처: 계산; 계산: 60*17/207)
- 나머지 약 55kg은 받침이 받음 (출처: 계산; 계산: 60-60*17/207)
- 스프링 늘어남(세기 10N/mm로 가정) 60kg에서 약 4.8mm, 무게에 비례(훅의 법칙) (출처: 계산; 계산: 60*9.80665*17/207/10)
- 랙(톱니 막대)과 피니언, 스프링이 하중을 받는 바늘 체중계 구조 (출처: https://patents.google.com/patent/US5731548; 계산: None)
- 쇳덩이 60kg 정육면체 한 변 약 197mm(철 밀도 7.87g/cm3) (출처: 계산; 계산: (60000/7.87)**(1/3)*10)
- 디지털 체중계: 하프브리지 로드셀 4개를 한 휘트스톤 브리지로 묶어 HX711 같은 증폭기로 읽음, 금속 게이지 계수 약 2 (출처: https://learn.sparkfun.com/tutorials/getting-started-with-load-cells; 계산: None)
- 체중계용 하프브리지 로드셀 50kg: 정격 출력 1.0mV/V, 저항 약 1,000옴, 합금강 (출처: https://akizukidenshi.com/goodsaffix/SC902-50kg.pdf; 계산: None)
- 체중계용 하프브리지 로드셀 크기 34 x 34mm (출처: https://qysensor.en.made-in-china.com/product/mNgQndExVpcj/China-34X34mm-Half-Bridge-50kg-Body-Scale-Weight-Sensor-with-3-Wires.html; 계산: None)
- 60kg을 4개가 나누면 귀퉁이당 15kg, 저항 변화 약 0.6옴(1,000옴 중 0.06%; 하프브리지 1mV/V = 저항 0.2% 변화 기준) (출처: 계산; 계산: 1000*2*1.0e-3*15/50)
- 브리지 출력: 60kg / 전체 200kg x 1.0mV/V x 3.3V(가정) = 약 1mV (출처: 계산; 계산: 60/200*1.0*3.3)
- HX711: 24비트 ADC, 이득 128, 1초에 10번 또는 80번, 체중계용 (출처: https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/73/HX711.pdf; 계산: None)
- 느린 화면 1/5 속도(올라서서 자리 잡는 데 실제 약 0.5초로 가정, 화면은 한 마디 = 90bpm 4박) (출처: 계산; 계산: (4*60/90)/0.5)

## ep006-meter: 전력량계(기계식 유도형·전자식) 원리
제목: 전기 계량기는 어떻게 셀까? 600바퀴=1kWh | 원리 #25
설명:
다음 원리: 전구는 왜 뜨거울까?
원판이 도는 옛날 계량기(유도형 전력량계) 속에는 알루미늄 원판과 코일 두 개가 있어요.
전압 코일은 가는 선을 아주 많이 감아 전기선 두 가닥 사이에 걸리고, 전류 코일은 굵은 선을 몇 번만 감아 집으로 가는 전류가 그대로 지나갑니다.
전압 코일의 자기장은 전류 코일보다 90° 늦게 뛰어서, 자기장이 옆으로 움직이는 것처럼 됩니다. 이 자기장이 원판에 맴돌이 전류(와전류)를 만들고, 원판을 미는 힘은 전압 × 전류(× 역률), 곧 쓰는 전력에 비례해요.
반전: 미는 힘만 있으면 원판은 계속 빨라집니다. 앞쪽 영구자석(브레이크 자석)이 빠를수록 세게 제동해서, 원판 속도가 전력에 비례하게 맞춰져요. 축의 웜 톱니가 바퀴 수를 숫자판에 셉니다.
계기정수 600 rev/kWh 계량기라면 600바퀴 = 1kWh. 2.5kW를 쓰면 2.4초에 한 바퀴(첫 장면은 실제 속도).
시험 공식: P[kW] = 3600 × n / (t × K)  (n 바퀴, t 초, K rev/kWh). 예: 24초에 10바퀴, K=600이면 2.5kW.
전자식(스마트) 계량기는 원판 대신 션트(아주 작은 저항)로 전류를, 분압 저항으로 전압을 재고, 계량 칩이 1초에 수천 번 v × i를 곱해 더합니다. 1Wh가 쌓일 때마다 LED가 한 번 깜빡여요(1000 imp/kWh).
HOW AN ELECTRICITY METER WORKS
Induction meter: the voltage coil's flux lags the current coil's flux by 90°, so the field moves across an aluminium disc and induces eddy currents. Torque ∝ V·I·cosφ = power; a permanent brake magnet makes speed ∝ power, and a register counts turns (600 rev/kWh here). Smart meter: shunt + voltage divider, a chip multiplies v×i thousands of times a second, and the LED blinks once per Wh (1000 imp/kWh).
이해를 돕기 위해 단순화한 그림입니다(부품 배치·원판 크기는 대표 예시, 제동 없을 때 빨라지는 정도는 과장, 전자식 속은 원리 그림). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 2.5kW 사용 · 600 rev/kWh] 원판 600바퀴 = 전기 1kWh
- [실제 속도 2.5kW 사용 · 600 rev/kWh] 2.5kW를 쓰면 2.4초에 한 바퀴
- [ 기계식(유도형) 계량기 · 덮개를 벗김] 덮개를 벗기면 코일 2개와 원판
- [ 기계식(유도형) 계량기 · 덮개를 벗김] 앞엔 브레이크 자석 위엔 숫자 바퀴
- [ 60Hz를 느리게 · 교류 한 주기 = 1마디] 전압·전류 자기장이 90° 엇갈려 뛴다
- [ 60Hz를 느리게 · 교류 한 주기 = 1마디] 옆으로 가는 자기장이 원판에 맴돌이 전류
- [ 60Hz를 느리게 · 교류 한 주기 = 1마디] 미는 힘이 V×I에 비례 = 쓰는 전력을 잰다
- [브레이크 자석을 빼면? 원리 그림 · 빨라지는 속도는 과장] 반전! 자석을 빼면 원판이 계속 빨라짐
- [브레이크 자석을 빼면? 원리 그림 · 빨라지는 속도는 과장] 빠를수록 세게 제동 속도가 전력에 비례
- [전기기능사 공식 계기정수 K = 600 rev/kWh] P = 3600n / tK 24초 10바퀴=2.5kW
- [ 전자식 계량기 · 원리 그림 · 60Hz를 느리게] 전자식은 원판 대신 칩이 V×I를 곱한다
- [ 전자식 계량기 · 원리 그림 · 60Hz를 느리게] 1초에 약 4,000번 곱해서 쌓는다
- [6kW일 때 실제 속도 1000 imp/kWh · 깜빡 1번 = 1Wh] 1Wh마다 LED 깜빡 깜빡임 수 = 요금
사실 목록:
- 단상 2선식 계량기 예(미쓰비시 M1B 30A): 계기정수 200V 600 rev/kWh(100V 1200, 240V 500), 겉 치수 155 x 137 x 113mm (출처: https://fa-dic.mitsubishielectric.co.jp/fa/document/others/pmd/spec_m1b/m1b.pdf; 계산: None)
- 유도형 계량기: 전압 코일 자기장은 90° 늦음, 두 자기장이 원판에 맴돌이 전류를 만들고 힘은 순간 전류 x 전압에 비례, 영구자석이 와전류 브레이크, 속도가 전력에 비례, 숫자판이 바퀴 수를 셈 (출처: https://en.wikipedia.org/wiki/Electricity_meter; 계산: None)
- 전압 코일은 가는 선을 많이 감아 전원에 병렬(자속이 전압보다 약 90° 늦음), 전류 코일은 부하와 직렬, 브레이크 자석의 제동 토크는 속도에 비례 (출처: https://electrical-engineering-portal.com/overview-of-single-phase-induction-type-energy-meter; 계산: None)
- 원판 지름 약 100~150mm, 두께 0.5~1mm(그림은 지름 100mm·두께 1mm) (출처: https://industrialmonitordirect.com/blogs/knowledgebase/electromechanical-kwh-meter-induction-disk-principle-3-phase-design; 계산: None)
- 원판 테두리 100칸 눈금 + 검은 표시(한 바퀴 시간을 재서 전력 계산) (출처: https://jidanni.org/geo/taipower/meter.html; 계산: None)
- 600 rev/kWh에서 2.5kW면 한 바퀴 2.4초(첫 장면 실제 속도 = 100bpm 한 마디) (출처: 계산; 계산: 3600/(600*2.5))
- 교류 60Hz 한 주기(1/60초)를 한 마디(2.4초)로 → 1/144 속도 (출처: 계산; 계산: (4*60/100)/(1/60))
- 시험 공식 P[kW] = 3600n/(tK): 24초에 10바퀴, K=600이면 2.5kW (출처: 계산; 계산: 3600*10/(24*600))
- 전자식: 션트 저항(보통 250~500µΩ)으로 전류, 분압(240V를 400:1~600:1)으로 전압, 칩이 전압·전류 샘플을 곱해 쌓아 에너지 계산 (출처: https://www.analog.com/en/resources/technical-articles/electricity-metering-with-lowcost-microcontrollers.html; 계산: None)
- 계량 칩 예: 1초에 3,906번 전력을 쌓음(TI MSP430 설계) → 자막 '약 4,000번' (출처: https://www.ti.com/document-viewer/lit/html/SLAA494B/GUID-2AEFDC29-A96C-42C6-9B23-F55EE6E8B789; 계산: None)
- 전자식 계량기 LED는 보통 1000 imp/kWh: 한 번 깜빡 = 1Wh = 3600J (출처: https://ssb22.user.srcf.net/elec/imp.html; 계산: None)
- 1000 imp/kWh에서 6kW면 0.6초(한 박)에 한 번 깜빡 (출처: 계산; 계산: 3600/(1000*6))
- 6kW x 0.6초 = 3600J = 1Wh (출처: 계산; 계산: 6000*0.6)

## ep007-bulb: 전구는 왜 뜨거울까? (백열전구 필라멘트 열복사 vs LED p-n 접합 원리)
제목: 전구는 왜 뜨거울까? 전기 95%가 열 | 원리 #26
설명:
다음 편: 볼펜 딸깍의 비밀 (원리 #27)
백열전구 안의 텅스텐 필라멘트에 전류가 흐르면 전자가 텅스텐 원자에 계속 부딪히고, 원자가 떨리면서 열이 납니다. 60W 전구의 필라멘트는 약 2,780K(약 2,500℃)까지 달궈져서 빛을 냅니다(열복사).
그런데 이 온도에서 나오는 빛은 대부분 눈에 안 보이는 적외선, 즉 열이에요. 전기 가운데 보이는 빛이 되는 건 5%도 안 됩니다.
필라멘트는 펴면 약 58cm(120V 60W 기준, 지름 0.046mm)나 되는 철사를 두 번 감은 이중 코일이라 약 2cm 안에 들어가요. 감아 두면 열이 덜 새서 더 뜨겁고 밝게 빛납니다.
유리구 속은 아르곤(+질소) 가스가 약 0.7기압으로 들어 있어, 텅스텐 원자가 날아가는(증발) 것을 늦춰 수명을 늘립니다.
LED는 아무것도 달구지 않아요. 반도체의 p-n 접합에서 전자가 구멍(정공)에 빠질 때 빛 알갱이(광자)가 나옵니다. 흰색 LED는 파란 칩 위에 노란 형광체를 덮어 흰빛을 만들어요. 그래서 같은 밝기에 전기를 최소 75% 덜 씁니다.
WHY ARE LIGHT BULBS SO HOT?
Current through the tungsten filament makes its atoms shake: heat. At about 2,780 K it glows, but most of that glow is infrared. Less than 5% of the power comes out as visible light. The 58 cm wire is a coiled coil about 2 cm long, and argon gas slows tungsten evaporation. An LED heats nothing to glow: electrons drop into holes at a p-n junction and emit photons. White LEDs are blue chips under a yellow phosphor, using at least 75% less energy for the same light.
이해를 돕기 위해 단순화한 그림입니다(비율은 실제 크기 기준 근사, 코일 감은 수와 원자는 줄여 그림). Simplified visuals for education.
그림과 음악은 모두 코드로 만들었습니다.
화면 자막:
- [실제 속도 60W 백열전구 절개도 · 60Hz] 전구 전기의 95%가 열!
- [실제 속도 60W 백열전구 절개도 · 60Hz] 필라멘트는 약 2,500℃
- [구조 A60 전구 · 지름 60mm · 실제 비율] 유리구 속은 아르곤 가스
- [구조 A60 전구 · 지름 60mm · 실제 비율] 텅스텐 필라멘트를 가는 철사가 잡음
- [ 60Hz 교류를 느리게 · 한 박 = 반 주기] 전자가 텅스텐 원자에 부딪힌다
- [ 60Hz 교류를 느리게 · 한 박 = 반 주기] 원자가 떨린다 그 떨림이 곧 열
- [ 60Hz 교류를 느리게 · 한 박 = 반 주기] 빛은 작은 조각, 대부분 적외선
- [이중 코일 60W(120V) 기준 · 철사 지름 0.046mm] 펴면 58cm 철사 약 2cm로 감김
- [이중 코일 60W(120V) 기준 · 철사 지름 0.046mm] 감아 두면 열이 덜 새서 더 밝다
- [아르곤 가스 약 0.7기압 · 텅스텐 원자 확대] 텅스텐이 조금씩 날아가 얇아진다
- [아르곤 가스 약 0.7기압 · 텅스텐 원자 확대] 아르곤이 되밀어 수명을 늘린다
- [반전! LED LED 전구 절개도 · 같은 A60 크기] 반전! LED는 달구지 않는다
- [반전! LED LED 전구 절개도 · 같은 A60 크기] 전자가 구멍에 빠지며 빛 한 알
- [반전! LED LED 전구 절개도 · 같은 A60 크기] 파란 빛 + 노란 형광체 = 흰빛
- [같은 밝기 800lm 기준 · 미국 에너지부] 같은 밝기에 전기 75% 덜
- [같은 밝기 800lm 기준 · 미국 에너지부] 백열전구는 난로, LED는 빛 공장
사실 목록:
- 60W 백열전구 필라멘트 온도 약 2,780K (출처: https://hyperphysics.gsu.edu/hbase/electric/lighting2.html; 계산: None)
- 2,780K는 약 2,507℃ → '약 2,500℃' (출처: 계산; 계산: 2780-273.15)
- 백열전구 전력 가운데 보이는 빛은 5% 미만(60W 120V 전구 광효율 2.1%, 14.5lm/W) (출처: https://en.wikipedia.org/wiki/Incandescent_light_bulb; 계산: None)
- 백열전구는 에너지의 약 90%를 열로 내보냄 (출처: https://www.energystar.gov/products/light_bulbs/learn-about-led-lighting; 계산: None)
- 60W 120V 전구 필라멘트: 펴면 약 580mm, 지름 0.046mm, 여러 번 감은 코일(이중 코일)로 증발·열 손실을 줄임 (출처: https://en.wikipedia.org/wiki/Incandescent_light_bulb; 계산: None)
- 58cm 철사를 약 2cm로 감음 → 약 29배 짧아짐 (출처: 계산; 계산: 580/20)
- 전구 속 불활성 가스(주로 아르곤 + 질소, 약 70kPa)가 필라멘트 증발과 산화를 줄임 (출처: https://en.wikipedia.org/wiki/Incandescent_light_bulb; 계산: 70/101.325)
- 가스 압력이 텅스텐 원자가 표면에서 날아가는 것을 늦춤 (출처: https://lamptech.co.uk/Documents/IN%20Atmosphere.htm; 계산: None)
- LED: n형·p형 반도체 사이에서 전자와 정공이 만나 재결합하며 빛이 생기고, 빛의 색(파장)은 반도체 재료로 정해짐 (출처: https://nobelprize.org/prizes/physics/2014/popular-information; 계산: None)
- 흰빛 LED: 파란 빛으로 형광체를 비춰 다른 색을 내게 해 흰빛을 만듦(노란빛을 띠는 형광체) (출처: https://www.energystar.gov/products/light_bulbs/learn-about-led-lighting; 계산: None)
- 가정용 LED 전구는 백열전구보다 전기를 최소 75% 덜 씀 (출처: https://www.energy.gov/energysaver/led-lighting; 계산: None)
- 같은 800lm: 60W 백열전구 → 75% 덜 쓰면 15W 이하 (출처: 계산; 계산: 60*(1-0.75))
- 60Hz 교류 한 주기(1/60초)를 2박(1.4286초)으로 → 약 1/86 속도 (출처: 계산; 계산: (2*60/84)/(1/60))
- A60(A19) 전구 지름 약 60mm, E26 나사 베이스 (출처: https://en.wikipedia.org/wiki/Incandescent_light_bulb; 계산: None)
