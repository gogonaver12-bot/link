#!/usr/bin/env bash
# link 저장소의 게임 스킬·프롬프트·에이전트·도구를 broken-crown-kit 폴더로 복사한다.
# 사용: bash tools/game/sync_kit.sh <kit 폴더>   (link 루트에서 실행, 먼저 python -m mother hub)
set -euo pipefail
K="${1:?kit 폴더 경로 필요}"
mkdir -p "$K"/{skills,prompts,agents,tools/game,tests,.claude/skills,.claude/agents}
cp skills/game-*.md "$K/skills/"
cp prompts/game/prompts.md "$K/prompts/game-prompts.md"
cp prompts/game/new-project-template.md "$K/prompts/game-new-project-template.md"
cp agents/game_*.yaml "$K/agents/"
for d in .claude/skills/game-*; do rm -rf "$K/$d"; cp -r "$d" "$K/.claude/skills/"; done
cp .claude/agents/game-*.md "$K/.claude/agents/"
cp tools/game/*.py "$K/tools/game/"; touch "$K/tools/__init__.py"
cp tests/test_game_tools.py "$K/tests/"
mkdir -p "$K/games" && cp -r games/. "$K/games/"
sed -i -e 's#prompts/game/prompts.md#prompts/game-prompts.md#g' -e 's#prompts/game/new-project-template.md#prompts/game-new-project-template.md#g' "$K"/skills/*.md "$K"/agents/*.yaml "$K"/.claude/agents/*.md "$K"/.claude/skills/*/SKILL.md
python tools/game/copy_pack.py --out "$K/COPY.md" >/dev/null && sed -i -e "s|prompts/game/prompts.md|prompts/game-prompts.md|g" -e "s|prompts/game/new-project-template.md|prompts/game-new-project-template.md|g" "$K/COPY.md"
echo "✅ 키트 동기화 → $K"
