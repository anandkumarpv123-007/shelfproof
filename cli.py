"""Reproducible generation, validation and scoring."""
import argparse,datetime,hashlib,json
from pathlib import Path
from benchmark import *
def validate(dataset):
 path=Path(dataset);items=json.loads((path/'oracle.json').read_text());errors=[];seen=set();pairs={}
 for t in items:
  if t['id'] in seen:errors.append('Duplicate ID: '+t['id'])
  seen.add(t['id'])
  if not independent_validate(t['scene'],t['answers']):errors.append('Oracle mismatch: '+t['id'])
  if hashlib.sha256((path/t['image']).read_bytes()).hexdigest()!=t['image_sha256']:errors.append('Image hash mismatch: '+t['id'])
  if render(t['scene'])!=(path/t['image']).read_bytes():errors.append('Render mismatch: '+t['id'])
  pairs.setdefault(t['pair_id'],{})[t['variant']]=t
 for pair in pairs.values():
  if set(pair)!={'base','changed'}:errors.append('Incomplete pair');continue
  a,b=pair['base']['answers'],pair['changed']['answers']
  if b['count']!=a['count']-1:errors.append('Count intervention invalid')
  if b['inventory_value']!=a['inventory_value']-a['price_binding']:errors.append('Value intervention invalid')
  if b['misplacement']!=a['misplacement']+1:errors.append('Misplacement intervention invalid')
 return {'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':not errors,'scenes_checked':len(items),'questions_checked':len(items)*6,'complete_pairs_checked':len(pairs),'checks':['independent answer recomputation','image SHA-256 integrity','byte-for-byte re-render reproducibility','paired count/value/misplacement intervention'],'errors':errors}
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
 g=sub.add_parser('generate');g.add_argument('--out',default='data');g.add_argument('--seed-start',type=int,default=100);g.add_argument('--seeds',type=int,default=10)
 v=sub.add_parser('validate');v.add_argument('--data',default='data');v.add_argument('--out',default='docs/validation.json')
 s=sub.add_parser('score');s.add_argument('predictions');s.add_argument('--data',default='data');s.add_argument('--out',default='runs/imported_cli.json')
 a=p.parse_args()
 if a.command=='generate':print(json.dumps(make_dataset(a.out,range(a.seed_start,a.seed_start+a.seeds)),indent=2))
 elif a.command=='validate':
  result=validate(a.data);Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
 else:
  obj=json.loads(Path(a.predictions).read_text());preds=obj['predictions'];items=[t for t in json.loads((Path(a.data)/'oracle.json').read_text()) if t['id'] in preds]
  if not items:raise SystemExit('No matching scene IDs')
  if set(preds)-{t['id'] for t in items}:raise SystemExit('Unknown scene IDs')
  result=score(items,preds,obj.get('model','Imported external predictions'),'imported_unverified');result['id']='imported_cli';result['timestamp']=datetime.datetime.now(datetime.timezone.utc).isoformat()
  Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(json.dumps(result,indent=2));print(f"Accuracy: {result['correct']}/{result['total']}. Provenance unverified.")
if __name__=='__main__':main()
