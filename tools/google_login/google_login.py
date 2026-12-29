"""구글 1회 연결 도우미 (PC에서 실행): 브라우저에서 '허용' 한 번 → 자동 업로드용 키 4개를 한 번에 만들어 준다.

준비: 같은 폴더에 client_secret.json (구글 클라우드 → OAuth 클라이언트 '데스크톱 앱' → JSON 다운로드)
실행: google_login.bat 더블클릭  (또는  python google_login.py)
GitHub CLI(gh)가 로그인돼 있으면 Secrets 에 자동 저장, 아니면 값만 보여줌 → 복사해서 붙여넣기.
"""
import json
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

REPO = "gogonaver12-bot/link"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/blogger"]
HERE = Path(__file__).resolve().parent


def main():
    story = "--story" in sys.argv  # AI 실사 드라마 전용 채널
    chkey = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--channel=")), "")  # 링크 앱 올리기 대기용 채널(beatmachine·blocksull 등)
    youtube_only = story or bool(chkey) or "--youtube" in sys.argv  # 새 유튜브 채널(브랜드 계정) 전용 연결
    args = [a for a in sys.argv[1:] if a not in ("--youtube", "--story") and not a.startswith("--channel=")]
    scopes = SCOPES[:2] if youtube_only else SCOPES
    secret_file = Path(args[0]) if args else HERE / "client_secret.json"
    if not secret_file.exists():
        cands = sorted(HERE.glob("client_secret*.json"))
        if not cands:
            sys.exit("client_secret.json 이 없어요. 구글 클라우드 → OAuth 클라이언트(데스크톱 앱) → JSON 다운로드 → 이 폴더에 저장")
        secret_file = cands[0]
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    print("브라우저가 열리면 " + (f"'{chkey}' 로 올릴 유튜브 채널을 선택" if chkey else "AI 실사 드라마 채널을 선택" if story else "업로드할 새 채널(예: F ai-LAB)을 선택" if youtube_only else "내 구글 계정 선택")
          + " → (확인되지 않은 앱 경고가 나오면 '고급' → '이동') → 허용")
    flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), scopes)
    creds = flow.run_local_server(port=0, prompt="consent select_account", access_type="offline")
    if not creds.refresh_token:
        sys.exit("refresh token 을 못 받았어요. 다시 실행해서 '허용'을 눌러 주세요.")
    info = json.loads(secret_file.read_text(encoding="utf-8"))
    client = info.get("installed") or info.get("web") or {}

    ch = build("youtube", "v3", credentials=creds, cache_discovery=False).channels().list(part="snippet", mine=True).execute()
    channel = ch["items"][0]["snippet"]["title"] if ch.get("items") else "(유튜브 채널 없음 — youtube.com 에서 채널 만들기)"
    want = ""
    if chkey:  # 채널 목록에 ID가 적힌 채널이면, 다른 채널을 골랐을 때 저장하지 않고 멈춤
        try:
            lst = json.loads((HERE.parents[1] / "data" / "upload_channels.json").read_text(encoding="utf-8"))["channels"]
            want = next((c.get("channel_id", "") for c in lst if c["key"] == chkey), "")
        except (OSError, ValueError, KeyError):
            pass
    if want and (not ch.get("items") or ch["items"][0]["id"] != want):
        sys.exit(f"고른 채널이 '{channel}'이에요. 올릴 채널이 아니라서 저장하지 않았어요. 이 파일을 다시 실행해 맞는 채널을 골라 주세요.")
    if youtube_only:
        name = ("YT_REFRESH_" + chkey.upper()) if chkey else ("YOUTUBE_STORY_REFRESH_TOKEN" if story else "YOUTUBE_OAUTH_REFRESH_TOKEN")
        blogs, values = [], {name: creds.refresh_token}
    else:
        blogs = build("blogger", "v3", credentials=creds, cache_discovery=False).blogs().listByUser(userId="self").execute().get("items", [])
        values = {"GOOGLE_OAUTH_CLIENT_ID": client.get("client_id", ""), "GOOGLE_OAUTH_CLIENT_SECRET": client.get("client_secret", ""),
                  "GOOGLE_OAUTH_REFRESH_TOKEN": creds.refresh_token, "BLOGGER_BLOG_ID": blogs[0]["id"] if blogs else ""}
    print(f"\n✅ 연결 성공 — 유튜브 채널: {channel}" + ("" if youtube_only else f" / 블로그: {blogs[0]['name'] if blogs else '없음(blogger.com 에서 하나 만들고 다시 실행)'}"))

    gh = shutil.which("gh")
    saved = []
    if not gh:
        print("ℹ️ GitHub CLI(gh)가 없어서 자동 저장은 못 해요 → 아래 값을 직접 넣어 주세요.")
    elif subprocess.run([gh, "auth", "status"], capture_output=True).returncode != 0:
        print("ℹ️ GitHub CLI(gh)가 로그인 안 돼 있어서 자동 저장은 못 해요 → 아래 값을 직접 넣어 주세요.")
    if gh and subprocess.run([gh, "auth", "status"], capture_output=True).returncode == 0:
        for k, v in values.items():
            if v and subprocess.run([gh, "secret", "set", k, "--repo", REPO], input=v, text=True, capture_output=True).returncode == 0:
                saved.append(k)
    if len(saved) == sum(1 for v in values.values() if v):
        print("🔐 GitHub Secrets 에 자동 저장 완료:", ", ".join(saved))
        return
    print("\n아래 값을 GitHub Secrets 에 하나씩 붙여넣으세요 (Name = 왼쪽, Secret = 오른쪽). 이 창은 닫으면 사라져요.\n")
    for k, v in values.items():
        if k not in saved:
            print(f"{k}\n{v or '(비어 있음)'}\n")
    webbrowser.open(f"https://github.com/{REPO}/settings/secrets/actions/new")
    input("다 넣었으면 Enter 를 눌러 종료")


def _log(msg):  # 창이 바로 닫혀도 원인을 볼 수 있게 이 폴더에 남김(키 값은 안 남김)
    try:
        from datetime import datetime
        with open(HERE / "google_login_last.log", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {' '.join(sys.argv[1:])} {msg}\n")
    except OSError:
        pass


if __name__ == "__main__":
    try:
        main()
        _log("끝(성공 또는 값 직접 붙여넣기 안내)")
    except SystemExit as e:
        _log(f"멈춤: {e}")
        print(f"\n⚠️ {e}" if e.code not in (None, 0) else "")
    except Exception as e:  # noqa: BLE001
        import traceback
        _log("오류: " + "".join(traceback.format_exception_only(type(e), e)).strip())
        traceback.print_exc()
        print("\n⚠️ 오류가 났어요. 이 창을 사진 찍어 보내 주거나, 같은 폴더 google_login_last.log 를 보내 주세요.")
    input("\nEnter 를 누르면 창이 닫혀요")
