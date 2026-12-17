import os,json,time,urllib.request,urllib.error
from pathlib import Path
token=os.environ['GTM_TOKEN']; base='http://127.0.0.1:5678'; engine='http://127.0.0.1:8765'
def call(u,p=None,auth=True):
 h={'Content-Type':'application/json'}
 if auth:h['Authorization']='Bearer '+token
 try:
  with urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(p).encode() if p is not None else None,headers=h),timeout=10) as r:
   b=r.read()
   try: v=json.loads(b)
   except: v=b.decode()
   return r.status,v
 except urllib.error.HTTPError as e:
  b=e.read()
  try: v=json.loads(b)
  except: v=b.decode()
  return e.code,v
for _ in range(60):
 try:
  s,_=call(base+'/healthz')
  if s==200:break
 except OSError:pass
 time.sleep(1)
else: raise RuntimeError('n8n startup timeout')
p={'event_id':'synthetic-live-001','lead':json.load(open(Path(__file__).with_name('leads.json')))[0]}
webhook=base+'/webhook/grain-gtm-intake'
for _ in range(15):
 status,a=call(webhook,p,False)
 if status!=404:break
 time.sleep(1)
print('Missing auth:',status);assert status in (401,403)
status,a=call(webhook,p); print('Authenticated n8n -> Python:',status,a.get('result') if isinstance(a,dict) else a);assert status in (200,201) and a['result']=='created'
status,b=call(webhook,p); print('Replay:',status,b.get('result') if isinstance(b,dict) else b);assert b['result']=='replay' and b['lead_id']==a['lead_id']
status,m=call(engine+'/api/metrics');print('Database:',m['accounts'],'account; sent:',m['emails_sent']);assert m['accounts']==1 and m['emails_sent']==0
status,rows=call(engine+'/api/leads');assert rows[0]['score_min']==75 and rows[0]['score_max']==100;print('Evidence score:',rows[0]['score_min'],rows[0]['score_max'])
print('PASS: actual n8n production webhook, authenticated HTTP request, SQLite persistence, scoring, replay protection. Synthetic data only.')
