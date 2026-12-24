#!/bin/bash
# 미리보기: tools/preview.sh <태그 e1|e2|e3> "<프레임,쉼표>" [샤드 6] [w 540] [h 960] [samples 28] → out/<태그>/NNNNN.jpg + sheet.jpg
# mode=final 로 움직임 확인: MODE=final tools/preview.sh e1 "a:b" → clean.mp4
set -e; T=$1; F=$2; N=${3:-6}; W=${4:-540}; H=${5:-960}; S=${6:-28}; M=${MODE:-preview}; cd "$(dirname "$0")/.."
python3 - "$T" "$F" "$N" "$W" "$H" "$S" "$M" <<'P'
import json,sys,time
t,f,n,w,h,s,m=sys.argv[1:]
fr=[[int(a),int(b),1] for a,b in [x.split(':') for x in f.split(',')]] if ':' in f else [int(x) for x in f.split(',')]
json.dump(dict(ep='bs21',tag=t,mode=m,shards=int(n),w=int(w),h=int(h),samples=int(s),frames=fr,at=time.time()),open('render/request.json','w'))
P
B=$(git branch --show-current); git add -A; git -c user.name=video-studio -c user.email=video-studio@users.noreply.github.com commit -qm "미리보기 $T

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"; git push -q origin "$B" 2>&1 | grep -iE "error|reject" || true; SHA=$(git rev-parse HEAD)
R=repos/gogonaver12-bot/link; ID=""; for i in $(seq 20); do ID=$(gh api "$R/actions/runs?head_sha=$SHA&per_page=5" --jq '[.workflow_runs[]|select(.name=="vs-render")][0].id // empty'); [ -n "$ID" ] && break; sleep 4; done; echo "run $ID"
for i in $(seq ${WAIT:-45}); do X=$(gh api $R/actions/runs/$ID --jq '.status+" "+(.conclusion//"")'); case "$X" in completed*) break;; esac; sleep 10; done; echo "$X"
for J in $(gh api "$R/actions/runs/$ID/jobs?per_page=30" --jq '.jobs[]|select(.name|startswith("render"))|.id' | head -${LOGS:-2}); do gh api $R/actions/jobs/$J/logs 2>/dev/null | sed 's/^[^ ]* //' | grep -E "^OK|^ERR|Error|error:|line [0-9]+" | grep -v "Node.js" | head -25; done
rm -rf out/$T; mkdir -p out/$T; git fetch -q origin "video-studio-out-$T" && git archive FETCH_HEAD | tar -x -C out/$T; ls out/$T | head -40
if ls out/$T/*.jpg >/dev/null 2>&1; then ffmpeg -y -v error -pattern_type glob -i "out/$T/*.jpg" -vf "scale=405:-1,tile=${COLS:-4}x${ROWS:-2}" -frames:v 1 out/$T/sheet.png || true; fi
