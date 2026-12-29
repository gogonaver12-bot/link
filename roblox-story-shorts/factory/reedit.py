#!/usr/bin/env python3
"""다 만든 편을 '있는 목소리 그대로' 다시 편집한다 (새 목소리를 못 만들 때, 12-29).
  python factory/reedit.py plan.json   (plan: src, new, order, loop_from, tail, media)
- 소리: 옛 완성본(media/shorts/<src>.mp4)에서 남길 장면의 소리를 장면 길이 그대로 잘라 쓴다(목소리+배경음+효과음 한 덩어리).
  마지막 장면 뒤에는 옛 끝부분 배경음을 tail초 붙인다.
- 그림: 장면 JSON은 그대로 두되 순서를 바꾸고, 모든 장면에 animator: true, 마지막 장면은 첫 장면 구도로(끝→처음 이음새).
- 결과: episodes/<new>.json + voice/<new>/<id>.wav. 그다음 python factory/local_make.py episodes/<new>.json
"""
import copy, json, subprocess, sys, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from make_episode import SR


def load_audio(mp4):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16) / 32768.0


def save(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def fade(x, ms=15):
    n = min(len(x) // 2, int(ms / 1000 * SR)); x = x.copy()
    if n:
        x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x


def main():
    plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    media = Path(plan["media"])
    old = json.loads((media / f"{plan['src']}.json").read_text(encoding="utf-8"))
    a = load_audio(media / f"{plan['src']}.mp4")
    start, t = {}, 0.0
    for sc in old["scenes"]:
        start[sc["id"]] = t; t += sc["rec"]
    # 장면 경계를 실제 소리에서 다시 찾기: 예상 경계 ±0.25초 안에서 가장 조용한 20ms(대사 사이 쉼)
    e20 = np.convolve(a ** 2, np.ones(int(0.02 * SR)) / int(0.02 * SR), mode="same")
    ids = [sc["id"] for sc in old["scenes"]]
    for sid in ids[1:]:
        c = int(start[sid] * SR); lo, hi = max(0, c - int(0.25 * SR)), min(len(a), c + int(0.12 * SR))
        start[sid] = (lo + int(np.argmin(e20[lo:hi]))) / SR
    end = {sid: (start[ids[i + 1]] if i + 1 < len(ids) else len(a) / SR) for i, sid in enumerate(ids)}
    # 맞는지 확인: 장면마다 목소리가 시작+0.15초 근처에서 커져야 한다
    env = np.convolve(np.abs(a), np.ones(int(0.02 * SR)) / int(0.02 * SR), mode="same")
    for sc in old["scenes"]:
        s0 = int((start[sc["id"]] + 0.15) * SR); pre = env[max(0, s0 - int(0.12 * SR)):s0].mean(); post = env[s0:s0 + int(0.25 * SR)].mean()
        pass  # print(f"{sc['id']} 시작 {start[sc['id']]:.2f}s  말 전 {pre:.3f} → 말 뒤 {post:.3f}")
    by = {sc["id"]: sc for sc in old["scenes"]}
    ep = copy.deepcopy(old)
    ep["clip_tag"] = plan["new"]; ep["out_name"] = plan["new"]; ep["music"] = "none"
    ep["reedit"] = {"from": plan["src"], "why": plan.get("why", "")}
    scenes = []
    for i, sid in enumerate(plan["order"]):
        sc = copy.deepcopy(by[sid]); last = i == len(plan["order"]) - 1
        s0 = int(start[sid] * SR); x = a[s0:int(end[sid] * SR)]; sc["rec"] = round(len(x) / SR, 3)
        if last and plan.get("tail"):
            tail = a[len(a) - int((plan["tail"] + 0.15) * SR):len(a) - int(0.15 * SR)]
            x = np.concatenate([fade(x), fade(tail, 40)])
            sc["rec"] = round(sc["rec"] + plan["tail"], 2)
        sc["dur"] = sc["rec"]
        save(ROOT / "voice" / plan["new"] / f"{sid}.wav", fade(x))
        sc.update({"voice_raw": True, "voice_at": 0.0, "voice_gain": 1.0, "sfx": []})
        sc.pop("mute", None)
        if sid in plan.get("visual", {}):   # 그림만 바꿈(대사·소리는 그대로)
            sc["scene3d"] = copy.deepcopy(plan["visual"][sid])
        sc["scene3d"]["animator"] = True
        if last and plan.get("loop_from"):
            first = copy.deepcopy(plan.get("visual", {}).get(plan["loop_from"]) or by[plan["loop_from"]]["scene3d"]); first["animator"] = True
            first.pop("cam2", None)
            sc["scene3d"] = first
        scenes.append(sc)
    ep["scenes"] = scenes
    if plan.get("groups"):
        ep["groups"] = [{"ids": g} for g in plan["groups"]]
    out = ROOT / "episodes" / f"{plan['new']}.json"
    out.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    print("만듦:", out, f"{sum(s['rec'] for s in scenes):.1f}초 (옛 {t:.1f}초)")


if __name__ == "__main__":
    main()
