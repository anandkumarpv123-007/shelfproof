"""Local benchmark workbench. Run: python app.py"""
from __future__ import annotations
import argparse,datetime,hashlib,io,json,os,random,secrets,threading,time,traceback,zipfile
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from benchmark import *
from providers import call_model
DATA=ROOT/'data';RUNS=ROOT/'runs';WEB=ROOT/'web';JOBS={};LOCK=threading.Lock();TOKEN=secrets.token_urlsafe(24)

def ensure_data():
    if not (DATA/'oracle.json').exists():make_dataset(DATA,range(100,110))

def load_items():return json.loads((DATA/'oracle.json').read_text())

def baseline(kind):
    items=load_items();preds={}
    for t in items:
        if kind=='oracle':preds[t['id']]=t['answers']
        elif kind=='slot_only':
            s=next(s for s in t['scene']['slots'] if s['sku']==t['scene']['target']);n=len(s['units'])
            preds[t['id']]={'count':n,'restock':max(0,s['minimum']-n),'price_binding':s['price'],'misplacement':0,'inventory_value':n*s['price'],'spatial':t['scene']['slots'][s['slot']]['sku']}
        else:preds[t['id']]={k:0 for k in FAMILIES}
    names={'oracle':'Oracle replay · scorer sanity check','slot_only':'Slot-only policy · metadata access','zero':'Always-zero control'}
    result=score(items,preds,names[kind],'control')
    result.update({'id':kind,'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'note':'CONTROL ONLY. Not a vision model result. The slot-only policy reads scene metadata and ignores misplaced SKU identity. Oracle replay verifies scoring plumbing, not benchmark validity.'})
    (RUNS/f'{kind}.json').write_text(json.dumps(result,indent=2));return result

def summaries():
    results=[]
    for p in RUNS.glob('*.json'):
        try:
            x=json.loads(p.read_text())
            if 'accuracy' in x:results.append({k:v for k,v in x.items() if k not in ('rows','responses')})
        except (json.JSONDecodeError,OSError):continue
    return sorted(results,key=lambda x:x.get('timestamp',''),reverse=True)

def run_job(jid,config):
    key=config.pop('key','') or os.environ.get({'gemini':'GEMINI_API_KEY','openai':'OPENAI_API_KEY','anthropic':'ANTHROPIC_API_KEY'}[config['provider']],'')
    try:
        if not key:raise ValueError('Enter a provider API key or configure its environment variable.')
        all_items=load_items();pairs=[]
        for t in all_items:
            if t['pair_id'] not in pairs:pairs.append(t['pair_id'])
        # Round-robin across difficulties rather than using only the first difficulty.
        pair_groups={d:[p for p in pairs if p.startswith(d+'-')] for d in ('standard','dense','shifted')}
        chosen=[]
        for n in range(max(len(v) for v in pair_groups.values())):
            for d in pair_groups:
                if n<len(pair_groups[d]):chosen.append(pair_groups[d][n])
        chosen=chosen[:int(config.get('pairs',3))];items=[t for t in all_items if t['pair_id'] in chosen]
        random.Random(2026).shuffle(items)
        JOBS[jid].update(total=len(items),state='running')
        preds={};responses=[];ablation=config.get('ablation','normal')
        if ablation not in ('normal','text_only','shuffled_image'):raise ValueError('Unknown ablation')
        # Shift by one base/changed pair AND across seeds. Both variants of a pair use another pair's same variant.
        mapping={pid:chosen[(i+1)%len(chosen)] for i,pid in enumerate(chosen)}
        if ablation=='shuffled_image' and len(chosen)<2:raise ValueError('Shuffled-image control requires at least 2 pairs.')
        for i,item in enumerate(items):
            source=item
            if ablation=='shuffled_image':source=next(t for t in all_items if t['pair_id']==mapping[item['pair_id']] and t['variant']==item['variant'])
            image=None if ablation=='text_only' else (DATA/source['image']).read_bytes()
            record={'id':item['id'],'image_source_id':source['id'] if image else None,'image_sha256':hashlib.sha256(image).hexdigest() if image else None,'prompt_questions':item['questions']}
            try:
                answer=call_model(config['provider'],config['model'],key,item,image,config.get('base_url',''))
                record.update(answer);preds[item['id']]=answer['answers']
            except Exception as exc:
                # Sanitized adapter errors only; omit network response content and credentials.
                error=str(exc).replace(key,'[REDACTED]')
                record['error']=error;preds[item['id']]={}
                if i==0:raise RuntimeError(error)
            responses.append(record)
            JOBS[jid].update(done=i+1)
            # Preserve partial evidence after each request, with no credentials.
            (RUNS/f'{jid}.partial').write_text(json.dumps({'config':config,'responses':responses},indent=2))
        result=score(items,preds,config['model']+' / '+ablation,'real_model')
        result.update({'id':jid,'provider':config['provider'],'ablation':ablation,'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'responses':responses,'request_count':len(items),'successful_requests':sum('error' not in r for r in responses),'dataset_sha256':hashlib.sha256((DATA/'tasks.json').read_bytes()).hexdigest(),'config':config})
        (RUNS/f'{jid}.json').write_text(json.dumps(result,indent=2))
        (RUNS/f'{jid}.partial').unlink(missing_ok=True)
        JOBS[jid].update(state='complete',result_id=jid)
    except Exception as exc:JOBS[jid].update(state='error',error=str(exc).replace(key,'[REDACTED]') if key else str(exc))
    finally:key=None

def package(public=False):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        for p in ROOT.rglob('*'):
            if not p.is_file():continue
            rel=p.relative_to(ROOT)
            if any(x in ('.git','__pycache__','.venv') for x in rel.parts) or p.suffix in ('.zip','.partial') or p.name.startswith('.env'):continue
            if public and (rel.parts[0] not in ('data',) or p.name=='oracle.json'):continue
            z.write(p,str(rel))
    return b.getvalue()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,obj,status=200,mime='application/json'):
        raw=json.dumps(obj).encode() if mime=='application/json' else obj
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        path=urlparse(self.path);q=parse_qs(path.query)
        try:
            if path.path=='/api/state':return self.send({'version':VERSION,'token':TOKEN,'manifest':json.loads((DATA/'manifest.json').read_text()),'runs':summaries(),'tasks':json.loads((DATA/'tasks.json').read_text()),'jobs':JOBS})
            if path.path=='/api/scene':
                seed=int(q.get('seed',['100'])[0]);difficulty=q.get('difficulty',['standard'])[0];changed=q.get('variant',['base'])[0]=='changed'
                scene=generate(seed,difficulty)[int(changed)];return self.send({'scene':scene,'answers':answers(scene),'questions':questions(scene),'validated':independent_validate(scene,answers(scene))})
            if path.path=='/api/image':
                scene=generate(int(q.get('seed',['100'])[0]),q.get('difficulty',['standard'])[0])[int(q.get('variant',['base'])[0]=='changed')]
                return self.send(render(scene),mime='image/png')
            if path.path=='/api/run':
                rid=q.get('id',[''])[0]
                if not rid or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in rid):raise ValueError('Invalid run ID')
                return self.send(json.loads((RUNS/f'{rid}.json').read_text()))
            if path.path=='/api/export':
                return self.send(package(q.get('public',['0'])[0]=='1'),mime='application/zip')
            file=WEB/('index.html' if path.path=='/' else path.path.lstrip('/'))
            if WEB.resolve() not in file.resolve().parents:return self.send({'error':'Not found'},404)
            if not file.is_file():return self.send({'error':'Not found'},404)
            mime={'.html':'text/html; charset=utf-8','.js':'application/javascript','.css':'text/css'}.get(file.suffix,'application/octet-stream')
            self.send(file.read_bytes(),mime=mime)
        except (ValueError,KeyError,FileNotFoundError) as exc:self.send({'error':str(exc)},400)
    def do_POST(self):
        try:
            if self.headers.get('X-ShelfProof-Token')!=TOKEN:return self.send({'error':'Refresh this local app before submitting.'},403)
            n=int(self.headers.get('Content-Length','0'))
            if n>2_000_000:raise ValueError('Request too large')
            config=json.loads(self.rfile.read(n));path=urlparse(self.path).path
            if path=='/api/evaluate':
                provider=config.get('provider');model=str(config.get('model','')).strip()
                if provider not in ('gemini','openai','anthropic') or not model:raise ValueError('Select provider and enter a model ID.')
                config['model']=model
                config['pairs']=max(1,min(30,int(config.get('pairs',3))))
                if any(j['state'] in ('queued','running') for j in JOBS.values()):raise ValueError('An evaluation is already running. Wait for it to finish.')
                jid='run_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+secrets.token_hex(3)
                JOBS[jid]={'state':'queued','done':0,'total':config['pairs']*2}
                threading.Thread(target=run_job,args=(jid,config),daemon=True).start();return self.send({'job_id':jid})
            if path=='/api/import':
                predictions=config.get('predictions');name=str(config.get('model','Imported model')).strip()
                if not isinstance(predictions,dict):raise ValueError('predictions must map scene IDs to answer objects')
                ids=set(predictions);items=[t for t in load_items() if t['id'] in ids]
                if not items:raise ValueError('No matching scene IDs. Use the exported tasks.json IDs.')
                if ids-set(t['id'] for t in items):raise ValueError('Unknown scene IDs in import')
                result=score(items,predictions,name,'imported_unverified');rid='import_'+secrets.token_hex(6)
                result.update(id=rid,timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),note='User-supplied predictions. Provider provenance is unverified; do not describe as an independently executed API run.')
                (RUNS/f'{rid}.json').write_text(json.dumps(result,indent=2));return self.send({'id':rid})
            self.send({'error':'Unknown endpoint'},404)
        except (ValueError,TypeError,KeyError,json.JSONDecodeError) as exc:self.send({'error':str(exc)},400)

def main():
    p=argparse.ArgumentParser();p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=8080);p.add_argument('--open',action='store_true');a=p.parse_args()
    ensure_data();RUNS.mkdir(exist_ok=True)
    for k in ('oracle','slot_only','zero'):
        if not (RUNS/f'{k}.json').exists():baseline(k)
    server=ThreadingHTTPServer((a.host,a.port),Handler)
    print(f'ShelfProof ready: http://localhost:{a.port}',flush=True)
    if a.open:
        import webbrowser
        threading.Timer(.5,lambda:webbrowser.open(f'http://localhost:{a.port}')).start()
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
if __name__=='__main__':main()
