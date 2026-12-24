#!/bin/bash
# 몸 상식 과학을 이 작업 컴퓨터(Claude 쪽)에서 만들기. GitHub Actions 안 씀.
# 사용: ./run_local.sh <편id,편id|new> [--push]
#   사실 관문(fact_ok) → 목소리(있는 파일, edge-tts가 되면 새로) → 렌더 → qa_all·pass_all 검사 → 통과 편만 media_local/
#   --push: 통과 편을 링크 메인 bodyscience-media 가지에 올림(업로드 대기열). 업로드(유튜브)는 안 함.
#   이미 대기열에 있거나 올라간 편은 --push 때도 건너뜀(덮어쓰지 않음).
set -e
cd "$(dirname "$0")"
IDS="${1:-new}"; PUSH="$2"
HAVE=$(git ls-remote --heads https://github.com/gogonaver12-bot/link.git bodyscience-media >/dev/null 2>&1 && \
  gh api "repos/gogonaver12-bot/link/git/trees/bodyscience-media" --jq '.tree[].path' 2>/dev/null | tr '\n' ' ' || true)
export MEDIA_HAVE="$HAVE" GROWTH_DIR=/mnt/project-files/growth BS_MEDIA=media_local BS_OUT="${BS_OUT:-out}"
rm -rf media_local; python3 auto_build.py "$IDS"
if [ "$PUSH" = "--push" ] && [ -d media_local ] && [ "$(ls -A media_local)" ]; then
  W=$(mktemp -d /tmp/bsmedia.XXXX); git clone -q --depth 1 -b bodyscience-media https://github.com/gogonaver12-bot/link.git "$W"
  for d in media_local/*; do id=$(basename "$d"); [ -e "$W/$id" ] && { echo "건너뜀(이미 대기열): $id"; continue; }; cp -r "$d" "$W/"; done
  cd "$W" && git add -A && { git diff --cached --quiet && echo "올릴 새 편 없음" || { git commit -qm "bs-local: 새 편" && git push -q origin bodyscience-media && echo "대기열에 올림"; }; }
fi
