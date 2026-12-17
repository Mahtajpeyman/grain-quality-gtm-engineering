"""Integration tests call real HTTP endpoints and assert durable SQLite state."""
import copy,json,tempfile,threading,unittest,urllib.request,urllib.error
from pathlib import Path
import engine
class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.db'
        self.s=engine.server(self.path,'test-only-secret',0)
        self.thread=threading.Thread(target=self.s.serve_forever,daemon=True);self.thread.start()
        self.base='http://127.0.0.1:'+str(self.s.server_port)
        self.leads=json.loads((engine.BASE/'leads.json').read_text())
    def tearDown(self):
        self.s.shutdown();self.s.server_close();self.thread.join();self.tmp.cleanup()
    def call(self,path,data=None,token='test-only-secret'):
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+token
        req=urllib.request.Request(self.base+path,data=None if data is None else json.dumps(data).encode(),headers=headers)
        try:
            with urllib.request.urlopen(req,timeout=5) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def add(self,i=0,event='seed'):
        return self.call('/webhook/leads',{'event_id':event,'lead':self.leads[i]})
    def test_auth(self):
        self.assertEqual(self.call('/api/leads',token=None)[0],401)
        self.assertEqual(self.call('/webhook/leads',{},token='wrong')[0],401)
    def test_invalid_payload(self):
        self.assertEqual(self.call('/webhook/leads',{'event_id':'a','lead':{}})[0],400)
        p=copy.deepcopy(self.leads[0]);p['signals']['scale']='yes'
        self.assertEqual(self.call('/webhook/leads',{'event_id':'a','lead':p})[0],400)
    def test_replay_and_conflict(self):
        a,b=self.add();self.assertEqual(a,201)
        a,c=self.add();self.assertEqual((a,c['result'],c['lead_id']),(200,'replay',b['lead_id']))
        self.assertEqual(self.add(1)[0],409)
        self.assertEqual(len(engine.records(self.path)),1)
    def test_company_dedupe(self):
        _,a=self.add();_,b=self.add(event='other')
        self.assertEqual(b['result'],'duplicate_company');self.assertEqual(a['lead_id'],b['lead_id'])
        self.assertEqual(len(engine.records(self.path)),1)
    def test_seed_filter_metrics(self):
        for i in range(len(self.leads)):self.assertEqual(self.add(i,str(i))[0],201)
        self.assertEqual(len(self.call('/api/leads?crop=Rice')[1]),2)
        self.assertEqual(len(self.call('/api/leads?q=DemoMaizeA')[1]),1)
        self.assertEqual(self.call('/api/metrics')[1]['crops'],{'Wheat':6,'Rice':2,'Maize':2})
        self.assertEqual(len(engine.records(self.path)),10)
    def test_unknown_not_false(self):
        self.add()
        r=self.call('/api/leads')[1][0]
        self.assertEqual((r['score_min'],r['score_max'],r['coverage']),(75,100,75))
    def test_stage_and_gate(self):
        _,a=self.add(8);p='/api/leads/'+a['lead_id']+'/stage'
        self.assertEqual(self.call(p,{'stage':'discovery'})[0],409)
        self.assertEqual(self.call(p,{'stage':'qualified'})[0],200)
        self.assertEqual(self.call(p,{'stage':'discovery'})[0],200)
        self.assertEqual(self.call(p,{'stage':'pilot_review'})[0],409)
    def test_review_is_not_send(self):
        _,a=self.add();p='/api/leads/'+a['lead_id']+'/draft'
        code,d=self.call(p,{});self.assertEqual(code,201)
        self.assertEqual(d['status'],'pending_review')
        path='/api/drafts/'+d['id']+'/review'
        code,d=self.call(path,{'decision':'approved'});self.assertEqual(code,200);self.assertFalse(d['sent'])
        self.assertEqual(self.call(path,{'decision':'approved'})[0],409)
        self.assertEqual(self.call('/api/metrics')[1]['emails_sent'],0)
        self.assertEqual(len(self.call('/api/audit')[1]),3)
if __name__=='__main__':unittest.main(verbosity=2)
