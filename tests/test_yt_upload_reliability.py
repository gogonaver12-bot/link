"""Read-only regression tests for upload reliability; no YouTube or GitHub calls."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location("local_"+name,ROOT/"tools"/"yt_upload"/(name+".py"))
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
u=load("upload"); q=load("save_queue")

class UploadTest(unittest.TestCase):
    def test_metadata(self):
        value="원리 -> 설명 < 1 > 0\x00\n"+"한"*2000
        cleaned=u.clean_description(value)
        self.assertNotIn("<", cleaned); self.assertNotIn(">",cleaned)
        self.assertNotIn("\x00",cleaned)
        self.assertLessEqual(len(cleaned.encode("utf-8")),5000)
        self.assertIn("→",cleaned)
        self.assertEqual(u.clean_description("한글"),"한글")

    def test_network_failure_is_saved_and_original_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            queue=Path(d)/"q.json"; channels=Path(d)/"c.json"
            queue.write_text(json.dumps({"items":[{"id":"a","title":"original","status":"ready","video_url":"https://example.invalid/v.mp4","path":"v.mp4"}]}))
            channels.write_text(json.dumps({"channels":[{"key":"beatmachine","name":"test"}]}))
            with patch.object(u,"QUEUE",queue),patch.object(u,"CHANNELS",channels),patch.dict("os.environ",{"YT_REFRESH_BEATMACHINE":"test","GOOGLE_OAUTH_CLIENT_ID":"i","GOOGLE_OAUTH_CLIENT_SECRET":"s"},clear=True),patch.object(u,"http",side_effect=TimeoutError("network timeout")),patch.object(sys,"argv",["upload","--id","a","--channel","beatmachine"]):
                with self.assertRaises(SystemExit):u.main()
            got=json.loads(queue.read_text())["items"][0]
            self.assertEqual(got["status"],"failed");self.assertIn("network timeout",got["error"])
            self.assertIn("attempted_at",got);self.assertEqual(got["title"],"original")

    def test_uploaded_cannot_regress(self):
        latest={"items":[{"id":"a","status":"uploaded","youtube_id":"existing","title":"original"}]}
        after={"items":[{"id":"a","status":"failed","error":"stale timeout","title":"original"}]}
        got=q.merge(latest,after,"a")["items"][0]
        self.assertEqual(got["status"],"uploaded");self.assertEqual(got["youtube_id"],"existing");self.assertNotIn("error",got)

if __name__=="__main__":unittest.main()
