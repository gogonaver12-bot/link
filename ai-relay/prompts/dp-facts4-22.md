당신은 과학·공학·의학 사실 검토자입니다. 아래는 한국어 교육용 쇼츠의 제목·설명·화면 자막·사실 목록입니다.
역할은 '사실 오류'만 찾기입니다. 문장 다듬기·새 내용 추가는 하지 마세요. 계산식은 값만 확인하세요.
1. 틀린 사실: 편 id, 해당 문장, 무엇이 맞는지, 근거.
2. 너무 단순화해서 시청자가 잘못 알게 될 문장도 같은 형식으로.
3. 문제 없으면 빈 목록.
답은 한국어로, JSON 하나만: {"<편 id>": {"errors": [], "misleading": []}, ...}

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
