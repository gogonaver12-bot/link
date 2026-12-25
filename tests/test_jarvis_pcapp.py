import importlib.util, tempfile, pathlib, subprocess, json, unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("pcapp",pathlib.Path(__file__).resolve().parents[1]/"mother/pcapp.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class PCTest(unittest.TestCase):
 def git(self,*a,cwd=None):
  return subprocess.check_output(["git",*a],cwd=cwd,text=True,stderr=subprocess.DEVNULL).strip()
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name);self.repo=self.root/"repo"; self.repo.mkdir(); self.bare=self.root/"remote.git"
  self.git("init","--bare",str(self.bare))
  self.git("init","-b","main",cwd=self.repo);self.git("config","user.name","Fixture",cwd=self.repo);self.git("config","user.email","fixture@example.invalid",cwd=self.repo)
  self.git("remote","add","origin",str(self.bare),cwd=self.repo)
  (self.repo/"jarvis").mkdir();self.tasks=self.repo/"jarvis/pc_tasks.json";self.tasks.write_text(json.dumps({"tasks":[{"id":"test1","action":"render","command":"","status":"pending","label":"fixture","ts":"2026-12-25T00:00:00"}]}))
  self.git("add",".",cwd=self.repo);self.git("commit","-m","seed",cwd=self.repo);self.git("push","-u","origin","main",cwd=self.repo)
  self.patch=patch.multiple(m,ROOT=self.repo,TASKS=self.tasks);self.patch.start();self.addCleanup(self.patch.stop)
 def test_failed_push_retry_without_rerender(self):
  original=m._git
  def blocked(*a):
   if a[0]=="push": return subprocess.CompletedProcess(a,1,"","test failure")
   return original(*a)
  with patch.object(m,"execute",return_value=(True,"made")) as render:
   with patch.object(m,"_git",side_effect=blocked):
    with self.assertRaisesRegex(RuntimeError,"결과 전송 실패"): m.poll_once()
   self.assertEqual(render.call_count,1)
   self.assertTrue(m._result_marker().exists())
   self.assertEqual(json.loads(self.tasks.read_text())["tasks"][0]["status"],"done")
   self.assertEqual(m.poll_once(),0)
   self.assertFalse(m._result_marker().exists())
   self.assertEqual(render.call_count,1)
  remote=self.git("--git-dir",str(self.bare),"show","main:jarvis/pc_tasks.json")
  self.assertEqual(json.loads(remote)["tasks"][0]["status"],"done")
 def test_failed_fetch_never_renders_stale_task(self):
  original=m._git
  def blocked(*a):
   if a[0]=="pull":return subprocess.CompletedProcess(a,1,"","test failure")
   return original(*a)
  with patch.object(m,"_git",side_effect=blocked),patch.object(m,"execute") as render:
   with self.assertRaisesRegex(RuntimeError,"Git pull 실패"):m.poll_once()
   render.assert_not_called()
 def test_export_failure_is_not_success(self):
  with patch.object(m,"load_env"),patch.object(m.subprocess,"run",side_effect=[subprocess.CompletedProcess([],0,"video done",""),subprocess.CompletedProcess([],0,b"",b""),subprocess.CompletedProcess([],1,b"",b"")]):
   ok,result=m.execute(["fixture"],"mock","test")
   self.assertFalse(ok);self.assertIn("앱 데이터 갱신 실패",result)
if __name__=="__main__":unittest.main()
