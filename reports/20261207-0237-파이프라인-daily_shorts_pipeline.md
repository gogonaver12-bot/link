# 파이프라인: 매일 숏츠 제작 및 성과 기반 대본 개선 파이프라인

### viral_analyst: 전일 업로드된 숏츠의 조회수와 성과 지표를 분석하여 다음 대본에 반영할 개선 포인트를 도출합니다.
전일 업로드된 숏츠의 **조회수, 지속시간(Retention), 이탈 구간, 좋아요/댓글/공유 수** 등 주요 성과 지표 데이터를 입력해 주시면, 아래 프레임워크에 맞춰 즉시 개선 포인트를 도출하고 다음 대본에 반영할 수정안을 제시해 드리겠습니다.

---

### 📋 분석 요청 양식 (복사해서 채워주세요)

1. **전일 업로드 영상 주제/제목:**
2. **조회수 & 구독자 수:** (예: 조회수 1.5만 / 구독자 3,000명 → 구독자의 5배 달성 여부 확인)
3. **평균 시청 지속시간 & 조회율(AVD / VTR):** (예: 50초 영상 중 평균 32초 시청, 조회율 64%)
4. **유의미한 지표:** (좋아요 몇 개, 댓글 몇 개, 공유 몇 개, 보관/저장 몇 개)
5. **유튜브 스튜디오 '시청자 유지' 그래프 특징:** (예: 3초 만에 40% 이탈 / 특정 구간에서 급격한 상승 등)
6. **다음에 쓸 다음 대본 초안:**

---

데이터를 남겨주시면 **[02 성과 분석]**과 **[04 대본 각색]** 원칙에 따라 즉시 피드백을 시작합니다.

### shorts_writer: 바이럴 분석 결과를 바탕으로 트렌디하고 몰입감 있는 오늘의 숏츠 대본을 작성합니다.
트렌디한 숏츠 심리 레버(호기심 갭, 감정적 거울, 갈등 엔진)를 결합하여 스크롤을 멈추게 하는 30초 분량의 바이럴 대본을 작성하고 `workspace/viral_short_script.md`에 저장했습니다.

결론 중심의 숏츠 대본 구성은 위 마크다운 파일을 확인해 주세요.

### shorts
🔒 새 채널(F ai-LAB) 연결 전 → 비공개로 업로드 (google_login_youtube.bat 실행하면 새 채널 공개)
Traceback (most recent call last):
  File "/home/runner/work/link/link/shorts_factory/upload.py", line 99, in <module>
    stats() if a.stats else upload(a.video, a.private) if a.video else ap.print_help()
    ^^^^^^^
  File "/home/runner/work/link/link/shorts_factory/upload.py", line 77, in stats
    api, rows = yt(), []
                ^^^^
  File "/home/runner/work/link/link/shorts_factory/upload.py", line 28, in yt
    creds.refresh(Request())
  File "/opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/google/auth/credentials.py", line 547, in refresh
    self._perform_refresh_token(request)
  File "/opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/google/oauth2/credentials.py", line 435, in _perform_refresh_token
    ) = reauth.refresh_grant(
        ^^^^^^^^^^^^^^^^^^^^^
  File "/opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/google/oauth2/reauth.py", line 367, in refresh_grant
    _client._handle_error_response(response_data, retryable_error)
  File "/opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/google/oauth2/_client.py", line 75, in _handle_error_response
    raise exceptions.RefreshError(
google.auth.exceptions.RefreshError: ('invalid_grant: Token has been expired or revoked.', {'error': 'invalid_grant', 'error_description': 'Token has been expired or revoked.'})
📊 규칙 피드백:
평균 시청지속률 0% (<70%) → 훅 더 짧게, 전체 30초 이하로
최고 조회수 1천 미만 → 주제 바꿔 A/B 테스트(같은 날 다른 주제 3개)
베스트: '침대에 누워도 잠이 안 오는 진짜 이유' 스타일 반복 / 워스트: '제42구역: 속삭이는 거울 1화 | 제42구역: 속삭이는 거울 - 제1화' 주제 중단
🤖 사용 AI: gemini:gemini-flash-lite-latest

🤖 AI 분석:
기존 채널에서 조회수가 높았던 영상들은 일상 속 호기심이나 AI 툴을 활용한 실험적 주제였습니다. 반면 조회수가 낮은 영상들은 수면이나 우주 등 다소 진부하거나 반복적인 주제였습니다. 벤치마크 데이터를 분석한 결과, 대중적으로 시각적 호기심을 자극하는 'AI 기술을 활용한 신기한 시각화 및 실험' 주제가 단기간에 폭발적인 반응을 이끌어내고 있습니다. 따라서 기존 수면·우주 테마에서 벗어나, 'AI에게 평범한 일상을 터무니없는 조건으로 시뮬레이션해달라고 시켰을 때 벌어지는 결과'를 다루는 실험실 콘셉트로 시청 지속 시간을 높이고자 합니다.
📝 027.json: AI에게 100년 뒤 미래의 서울 교통체계를 시뮬레이션해달라 해봤더니
027.json: 훅 39→56점으로 개선
027.json: 표지 문구 → 신호등이 사라진 / 미래 서울 도로의 / 진짜 모습 1가지
🔎 무료 실사 영상 검색: ['future seoul city', 'flying cars animation', 'ai simulation', 'futuristic traffic', 'sci-fi city']
  ⚠️ Gemini 이미지 불가(429) → 무료 이미지 AI(Pollinations)로
  🎨 AI 이미지 future seoul city: ai_542681a7609b.jpg
  ⏳ 무료 이미지 AI 잠깐 대기 45초
  🎨 AI 이미지 flying cars animation: ai_fed387509fbc.jpg
  ⏳ 무료 이미지 AI 잠깐 대기 43초
  🎨 AI 이미지 ai simulation: ai_7cb3f3ff1d95.jpg
  ⏳ 무료 이미지 AI 잠깐 대기 44초
  🎨 AI 이미지 futuristic traffic: ai_b3a2c60898c7.jpg
  ⏳ 무료 이미지 AI 잠깐 대기 45초
  ⏳ 무료 이미지 AI 잠깐 대기 13초
  ⏳ 무료 이미지 AI 잠깐 대기 34초
  🎨 AI 이미지 sci-fi city: ai_3f6e09c3e024.jpg
  ⚠️ Gemini 영상 불가(429) — AI Studio 결제 연결이 필요할 수 있어요
✅ /home/runner/work/link/link/shorts_factory/out/027.mp4 (34.9초)
e_error_response(response_data, retryable_error)
  File "/opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/google/oauth2/_client.py", line 75, in _handle_error_response
    raise exceptions.Refre
