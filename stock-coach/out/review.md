# 교차 검사 (2026-12-21)

- 미래 정보 누출 시험(코드): 130번 중 0번 차이 → 통과
- 데이터 점검(코드): 수급 빈칸 0일, 하루 30% 넘는 급변 1번(액면분할 의심)

## ChatGPT (코드·누출)
(모델 목록을 못 받음)

## Gemini (데이터)
gemini-flash-lite-latest: [{"error":{"code":503,"message":"This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.","status":"UNAVAILABLE"}}]

## NVIDIA (숫자 해석)
nvidia/llama-3.1-nemotron-safety-guard-8b-v3: {"status":404,"title":"Not Found","detail":"Function id 'ec6a02a5-d259-44c8-8425-e72bfefcf2f9' version 'null': Specified function in account 'AglfrJHTojPePGeSx8kXiIlvdC8URpnGj32xcs1UHew' is not found"

## 판정 (숫자로만)
안 본 구간 -7.0%, 그냥 들고 있기 -28.7%, 무작위 중 더 잘한 비율 60.6% → 채택 안 함