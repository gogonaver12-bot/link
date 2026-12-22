# 팩터 결과 교차 검사

## Gemini (데이터·편향)
gemini-flash-lite-latest: 생존 편향 검사: 상장폐지 종목을 포함하고 악재 폐지에 -90%를 적용하여 생존 편향이 일부 통제되었습니다. (심각)
데이터 오류 검사: 네이버 시세 데이터 사용 및 매년 전략이 동적으로 변경되어 데이터 일관성 검증이 필요합니다. (보통)
표본 크기 검사: 유니버스가 거래대금 상위 100개 중 10~20종목에 불과하여 표본 크기가 매우 작습니다. (심각)

## NVIDIA (숫자 해석)
nvidia/nemotron-3-nano-omni-30b-a3b-reasoning: 2019~2020 reversal 전략: train 1.06/0.35 vs hold -0.13/-0.05, randomBeat 0.35 → 과적합 심각  
2020 reversal randomBeat 0.35 → 우연성 가능성 높음, 보통  
2015~2021 매년 pick 방식이 급변 (mom, reversal, lowvol 등) → 과적합 심각  
hold 성과 2020·2021 양호하지만 train·hold 격차 큼 → 사소