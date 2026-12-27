import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.yt_upload import save_queue, build_queue, upload

def queue(*rows):
    return {"updated": "2026-12-27T02:50:00+00:00", "items": list(rows)}

def rows(q):
    return {r["id"]:r for r in q["items"]}

class MergeTests(unittest.TestCase):
    def test_other_worker_preserves_latest_failure_and_new_success(self):
        latest=queue({"id":"06","status":"failed","error":"GET 503"},
                     {"id":"16","status":"failed","error":"limit"})
        after=queue({"id":"06","status":"failed","error":"invalid description"},
                    {"id":"16","status":"uploaded","youtube_id":"video16","error":"limit"})
        got=rows(save_queue.merge(latest,after,"16"))
        self.assertEqual(got["06"]["error"],"GET 503")
        self.assertEqual(got["16"]["youtube_id"],"video16")
        self.assertNotIn("error",got["16"])
    def test_never_downgrade_upload(self):
        latest=queue({"id":"16","status":"uploaded","youtube_id":"video16","stats":{"at":"latest"},"error":"limit"})
        after=queue({"id":"16","status":"failed","error":"limit"})
        for item in ("", "16", "other"):
            got=rows(save_queue.merge(latest,after,item))["16"]
            self.assertEqual(got["status"],"uploaded")
            self.assertEqual(got["youtube_id"],"video16")
            self.assertNotIn("error",got)
    def test_stats_keep_newer_and_ignore_wrong_id(self):
        current={"id":"16","status":"uploaded","youtube_id":"video16","stats":{"at":"2026-12-27T02:50:00+00:00","views":10},"reupload":True}
        latest=queue(current)
        wrong=queue({"id":"16","status":"uploaded","youtube_id":"other","stats":{"at":"2026-12-27T03:50:00+00:00","views":99}})
        old=queue({"id":"16","status":"uploaded","youtube_id":"video16","stats":{"at":"2026-12-27T01:50:00+00:00","views":1}})
        new=queue({"id":"16","status":"uploaded","youtube_id":"video16","stats":{"at":"2026-12-27T03:50:00+00:00","views":20}})
        self.assertEqual(rows(save_queue.merge(latest,wrong))["16"]["stats"]["views"],10)
        self.assertEqual(rows(save_queue.merge(latest,old))["16"]["stats"]["views"],10)
        final=rows(save_queue.merge(latest,new))["16"]
        self.assertEqual(final["stats"]["views"],20)
        self.assertNotIn("reupload",final)
    def test_new_and_latest_only_rows_and_catalog(self):
        latest=queue({"id":"a","status":"failed","error":"503","title":"old","title_edit":"my edit"},
                     {"id":"b","status":"ready"})
        after=queue({"id":"a","status":"ready","title":"new"},{"id":"c","status":"ready"})
        got=rows(save_queue.merge(latest,after))
        self.assertEqual(set(got),{"a","b","c"})
        self.assertEqual(got["a"]["title"],"new")
        self.assertEqual(got["a"]["title_edit"],"my edit")
        self.assertEqual(got["a"]["error"],"503")
    def test_current_item_on_failure(self):
        latest=queue({"id":"06","status":"failed","error":"description"})
        after=queue({"id":"06","status":"failed","error":"GET 503"})
        self.assertEqual(rows(save_queue.merge(latest,after,"06"))["06"]["error"],"GET 503")
    def test_builder_clears_stale_error(self):
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)/"queue.json"
            q.write_text(json.dumps(queue({"id":"dp-demo","status":"uploaded","youtube_id":"vid","error":"limit"},
                                         {"id":"missing","source":"dot","status":"uploaded","youtube_id":"old","error":"limit"})),encoding="utf-8")
            item={"id":"dp-demo","source":"dot","title":"demo","tags":[]}
            with patch.object(build_queue,"QUEUE",q), patch.object(build_queue,"SOURCES",{"dot":"branch"}), patch.object(build_queue,"fetch",return_value="ref"), patch.object(build_queue,"items_dot",return_value=iter([item])):
                build_queue.main()
            got=rows(json.loads(q.read_text(encoding="utf-8")))
            self.assertNotIn("error",got["dp-demo"])
            self.assertNotIn("error",got["missing"])
            self.assertEqual(got["dp-demo"]["youtube_id"],"vid")

class UploadTests(unittest.TestCase):
    def simulate(self, responses, expect_success):
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)/"queue.json";ch=Path(d)/"channels.json"
            q.write_text(json.dumps(queue({"id":"06","status":"failed","error":"old","title":"a","video_url":"https://example.invalid/video.mp4","source":"whatif","path":"video.mp4"})),encoding="utf-8")
            ch.write_text(json.dumps({"channels":[{"key":"test","name":"test"}]}),encoding="utf-8")
            with patch.object(upload,"QUEUE",q), patch.object(upload,"CHANNELS",ch), patch.object(sys,"argv",["upload","--id","06","--channel","test"]), patch.dict(os.environ,{"YT_REFRESH_TEST":"local-test"},clear=True), patch.object(upload,"http",side_effect=responses) as http, patch.object(upload.time,"sleep") as sleep, patch.object(upload,"via_google",return_value={"method":"google","youtube_id":"mockvideo01","locked_private":False}) as submit,patch.object(upload,"cross_post",return_value={}):
                if expect_success:
                    upload.main()
                else:
                    with self.assertRaises(SystemExit) as cm: upload.main()
                    self.assertEqual(cm.exception.code,1)
                self.assertEqual(submit.call_count,1 if expect_success else 0)
                self.assertLessEqual(http.call_count,3)
                self.assertEqual(sleep.call_count,http.call_count-1)
            return rows(json.loads(q.read_text(encoding="utf-8")))["06"]
    def test_503_then_success_single_submission(self):
        row=self.simulate([(503,{},b""),(200,{},b"x"*10000)],True)
        self.assertEqual(row["status"],"uploaded")
        self.assertNotIn("error",row)
    def test_persistent_503_no_submission(self):
        row=self.simulate([(503,{},b"")]*3,False)
        self.assertIn("503",row["error"])
    def test_permanent_404_no_retry_no_submission(self):
        row=self.simulate([(404,{},b"")],False)
        self.assertIn("404",row["error"])
    def test_network_exception_recover(self):
        row=self.simulate([TimeoutError(),(200,{},b"x"*10000)],True)
        self.assertEqual(row["status"],"uploaded")

if __name__=="__main__":
    unittest.main()
