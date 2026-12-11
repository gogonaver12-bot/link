---
name: jarvis-video-factory-upgrade-v4
description: "[참고 프롬프트 · jarvis-video-factory] 2026-11-06 수동 시작 개선 회차: 입체 위성 — 필요할 때 복사해서 쓰는 문안(이 저장소 작업 규칙보다 우선하지 않음)"
---
<!-- 자동 생성: prompts/jarvis-video-factory/upgrade-v4.md 에서 (mother hub sync) -->
<!-- source: gogonaver12-bot/JARVIS-VIDEO-FACTORY feat/video-unified-20261107 docs/upgrade_v4_ko.md (ce68415), 2026-12-11 통합 · 키·계정 정보 없음 확인 -->
<!-- source: gogonaver12-bot/JARVIS-VIDEO-FACTORY feat/video-unified-20261107 docs/upgrade_v4_ko.md (ce68415), 2026-12-11 통합 · 키·계정 정보 없음 확인 -->
# 2026-11-06 수동 시작 개선 회차: 입체 위성

사용자가 예약을 기다리지 않고 즉시 업그레이드를 요청했다. 기존 v3의 큰 한계 중 평면적인 주 피사체를 이번 범위로 선택했다. 다른 작업의 미커밋 파일을 보존하기 위해 `feat/shorts-v4-depth-20261106` 별도 worktree에서 진행한다.

## 참고 근거

- 이전에 확인한 K/DA FIRESTARTER 영상의 공간감·조명 분석 기록을 재사용했다. 이번 회차에 새 영상을 시청했다고 주장하지 않는다.
- [NASA Dawn 우주선 설명](https://science.nasa.gov/mission/dawn/technology/spacecraft/)의 본체·태양광 패널·통신 안테나라는 일반 구성 요소를 참고했다. 본문을 확인했으며 이미지·모델·음성은 내려받거나 사용하지 않았다. 결과는 Dawn 복제품이나 정확한 과학 모델이 아닌 자체 설계한 창작 위성이다.
- Blender 카메라 공식 문서 열람은 도구에서 HTTP 402 오류로 실패했다. 해당 문서를 확인한 근거로 쓰지 않았으며 결제를 시도하지 않았다.

## 이번 변경

기존 렌더러에 선택적인 장면 그리기 연결점을 추가해 v2/v3 기본 동작을 유지한다. `jarvis.shorts_v4`에서 직접 만든 다각형 모델을 원근 투영하고 깊이 순으로 그린다. 본체·방열판·태양광 셀·접시형 안테나를 모델링하고 면의 방향에 따라 명암을 계산한다. 좌우/상하 회전으로 화면에서 보이는 면과 크기가 달라진다. 새 패키지·실행 바이너리·다운로드 모델은 없다.

초기 정지 화면 검사에서 큰 패널 면의 평균 깊이 정렬 때문에 태양광 셀이 일부 가려졌다. 해당 덮개 면을 제거하고 테두리와 개별 셀로 구성해 수정했다. 완전한 깊이 버퍼나 광선 추적 렌더러는 아니므로 영화급 재질·반사·그림자를 구현했다고 주장하지 않는다.

## Claude 사용 여부

Claude 사용량 페이지는 재로그인 화면으로 이동해 추가 과금 비활성화를 확인할 수 없었다. 이번 회차에 Claude 모델 호출은 하지 않았고 Codex가 구현했다. 사용자의 인증 정보·결제 설정을 바꾸지 않았다.

## 실행

```powershell
python -m jarvis.shorts_v4 --assets "../assets" --ko-model "../assets-ko-tts/supertonic-3" --tts-python "../venv-ko-tts/Scripts/python.exe" --output "../shorts-runs-v4" --limit 1
python -m pytest tests/test_shorts_v4.py tests/test_shorts_v3.py -q
```

개별 실행 결과와 실제 MP4 검증은 실행 폴더의 report.json 및 validation.json으로 확인한다. 미완성 결과를 완료로 취급하지 않는다. 추가 API/서비스 결제 0원이며 기존 구독·전기 비용은 미측정이다. 판매·조회수·입금은 검증하지 않는다.
