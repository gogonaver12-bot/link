"""게임 스킬·프롬프트·에이전트를 복붙용 한 파일로 묶는다.

사용: python tools/game/copy_pack.py [--out reports/game/COPY.md] [--json 경로]
"""
import argparse, json, re
from pathlib import Path
import yaml

CORE = [("game-dev-core", "게임 제작 공통 규칙", "새 게임 시작·역할 분담·절차·Unity 7 대비·도구"),
        ("game-genre-research", "장르 인기작 조사", "Steam 순위 → 기능·시스템·테마·UI 벤치마킹"),
        ("game-video-analysis", "게임 영상 분석", "트레일러·플레이 영상 → 장면 요약 분석")]


def _read(root, rel):
    return (root / rel).read_text(encoding="utf-8").strip()


def collect(root=Path(".")):
    """공통(모든 게임) → 새 게임 템플릿 → 에이전트 → 게임별 프로필 순."""
    items = [{"g": "공통 스킬", "t": t, "d": d, "x": _read(root, f"skills/{n}.md")}
             for n, t, d in CORE if (root / f"skills/{n}.md").exists()]
    pp = "prompts/game/prompts.md" if (root / "prompts/game/prompts.md").exists() else "prompts/game-prompts.md"
    for m in re.finditer(r"## (\d+)\. ([^\n]+)\n(.*?)(?=\n## |\Z)", _read(root, pp), re.S):
        items.append({"g": "공통 프롬프트", "t": f"{m.group(1)}. {m.group(2)}", "d": "[게임]에 게임 이름을 넣어 쓰기",
                      "x": m.group(3).strip().strip('"')})
    for tp in ("prompts/game/new-project-template.md", "prompts/game-new-project-template.md"):
        if (root / tp).exists():
            body = re.search(r"```markdown\n(.*?)```", _read(root, tp), re.S)
            items.append({"g": "새 게임 템플릿", "t": "게임 프로필 템플릿", "d": "skills/game-<프로젝트>.md 로 저장해 칸 채우기",
                          "x": (body.group(1) if body else _read(root, tp)).strip()})
            break
    a = yaml.safe_load(_read(root, "agents/game_dev.yaml"))
    items.append({"g": "에이전트", "t": f"게임개발팀 (v{a['version']})",
                  "d": "ChatGPT·Gemini 맞춤 지침 / Claude 프로젝트 지침에 붙여넣기", "x": a["system"].strip()})
    core = {n for n, _, _ in CORE}
    for f in sorted((root / "skills").glob("game-*.md")):
        if f.stem not in core:
            items.append({"g": "게임별 프로필", "t": f.stem.replace("game-", ""), "d": "이 게임에만 해당",
                          "x": f.read_text(encoding="utf-8").strip()})
    return items


def to_md(items):
    body = "\n\n---\n\n".join(f"# {i['g']}: {i['t']}\n\n{i['x']}" for i in items)
    return ("# 게임 제작 스킬·프롬프트 복붙 모음 (모든 게임 공통 + 게임별 프로필)\n\n"
            "원본: skills/game-*.md · prompts/game/ · agents/game_dev.yaml "
            "(이 파일은 tools/game/copy_pack.py로 자동 생성)\n\n" + body + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/game/COPY.md"); ap.add_argument("--json")
    a = ap.parse_args()
    items = collect()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(to_md(items), encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    print(f"✅ {len(items)}개 → {a.out}")


if __name__ == "__main__":
    main()
