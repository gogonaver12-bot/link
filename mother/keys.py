"""키 찾기: 링크 메인 GitHub Secrets에 든 키를 어떤 작업이든 자동으로 찾아 쓴다.

- Actions 안에서 `ALL_SECRETS: ${{ toJSON(secrets) }}` 를 받아 모든 시크릿을 환경변수로 연다
  (`python -m mother keys load`). 나중에 새 키를 추가해도 워크플로를 고칠 필요가 없다.
- 이름이 달라도 찾는다: CHATGPT_API → OPENAI_API_KEY, "엔비디아" → NVIDIA_API_KEY.
- 키 값은 절대 출력·저장하지 않는다. 기록에는 이름과 있음/없음만 남긴다.
"""
import json
import os
import re
import sys

from . import store

# 표준 이름 → 다른 이름으로 저장돼 있을 때 찾을 후보
ALIASES = {
    "ANTHROPIC_API_KEY": ["CLAUDE_API_KEY", "CLAUDE_API"],
    "OPENAI_API_KEY": ["CHATGPT_API_KEY", "CHATGPT_API", "GPT_API_KEY"],
    "GEMINI_API_KEY": ["GEMINI_API", "GOOGLE_AI_API_KEY"],
    "YOUTUBE_API_KEY": ["YOUTUBE_API"],
    "HF_TOKEN": ["HUGGINGFACE_TOKEN"],
}

# 사람이 부르는 이름 → 표준 이름
SERVICES = {
    "claude": "ANTHROPIC_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "클로드": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY", "chatgpt": "OPENAI_API_KEY", "gpt": "OPENAI_API_KEY", "챗gpt": "OPENAI_API_KEY", "챗지피티": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY", "제미나이": "GEMINI_API_KEY", "제미니": "GEMINI_API_KEY",
    "nvidia": "NVIDIA_API_KEY", "엔비디아": "NVIDIA_API_KEY", "ndb": "NVIDIA_API_KEY",
    "groq": "GROQ_API_KEY", "그록": "GROQ_API_KEY", "cerebras": "CEREBRAS_API_KEY",
    "openrouter": "OPENROUTER_API_KEY", "mistral": "MISTRAL_API_KEY", "deepseek": "DEEPSEEK_API_KEY",
    "grok": "XAI_API_KEY", "xai": "XAI_API_KEY", "qwen": "DASHSCOPE_API_KEY", "dashscope": "DASHSCOPE_API_KEY",
    "kimi": "MOONSHOT_API_KEY", "moonshot": "MOONSHOT_API_KEY", "together": "TOGETHER_API_KEY",
    "upstage": "UPSTAGE_API_KEY", "solar": "UPSTAGE_API_KEY", "clova": "CLOVA_API_KEY", "클로바": "CLOVA_API_KEY",
    "llama": "LLAMA_API_KEY", "meta": "LLAMA_API_KEY", "perplexity": "PERPLEXITY_API_KEY",
    "huggingface": "HF_TOKEN", "hf": "HF_TOKEN", "허깅페이스": "HF_TOKEN",
    "youtube": "YOUTUBE_API_KEY", "유튜브": "YOUTUBE_API_KEY", "pexels": "PEXELS_API_KEY",
    "pixabay": "PIXABAY_API_KEY", "pollinations": "POLLINATIONS_TOKEN", "naver": "NAVER_CLIENT_ID",
    "네이버": "NAVER_CLIENT_ID", "google": "GOOGLE_API_KEY", "구글": "GOOGLE_API_KEY",
    "uploadpost": "UPLOADPOST_API_KEY", "upload-post": "UPLOADPOST_API_KEY",
}

SKIP = {"github_token"}  # 기본 토큰은 그대로 둠


def _norm(s):
    return re.sub(r"[\s_\-]", "", str(s).lower())


def canonical(name):
    n = str(name).strip()
    if n.upper() in ALIASES or re.fullmatch(r"[A-Z0-9_]+", n):
        return n.upper()
    return SERVICES.get(_norm(n), n.upper())


