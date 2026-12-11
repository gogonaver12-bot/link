---
name: jarvis-video-factory-zero-cost-shorts
description: "[참고 프롬프트 · jarvis-video-factory] 로컬 쇼츠 제작 파이프라인 — 필요할 때 복사해서 쓰는 문안(이 저장소 작업 규칙보다 우선하지 않음)"
---
<!-- 자동 생성: prompts/jarvis-video-factory/zero-cost-shorts.md 에서 (mother hub sync) -->
<!-- source: gogonaver12-bot/JARVIS-VIDEO-FACTORY feat/video-unified-20261107 docs/zero_cost_shorts_ko.md (ce68415), 2026-12-11 통합 · 키·계정 정보 없음 확인 -->
<!-- source: gogonaver12-bot/JARVIS-VIDEO-FACTORY feat/video-unified-20261107 docs/zero_cost_shorts_ko.md (ce68415), 2026-12-11 통합 · 키·계정 정보 없음 확인 -->
# 로컬 쇼츠 제작 파이프라인

기존 API 모듈·렌더러·AGENTS.md를 변경하지 않는 별도 실행 경로다. 기존 렌더러의 외부 Edge TTS 호출과 작업 폴더 삭제를 사용하지 않는다. 새 파이프라인은 결제, API 키 접근/변경, 게시, 고객 연락, 파일 삭제 기능이 없다.

## 실행

Python 3.12와 기존 Pillow, PATH의 FFmpeg/ffprobe가 필요하다. 이 작업은 설치되어 있던 Python 3.12.10, Pillow 13.0.0, pytest 9.2.0, FFmpeg 9.0.2에서 검증했다. 저장소 requirements.txt의 고정 버전과 실제 호스트 버전이 다르므로 다른 버전까지 통과했다고 보지 않는다. 전역 설치와 기존 requirements 변경은 수행하지 않았다.

저장소 루트에서 PowerShell 또는 CMD로 실행한다. 공백·한글 경로는 따옴표로 감싼다.

```powershell
python scripts/prepare_shorts_assets.py --directory "../assets" --download
python -m jarvis.shorts_factory --assets "../assets" --output "../shorts-runs" --limit 3
```

첫 명령은 공개 파일을 한 번 내려받아 로컬에 준비한다. TTS 온라인 서비스나 유료 API를 사용하지 않는다. 이 컴퓨터에서는 이미 준비했으므로 `--download` 없이 무결성 검사만 하면 된다. 다운로드/설치 패키지의 실행 권한을 우회하지 않는다. 잠금 파일의 SHA-256과 다르거나 파일이 부분적으로 존재하면 덮어쓰지 않고 중단한다. 새 다운로드 폴더를 사용하거나 변경된 파일을 검토해야 한다. Python 패키지는 자동 설치하지 않는다.

기본 `--planner demo`는 예제 대본을 이용하며 네트워크 호출을 하지 않는다. API 키 유무와 관계없이 클라우드 서비스로 대체하지 않는다. 수동 대본은 `--plan "대본.json"`으로 지정한다. 같은 경로에서 다시 실행해도 고유 실행 폴더에 저장하므로 이전 결과를 보존한다.

```powershell
python -m jarvis.shorts_factory --assets "../assets" --output "../shorts-runs" --planner ollama --limit 3
python -m pytest tests/test_shorts_factory.py -q
```

Ollama 모드는 이미 설치된 `qwen2.5-coder:7b`만 고정된 `127.0.0.1:11434`로 호출한다. 프록시를 사용하지 않는다. 모델 자동 다운로드·유료 대체·Claude 개인 인증 사용은 없다. 모델의 형식 오류/연결 오류는 최대 두 번 시도하고 실패를 기록한다. 입력 검증은 품질이나 독창성을 보증하지 않으므로 자동 생성 대본은 판매 전 검토해야 한다. 이번 샘플은 실제 로컬 Ollama 초안의 부실한 문장 길이와 이야기 구성을 확인하고 수정한 예제 대본으로 제작했다. 수정 없는 Ollama 자동 생성의 판매 품질이 검증된 것은 아니다.

## 단계와 결과

1. 주제: 신호·씨앗·노을의 창작 SF 세 주제. 실시간 트렌드 조사 결과로 표시하지 않는다.
2. 대본: 주제당 다섯 장면, 영어 내레이션과 한국어 번역. 허용된 주제 ID와 길이를 검사한다.
3. TTS: 로컬 Piper 2023.11.14-2, `en_US-ljspeech-high`. 실제 WAV 길이·음량을 측정한다. 한국어 TTS는 이번 구현 범위에 포함하지 않는다.
4. 영상: 자체 생성 모션그래픽. 외부 영상, 음악, 로고, 인물 사진을 수집하지 않는다.
5. 자막: 장면별 음성 길이에 맞춘 한국어 화면 자막과 한국어/영어 SRT. 단어 단위 강제 정렬은 아니다.
6. 렌더링: 720×1280에서 그린 그래픽을 1080×1920으로 확대, 30fps H.264/AAC MP4. 음성 음량 정규화와 faststart 적용.
7. 검증: 전체 프레임·음성 디코딩, 해상도/코덱/길이, A/V 길이 차이, 최종 음성 RMS와 해시. 음성 의미·발음·번역·판매 적합성의 자동 판정은 하지 않는다.

