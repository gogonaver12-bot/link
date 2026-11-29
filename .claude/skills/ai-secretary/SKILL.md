---
name: ai-secretary
description: "PPT 강의·강의 조사자료 정리·사진/이미지 생성·AI 팀원 지시를 오더 한 줄로 처리하는 LINK AI 비서(bisa) 사용법. 사용자가 강의 자료, 발표 PPT, 슬라이드, 조사 정리, 이미지/사진 생성, 새 에이전트 추가를 원할 때."
---
<!-- 자동 생성: skills/ai-secretary.md 에서 (mother hub sync) -->
## 언제 쓰나
강의·발표 PPT, 강의용 조사자료, 사진·이미지, "이 일 맡을 AI 팀원 추가" 요청.

## 실행
```
python -m mother bisa "인공지능 윤리 강의 PPT 10장 만들어줘"   # 조사→설계→이미지→pptx+대본
python -m mother bisa "기후변화 강의 조사자료 정리해줘"         # 출처 번호 달린 research.md
python -m mother bisa "벚꽃길 사진 2장"                        # images/
python -m mother bisa feedback "고칠 점"                       # 선호 저장 + 마지막 결과 다시
python -m mother bisa add 이름 "역할" 키워드…                   # AI 팀원 추가
python -m mother bisa sessions                                 # 다른 세션 작업 찾기 → absorb 로 가져오기
```
결과: `workspace/secretary/<날짜-주제>/`, 보고: `reports/bisa/`. 깃허브에선 이슈 제목 `비서: 오더` 로 실행.

## 규칙
- 먼저 기존 기능으로 해결하고, 새 기능은 `plugins/<이름>.py`(템플릿 `mother/bisa/abilities/_template.py`)로 추가
- 결과 점수(`data/bisa.jsonl`)가 낮으면 `bisa upgrade` → 교훈이 다음 작업에 자동 반영
- 키는 Secrets/.env 에만. 이미지·자료 출처는 결과 파일에 남겨 확인 가능하게
