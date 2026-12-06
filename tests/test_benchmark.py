import copy,hashlib,io,json,tempfile,unittest
from pathlib import Path
from PIL import Image,ImageChops
from benchmark import *
from providers import request_spec,prompt_for
class BenchmarkTests(unittest.TestCase):
 def test_reproducible(self):
  a,b=generate(2026);c,d=generate(2026)
  self.assertEqual(a,c);self.assertEqual(b,d);self.assertEqual(render(a),render(c))
 def test_seeds_change_evidence(self):self.assertNotEqual(render(generate(1)[0]),render(generate(2)[0]))
 def test_known_fixture(self):
  s={'target':'A11','slots':[{'slot':1,'sku':'A11','price':20,'minimum':4,'units':['A11','B22']},{'slot':2,'sku':'B22','price':30,'minimum':2,'units':['A11','B22','B22']}]}
  expected=dict(count=2,restock=2,price_binding=20,misplacement=2,inventory_value=40,spatial='B22')
  self.assertEqual(answers(s),expected);self.assertTrue(independent_validate(s,expected))
 def test_validator_rejects_corrupt_answer(self):
  s=generate(44)[0];a=answers(s);a['count']+=1;self.assertFalse(independent_validate(s,a))
 def test_pair_interventions_450_pairs(self):
  for seed in range(150):
   for difficulty in ('standard','dense','shifted'):
    a,b=generate(seed,difficulty);changes=[]
    for sa,sb in zip(a['slots'],b['slots']):
     self.assertEqual({k:v for k,v in sa.items() if k!='units'},{k:v for k,v in sb.items() if k!='units'})
     changes.extend((u,v) for u,v in zip(sa['units'],sb['units']) if u!=v)
    self.assertEqual(len(changes),1);aa,ab=answers(a),answers(b)
    self.assertEqual(ab['count'],aa['count']-1);self.assertEqual(ab['misplacement'],aa['misplacement']+1)
    self.assertEqual(ab['inventory_value'],aa['inventory_value']-aa['price_binding'])
    for key in ('spatial','price_binding'):self.assertEqual(aa[key],ab[key])
    for scene in (a,b):self.assertTrue(independent_validate(scene,answers(scene)))
 def test_visible_localized_change(self):
  a,b=generate(100);delta=ImageChops.difference(Image.open(io.BytesIO(render(a))),Image.open(io.BytesIO(render(b))))
  box=delta.getbbox();self.assertIsNotNone(box);self.assertLess(box[2]-box[0],75);self.assertLess(box[3]-box[1],90)
 def test_png_has_no_oracle_metadata(self):
  for d in ('standard','dense','shifted'):
   im=Image.open(io.BytesIO(render(generate(1,d)[0])));self.assertGreaterEqual(im.width,1440);self.assertEqual(im.info,{})
 def test_target_locations_vary(self):self.assertEqual({generate(s)[0]['target_slot'] for s in range(100)},{1,2,3,5,6,7})
 def test_restock_not_negative(self):
  for seed in range(100):self.assertGreaterEqual(answers(generate(seed)[0])['restock'],0)
 def test_numeric_scoring_strict(self):
  for p in (True,None,'2 units','NaN','Infinity',2.1,{},[]):self.assertFalse(correct(p,2))
  for p in (2,2.0,'2','2.0'):self.assertTrue(correct(p,2))
 def test_string_scoring(self):self.assertTrue(correct(' k10 ','K10'));self.assertFalse(correct(10,'K10'))
 def test_parser(self):
  self.assertEqual(parse_response('```json\n{"answers":{"count":2}}\n```'),{'count':2})
  for raw in ('[2]','{"answers":2}'):
   with self.assertRaises(ValueError):parse_response(raw)
 def test_export_hashes_and_answer_separation(self):
  with tempfile.TemporaryDirectory() as td:
   m=make_dataset(td,[1],('standard',));tasks=json.loads((Path(td)/'tasks.json').read_text());self.assertEqual(m['questions'],12)
   for t in tasks:
    self.assertNotIn('answers',t);self.assertNotIn('scene',t)
    self.assertEqual(hashlib.sha256((Path(td)/t['image']).read_bytes()).hexdigest(),t['image_sha256'])
 def fixture_items(self):
  a,b=generate(2)
  return [{'id':'a','pair_id':'p','variant':'base','difficulty':'standard','answers':answers(a)},{'id':'b','pair_id':'p','variant':'changed','difficulty':'standard','answers':answers(b)}]
 def test_wrong_and_missing_predictions(self):
  items=self.fixture_items();preds={t['id']:copy.deepcopy(t['answers']) for t in items};self.assertEqual(score(items,preds)['accuracy'],1)
  preds['a']['count']+=1;self.assertLess(score(items,preds)['accuracy'],1);self.assertEqual(score(items,preds)['paired_count_accuracy'],0)
  self.assertEqual(score(items,{})['missing_answers'],12)
 def test_delta_not_pair_accuracy(self):
  s=score(self.fixture_items(),{'a':{'count':99},'b':{'count':98}})
  self.assertEqual(s['count_delta_accuracy'],1);self.assertEqual(s['paired_count_accuracy'],0)
 def test_no_image_request_and_no_key_in_url(self):
  item={'questions':questions(generate(42)[0])}
  for provider in ('gemini','openai','anthropic'):
   url,headers,body=request_spec(provider,'test-model','SECRET_TEST',item,None);s=json.dumps(body)
   for token in ('SECRET_TEST','data:image','inline_data'):self.assertNotIn(token,s)
   self.assertNotIn('SECRET_TEST',url)
 def test_request_has_image_without_oracle(self):
  scene=generate(42)[0];item={'questions':questions(scene),'answers':answers(scene),'scene':scene}
  _,_,body=request_spec('openai','m','secret',item,render(scene));c=body['messages'][0]['content']
  self.assertTrue(c[1]['image_url']['url'].startswith('data:image/png;base64,'))
  self.assertEqual(c[0]['text'],prompt_for(item))
  for token in ('"answers"','"slots"'):self.assertNotIn(token,c[0]['text'])
 def test_endpoint_requires_https(self):
  with self.assertRaises(ValueError):request_spec('openai','m','k',{'questions':[]},None,'http://untrusted.example')
if __name__=='__main__':unittest.main()