실행 폴더에는 `report.json`, 각 작품 폴더에는 MP4, `script.json`, `captions.ko.srt`, `captions.en.srt`, `validation.json`, 장면 미리보기와 중간 파일이 남는다. 실패한 작품은 원인과 함께 기록하고 다음 작품을 계속한다. 인코딩 실패는 최대 한 번 재시도하고 실패 파일도 남긴다. 무한 재시도나 무기한 백그라운드 서비스는 없다.

## 비용과 권리

- 추가 서비스 결제/API 지출은 0원이다. 기존 구독 사용량, 전기, 장비 비용은 측정하지 않았으므로 총 운영원가가 0원이라고 주장하지 않는다.
- [Piper](https://github.com/rhasspy/piper/blob/2023.11.14-2/LICENSE.md)는 MIT다. 번들 eSpeak NG는 GPL, ONNX Runtime은 MIT이며 이번에는 로컬 실행만 하고 실행 파일을 납품물이나 Git에 재배포하지 않는다.
- [음성 저장소](https://huggingface.co/rhasspy/piper-voices/blob/main/README.md)는 MIT로 표시된다. [개별 모델 카드](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/high/MODEL_CARD)는 LJ Speech를 퍼블릭 도메인으로 표시한다. [데이터 제공자](https://keithito.com/LJ-Speech-Dataset/)는 미국 내 퍼블릭 도메인과 이용 제한 없음을 명시한다. 모든 국가의 권리나 음성에 대한 독점권까지 보증하는 것은 아니다. 특정 인물 사칭·추천 표현을 넣지 않는다.
- Noto Sans KR은 [SIL OFL 1.1](https://github.com/google/fonts/blob/main/ofl/notosanskr/OFL.txt)이다. 해당 조건은 폰트로 만든 문서/영상 자체를 OFL로 배포하도록 요구하지 않는다. 폰트 원본은 별도 판매하지 않는다.
- 로컬 Qwen2.5-Coder-7B 모델은 Apache-2.0이다. 그래픽은 이번 코드에서 생성하며 스톡 영상·BGM의 제3자 권리 문제를 추가하지 않는다. AI 대본의 전 세계 유일성이나 저작권 등록 가능성은 검사하지 않았다.
- FFmpeg는 설치된 GPL 활성화 빌드를 로컬 실행했다. 도구 라이선스와 출력 영상의 권리는 구분한다. 코덱 특허 등 모든 지역의 법률상 지출 가능성까지 0원으로 보증하지 않는다.

## v2 경로: 한국어 음성·훅·덩어리 자막 (2026-11-05 추가)

v1(`jarvis.shorts_factory`)은 그대로 두고 별도 진입점 `jarvis.shorts_v2`를 추가했다. 참고 분석과 적용 근거는 `docs/reference_analysis_ko.md`에 있다.

```powershell
python -m venv "../venv-ko-tts"
& "../venv-ko-tts/Scripts/python.exe" -m pip install "supertonic==1.3.1"
python -I scripts/prepare_ko_tts.py --directory "../assets-ko-tts/supertonic-3" --download
python -m jarvis.shorts_v2 --assets "../assets" --ko-model "../assets-ko-tts/supertonic-3" --tts-python "../venv-ko-tts/Scripts/python.exe" --output "../shorts-runs-v2" --limit 1
python -m pytest tests/test_shorts_factory.py tests/test_shorts_v2.py -q
```

- 한국어 TTS: Supertone **Supertonic 3** (Hugging Face `Supertone/supertonic-3`, 리비전 `3cadd1ee6394adea1bd021217a0e650ede09a323`), 고정 음성 스타일 `M3`. 파일 SHA-256은 `jarvis/ko_tts.lock.json`에 고정했고 다르면 실행하지 않는다. 실행 시 `auto_download=False`로 네트워크를 쓰지 않는다. 전역 Python이 아닌 별도 venv에서만 실행한다.
- 권리: 모델 가중치는 BigScience **OpenRAIL-M**(2022-08-18). 상업적 사용 금지 조항은 없고 출력물 권리를 주장하지 않는다(6조). 다만 Attachment A (e)에 따라 **기계 생성임을 명확히 표시**해야 하므로 화면 상단과 종료 카드에 "AI 음성"을 넣었다. 사칭·딥페이크 금지(g). 모델 파일을 재배포하면 라이선스 사본과 사용 제한 고지가 필요하므로 Git·납품물에 포함하지 않는다. 7조에 따라 최신 버전 사용 노력 의무가 있어 2보다 최신인 3을 선택했다. 학습 데이터의 출처와 화자 동의 정보는 공개 문서에서 확인하지 못했다.
- SDK `supertonic` 1.3.1은 MIT, 의존성 onnxruntime MIT, numpy BSD-3 등, soundfile BSD-3, huggingface_hub Apache-2.0 (설치된 패키지 메타데이터 기준).
- 배경 화음·효과음은 `jarvis/shorts_v2.py`에서 수식으로 생성한다(외부 음원·샘플·멜로디 없음). 그래픽도 코드로 그린다.
- 자막 시점은 글자 수 비례 추정이며 강제 정렬이 아니다. 자막은 화면 높이 55~76% 안에 있지 않으면 렌더링을 실패시킨다.
- v2 그림은 `signal` 이야기 전용이다. `seed`·`sunset`은 장면 그림을 새로 만들어야 하므로 이번에 제작하지 않았다.

## v3 경로: 영화적 색보정·빛·임팩트 (2026-11-06 추가)

`jarvis.shorts_v3`는 v2와 같은 대본·한국어 음성·자막·검증을 쓰고, 화면 마감과 효과음만 추가한다. v2 출력은 그대로다(v2에는 기본값이 `None`인 선택적 연결 지점만 추가). 근거는 `docs/reference_analysis_ko.md`의 v3 절.

```powershell
python -m jarvis.shorts_v3 --assets "../assets" --ko-model "../assets-ko-tts/supertonic-3" --tts-python "../venv-ko-tts/Scripts/python.exe" --output "../shorts-runs-v3" --limit 1
python -m pytest tests/test_shorts_factory.py tests/test_shorts_v2.py tests/test_shorts_v3.py -q
```

- 화면: 장면별 색보정(차가운 저채도 → 반전 순간 따뜻한 고채도), 블룸, 빛줄기, 깊이별 입자, 비네트, 그레인, 반전 순간 섬광·흔들림. 자막·훅·제목 글자는 마감 처리 뒤에 그려 선명도를 유지한다.
- 소리: 반전 전 저음 박동, 상승음, 반전 순간 저음 타격. 모두 수식으로 합성했다.
- 렌더링 시간은 v2보다 길다(프레임당 후처리 추가). 새 외부 소재·패키지는 없다.

## 3D 공포 쇼츠 경로 (2026-11-06 추가)

`jarvis.shorts_horror3d`는 오리지널 공포 단편 "복도 센서등"(`examples/shorts_horror_3d.json`)을 실제 3D 장면으로 렌더링한다. Blender나 GPU 라이브러리를 설치하지 않고, 이미 있는 numpy로 광선을 계산한다.

```powershell
python -m jarvis.shorts_horror3d --assets "../assets" --ko-model "../assets-ko-tts/supertonic-3" --tts-python "../venv-ko-tts/Scripts/python.exe" --output "../shorts-runs-horror3d"
python -m pytest tests/test_shorts_horror3d.py -q
```

- 장면: 문 패임·센서등·비상구 표시가 있는 아파트 복도(원근 카메라로 걷기), 현관 렌즈 시점(어안 렌즈), 현관 내부(보이지 않는 두 인물의 그림자를 계산).
- 조명: 센서등마다 거리 감쇠·안개 번짐·깜빡임, 비상구 초록빛, 현관 잠금장치 불빛. 432×768로 렌더링 후 720×1280, 최종 1080×1920.
- 소리: 방 소음·저음 드론, 등을 따라가는 형광등 웅웅거림, 스위치 딸깍, 심장 박동, 불협화음 효과, 반전 직전 무음. 모두 수식으로 합성.
- 렌더링은 CPU로 프레임당 약 1초. 장면 기하는 단순 상자이며 인물·캐릭터 모델은 없다.
- 대본 규칙은 v1/v2 규칙을 그대로 적용한다(이야기 id만 별도 규칙).

## 수익과 지속 실행

2026-11-04~11-17의 순이익 20만 원은 검증 목표다. 이번 작업은 게시나 고객 연락을 하지 않으므로 실제 조회수, 계약, 입금, 순이익 데이터가 없다. 제작 완료를 판매 또는 수익 달성으로 표시하지 않는다. `report.json`의 매출·조회수·순이익은 `null`이다. 순이익 검증에는 실제 입금, 환불, 수수료, 제작비 증빙이 필요하다.

현재 로컬 작업 세션에서 최대 세 편을 처리하고 종료한다. 별도 예약 작업이나 항상 실행되는 서비스를 등록하지 않았다. [Work 공식 안내](https://learn.chatgpt.com/docs/get-started-with-work)의 실행 환경 구분에 따라 로컬 파일·도구를 쓰는 이 작업이 컴퓨터 종료 후 그대로 계속된다고 보장하지 않는다. 완료 파일은 디스크에 남는다.