def find_name(name):
    """필요한 키의 실제 환경변수 이름(값 아님). 없으면 None."""
    c = canonical(name)
    for cand in [c] + ALIASES.get(c, []):
        if os.getenv(cand, "").strip():
            return cand
    word = _norm(name).upper()
    if len(word) >= 3:  # 마지막: 이름에 그 단어가 들어간 시크릿 (예: AUDIO → AUDIO_KEY)
        for k in sorted(os.environ):
            if word in _norm(k).upper() and os.environ[k].strip() and re.search(r"KEY|TOKEN|SECRET|API|ID", k):
                return k
    return None


def get(name, required=False):
    """키 값을 돌려준다(코드 안에서만 쓰고 절대 출력하지 말 것)."""
    k = find_name(name)
    if k:
        return os.environ[k].strip()
    if required:
        raise KeyError(f"{canonical(name)} 키가 링크 메인 Secrets에 없어요 — Settings → Secrets → Actions 에 추가")
    return ""


def has(name):
    return find_name(name) is not None


def _write_env(name, value):
    path = os.getenv("GITHUB_ENV")
    if not path:
        os.environ[name] = value
        return
    delim = "EOF_" + os.urandom(6).hex()
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{name}<<{delim}\n{value}\n{delim}\n")
    os.environ[name] = value


def load(raw=None):
    """Actions 전용: toJSON(secrets) 를 모두 환경변수로 열고 표준 이름도 채운다. 반환: 연 이름 목록."""
    raw = raw if raw is not None else os.getenv("ALL_SECRETS", "")
    try:
        data = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        data = {}
    opened = []
    for k, v in data.items():
        if not isinstance(v, str) or not v.strip() or k.lower() in SKIP or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
            continue
        _write_env(k, v.strip())
        opened.append(k)
    if os.getenv("CLAUDE_API_KEY", "").strip():  # 민님이 새로 넣은 키가 우선 (옛 ANTHROPIC_API_KEY 가 남아 있어도)
        _write_env("ANTHROPIC_API_KEY", os.environ["CLAUDE_API_KEY"].strip())
    for c, al in ALIASES.items():  # 다른 이름으로만 저장된 키 → 표준 이름으로도 열기
        if not os.getenv(c, "").strip():
            for a in al:
                if os.getenv(a, "").strip():
                    _write_env(c, os.environ[a].strip())
                    opened.append(f"{c}(←{a})")
                    break
    if "ALL_SECRETS" in os.environ:
        del os.environ["ALL_SECRETS"]
    save_status()
    return opened


def present():
    return sorted(k for k, v in os.environ.items()
                  if v.strip() and re.search(r"KEY|TOKEN|SECRET|API|_ID$", k) and k not in ("GITHUB_TOKEN",)
                  and not k.startswith(("GITHUB_", "RUNNER_", "ACTIONS_", "INPUT_")))


def save_status():
    """이름과 있음/없음만 data/keys_status.json 에 남긴다 (Actions 밖 세션이 무엇을 쓸 수 있는지 알도록)."""
    if not os.getenv("GITHUB_ACTIONS"):
        return None
    st = {"ts": store.now().isoformat(timespec="seconds"), "names": present(),
          "services": {s: has(s) for s in sorted(set(SERVICES.values()))}}
    store.save_json("keys_status.json", st)
    return st


def main(argv):
    act = argv[0] if argv else "status"
    if act == "load":
        names = load()
        print(f"🔑 링크 메인 키 {len(names)}개 열림 (값은 숨김)")
    elif act == "find" and len(argv) > 1:
        k = find_name(argv[1])
        print(f"{argv[1]} → {k} ✅" if k else f"{argv[1]} → 없음 ⬜ ({canonical(argv[1])})")
    else:
        for c in sorted(set(SERVICES.values())):
            k = find_name(c)
            print(f"{'✅' if k else '⬜'} {c}" + (f" (←{k})" if k and k != c else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
