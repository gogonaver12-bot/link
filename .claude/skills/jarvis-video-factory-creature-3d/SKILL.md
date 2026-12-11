---
name: jarvis-video-factory-creature-3d
description: "[참고 프롬프트 · jarvis-video-factory] 창작 괴물 3D 제작: 청음실 — 필요할 때 복사해서 쓰는 문안(이 저장소 작업 규칙보다 우선하지 않음)"
---
<!-- 자동 생성: prompts/jarvis-video-factory/creature-3d.md 에서 (mother hub sync) -->
<!-- source: gogonaver12-bot/JARVIS-VIDEO-FACTORY feat/video-unified-20261107 docs/creature_3d_ko.md (ce68415), 2026-12-11 통합 · 키·계정 정보 없음 확인 -->
<!-- source: gogonaver12-bot/JARVIS-VIDEO-FACTORY feat/video-unified-20261107 docs/creature_3d_ko.md (ce68415), 2026-12-11 통합 · 키·계정 정보 없음 확인 -->
# 창작 괴물 3D 제작: 청음실

기존 2D/v4 제작 경로를 보존하고 `jarvis.creature_factory`를 별도 실행 경로로 추가했다. 외부 모델을 가져오지 않고 Blender에서 격리실과 네 팔·큰 귀를 가진 창작 괴물 '되울림'을 만든다. SCP 설정·개체·로고·문서를 사용하지 않는다.

## 구현 범위

- 151개 오브젝트, 111개 메시와 곡선, 절차적 재질, 청색/주황 조명, 문 열림, 다섯 카메라 구도.
- 몸체 이동과 네 팔의 부모 관절 회전. 스킨/아마추어 리깅·물리 기반 보행·모션 캡처는 구현하지 않았다.
- 기존 승인 로컬 Supertonic 3 한국어 TTS, 자체 합성한 노크/공간음, ASS 자막, FFmpeg MP4 조립 및 전체 디코딩 검사.
- 720×1280·24fps 원본 렌더를 1080×1920으로 확대한다. 네이티브 FHD 또는 영화급 사실성으로 표현하지 않는다.
- 장면/괴물은 이 작품에 맞춘 절차적 모델이다. 임의 주제에서 원하는 3D 모델이 자동 생성되는 범용 서비스가 아니다.

## 도구·권리

공식 Blender 4.5.15 LTS Windows x64 ZIP을 프로젝트 작업 폴더에만 풀었다. 공식 SHA256 목록과 대조 후 실행했다. 전역 Python/패키지/설치 설정은 바꾸지 않았다.

검증한 ZIP SHA256: `52dd02fd74877fa08e74b67d7854cf32468a232c02aaa19b6844c91285574f8d`.

- 공식 배포: https://download.blender.org/release/Blender4.5/
- Blender 라이선스: https://www.blender.org/about/license/ — GPL 프로그램 라이선스와 제작한 작품의 권리는 구분된다. 공식 안내에서 제작물 및 .blend의 상업적 사용 가능 여부를 확인했다.
- 음성 모델과 Noto Sans KR은 기존 `shorts_v2`의 해시 검증 및 개별 라이선스 조건을 그대로 적용한다. AI 음성 표기를 영상에 포함한다. OpenRAIL-M 사용 제한도 유지한다.
- 영상/모델/음악 다운로드와 유료 생성 API는 사용하지 않는다. 창작 설정·기하·효과음으로 제작했지만 전 세계 작품과 비유사성 또는 법적 무위험을 보증하지 않는다.

## 실행

저장소 작업 폴더에서 기존 로컬 의존성이 있는 Python과 FFmpeg를 사용한다. 아래 경로는 이번 호스트의 형제 작업 폴더 구성이다. `prepare`가 출력한 고유 `job.json`을 다음 단계에 전달한다.

```powershell
python -m jarvis.creature_factory prepare --output "../creature-runs" --assets "../assets" --ko-model "../assets-ko-tts/supertonic-3" --tts-python "../venv-ko-tts/Scripts/python.exe"
python -m jarvis.creature_factory render --preview --job "<job.json>" --blender "../blender-portable/runtime/blender-4.5.15-windows-x64/blender.exe"
python -m jarvis.creature_factory render --job "<job.json>" --blender "../blender-portable/runtime/blender-4.5.15-windows-x64/blender.exe"
python -m jarvis.creature_factory assemble --job "<job.json>"
```

미리보기 단계에서 `.blend`와 장면 3개를 생성한다. 화면을 검토한 뒤 전체 프레임을 렌더한다. 기존 프레임/로그/영상 덮어쓰기를 거절하며 누락 프레임이 있으면 조립하지 않는다. 실패 시 로그 원인을 확인하고 새 실행 폴더를 사용한다. 무한 재시도나 유료 대체 실행은 없다. 배포한 .blend를 다른 폴더에서 다시 렌더할 때는 Blender 출력 경로를 새 폴더로 지정해야 한다.

## 비용·성과·한계

추가 API/서비스 결제 0원. 기존 구독·전력·하드웨어 비용은 미측정이며 총 제작비 0원이라는 뜻이 아니다. 외부 게시·조회수·판매·수익 검증은 하지 않았다. Claude의 추가 과금 비활성 상태를 확인할 수 없어 호출하지 않았고 Codex가 로컬 구현했다. 장면 밝기·괴물 재질·유기적인 움직임은 후속 개선 여지가 있다. 실제 실행 결과는 각 실행 폴더의 `scene_manifest.json`, `validation.json`, `status.json`에서 확인한다.

## 이번 실행 검증

2026-11-06(KST) 샘플 1편 완료: 568프레임, 23.666667초, 1080×1920, 24fps, H.264/AAC, 12,122,525바이트. MP4 전체 디코딩 통과, 최종 오디오 RMS 4180.85/peak 26425(16bit PCM). Python 구문 및 모듈 CLI 실행, 실제 Blender 장면 생성/전체 렌더/FFmpeg 조립을 실행했다. 최종 영상의 1·6·11·15.2·20초 화면을 검사해 한국어 자막과 장면 구도를 확인했다. 청취 평가는 수행하지 않았다. 영상 SHA256은 `0bb606a4fb47ae14809916e7fa1da4e7d5bba944c1c6ec2c616ba5a147ec56ce`이다.
