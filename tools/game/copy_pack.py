"""게임 스킬·프롬프트·에이전트를 복붙용 한 파일로 묶는다.

사용: python tools/game/copy_pack.py [--out reports/game/COPY.md] [--json 경로]
"""
import argparse, json, re
from pathlib import Path
import yaml

SKILLS = [("game-broken-crown", "부서진 왕관 제작 규칙", "게임 정보·역할 분담·작업 절차"),
          ("game-genre-research", "장르 인기작 조사", "Steam 순위 → 기능·시스템·테마·UI 벤치마킹"),
          ("game-video-analysis", "게임 영상 분석", "트레일러·플레이 영상 → 장면 요약 분석")]


def collect(root=Path(".")):
    items = [{"g": "스킬", "t": t, "d": d, "x": (root / f"skills/{n}.md").read_text(encoding="utf-8").strip()}
             for n, t, d in SKILLS if (root / f"skills/{n}.md").exists()]
    p = (root / ("prompts/game/prompts.md" if (root / "prompts/game/prompts.md").exists() else "prompts/game-prompts.md")).read_text(encoding="utf-8")
    for m in re.finditer(r"## (\d+)\. ([^\n]+)\n(.*?)(?=\n## |\Z)", p, re.S):
        items.append({"g": "프롬프트", "t": f"{m.group(1)}. {m.group(2)}", "d": "",
                      "x": m.group(3).strip().strip('"')})
    a = yaml.safe_load((root / "agents/game_dev.yaml").read_text(encoding="utf-8"))
    items.append({"g": "에이전트", "t": f"게임개발팀 (v{a['version']})",
                  "d": "ChatGPT·Gemini 맞춤 지침 / Claude 프로젝트 지침에 붙여넣기", "x": a["system"].strip()})
    return items


def to_md(items):
    body = "\n\n---\n\n".join(f"# {i['g']}: {i['t']}\n\n{i['x']}" for i in items)
    return ("# 부서진 왕관 — 스킬·프롬프트 복붙 모음\n\n"
            "원본: skills/game-*.md · prompts/game/prompts.md · agents/game_dev.yaml "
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
