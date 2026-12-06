import io,json,tempfile,threading,unittest,urllib.request,urllib.error,zipfile
from pathlib import Path
from unittest.mock import patch
import app
from providers import call_model

class ServerTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  app.ensure_data();cls.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
  cls.base='http://127.0.0.1:'+str(cls.server.server_address[1]);threading.Thread(target=cls.server.serve_forever,daemon=True).start()
 @classmethod
 def tearDownClass(cls):cls.server.shutdown();cls.server.server_close()
 def get(self,path):
  with urllib.request.urlopen(self.base+path) as r:return r.status,r.read()
 def test_state_does_not_publish_answer_manifest(self):
  code,raw=self.get('/api/state');self.assertEqual(code,200);s=json.loads(raw)
  self.assertEqual(s['manifest']['scenes'],60);self.assertNotIn('answers',s['tasks'][0]);self.assertNotIn('scene',s['tasks'][0])
 def test_static_assets_served(self):
  for path,token in [('/','ShelfProof'),('/app.js','start-eval'),('/style.css','--accent')]:self.assertIn(token,self.get(path)[1].decode())
 def test_image_and_scene(self):
  _,image=self.get('/api/image?seed=999&difficulty=dense');self.assertTrue(image.startswith(b'\x89PNG'))
  _,raw=self.get('/api/scene?seed=999&difficulty=dense');self.assertTrue(json.loads(raw)['validated'])
 def test_post_without_session_token_rejected(self):
  req=urllib.request.Request(self.base+'/api/import',data=b'{}',headers={'Content-Type':'application/json'})
  with self.assertRaises(urllib.error.HTTPError) as ctx:urllib.request.urlopen(req)
  self.assertEqual(ctx.exception.code,403)
 def test_public_download_answer_free(self):
  _,raw=self.get('/api/export?public=1');z=zipfile.ZipFile(io.BytesIO(raw))
  self.assertIn('data/tasks.json',z.namelist());self.assertNotIn('data/oracle.json',z.namelist())
  self.assertTrue(all(n.startswith('data/') for n in z.namelist()))
 def test_run_pipeline_with_mocked_provider(self):
  # No network call; temporary evidence is destroyed after the test.
  with tempfile.TemporaryDirectory() as td,patch.object(app,'RUNS',Path(td)),patch.object(app,'call_model',return_value={'answers':{},'raw':'{}','usage':{},'elapsed_seconds':0,'parse_error':None}) as provider:
   app.JOBS['test']={'state':'queued','done':0,'total':0}
   config={'provider':'gemini','model':'MOCK_TEST_ONLY','key':'SENSITIVE_TEST_KEY','pairs':3,'ablation':'normal'}
   app.run_job('test',config)
   self.assertEqual(app.JOBS['test']['state'],'complete');self.assertEqual(provider.call_count,6)
   raw=(Path(td)/'test.json').read_text();self.assertNotIn('SENSITIVE_TEST_KEY',raw)
   result=json.loads(raw);self.assertEqual(result['accuracy'],0);self.assertEqual(result['complete_pairs'],3)
   self.assertEqual(set(result['per_difficulty']),{'standard','dense','shifted'})
   for call in provider.call_args_list:
    # Adapter receives the full task internally, but prompt builder strips the oracle.
    self.assertTrue(call.args[4].startswith(b'\x89PNG'))
   del app.JOBS['test']
 def test_failed_provider_has_explicit_error(self):
  with tempfile.TemporaryDirectory() as td,patch.object(app,'RUNS',Path(td)),patch.object(app,'call_model',side_effect=RuntimeError('Provider HTTP 401')):
   app.JOBS['failed']={'state':'queued','done':0,'total':0};app.run_job('failed',{'provider':'gemini','model':'MOCK','key':'DUMMY','pairs':1})
   self.assertEqual(app.JOBS['failed']['state'],'error');self.assertIn('401',app.JOBS['failed']['error']);self.assertFalse((Path(td)/'failed.json').exists());del app.JOBS['failed']

class AdapterTests(unittest.TestCase):
 def test_provider_response_parsing(self):
  payloads={'gemini':{'candidates':[{'content':{'parts':[{'text':'{"count":2}'}]}}]},'openai':{'choices':[{'message':{'content':'{"count":2}'}}]},'anthropic':{'content':[{'type':'text','text':'{"count":2}'}]}}
  for provider,payload in payloads.items():
   with patch('urllib.request.urlopen') as mock:
    mock.return_value.__enter__.return_value=io.BytesIO(json.dumps(payload).encode())
    result=call_model(provider,'MOCK','DUMMY',{'questions':[]},None)
    self.assertEqual(result['answers']['count'],2);self.assertIsNone(result['parse_error'])
if __name__=='__main__':unittest.main()
