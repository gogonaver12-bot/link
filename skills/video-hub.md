---
name: video-hub
description: "영상 만들 때 먼저 읽는 통합 안내 — 숏츠·시네마틱 다큐·PC 공포/뉴스·AI 실사 드라마·모션그래픽·도트 루프 중 무엇으로 만들지 고르고, 세션들에서 배운 영상 규칙(장면은 항상 움직임, 무료 소스, 목소리 라이선스)을 지킨다."
---
<!-- 2026-12-11 통합: LINK 영상 세션들(숏츠 수익화·AI 비서 자동화·스토리 일관성·영상 세션 통합) + JARVIS-VIDEO-FACTORY(feat/video-unified) + 설치 스킬 -->
# 영상 통합 안내 (LINK · 자비스 영상공장)

## 1. 무엇으로 만들까
| 원하는 영상 | 도구 (명령 / 앱 버튼) | 렌더 위치 |
|---|---|---|
| 매일 AI 숏츠 + 유튜브 업로드 | `python -m mother shorts [--topic]` / 영상제작 → 🚀 만들기 | 클라우드 |
| 얼굴 없는 다큐·설명 영상(카드 보드·카메라 이동) | `mother film "주제" --aspect 9:16 --look night` / 🎞 클라우드 제작 | 클라우드 |
| 같은 다큐를 Supertonic 목소리로 | `mother local plan film "주제"` / 🎞 → 🖥 PC 영상공장 | PC |
| 공포 3D · AI 뉴스 쇼츠 | `mother local plan horror|ainews "브리프"` / 🖥 PC 렌더 쇼츠 | PC |
| AI 실사·애니 드라마(회차) | `mother story new "로그라인"` (Flow 캐릭터 카드로 얼굴 고정) | 클라우드 |
| 모션그래픽·차트·자막 클립(HTML→영상) | `hyperframes` 스킬 (`HYPERFRAMES_NO_TELEMETRY=1`) | 클라우드/PC |
| 도트(픽셀) 루프·게임 장면 | `pixelcore` 스킬 | 클라우드/PC |
| 코드로 그리는 시네마틱 장면 직접 설계 | `cinematic-film` 스킬 (mother film 엔진) | 클라우드/PC |

## 2. 세션들에서 배운 규칙
- **장면은 항상 움직인다**: 정지 화면 금지, 줄(자막)마다 장면 전환 + 느린 줌/카메라 이동, 전환은 너무 빠르지 않게 (AI 비서 자동화 세션, PR #89).
- **캐릭터 일관성**: 드라마는 인물별 고정 외모 설명을 장면 프롬프트 맨 앞에 붙이고 Flow 캐릭터 이미지로 고정 (스토리 일관성 세션, PR #71).
- **장면 프롬프트**: `video_prompt_dna` 5단계 공식(샷·피사체 동작 1개·배경·조명·렌즈), 추상 형용사 금지.
- **무료·상업 가능 소스만**: NASA(퍼블릭 도메인, 우주·과학), Wikimedia Commons(사진마다 출처 표기 — cinematic-film이 credits.md 자동), Pixabay(키 필요, 상업 가능). 글자 박힌 영상은 배경으로 쓰지 않는다. 사진이 모자라면 반복 대신 카드·도형으로 채운다.
- **목소리 라이선스**: Supertonic 3(OpenRAIL-M, 상업 가능, 로컬) 우선 → edge-tts는 비공식 서비스라 수익 채널엔 비권장 → espeak-ng는 시험용.
- **원본 재업로드 금지**: 레퍼런스 영상은 분석용으로만(yt-dlp로 받아도 다시 올리지 않음). 남의 영상 복제 스킬(reverse-any-video 등)은 쓰지 않는다.
- **수익화**: 같은 틀 찍어내기는 유튜브 재사용 콘텐츠로 막힐 수 있다 — 주제·대본·구성을 매번 바꾸고 사실 확인된 내용만.
- **결과 확인**: 렌더 뒤 프레임 3~4장을 뽑아 글자 크기(세로 영상 자막·카드)와 빈 화면을 본다.

## 3. 영상공장 참고 문서 (prompts/jarvis-video-factory/)
`prompt-dna`(장면 DNA) · `reference-analysis`(참고 쇼츠 분석) · `reel-review`(릴스 검토) · `zero-cost-shorts`(로컬 무료 파이프라인) · `upgrade-v4`(입체 위성 회차) · `creature-3d`(창작 괴물 3D) · `prompt-research`(프롬프트 자동 연구)

## 4. PC 준비 (한 번)
`pip install -r .claude/skills/cinematic-film/requirements.txt` + ffmpeg · `tools/local_runner/local_config.json`의 `factory_dir`·`tts_python`·`ko_model`이 맞으면 다큐도 Supertonic 목소리(`film_voice` M1~M5·F1~F5)로 자동.

## 5. 채널 성장 운영
비트머신·블록sull·Bit Science·몸 상식 과학의 제목·대본·영상·성과 분석에는 `skills/shorts-channel-growth.md`를 먼저 적용한다. 기존 원본과 렌더 파이프라인은 보존하고 기획 카드·시청 유지·구독 전환을 비교한다.
