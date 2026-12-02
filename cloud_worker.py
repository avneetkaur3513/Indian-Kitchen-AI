"""Mac-independent cooking app: static assets + Workers AI, with no paid fallback."""
import json,time,math
from urllib.parse import urlsplit
from collections import defaultdict,deque
from workers import WorkerEntrypoint,Response
from js import Object
from pyodide.ffi import to_js
from cloud_core import INSTRUCTIONS,RECIPES,context,exact_fact,validate_chat
from kitchen_rules import reference_reply

VERIFIED_AT=None
RATE=defaultdict(deque)
SECURITY={'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','Cache-Control':'no-store'}
def js(value):return to_js(value,dict_converter=Object.fromEntries)
def reply(data,status=200):return Response(json.dumps(data,ensure_ascii=False),status=status,headers={**SECURITY,'Content-Type':'application/json; charset=utf-8'})
def limited(ip,bucket,maximum):
 now=time.monotonic()
 if len(RATE)>2000:
  for key in list(RATE):
   if not RATE[key] or now-RATE[key][-1]>60:del RATE[key]
  if len(RATE)>2000:return True
 q=RATE[(ip,bucket)]
 while q and now-q[0]>60:q.popleft()
 if len(q)>=maximum:return True
 q.append(now);return False

def recorded(body):
 message,recipe,history,step=validate_chat(body)
 if sum(len(x['content']) for x in history)>24000:raise ValueError('Please start a fresh conversation.')
 if recipe and message.lower().rstrip('?.! ') in ('explain the current step','explain current step','what is the current step'):
  result=(f'Step {step+1}: '+recipe['steps'][step],'recipe-data')
 else:
  result=reference_reply(message,recipe,body,RECIPES,history)
  if not result and not history:
   fact=exact_fact(recipe,message)
   if fact:result=(fact,'recipe-data')
 return message,recipe,history,step,result

class Default(WorkerEntrypoint):
 async def fetch(self,request):
  global VERIFIED_AT
  parts=urlsplit(str(request.url));path=parts.path
  if not path.startswith('/api/'):
   return await self.env.ASSETS.fetch(request)
  if path=='/api/health' and request.method=='GET':
   return reply({'ok':True,'recipes':len(RECIPES),'ai_configured':True,'provider':'cloudflare','ai_verified':bool(VERIFIED_AT),'verified_at':VERIFIED_AT})
  if path!='/api/assistant':return reply({'error':'Not found'},404)
  if request.method!='POST':return reply({'error':'Method not allowed'},405)
  origin=request.headers.get('Origin')
  if origin and str(origin)!=parts.scheme+'://'+parts.netloc:return reply({'answer':'Please use the app in its own browser tab.','error':'invalid_origin'},403)
  if not str(request.headers.get('Content-Type') or '').lower().startswith('application/json'):return reply({'answer':'Unsupported request format.','error':'unsupported_media_type'},415)
  ip=str(request.headers.get('CF-Connecting-IP') or 'local')
  if limited(ip,'all',30):return reply({'answer':'Give the chef a moment, then try again.','error':'rate_limit'},429)
  try:
   declared=request.headers.get('Content-Length')
   if declared and (int(declared)<1 or int(declared)>100000):raise ValueError('This question is too long. Please shorten it.')
   raw=str(await request.text())
   if len(raw.encode('utf-8'))>100000:raise ValueError('This question is too long. Please shorten it.')
   body=json.loads(raw);message,recipe,history,step,result=recorded(body)
  except (ValueError,TypeError,UnicodeDecodeError):return reply({'answer':'Please enter a valid question, or start a fresh conversation.','error':'bad_request'},400)
  common={'recipe_id':recipe['id'] if recipe else None,'source_url':recipe.get('source_url') if recipe else None}
  if result:return reply({'answer':result[0],'mode':result[1],**common})
  if limited(ip,'model',8):return reply({'answer':'Give the chef a moment, then try again.','error':'rate_limit'},429)
  pantry=[str(x)[:60] for x in body.get('pantry',[])[:40]] if isinstance(body.get('pantry'),list) else []
  record={'selected_recipe':context(recipe),'current_step_number':step+1 if recipe else None,'pantry':pantry}
  basis=body.get('serving_basis')
  if isinstance(basis,dict):
   base,target=basis.get('base'),basis.get('target')
   if all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and 1<=v<=100 for v in [base,target]):record['requested_yield']={'base':base,'target':target,'base_verified':bool(recipe and recipe.get('scaling_verified') and base==recipe.get('base_servings'))}
  messages=[{'role':'system','content':INSTRUCTIONS+'\nREFERENCE DATA:\n'+json.dumps(record,ensure_ascii=False)}]+history+[{'role':'user','content':message}]
  try:
   output=await self.env.AI.run(str(self.env.AI_MODEL),js({'messages':messages,'max_tokens':1200,'temperature':0.25}))
   data=output.to_py() if hasattr(output,'to_py') else output
   answer=str(data.get('response','')).strip()
   if not answer or '<think>' in answer:raise ValueError('Empty response')
   VERIFIED_AT=int(time.time())
   return reply({'answer':answer,'mode':'generative-ai','provider':'cloudflare',**common})
  except Exception:
   return reply({'answer':'The chef cannot answer that right now. Please try again shortly. You can still use the recipe guide.','error':'assistant_unavailable'},503)
