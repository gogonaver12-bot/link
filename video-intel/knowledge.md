# video-intel — 흡수한 영상 기법이 공장 어디에 들어갔는지 (공장 스레드·다음 세션용 색인)
읽은 영상 목록은 items.jsonl(한 줄 = 한 편). 새로 찾으면 id로 겹침 확인 후 추가, 같은 기법은 한 번만.
규칙 본문: growth/rules.json common.faceless_workflow (topic, script, edit, ranking_variant, auto_qa, after_upload, camera, sound, voice_tts, reference_match, policy)

| 기법 | 도구 | 들어간 곳 |
|---|---|---|
| 터진 소재·레전드 찾기, 소재 바꾸기 | growth/topic_miner.py (ai-relay `topics:`) | rules topic |
| 아이디어 10→대본 A·B·C→다른 AI 심사 | growth/script_pick.py (role:script 제미나이 / role:judge) | rules script, 세 브리프 |
| 컷=자막 바뀔 때, 최장 3.5초 | growth/qa_extra.py qa_cut_pace·qa_cut_on_line | check_growth.py qa_* |
| 무음 구멍·클리핑·1080x1920 30fps | qa_extra.py | check_growth.py qa_* |
| 랭킹 5~7·섞고 1위 마지막 | growth/rank_order.py | rules ranking_variant |
| 목소리 처리·배경음 덕킹·효과음 3겹 | growth/voice_chain.py | rules sound, 브리프 |
| 카메라 4가지·감정별 움직임·감속 넘침 | (규칙) | rules camera, 브리프 |
| TTS 목소리 설명 고정·줄마다 연기 | (규칙) | rules voice_tts |

## 시험 결과 (2026-12-23)
- qa_extra: 몸 상식 과학 bs01~05 통과(끝 구독 판 제외), 블록sull story9 통과, Bit science whatif05 컷 간격 6초로 불합격 → 만약에 엔진에 장면 안 컷 필요.
- topic_miner(Actions): Zack D. Films·What If RSS에서 터진 편 뽑힘(예: What If 'Earth stops spinning' 12.6배).
- script_pick: 제미나이가 몸 상식·Bit science·로블록스 대본 A·B·C 만듦 → 그록 심사.
