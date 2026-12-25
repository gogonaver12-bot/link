"""Offline orchestration tests using deliberately fake renderer/QA fixtures.
They do not certify the visual quality of an actual episode.
"""
import json
import tempfile
import unittest
from pathlib import Path
from offline_batch import inspect, pack, produced

class Offline(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.work=self.root/"work";self.work.mkdir()
        self.out=self.root/"media";self.growth=self.root/"growth";self.growth.mkdir()
        self.queue=self.root/"queue.json"
        self.queue.write_text(json.dumps({"items":[{"id":"body-queued","status":"failed"}]}))
        for path in ("episodes","fonts","channel","voice"): (self.work/path).mkdir()
        es=[]
        for name,fact in [("queued",True),("ready",True),("notreviewed",False),("novoice",True),("nosource",True)]:
            es.append({"id":name,"fact_ok":fact,"lines":[{"say":"test"}]})
            if name!="nosource": (self.work/"episodes"/f"{name}.py").write_text("# fixture")
            if name!="novoice":
                d=self.work/"voice"/name;d.mkdir()
                for k in ("00","share","ask"): (d/f"{k}.mp3").write_bytes(b"fixture"*200)
        (self.work/"scripts.json").write_text(json.dumps({"episodes":es}))
        (self.work/"bs_core.py").write_text("import sys,pathlib\npathlib.Path(sys.argv[2]).write_bytes(b'x'*20000)\n")
        (self.work/"make_meta.py").write_text("import pathlib\nfor p in pathlib.Path('out').iterdir():\n (p/'upload.txt').write_text('fixture')\n (p/'upload_settings.json').write_text('{}')\n")
        self.qa=self.growth/"check_growth.py"
        self.qa.write_text('print(\'{"qa_all":true,"pass_all":true}\')')
    def test_preflight(self):
        got={e["id"]:e["status"] for e in inspect(self.work,self.queue,self.out)}
        self.assertEqual(got,{"queued":"already_queued","ready":"ready","notreviewed":"fact_review_required","novoice":"cached_voice_missing","nosource":"renderer_source_missing"})
        self.assertFalse(self.out.exists())
    def test_success_and_no_duplicate(self):
        pack(self.work,self.out,self.growth,"ready")
        self.assertTrue(produced(self.out,"ready"))
        self.assertEqual({e["id"]:e["status"] for e in inspect(self.work,self.queue,self.out)}["ready"],"local_complete")
        self.assertFalse((self.work/"out").exists())
        with self.assertRaises(FileExistsError): pack(self.work,self.out,self.growth,"ready")
        self.assertTrue(produced(self.out,"ready"))
    def test_quality_failure(self):
        self.qa.write_text('print(\'{"qa_all":false,"pass_all":true}\')')
        with self.assertRaises(RuntimeError): pack(self.work,self.out,self.growth,"ready")
        self.assertFalse((self.out/"ready").exists())
    def test_existing_partial_preserved(self):
        (self.out/"ready").mkdir(parents=True)
        (self.out/"ready"/"notes").write_text("keep")
        self.assertEqual({e["id"]:e["status"] for e in inspect(self.work,self.queue,self.out)}["ready"],"existing_output_review")
        self.assertEqual((self.out/"ready"/"notes").read_text(),"keep")
if __name__=="__main__": unittest.main()
