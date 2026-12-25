# AI 없이 이어서 제작 (몸 상식 과학)
기존 `factory/bs_core.py`와 품질 검수 도구를 그대로 사용하는 추가 로컬 실행 경로입니다.
클로드/다른 AI 한도 또는 네트워크가 없어도 준비된 에피소드만 실행합니다. 새로운 주제를 자동 창작하거나 의학 검증을 건너뛰지 않습니다.

1. Claude 작업 컴퓨터에서 쓰던 공장 작업 디렉터리(렌더 코드, `scripts.json`, `episodes/`, `fonts/`, `channel/`, `voice/<id>/`가 모두 있는 폴더), 기존 growth 검수 폴더, 최신 LINK main의 `data/upload_queue.json` 사본을 준비합니다.
2. 계획 확인 (읽기 전용, 인터넷·AI 호출 없음):
   ```sh
   python3 offline_batch.py --workdir ./work --queue ./upload_queue.json --output ./offline_media
   ```
3. 미제작·사실 확인 완료·캐시 음성 존재·렌더 소스 준비된 편 중 한 편만 기존 렌더로 제작합니다. 먼저 계획을 확인한 뒤 실행하세요.
   ```sh
   python3 offline_batch.py --workdir ./work --queue ./upload_queue.json --output ./offline_media --growth-dir ./growth --run --limit 1
   ```
4. 기존 품질 검수 `qa_all`, `pass_all` 모두 통과해야 `offline_media/<id>/`에 영상, 설명, 설정, 검수 기록이 남습니다. 실패는 실패로 반환하고 원본/기존 결과를 덮어쓰지 않습니다.
5. 정상 영상은 기존 검토 흐름으로 대기열에 넣을 수 있습니다. 이 도구 자체는 GitHub 업로드, 공개 게시, AI API, TTS 서비스를 호출하지 않습니다.

`already_queued`는 현재 대기열에서 준비·업로드·업로드 실패 여부와 무관하게 이미 만든 영상입니다. 업로드 오류 때문에 같은 영상을 다시 만들지 않습니다.
`cached_voice_missing` 또는 `fact_review_required`는 추가 준비가 필요하다는 뜻입니다.
이 로컬 경로는 실제 PC가 꺼져 있을 때 자동으로 실행되는 서비스가 아닙니다. PC에 설치된 기존 런타임, 폰트, ffmpeg, numpy/Pillow가 필요합니다. GitHub Actions 렌더는 다시 켜지 않았습니다.
