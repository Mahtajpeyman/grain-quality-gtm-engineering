"""Grain GTM — dependency-free reference CRM and authenticated webhook."""
import argparse, csv, hashlib, hmac, io, json, os, re, sqlite3, uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

BASE=Path(__file__).parent
STAGES=['research','qualified','discovery','pilot_review','closed']
WEIGHTS={'crop_match':35,'intake':25,'quality':25,'scale':15}
PRODUCT={
'Wheat':'Illustrative wheat use case; validate requirements before proposing a pilot.',
'Rice':'Illustrative rice use case; validate requirements before proposing a pilot.',
'Maize':'Illustrative maize discovery-only gate; not a claim about a real product.'}
SCHEMA='''
CREATE TABLE IF NOT EXISTS leads(id TEXT PRIMARY KEY, company TEXT NOT NULL, company_key TEXT NOT NULL, crop TEXT NOT NULL, payload TEXT NOT NULL, score_min INTEGER NOT NULL, score_max INTEGER NOT NULL, coverage INTEGER NOT NULL, stage TEXT NOT NULL, created TEXT NOT NULL, UNIQUE(company_key,crop));
CREATE TABLE IF NOT EXISTS events(event_id TEXT PRIMARY KEY, digest TEXT NOT NULL, lead_id TEXT NOT NULL REFERENCES leads(id), created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY, lead_id TEXT NOT NULL REFERENCES leads(id), subject TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT NOT NULL, entity TEXT NOT NULL, detail TEXT NOT NULL, created TEXT NOT NULL);
'''
def now(): return datetime.now(timezone.utc).isoformat()
def db(path):
    c=sqlite3.connect(path,timeout=10)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c
def init(path):
    with db(path) as c: c.executescript(SCHEMA)
def audit(c,action,entity,detail=''):
    c.execute('INSERT INTO audit(action,entity,detail,created) VALUES(?,?,?,?)',(action,entity,detail,now()))
def validate(p):
    if not isinstance(p,dict): raise ValueError('JSON object required')
    fields=['company','group','segment','crop','source','evidence','role','hypothesis','discovery_question','enrichment_origin']
    for k in fields:
        if not isinstance(p.get(k),str) or not p[k].strip() or len(p[k])>4000: raise ValueError('invalid '+k)
    if p['crop'] not in PRODUCT: raise ValueError('invalid crop')
    u=urlparse(p['source'])
    if u.scheme!='https' or not u.hostname: raise ValueError('HTTPS evidence source required')
    if not isinstance(p.get('signals'),dict) or set(p['signals'])!=set(WEIGHTS) or any(v is not None and type(v) is not bool for v in p['signals'].values()): raise ValueError('signals must be true, false or null')
    # Discard additional fields rather than store unneeded personal data.
    return {k:p[k].strip() for k in fields}|{'signals':p['signals']}
def score(p):
    return sum(w for k,w in WEIGHTS.items() if p['signals'][k] is True),sum(w for k,w in WEIGHTS.items() if p['signals'][k] is not False),sum(w for k,w in WEIGHTS.items() if p['signals'][k] is not None)
def ingest(path,event,p):
    p=validate(p)
    if not isinstance(event,str) or not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}',event): raise ValueError('invalid event_id')
    canonical=json.dumps(p,sort_keys=True,ensure_ascii=False); digest=hashlib.sha256(canonical.encode()).hexdigest()
    key=' '.join(re.sub(r'[^\w]+',' ',p['company'].casefold()).split())
    with db(path) as c:
        c.execute('BEGIN IMMEDIATE')
        e=c.execute('SELECT * FROM events WHERE event_id=?',(event,)).fetchone()
        if e:
            if e['digest']!=digest: return 409,{'error':'event_id already used with different payload'}
            return 200,{'lead_id':e['lead_id'],'result':'replay'}
        row=c.execute('SELECT id,payload FROM leads WHERE company_key=? AND crop=?',(key,p['crop'])).fetchone()
        if row:
            lid=row['id']; result='duplicate_company'
            # Never silently overwrite source evidence or stage.
            audit(c,'duplicate_company',lid,event)
        else:
            lid=str(uuid.uuid4()); lo,hi,cov=score(p)
            c.execute('INSERT INTO leads VALUES(?,?,?,?,?,?,?,?,?,?)',(lid,p['company'],key,p['crop'],canonical,lo,hi,cov,'research',now()))
            result='created'; audit(c,'lead_created',lid,event)
        c.execute('INSERT INTO events VALUES(?,?,?,?)',(event,digest,lid,now()))
        return (201 if result=='created' else 200),{'lead_id':lid,'result':result}
def records(path):
    with db(path) as c:
        return [{**json.loads(r['payload']),**{k:r[k] for k in ['id','score_min','score_max','coverage','stage','created']},'product_stage':PRODUCT[r['crop']]} for r in c.execute('SELECT * FROM leads ORDER BY score_min DESC, company')]
