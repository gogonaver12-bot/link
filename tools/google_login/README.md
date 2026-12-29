# 구글 1회 연결 (유튜브·블로그 자동 업로드)

1. [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) · [Blogger API](https://console.cloud.google.com/apis/library/blogger.googleapis.com) → **사용**
2. [OAuth 동의 화면](https://console.cloud.google.com/auth/overview): 외부 · 앱 이름·이메일 입력 → 대상(Audience)에 내 이메일 테스트 사용자 추가 → **앱 게시(프로덕션)**
3. [OAuth 클라이언트 만들기](https://console.cloud.google.com/auth/clients/create): 유형 **데스크톱 앱** → 만들기 → **JSON 다운로드** → 이 폴더에 `client_secret.json` 으로 저장
4. **google_login.bat 더블클릭** → 브라우저에서 계정 선택 → (경고 시 '고급' → '이동') → **허용**
5. 나온 값 4개를 GitHub Secrets에 붙여넣기 (GitHub CLI 로그인돼 있으면 자동 저장)

`client_secret.json` 은 저장소에 올리지 마세요(.gitignore 처리됨).

## 새 유튜브 채널(F ai-LAB)로 올리기
1. youtube.com → 프로필 → 채널 전환 → **채널 만들기** → 이름 `F ai-LAB`
2. 이 폴더의 `google_login_youtube.bat` 더블클릭 → 브라우저에서 **F ai-LAB** 선택 → 허용
3. `YOUTUBE_OAUTH_REFRESH_TOKEN` 이 Secrets 에 저장되면 다음 실행부터 숏츠는 새 채널로 올라가요 (블로그는 기존 계정 그대로)


## AI 실사 드라마를 다른 구글 계정으로 올리기
1. 다른 구글 계정으로 youtube.com 로그인 → 프로필 → **채널 만들기** (이름 예: AI 실사 드라마)
2. 구글 클라우드 콘솔 → API 및 서비스 → OAuth 동의 화면 → **테스트 사용자**에 그 다른 계정 이메일 추가 (앱이 '테스트' 상태일 때 필수, 안 하면 "액세스 차단됨")
3. PC에서 `google_login_story.bat` 실행 → 브라우저에서 **다른 계정** 선택 → 허용 → `YOUTUBE_STORY_REFRESH_TOKEN` 자동 저장
4. 그 전까지 만든 드라마는 메인 채널에 안 올리고 보관함(GitHub 릴리스 story-backlog)에 저장 → 연결되면 매일 실행 때 오래된 순서로 자동 업로드


## 채널 여러 개를 한 번에 연결
`google_login_all.bat` 더블클릭 → 열린 창에서 앱 게시(한 번) → 연결 시작 → 채널마다 고르고 허용. 끝나면 스스로 다음 채널로 넘어가요.
다른 채널을 고르면 저장하지 않고 다시 고르게 해요. 키는 GitHub Secrets 로만 가고 화면이나 파일에 남지 않아요. GitHub CLI 로그인이 필요하고, 없으면 링크 앱의 '채널 한 번에 연결'을 쓰면 돼요.
