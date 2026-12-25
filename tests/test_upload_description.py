"""No real uploads: validate UTF-8 descriptions and mock the upload transport."""
import importlib.util, json, os, pathlib, unittest
from unittest.mock import patch
P = pathlib.Path(__file__).resolve().parents[1]/"tools/yt_upload/upload.py"
spec=importlib.util.spec_from_file_location("jarvis_upload",P);up=importlib.util.module_from_spec(spec);spec.loader.exec_module(up)
class UploadDescription(unittest.TestCase):
 def test_metadata_limits(self):
  for raw in ("a -> b < c > d", "a <- b", "한"*2000, "😀"*1800, "unchanged"):
   cleaned=up.clean_description(raw);self.assertLessEqual(len(cleaned.encode("utf-8")),5000);self.assertNotIn("<",cleaned);self.assertNotIn(">",cleaned)
  self.assertEqual(up.clean_description("a -> b"),"a → b")
 def test_google_transport(self):
  it={"title":"fixture","source":"body","description":"a -> b "+"한"*2000}
  calls=[]
  def fake(url,data=None,headers=None,method=None,timeout=600):
   calls.append(url)
   if "oauth2" in url:return 200,{},b'{"access_token":"test"}'
   if "uploadType=resumable" in url:
    self.assertEqual(json.loads(data)["snippet"]["description"],up.clean_description(it["description"]))
    return 200,{"Location":"mock://upload"},b""
   if url=="mock://upload":return 200,{},b'{"id":"test0000000","status":{"privacyStatus":"public"}}'
   self.fail("unexpected transport call")
  with patch.object(up,"http",fake),patch.dict(os.environ,{"GOOGLE_OAUTH_CLIENT_ID":"fixture","GOOGLE_OAUTH_CLIENT_SECRET":"fixture"}):
   self.assertEqual(up.via_google(it,{},b"fixture","fixture")["youtube_id"],"test0000000")
  self.assertEqual(len(calls),3)
if __name__=="__main__":unittest.main()
