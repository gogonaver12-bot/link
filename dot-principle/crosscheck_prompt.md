# 원리 점검 의견 받기 (다른 AI 교차 확인)
아래 영상 대본(spec.json의 description·facts·자막)을 읽고 다음만 답해 주세요. 새 내용 추가나 문장 다듬기는 하지 마세요.
1. 틀린 사실이 있나요? 있으면 어느 문장, 무엇이 맞는지, 근거.
2. 너무 단순화해서 오해를 부를 문장이 있나요?
3. 숫자 계산이 맞나요? (facts의 calc)
답 형식: JSON {"errors": [...], "misleading": [...], "calc_ok": true/false}
역할 나눔(겹치지 않게): ChatGPT=사실 오류, Gemini=오해 소지 표현, NVIDIA 무료 모델=숫자 계산만.
한도에 걸린 AI가 있으면 그 역할만 다음 AI로 넘긴다(routine_prompt.md 9번). 같은 역할을 두 AI가 동시에 하지 않는다.
