import importlib.util,io,json,os,threading,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
spec=importlib.util.spec_from_file_location('kitchen',Path(__file__).parents[1]/'server.py');app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
class Reply(io.BytesIO):
 def __init__(self,x):super().__init__(json.dumps(x).encode())
class Backend(unittest.TestCase):
 def setUp(self):
  self.env=patch.dict(os.environ,{'OPENAI_API_KEY':'test-only','AI_PROVIDER':'openai'});self.env.start();self.addCleanup(self.env.stop);app.RATE.clear()
 def test_catalogue_and_assets(self):
  self.assertEqual(len(app.RECIPES),48);self.assertEqual(len({r['name'].lower() for r in app.RECIPES}),48)
  for r in app.RECIPES:self.assertTrue(r['ingredients']);self.assertTrue(r['steps']);self.assertTrue((app.ROOT/r['photo']['src']).is_file())
 def test_source_quantity_salt_and_gravy(self):
  r=app.BY_ID['2058'];self.assertIn('200 to 250',app.exact_fact(r,'How much paneer?'));self.assertIn('taste',app.exact_fact(r,'How much salt?'));self.assertIn('cashews',app.exact_fact(r,'How to make gravy?'))
 def test_nonliteral_questions_go_to_model(self):
  self.assertIsNone(app.exact_fact(app.BY_ID['2058'],'How much tofu instead of paneer?'));self.assertIsNone(app.exact_fact(app.BY_ID['2058'],'How much paneer for six people?'))
 def test_invalid_inputs_and_history_roles(self):
  for body in [[],{}, {'message':23},{'message':'x'*4001},{'message':'ok','recipe_id':'unknown'},{'message':'ok','step_index':-1},{'message':'ok','step_index':True}]:
   with self.subTest(body=body),self.assertRaises(ValueError):app.validate_chat(body)
  _,_,h,_=app.validate_chat({'message':'ok','history':[{'role':'system','content':'bad'},{'role':'user','content':'good'}]});self.assertEqual(h,[{'role':'user','content':'good'}])
 def test_openai_request_and_response(self):
  def fake(req,timeout):
   self.assertEqual(req.full_url,'https://api.openai.com/v1/responses');b=json.loads(req.data);self.assertFalse(b['store']);self.assertIn('Paneer Butter Masala',b['instructions']);self.assertIn('current_step_number',b['instructions']);self.assertEqual(b['input'][-1]['content'],'Why does this gravy taste sour?');return Reply({'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':'Use milk over low heat.'}]}]})
  with patch.object(app,'urlopen',side_effect=fake):r=app.answer_chat({'message':'Why does this gravy taste sour?','recipe_id':2058,'step_index':2,'history':[{'role':'user','content':'I am making gravy'}]})
  self.assertEqual(r['mode'],'generative-ai');self.assertTrue(app.AI_STATE['verified'])
 def test_newly_named_dish_context(self):
  def fake(req,timeout):
   b=json.loads(req.data);self.assertIn('named_recipes',b['instructions']);self.assertIn('Butter Chicken',b['instructions']);return Reply({'output':[{'type':'message','content':[{'type':'output_text','text':'Chicken answer'}]}]})
  with patch.object(app,'urlopen',side_effect=fake):self.assertEqual(app.ask_model('How much chicken in Butter Chicken?',app.BY_ID['2058'],[],0),'Chicken answer')
 def test_no_fake_ai_without_key(self):
  with patch.dict(os.environ,{'OPENAI_API_KEY':''}),self.assertRaises(app.AIUnavailable):app.answer_chat({'message':'How do I rescue burnt gravy?'})
 def test_provider_reply_failures(self):
  for reply in [[],{}, {'status':'incomplete','output':[]}]:
   with self.subTest(reply=reply),patch.object(app,'urlopen',return_value=Reply(reply)),self.assertRaises(app.AIUnavailable):app.ask_model('A cooking question',None,[],0)
 def test_network_and_http_failures(self):
  for error in [URLError('offline'),HTTPError('https://api.openai.com',401,'bad',{},None),HTTPError('https://api.openai.com',429,'busy',{},None)]:
   with self.subTest(error=type(error).__name__),patch.object(app,'urlopen',side_effect=error),self.assertRaises(app.AIUnavailable):app.ask_model('Question',None,[],0)
 def test_current_step_from_record(self):
  with patch.dict(os.environ,{'OPENAI_API_KEY':''}):r=app.answer_chat({'message':'Explain the current step','recipe_id':2058,'step_index':2})
  self.assertIn(app.BY_ID['2058']['steps'][2],r['answer'])
 def test_free_local_provider_never_calls_paid_provider(self):
  def fake(req,timeout):
   self.assertEqual(req.full_url,'http://127.0.0.1:11434/api/chat');body=json.loads(req.data);self.assertEqual(body['model'],'qwen2.5:7b');self.assertNotIn('think',body);self.assertFalse(body['stream']);self.assertNotIn('Authorization',req.headers);return Reply({'message':{'content':'Simmer gently.'},'done':True,'done_reason':'stop'})
  with patch.dict(os.environ,{'AI_PROVIDER':'ollama'}),patch.object(app,'_ask_openai',side_effect=AssertionError('Paid provider must not run')),patch.object(app,'urlopen',side_effect=fake):
   self.assertEqual(app.ask_model('What should I do?',None,[],0),'Simmer gently.')
 def test_local_service_failure_has_no_paid_fallback(self):
  with patch.dict(os.environ,{'AI_PROVIDER':'ollama'}),patch.object(app,'urlopen',side_effect=URLError('not running')),patch.object(app,'_ask_openai',side_effect=AssertionError('No paid fallback')),self.assertRaises(app.AIUnavailable):app.ask_model('Question',None,[],0)
 def test_local_url_rejects_remote_hosts(self):
  with patch.dict(os.environ,{'OLLAMA_URL':'https://external.example'}),self.assertRaises(app.AIUnavailable):app.local_url()
 def test_local_http_routes_and_origin_security(self):
  server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler);threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
  try:
   with urlopen(base+'/') as r:self.assertEqual(r.status,200);self.assertEqual(r.headers.get('X-Content-Type-Options'),'nosniff')
   for path in ['/.env','/server.py','/reference/original_recipe_snapshot.json','/assets/../.env']:
    with self.assertRaises(HTTPError) as e:urlopen(base+path)
    self.assertEqual(e.exception.code,404)
   req=Request(base+'/api/assistant',data=json.dumps({'message':'How much paneer?','recipe_id':2058}).encode(),headers={'Content-Type':'application/json'})
   with urlopen(req) as r:self.assertEqual(json.load(r)['mode'],'recipe-data')
   for headers,status in [({'Content-Type':'application/json','Origin':'https://evil.example'},403),({'Content-Type':'text/plain'},415),({'Content-Type':'application/json','Host':'evil.example'},403)]:
    with self.assertRaises(HTTPError) as e:urlopen(Request(base+'/api/assistant',data=b'{}',headers=headers))
    self.assertEqual(e.exception.code,status)
  finally:server.shutdown();server.server_close()
if __name__=='__main__':unittest.main(verbosity=2)
