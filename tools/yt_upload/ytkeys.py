"""채널 연결 키를 환경변수(YT_REFRESH_<채널>)에서 찾는다. 값은 출력·저장하지 않는다.
새 채널의 환경변수 줄은 add_channel.py가 워크플로에 넣는다(비밀값 전체를 넘기지 않으려고)."""
import os
import re


def env_name(key):
    return "YT_REFRESH_" + re.sub(r"\W", "_", key.upper())


def get(name):
    return os.getenv(name, "").strip()


def refresh(key):
    return get(env_name(key))
