"""Verify retained model evidence without network calls or API credentials."""
import hashlib,json
from pathlib import Path
from benchmark import ROOT,score,parse_response
def main():
    public=json.loads((ROOT/'data/tasks.json').read_text(encoding='utf-8'))
    tasks={t['id']:t for t in public}
    oracle=json.loads((ROOT/'data/oracle.json').read_text(encoding='utf-8'))
    dataset_hash=hashlib.sha256((ROOT/'data/tasks.json').read_bytes()).hexdigest()
    checked=0
    for path in sorted((ROOT/'runs').glob('*.json')):
        run=json.loads(path.read_text(encoding='utf-8'))
        if run.get('kind')!='real_model':continue
        assert run['dataset_sha256']==dataset_hash,'Dataset changed: '+path.name
        predictions={}
        for record in run['responses']:
            source=record.get('image_source_id')
            if source is None:assert record['image_sha256'] is None
            else:
                task=tasks[source]
                assert record['image_sha256']==task['image_sha256']
                assert hashlib.sha256((ROOT/'data'/task['image']).read_bytes()).hexdigest()==task['image_sha256']
            if not record.get('error') and not record.get('parse_error'):assert parse_response(record['raw'])==record['answers']
            predictions[record['id']]=record.get('answers',{})
        recomputed=score([t for t in oracle if t['id'] in predictions],predictions)
        assert recomputed['correct']==run['correct'] and recomputed['total']==run['total']
        if run.get('parent_run_id'):
            parent_path=ROOT/'runs'/f"{run['parent_run_id']}.json"
            assert hashlib.sha256(parent_path.read_bytes()).hexdigest()==run['parent_run_sha256'],'Parent bytes changed'
            parent=json.loads(parent_path.read_text(encoding='utf-8'))
            old={r['id']:r for r in parent['responses']}
            changed=set(run['recovered_scene_ids'])
            assert all(record==old[record['id']] for record in run['responses'] if record['id'] not in changed),'A completed original response changed'
        checked+=1
    print(f'Verified {checked} retained API runs, image hashes, scores and recovery lineage. No API calls made.')
if __name__=='__main__':main()
