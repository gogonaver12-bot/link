---
name: jarvis-video-factory-reel-review
description: "[참고 프롬프트 · jarvis-video-factory] 릴스 접근 확인 및 프롬프트 개선 (2026-11-06) — 필요할 때 복사해서 쓰는 문안(이 저장소 작업 규칙보다 우선하지 않음)"
---
<!-- 자동 생성: prompts/jarvis-video-factory/reel-review.md 에서 (mother hub sync) -->
<!-- source: gogonaver12-bot/JARVIS-VIDEO-FACTORY feat/video-unified-20261107 docs/reel_review_ko.md (ce68415), 2026-12-11 통합 · 키·계정 정보 없음 확인 -->
<!-- source: gogonaver12-bot/JARVIS-VIDEO-FACTORY feat/video-unified-20261107 docs/reel_review_ko.md (ce68415), 2026-12-11 통합 · 키·계정 정보 없음 확인 -->
# 릴스 접근 확인 및 프롬프트 개선 (2026-11-06)

## 확인 범위

아래 8개 URL을 각각 열었으나 모두 `Online fetch throttled`로 실패했다.
이는 이번 열람 도구의 접근 제한이며, 삭제·비공개 여부를 판정한 것이 아니다.
영상 프레임, 음성, 자막, 제작 도구, 컷 구성은 확인하지 못했다. 영상별 내용 분석이나 공통 성공 패턴을 추정하지 않았다.

| 원본 | 결과 |
| --- | --- |
| https://www.instagram.com/reel/De_qY6Tz_KN/ | 접근 제한, 내용 미확인 |
| https://www.instagram.com/reel/DcTJ8nXhuj0/ | 접근 제한, 내용 미확인 |
| https://www.instagram.com/reel/DfOOBZBFPrU/ | 접근 제한, 내용 미확인 |
| https://www.instagram.com/reel/DfR6R3XJkOl/ | 접근 제한, 내용 미확인 |
| https://www.instagram.com/reel/DeG8hRIsF8P/ | 접근 제한, 내용 미확인 |
| https://www.instagram.com/reel/DbW3S18v9pa/ | 접근 제한, 내용 미확인 |
| https://www.instagram.com/reel/DfI0l9BEcjk/ | 접근 제한, 내용 미확인 |
| https://www.instagram.com/reel/DfESjnIp0Cj/ | 접근 제한, 내용 미확인 |

## 추가 참고 영상 조사

공식 페이지에서 다음 영상 링크와 주제를 확인했다. 재생·대본을 확보하지 못했으므로 영상 자체를 시청·분석한 결과는 아니다.

| 영상 | 발견 근거 및 접근 결과 |
| --- | --- |
| [Shorts TIMELINE Editor](https://www.youtube.com/watch?v=H9KGNAA-LTg) | YouTube 공식 편집 도움말의 링크. 열람 throttled |
| [Shotcut Adding Text](https://www.youtube.com/embed/sfsy3TfV-Gw) | Shotcut 공식 튜토리얼 목록. 열람 throttled |
| [Shotcut Record a Voice-Over](https://www.youtube.com/embed/SkLgpx2E6CI) | Shotcut 공식 튜토리얼 목록. 열람 throttled |

확인 가능한 문서 근거:
- [YouTube Shorts 편집 도움말](https://support.google.com/youtube/answer/13380879?hl=en): 화면 텍스트로 맥락 전달, 타임라인에서 표시 시점 조절, 내레이션으로 부족한 설명 보완.
- [Shotcut 튜토리얼](https://www.shotcut.org/tutorials/): 위 텍스트·음성 튜토리얼 목록 및 무료 오픈소스 편집기 안내.
- [Shotcut 자막 문서](https://forum.shotcut.org/t/view-subtitles/45312): 자막 교정·타이밍 조절·미리보기, SRT 내보내기, 읽기 시간 확보 및 주요 피사체 가림 방지.

## 적용 및 무료 도구 선택

- 기존 `director_prompt_rules()`에 짧은 자막, 읽기 시간, 피사체 가림 방지, 내레이션 맥락 보완 규칙을 추가했다. 이는 공식 문서에서 도출한 제작 제안이며 릴스에서 관찰한 특징이 아니다.
- `ideate()`는 제목·길이만 받으므로 편집 완성도를 평가하도록 하던 문구를 제거했다. 메타데이터는 JSON 데이터로 구분하고 미확인 영상의 관찰 사실을 만들지 않도록 명시했다. 모델 준수를 보장하는 보안 경계는 아니다.
- Shotcut을 선택적 수동 자막 교정·SRT 검수 도구로 제안한다. 설치나 실행은 하지 않았고 프로젝트 의존성에도 추가하지 않았다.
- 기존 렌더러와 FFmpeg 경로를 유지했다. 프롬프트 개선만으로 실제 자막 동기화나 화질 개선이 검증된 것은 아니다.
- 생성 API, TTS, 모델 다운로드, 유료 서비스, 업로드는 실행하지 않는다. 키를 조회·출력하지 않는다.

## 남은 확인

사용 권한이 있는 원본 영상 파일 또는 시간 표시가 있는 자막·프레임이 제공되면 훅, 컷, 자막, 음성, 결말을 관찰 근거와 함께 분석할 수 있다.
현재 main의 `overnight_evolution.yml`에는 `jarvis/**` 변경에 반응하는 push 실행 및 예약 실행이 있다. README의 자동 실행 없음 안내와 다르다. 이번 변경은 별도 브랜치 PR까지만 진행하며 병합·워크플로 실행은 하지 않는다.
