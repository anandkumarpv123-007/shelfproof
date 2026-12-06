"""Retry transport-failed scenes only; preserve the original run and valid wrong answers."""
import copy,datetime,hashlib,json
from pathlib import Path
from benchmark import ROOT,score
from providers import call_model
PARENT_ID='run_20261206_192157_93c93c'
def rebuild(parent,items,replacements,new_id):
    failed={r['id'] for r in parent['responses'] if r.get('error')}
    if set(replacements)!=failed:raise ValueError('Recovery must target exactly the transport-failed scene IDs.')
    records=[copy.deepcopy(replacements.get(r['id'],r)) for r in parent['responses']]
    result=score(items,{r['id']:r.get('answers',{}) for r in records},parent['model']+' / transport recovery','real_model')
    result.update(id=new_id,timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),provider=parent['provider'],ablation=parent['ablation'],config=copy.deepcopy(parent['config']),dataset_sha256=parent['dataset_sha256'],responses=records,request_count=len(records),successful_requests=sum(not r.get('error') for r in records),parent_run_id=parent['id'],reused_scene_responses=len(records)-len(replacements),new_scene_requests=len(replacements),new_http_attempts=sum(r.get('http_attempts',1) for r in replacements.values()),recovered_scene_ids=sorted(failed),note='Original run preserved. Reuses all completed original responses, including wrong answers and abstentions; retries only transport failures. This is recovery evidence, not an independent full rerun.')
    return result
def main():
    import tkinter as tk
    from tkinter import simpledialog,messagebox
    status_path=ROOT/'docs/recovery_status.json'
    def status(state,**fields):status_path.write_text(json.dumps({'state':state,**fields},indent=2),encoding='utf-8')
    parent_path=ROOT/'runs'/f'{PARENT_ID}.json'
    parent=json.loads(parent_path.read_text())
    failed=[r for r in parent['responses'] if r.get('error')]
    if len(failed)!=2:raise ValueError('Expected exactly two transport errors; no API calls started.')
    assert hashlib.sha256((ROOT/'data/tasks.json').read_bytes()).hexdigest()==parent['dataset_sha256']
    all_items=json.loads((ROOT/'data/oracle.json').read_text())
    ids={r['id'] for r in parent['responses']};items=[t for t in all_items if t['id'] in ids]
    ui=tk.Tk();ui.withdraw();ui.attributes('-topmost',True)
    status('waiting_for_local_key',model=parent['config']['model'],scene_ids=[r['id'] for r in failed])
    key=simpledialog.askstring('ShelfProof - recover TWO rate-limited images','Paste your Gemini API key locally.\nOnly the TWO failed image requests will be retried.\nAll valid answers, including mistakes, are preserved.\nThe key is never printed or saved.',show='*',parent=ui)
    if not key:status('cancelled');ui.destroy();return
    key=key.strip();replacements={}
    try:
        for i,old in enumerate(failed):
            status('running',done=i,total=2,scene_id=old['id'])
            item=next(t for t in items if t['id']==old['id'])
            image=(ROOT/'data'/item['image']).read_bytes()
            assert hashlib.sha256(image).hexdigest()==old['image_sha256']
            record={k:copy.deepcopy(old[k]) for k in ('id','image_source_id','image_sha256','prompt_questions')}
            try:record.update(call_model(parent['provider'],parent['config']['model'],key,item,image,parent['config'].get('base_url','')))
            except Exception as exc:record['error']=str(exc).replace(key,'[REDACTED]')
            replacements[record['id']]=record
        new_id='run_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_recovery'
        result=rebuild(parent,items,replacements,new_id)
        result['parent_run_sha256']=hashlib.sha256(parent_path.read_bytes()).hexdigest()
        (ROOT/'runs'/f'{new_id}.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        errors=sum(bool(r.get('error')) for r in result['responses'])
        status('complete',run_id=new_id,correct=result['correct'],total=result['total'],remaining_api_errors=errors)
        messagebox.showinfo('ShelfProof recovery',f"Saved new run: {result['correct']}/{result['total']} correct.\nRemaining API errors: {errors}\nRefresh the dashboard results. Original run preserved.",parent=ui)
    except Exception as exc:
        error=str(exc).replace(key,'[REDACTED]');status('error',error=error);messagebox.showerror('ShelfProof recovery',error,parent=ui)
    finally:key=None;ui.destroy()
if __name__=='__main__':main()