def create_draft(path,lid):
    with db(path) as c:
        r=c.execute('SELECT * FROM leads WHERE id=?',(lid,)).fetchone()
        if not r: return 404,{'error':'unknown lead'}
        p=json.loads(r['payload']); role=p['role']; crop=p['crop']
        subject=f'Discovery: {crop.lower()} quality inspection'
        body=f"Hello {role} team,\n\nI am exploring visual grain inspection for {crop.lower()} with a demonstration project. This synthetic scenario illustrates a potential use case. {p['discovery_question']}\n\n{PRODUCT[crop]} Would a short technical discovery conversation be useful?\n\nBest regards,\nDemo team\n\n[Internal review: verify recipient, evidence and lawful channel before any outreach. Remove this note before sending.]"
        did=str(uuid.uuid4())
        c.execute('INSERT INTO drafts VALUES(?,?,?,?,?,?)',(did,lid,subject,body,'pending_review',now()))
        audit(c,'draft_created',did,lid)
    return 201,{'id':did,'status':'pending_review','subject':subject,'body':body}
def update_stage(path,lid,stage):
    if stage not in STAGES: raise ValueError('invalid stage')
    with db(path) as c:
        c.execute('BEGIN IMMEDIATE')
        r=c.execute('SELECT stage,crop FROM leads WHERE id=?',(lid,)).fetchone()
        if not r: return 404,{'error':'unknown lead'}
        if stage=='pilot_review' and r['crop']=='Maize': return 409,{'error':'maize validation gate: discovery only'}
        if abs(STAGES.index(stage)-STAGES.index(r['stage']))>1 and stage!='closed': return 409,{'error':'advance one stage at a time'}
        c.execute('UPDATE leads SET stage=? WHERE id=?',(stage,lid)); audit(c,'stage_changed',lid,r['stage']+' -> '+stage)
    return 200,{'id':lid,'stage':stage}
def approve(path,did,decision):
    if decision not in ('approved','rejected'): raise ValueError('invalid review decision')
    with db(path) as c:
        c.execute('BEGIN IMMEDIATE')
        r=c.execute('SELECT status FROM drafts WHERE id=?',(did,)).fetchone()
        if not r:return 404,{'error':'unknown draft'}
        if r['status']!='pending_review':return 409,{'error':'draft already reviewed'}
        c.execute('UPDATE drafts SET status=? WHERE id=?',(decision,did)); audit(c,'draft_reviewed',did,decision)
    return 200,{'id':did,'status':decision,'sent':False}
def server(path,token,port=8765,host='127.0.0.1'):
    init(path)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def send_json(self,status,p):
            b=json.dumps(p,ensure_ascii=False).encode()
            self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
        def auth(self):
            return hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+token)
        def route(self,method):
            if not self.auth():return self.send_json(401,{'error':'authentication required'})
            u=urlparse(self.path);parts=u.path.strip('/').split('/')
            try:
                if method=='GET':
                    if u.path=='/api/leads':
                        q=parse_qs(u.query);rows=records(path)
                        for field in ('crop','stage'):
                            if field in q:rows=[r for r in rows if r[field]==q[field][0]]
                        if 'q' in q:rows=[r for r in rows if q['q'][0].casefold() in r['company'].casefold()]
                        return self.send_json(200,rows)
                    if u.path=='/api/metrics':
                        r=records(path)
                        with db(path) as c: d=c.execute('SELECT status,COUNT(*) n FROM drafts GROUP BY status').fetchall()
                        return self.send_json(200,{'accounts':len(r),'crops':{k:sum(x['crop']==k for x in r) for k in PRODUCT},'stages':{k:sum(x['stage']==k for x in r) for k in STAGES},'drafts':{x['status']:x['n'] for x in d},'emails_sent':0})
                    if u.path in ('/api/drafts','/api/audit'):
                        table=parts[-1]
                        with db(path) as c:rows=[dict(r) for r in c.execute('SELECT * FROM '+table+' ORDER BY created DESC')]
                        return self.send_json(200,rows)
                    return self.send_json(404,{'error':'not found'})
                if self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.send_json(415,{'error':'JSON required'})
                n=int(self.headers.get('Content-Length','0'))
                if n<1 or n>65536:return self.send_json(413,{'error':'invalid body length'})
                body=json.loads(self.rfile.read(n))
                if not isinstance(body,dict):raise ValueError('object required')
                if u.path=='/webhook/leads':status,data=ingest(path,body.get('event_id'),body.get('lead'))
                elif len(parts)==4 and parts[:2]==['api','leads'] and parts[3]=='draft':status,data=create_draft(path,parts[2])
                elif len(parts)==4 and parts[:2]==['api','leads'] and parts[3]=='stage':status,data=update_stage(path,parts[2],body.get('stage'))
                elif len(parts)==4 and parts[:2]==['api','drafts'] and parts[3]=='review':status,data=approve(path,parts[2],body.get('decision'))
                else:status,data=404,{'error':'not found'}
                return self.send_json(status,data)
            except (ValueError,TypeError) as e: return self.send_json(400,{'error':str(e)})
        def do_GET(self):self.route('GET')
        def do_POST(self):self.route('POST')
    return ThreadingHTTPServer((host,port),Handler)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--db',default='grain.db');parser.add_argument('--port',type=int,default=8765);parser.add_argument('--seed',action='store_true');args=parser.parse_args()
    token=os.environ.get('GTM_TOKEN')
    if not token:parser.error('Set GTM_TOKEN (private random password)')
    init(args.db)
    if args.seed:
        for i,p in enumerate(json.loads((BASE/'leads.json').read_text())):ingest(args.db,f'synthetic-seed-{i+1}',p)
    s=server(args.db,token,args.port)
    print(f'Listening on http://127.0.0.1:{args.port}')
    s.serve_forever()
