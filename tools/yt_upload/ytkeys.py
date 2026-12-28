"""채널 연결 키를 환경변수에서 찾는다. 새 채널을 더해도 워크플로를 고치지 않게, Actions가 넘긴
SECRETS_JSON(= toJSON(secrets))에서 YT_REFRESH_<채널> 하나만 꺼내 쓴다. 값은 출력·저장하지 않는다."""
import json
import os
import re


def env_name(key):
    return "YT_REFRESH_" + re.sub(r"\W", "_", key.upper())


def get(name):
    v = os.getenv(name, "").strip()
    if v:
        return v
    try:
        return str(json.loads(os.getenv("SECRETS_JSON") or "{}").get(name, "")).strip()
    except (ValueError, AttributeError):
        return ""


def refresh(key):
    return get(env_name(key))
