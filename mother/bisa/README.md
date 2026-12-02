# 🤵 AI 비서 (bisa)

오더 한 줄 → 비서가 알맞은 **기능**이나 **AI 팀원**을 골라 실행 → **스스로 검수**(점수 미달이면 문제를 피드백 삼아 다시 만듦) → 결과 보고.

| 오더 예시 | 하는 일 | 결과 |
|---|---|---|
| `인공지능 윤리 강의 PPT 10장 만들어줘` | 조사 → 슬라이드 설계 → AI 이미지 → PPT | `.pptx`(발표자 노트) · `script.md`(강의 대본) · `research.md` |
| `기후변화 강의 조사자료 정리해줘` | 구글·네이버(키 있으면)·위키백과·논문 검색 + 본문 크롤링 | 출처 번호 달린 `research.md` · `sources.json` |
| `봄 벚꽃길 사진 2장` · `귀여운 고양이 일러스트 세로로` | 영어 프롬프트로 바꿔 이미지 생성 | `images/*.png·jpg` |
| `회의록 정리해줘` · `블로그 원고 써줘` | 키워드가 맞는 AI 팀원에게 | `result.md` |
| `인스타 저장소 확인해줘` | 저장한 릴스 중 새것만 영상까지 보고 도구 검증 (**내 PC 전용**: Chrome 로그인 + Claude Code, `.env`의 `INSTA_USER`) | `result.md` 판정표 |
| `@researcher 경쟁사 찾아줘` | 지정한 팀원에게 직접 | `result.md` |
| 그 밖의 오더 | 마더(CEO)가 팀을 골라 나눠 맡김 | `reports/` |

결과는 `workspace/secretary/<날짜-주제>/`, 요약 보고는 `reports/bisa/` (휴대폰 앱 보고서 탭에 보임).

## 실행하는 3가지 방법
1. **휴대폰·PC 어디서나 (깃허브)**: 이슈 제목을 `비서: 광합성 중학생 강의 PPT 8장` 으로 만들면 자동 실행 → 결과 링크가 댓글로 옴 (저장소 주인·협업자만)
2. **Actions → ai-secretary → Run workflow** → 오더 입력
3. **내 PC**: `pip install -r requirements.txt` → `python -m mother bisa "오더"`

## 관리 명령
```
python -m mother bisa list                         # 기능·팀원 목록
python -m mother bisa add estimator "견적서 전문가" 견적 단가   # AI 팀원 추가 (키워드 오더를 맡음)
python -m mother bisa plugin quiz                  # 코드 기능 틀 → plugins/quiz.py
python -m mother bisa feedback "글씨 더 크게, 8장으로"   # 선호로 영구 저장 + 마지막 결과 다시 만듦
python -m mother bisa upgrade                      # 반복 문제 → 교훈 규칙 저장 + 점수 낮은 팀원 프롬프트 개선
python -m mother bisa log                          # 최근 작업·점수
python -m mother bisa sessions                     # 다른 세션 브랜치에서 main에 없는 기능·스킬 찾기
python -m mother bisa absorb <브랜치> skills/x.md   # 골라서 가져오기 (키·.env·data·워크플로는 차단)
```

## 스스로 고치고 업그레이드하는 방식
- **자가 검수**: PPT는 장수·글머리 줄 수·문장 길이·대본·주제 이탈·이미지, 조사는 출처 수·분량·형식을 점수로 → `pass_score`(기본 75) 미달이면 문제 목록을 다음 회차 프롬프트에 넣어 다시 (최대 `retry_rounds`회)
- **자동 복구**: 기능 실행 중 에러 → `data/errors.jsonl` 기록 → AI 없이 되는 오프라인 방식으로 다시 만들어 결과는 항상 나옴
- **피드백 학습**: `feedback` 내용은 `data/bisa_prefs.md`, 반복 문제는 `data/bisa_lessons.md` 에 쌓여 모든 다음 작업에 반영 (매일 자동 실행에도 포함)

## 키 (없어도 동작, 있으면 품질 ↑)
| 키 (GitHub Secrets 또는 `.env`) | 용도 |
|---|---|
| `GEMINI_API_KEY` (무료) · `GROQ_API_KEY` (무료) 등 | 글쓰기·슬라이드 설계. 없으면 위키백과 문장으로 오프라인 구성 |
| `GEMINI_API_KEY` · `OPENAI_API_KEY` · `POLLINATIONS_TOKEN` | 이미지. 없으면 무료 Pollinations(로고 작게 붙음) |
| `PEXELS_API_KEY` (무료) | 실사 사진 검색 |
| `GOOGLE_API_KEY`+`GOOGLE_CSE_ID` · `NAVER_CLIENT_ID`+`NAVER_CLIENT_SECRET` (무료) | 웹 검색 (없으면 위키백과·논문만) |

## 새 기능 추가 (코드)
`mother/bisa/abilities/_template.py` 형식: `KEY`·`NAME`·`KEYWORDS`(단어: 점수)·`run(ctx)`·`check(res, ctx)`(선택).
`plugins/` 에 넣으면 자동 인식, 같은 `KEY`면 기존 기능을 덮어써 업그레이드.

## 다른 사람과 공유
이 저장소를 **Fork** → 내 저장소 Settings → Secrets 에 무료 키(`GEMINI_API_KEY`) 하나 → Actions 켜기 → 이슈로 오더. 키는 각자 Secrets 에만 들어가고 코드·로그엔 남지 않음.
