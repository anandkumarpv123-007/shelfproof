"""Generation, integrity checks, runtime repeatability and external scoring."""
import argparse,datetime,hashlib,json
from pathlib import Path
from benchmark import *

def validate(dataset,strict_render=False):
 path=Path(dataset);items=json.loads((path/'oracle.json').read_text());errors=[];seen=set();pairs={};render_mismatches=[];repeatable=True
 for t in items:
  if t['id'] in seen:errors.append('Duplicate ID: '+t['id'])
  seen.add(t['id'])
  if not independent_validate(t['scene'],t['answers']):errors.append('Oracle mismatch: '+t['id'])
  canonical=(path/t['image']).read_bytes()
  if hashlib.sha256(canonical).hexdigest()!=t['image_sha256']:errors.append('Image hash mismatch: '+t['id'])
  local=render(t['scene'])
  if local!=render(t['scene']):repeatable=False;errors.append('Local rendering not repeatable: '+t['id'])
  if local!=canonical:render_mismatches.append(t['id'])
  pairs.setdefault(t['pair_id'],{})[t['variant']]=t
 for pair in pairs.values():
  if set(pair)!={'base','changed'}:errors.append('Incomplete pair');continue
  a,b=pair['base']['answers'],pair['changed']['answers']
  if b['count']!=a['count']-1:errors.append('Count intervention invalid')
  if b['inventory_value']!=a['inventory_value']-a['price_binding']:errors.append('Value intervention invalid')
  if b['misplacement']!=a['misplacement']+1:errors.append('Misplacement intervention invalid')
 warnings=[]
 if render_mismatches:
  warnings.append(f'{len(render_mismatches)} canonical PNGs differ from this runtime re-render. The supplied canonical files remain the evaluation inputs. Cross-runtime byte reproduction has not passed; see docs/runtime.json.')
  if strict_render:errors.append('Strict canonical byte reproduction failed for '+str(len(render_mismatches))+' scenes.')
 return {'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':not errors,'validation_scope':'oracle, canonical file integrity, paired interventions and within-runtime deterministic rendering','strict_render':strict_render,'scenes_checked':len(items),'questions_checked':len(items)*6,'complete_pairs_checked':len(pairs),'checks':['independent answer recomputation','canonical image SHA-256 integrity','two identical local renders per scene','paired count/value/misplacement intervention'],'local_render_repeatable':repeatable,'canonical_byte_reproduction_passed':not render_mismatches,'canonical_rerender_mismatch_ids':render_mismatches,'warnings':warnings,'errors':errors}

def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
 g=sub.add_parser('generate');g.add_argument('--out',default='data');g.add_argument('--seed-start',type=int,default=100);g.add_argument('--seeds',type=int,default=10)
 v=sub.add_parser('validate');v.add_argument('--data',default='data');v.add_argument('--out',default='docs/validation.json');v.add_argument('--strict-render',action='store_true',help='Also require byte-identical reproduction of canonical PNGs across renderer environments.')
 s=sub.add_parser('score');s.add_argument('predictions');s.add_argument('--data',default='data');s.add_argument('--out',default='runs/imported_cli.json')
 a=p.parse_args()
 if a.command=='generate':print(json.dumps(make_dataset(a.out,range(a.seed_start,a.seed_start+a.seeds)),indent=2))
 elif a.command=='validate':
  result=validate(a.data,a.strict_render);Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
 else:
  obj=json.loads(Path(a.predictions).read_text());preds=obj['predictions'];items=[t for t in json.loads((Path(a.data)/'oracle.json').read_text()) if t['id'] in preds]
  if not items:raise SystemExit('No matching scene IDs')
  if set(preds)-{t['id'] for t in items}:raise SystemExit('Unknown scene IDs')
  result=score(items,preds,obj.get('model','Imported external predictions'),'imported_unverified');result['id']='imported_cli';result['timestamp']=datetime.datetime.now(datetime.timezone.utc).isoformat()
  Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(json.dumps(result,indent=2));print(f"Accuracy: {result['correct']}/{result['total']}. Provenance unverified.")
if __name__=='__main__':main()
