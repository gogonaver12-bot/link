# Adobe Stock 이미지 4배 키우기 (PC 그래픽카드)

`이미지키우기.bat` 더블클릭 → 링크 메인 `stock-raw` 가지의 새 이미지(+ `input` 폴더에 직접 넣은 것)를
Real-ESRGAN x4plus로 4배 키워 Adobe 기준(JPEG·sRGB·4~100MP·45MB 이하)으로 저장하고 `stock-upscaled` 가지로 돌려놓음.

- 크기: AI로 4배 키운 뒤 약 5MP로 다시 줄여 저장(뭉개짐 줄임). 4배 그대로는 `이미지키우기.bat --full`.
- 결과: `out\날짜_시간\*.jpg` + `report.json`. 자동 검사에 걸린 것은 `out\날짜_시간_확인필요\`.
- 도트 그림: 경로에 `pixel/` 폴더가 있거나 이름에 `pixel`이 있으면 AI 대신 계단 그대로(최근접) 키움.
- 엔진: 처음 실행 때 공식 배포본(xinntao/Real-ESRGAN v0.2.5.0)을 받아 sha256 확인 후 `work\engine`에 둠.
- 노트북 내장 그래픽 대신 NVIDIA를 자동으로 고름. 메모리 부족 오류면 `이미지키우기.bat --tile 200`.
- 이미 키운 이미지는 `work\done.json`에 기록돼 다시 안 함(`--redo`로 다시).
- 자동 예약(매일 9시): `schtasks /create /tn stock-upscale /sc daily /st 09:00 /tr "\"%CD%\이미지키우기.bat\" auto"`
- 쓰지 않은 모델: 4x-UltraSharp 등은 비상업 라이선스라 판매용에 못 씀.

생성 쪽 약속: 원본은 `stock-raw` 가지에 PNG/JPG로(도트는 `pixel/` 아래). 결과 가지는 최신 묶음 하나만 남김(저장소 용량 보호).
