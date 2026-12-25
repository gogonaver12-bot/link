import json,tempfile,unittest
from pathlib import Path
from local_resume import check,valid_png
class Resume(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  for folder in ("scenes","engine"): (self.root/folder).mkdir()
  for s in ("kit","animator"): (self.root/"engine"/(s+".py")).write_text("# test")
  (self.root/"scenes"/"bs21.py").write_text("OWN={0:'e1',1:'e2'}")
  (self.root/"scenes"/"bs21.json").write_text(json.dumps({"fps":30,"shots":[[0,5],[5,10]]}))
 def test_missing_modules_not_invented(self):
  missing,count=check(self.root,"bs21");self.assertEqual(count,10);self.assertEqual(missing,["scenes/bs21_e1.py","scenes/bs21_e2.py"])
  for name in ("e1","e2"):(self.root/"scenes"/f"bs21_{name}.py").write_text("# test")
  self.assertEqual(check(self.root,"bs21"),([],10))
 def test_truncated_frame(self):
  p=self.root/"00000.png";p.write_bytes(b"\x89PNG\r\n\x1a\n")
  self.assertFalse(valid_png(p))
if __name__=="__main__":unittest.main()
