"""롱폼: 조각 이어 붙이기, 제목, 아동용 고르기"""
import hashlib, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "yt_upload"))
import build_queue as bq
import upload as up


def test_long_title_has_no_shorts_tag():
    assert up.shorts_title({"title": "이야기", "kind": "long"}) == "이야기"


def test_parts_joined_and_checked(monkeypatch):
    data = {"a": b"x" * 9000, "b": b"y" * 9000}
    monkeypatch.setattr(up, "http", lambda u, **k: (200, {}, data[u]))
    it = {"parts": ["a", "b"], "full_sha256": hashlib.sha256(data["a"] + data["b"]).hexdigest()}
    assert up.get_video(it) == data["a"] + data["b"]
    it["full_sha256"] = "0"
    with pytest.raises(RuntimeError):
        up.get_video(it)


def test_single_file_missing_stops(monkeypatch):
    monkeypatch.setattr(up, "http", lambda u, **k: (404, {}, b""))
    with pytest.raises(RuntimeError):
        up.get_video({"video_url": "v"})


def test_queue_reads_long_folder(monkeypatch):
    files = "ep/video.mp4\nep/upload.txt\nep/full/part01\nep/full/part00\nep/full/sha256\nold/video.mp4\nold/upload.txt"
    txt = {"ep/upload.txt": "제목\n\n설명\n\n태그: 가\n형식: 롱폼\n아동용: 묻기", "ep/full/sha256": "abc  full.mp4", "old/upload.txt": "옛 제목\n\n설명 #태그"}
    monkeypatch.setattr(bq, "git", lambda *a: files)
    monkeypatch.setattr(bq, "show", lambda ref, p: txt.get(p))
    a, b = list(bq.items_dot("r", "kstory-media", "ks", "kstory"))
    assert a["kind"] == "long" and a["ask_kids"] and a["full_sha256"] == "abc" and [p[-6:] for p in a["parts"]] == ["part00", "part01"]
    assert "형식" not in a["description"] and "아동용" not in a["description"]
    assert not {"kind", "parts", "ask_kids"} & set(b)
