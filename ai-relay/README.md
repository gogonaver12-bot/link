# ai-relay
같은 지시문을 제미나이와 챗GPT에 보내 결과를 받는 버튼식 작업.
- 지시문: `ai-relay/prompts/이름.md`
- 실행: Actions → ai-relay → Run workflow (prompt 이름, ai = all/gemini/chatgpt)
- 결과: 실행 로그의 "show results" 단계, 그리고 아티팩트 `ai-relay-out` (3일 보관, 저장소에는 안 올림)
- 키가 없거나 안 되는 AI는 건너뜀. 새 챗GPT 키를 시크릿에 넣으면 다음 실행부터 같이 돎.
