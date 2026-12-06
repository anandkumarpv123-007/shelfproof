import copy,unittest
from recover_failed import rebuild
from benchmark import generate,answers
class RecoveryTests(unittest.TestCase):
 def fixture(self):
  a,b=generate(1);items=[{'id':'a','pair_id':'p','variant':'base','difficulty':'standard','answers':answers(a)},{'id':'b','pair_id':'p','variant':'changed','difficulty':'standard','answers':answers(b)}]
  wrong=copy.deepcopy(items[0]['answers']);wrong['count']=99
  parent={'id':'parent','model':'test / normal','provider':'gemini','ablation':'normal','config':{'model':'test','ablation':'normal'},'dataset_sha256':'test','responses':[{'id':'a','answers':wrong},{'id':'b','error':'HTTP 429'}]}
  return parent,items
 def test_preserves_wrong_answers_and_parent(self):
  parent,items=self.fixture();before=copy.deepcopy(parent)
  r=rebuild(parent,items,{'b':{'id':'b','answers':items[1]['answers'],'http_attempts':1}},'recovered')
  self.assertEqual(parent,before);self.assertEqual(r['responses'][0]['answers']['count'],99);self.assertEqual(r['correct'],11)
  self.assertEqual(r['parent_run_id'],'parent');self.assertEqual(r['new_scene_requests'],1);self.assertEqual(r['reused_scene_responses'],1)
 def test_rejects_selective_rerun_of_valid_answer(self):
  parent,items=self.fixture()
  with self.assertRaises(ValueError):rebuild(parent,items,{'a':{'id':'a','answers':items[0]['answers']}},'invalid')
 def test_repeated_transport_failure_still_incorrect(self):
  parent,items=self.fixture();r=rebuild(parent,items,{'b':{'id':'b','error':'HTTP 429'}},'failed_again')
  self.assertEqual(r['successful_requests'],1);self.assertEqual(r['correct'],5);self.assertEqual(r['missing_answers'],6)
if __name__=='__main__':unittest.main()
