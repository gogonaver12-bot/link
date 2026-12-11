# 도구 검증 기록 (2026-12-09)

| 계정(게시물) | 찾은 것 | 판정 |
|---|---|---|
| moodmode.ai 칼럼(faceless-youtube-channel-claude) | Moh4696/cinematic-skill (MIT, ⭐1.6k) — 주제 1개로 90초 다큐 영상, 무료 로컬 TTS(say/espeak), 사진은 Wikimedia Commons | 설치함(2026-12-10) — 코드 검토 통과(훅 없음, 외부 접속은 Wikimedia·폰트·지도뿐), `.claude/skills/cinematic-film/`, 샘플 25초 렌더 성공 |
| 유튜브 커뮤니티 글(Ugkxq1kmeraPyzUw…) | — | 확인 불가 — 404(삭제·비공개) |
| 인스타 claude.jipsa(Dgo_OADINJ8) | Agent Reach, yt-dlp, watch, earshot, OpenMontage | yt-dlp 이미 있음 · 나머지 확인 불가 — 댓글→DM으로 설치본을 받는 구조이고 공식 저장소 주소 없음 |

## 2026-12-10 추가 (유튜브 15 · 인스타 11 · 웹 1)
| 계정(게시물) | 찾은 것 | 판정 |
|---|---|---|
| 사장님은 말만 합니다(fuNsKrTZTEQ) | 깃허브 인기 클로드 스킬 13개 실측(효과 큼 8) | ponytail 텍스트 규칙만 `skills/ponytail.md`로 설치함(훅 제외) · frontend-design·superpowers 이미 있음 · blender 6개·threejs 7개·logo-design 설치함(2026-12-10 사용자 승인, 유료 생성기 3개 제외) · godot-ai·mcp-for-blender·chrome-devtools-mcp 제외(사용 통계 기본 켜짐) · sprite-gen 제외(유료 계정) |
| devsnack.kr(Dgo2kuwNYJL) | xikhar/pixelcore (MIT, 도트 아트 엔진) | 설치함 — 훅·외부 전송 없음, `.claude/skills/pixelcore/` |
| Todaycoding(YywX3ubXG-c) | Unity 7 알파 변경점 | 반영함 — `skills/game-broken-crown.md` 'Unity 7 대비' |
| scalingwithsoltane(DgpilZ3CqbF) | Jolt·Terrain3D·Effekseer·Voxel Tools·Recast | 게임 스킬에 참고로 기록(무료, 지금 설치 안 함) |
| click.wave.company(Df4qgFXkmiH) | MoneyPrinterTurbo(주제→숏츠 자동) | 이미 있음 — 우리 `shorts_factory`·`film`과 같은 기능 |
| moodmode.ai(DgZz8YVE4Ua) | 제목·첫 5초 검사 스킬 | 확인 불가 — 댓글→DM 구조 · 이미 `hook` 채점 명령 있음 |
| clauder.kr(Dgujbr4k8Qf) | Superpowers·Caveman·Claude Code Setup·Security·OmniRoute | Superpowers 이미 있음 · Caveman 제외(말투 압축 — 기존 짧게 답하기 규칙과 겹침) · 나머지 이름만 있어 확인 불가 |
| milesahead.ai(DggdqCchp5M) | Craft Anything(사이트 복제 스킬) | 제외 — 저장소 미기재·댓글 유도, 남의 디자인 복제 위험 |
| biggie_ai(DgpRY9upwMD) | Claude + Tripo 3D | 제외 — 유료(Pro·API 키), 광고 |
| cl.coach.ai(Dgrr8ShvQHe) | 앱 복제 프롬프트 266줄 | 확인 불가 — 댓글→DM |
| ai.favmag(DgaLOutkiv7) | keep-warm(코드로 만든 20초 애니) | 참고만 — `film`(코드 영상)과 같은 방향 |
| 스마트대디(f9_ER2gbclA) | 제미나이 카본 vs 클로드 페이블 비교·Higgsfield | 참고만 — Higgsfield 유료 |
| 단청 1인 개발(ij_YC7BHIoQ) | Claude Code로 76일 RPG | 참고만 — 서버 먼저, 그림은 AI 분업 |
| 피트니스도서관·해부학 광고·스트레칭·애니·게임 쇼츠 6개 | AI 도구 없음 | 해당 없음 |
| z4L2zPo58Kg·NNA2CFMplcM·BQXfq95ck1E·m4lO8fd9AFc·ZzHRAvOF-PM·ffUD61ps4LY | — | 확인 불가 — 계정 삭제 또는 유튜브 봇 차단 |
| 인스타 저장 컬렉션 1번 | — | 확인 불가 — 로그인 브라우저 필요, PC에서 `python -m mother bisa "인스타 저장소 확인"` |

## 2026-12-11 영상 세션·깃허브 통합
| 출처 | 찾은 것 | 판정 |
|---|---|---|
| 영상 세션 6곳(숏츠 수익화·스토리 일관성·AI 비서 자동화·영상 세션 통합·영상 채팅 통합·영상제작 일일) | 장면 항상 움직임·느린 전환, Flow 캐릭터 고정, NASA·Pixabay 무료 소스 | 이미 LINK에 병합됨 → `skills/video-hub.md`에 규칙으로 정리 (AI 비서 자동화 세션은 신뢰 기기 전용이라 직접 열람 불가) |
| JARVIS-VIDEO-FACTORY feat/video-unified | Supertonic 3 음성 워커(ko_tts_worker.py, OpenRAIL-M 상업 가능) | 연동함 — PC 다큐가 영상공장 목소리 자동 사용(`film_voice`) |
| 〃 docs | 참고 분석·릴스 검토·무료 파이프라인·v4·괴물 3D·프롬프트 연구 6개 | 통합함 — `prompts/jarvis-video-factory/` (키·계정 없음 확인) |
| heygen-com/hyperframes (skills.sh 187만 설치) | HTML→영상 스킬 | 설치함(4개) — 사용 통계 기본 켜짐 → 패치로 끔 · reverse-any-video 제외(영상 복제) |
