# Video-studio: AI를 못 쓸 때 로컬에서 이어서 렌더
기존 Blender 원본 장면과 타임라인을 사용합니다. 삭제한 GitHub Actions 렌더는 다시 켜지 않습니다.
현재 GitHub의 `bs21`은 대본·15개 장면 배정·900프레임 타임라인과 별도 voice 브랜치의 음성이 있지만, 작업 컴퓨터로 옮긴 `scenes/bs21_e1.py`, `bs21_e2.py`, `bs21_e3.py`가 이 브랜치에 없습니다. 실제 원본 파일을 먼저 가져와야 합니다. 비슷한 장면을 새로 만들어 대체하지 않습니다.

- `python local_resume.py --root <video-studio 작업 폴더> --ep bs21 --out <새 결과 폴더>`: 계획만 조회, 필요한 파일·누락 프레임 확인.
- `python local_resume.py --root <작업 폴더> --ep bs21 --out <새 결과 폴더> --frames 0,78,146 --render`: 실제 기존 장면 미리보기.
- `python local_resume.py --root <작업 폴더> --ep bs21 --out <같은 결과 폴더> --render --join`: 동일 설정 전체 프레임 처리, 중간에 재시작해도 검사한 PNG는 보존. 전체 영상 프레임이 완성된 경우에만 무음 `clean.mp4` 생성.
이 도구는 이전 시각 렌더 단계와 동일한 역할입니다. 녹음/자막/편집/최종 QA는 원래 작업의 데이터가 필요하며 자동 업로드하지 않습니다.
Blender와 FFmpeg가 설치된 컴퓨터에서 동작합니다.

검증: Blender 4.3.2에서 테스트용 2프레임을 실제 로컬 렌더(1번 중단 구간 재개)하고 FFmpeg로 2프레임 영상 결합했습니다. 이 테스트는 원래 bs21 영상의 품질 검수가 아닙니다. 테스트 컴퓨터의 Blender에는 OIDN이 없어서 별도 테스트 옵션 `--no-denoise`를 사용했습니다. 실제 영상에는 원래 품질 설정의 Blender 4.5/OIDN을 권장합니다.
