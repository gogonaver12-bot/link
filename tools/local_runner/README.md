# PC 렌더 쇼츠 (호러 3D · AI 뉴스)

폰 앱(영상제작 → 🖥 PC 렌더 쇼츠)이나 `python -m mother local plan horror "브리프"`로 대본을 만들면 `jarvis/local_jobs.json`에 대기열이 생겨요.
이 PC에서 `run_local_jobs.bat`을 더블클릭하면 대기열을 렌더해서 폰 앱 '방금 만든 영상'으로 보내요.

- 렌더 엔진: JARVIS-VIDEO-FACTORY `feat/video-unified-20261107` 브랜치(쇼츠 v2~v4, Blender 3D, 호러, AI 뉴스) 작업 폴더
- 처음 실행 때 경로(작업 폴더·assets·Supertonic 3 모델·TTS 파이썬)를 물어보고 `local_config.json`에 저장(저장소에 안 올라감)
- 결과는 720p·4.5Mbps로 줄여 폰 전송 한도(30MB) 안으로. `local_config.json`에서 `"glitch": true`면 장면 전환 RGB 글리치
- 자동 예약(30분마다): `schtasks /create /tn link-local-shorts /sc minute /mo 30 /tr "\"%CD%\run_local_jobs.bat\" auto"`

## 시네마틱 다큐(film)
- 앱 🎞 시네마틱 다큐 → 🖥 PC 영상공장, 또는 `python -m mother local plan film "주제"`
- PC 준비: `pip install -r .claude/skills/cinematic-film/requirements.txt` + ffmpeg
- 목소리: `local_config.json`에 `"film_tts_cmd"` 넣기(예: Supertonic 파이썬 명령, `{txt}` 텍스트 파일을 읽어 `{out}` wav로 저장). 비우면 edge-tts.

## JARVIS PC 프로그램 (폰 앱과 같은 화면)
- `C:\link\JARVIS.bat` 더블클릭 → 브라우저에 자비스 앱이 열리고, 버튼을 누르면 GitHub 대신 **이 PC에서 바로 실행**돼요(토큰 필요 없음).
- 더보기 → 🖥 PC 전용: 영상공장 대기열 렌더 · 인스타 저장소 확인 · 자비스 업데이트. 🧩 모든 서비스: 사이트·아티팩트·저장소 한곳에.
- 📱 폰 원격: 폰 앱 더보기 → 🖥 PC 전용 버튼·명령 입력 → PC에서 켜 둔 JARVIS가 1분 안에 받아 실행하고 결과를 폰에 띄워요(`python -m mother pc render|insta|update|list`, `pc cmd "명령"`).
- 안전: 127.0.0.1 에서만 열리고, 실행할 때마다 새 키를 만들어 같은 창에서만 명령이 통해요. `python -m mother app` 과 같아요.
