import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark import make_dataset,render
from cli import validate
class ValidationTests(unittest.TestCase):
 def test_detects_tampered_canonical_bytes(self):
  with tempfile.TemporaryDirectory() as td:
   make_dataset(td,[1],('standard',));p=next((Path(td)/'images').glob('*.png'));p.write_bytes(p.read_bytes()+b'tampered')
   r=validate(td);self.assertFalse(r['passed']);self.assertTrue(any('Image hash mismatch' in e for e in r['errors']))
 def test_detects_tampered_oracle(self):
  with tempfile.TemporaryDirectory() as td:
   make_dataset(td,[1],('standard',));p=Path(td)/'oracle.json';items=json.loads(p.read_text());items[0]['answers']['count']+=1;p.write_text(json.dumps(items))
   r=validate(td);self.assertFalse(r['passed']);self.assertTrue(any('Oracle mismatch' in e for e in r['errors']))
 def test_cross_runtime_difference_remains_visible_and_strict_failure(self):
  with tempfile.TemporaryDirectory() as td:
   make_dataset(td,[1],('standard',))
   with patch('cli.render',side_effect=lambda scene:render(scene)+b'other-runtime'):
    r=validate(td);strict=validate(td,strict_render=True)
   self.assertTrue(r['passed']);self.assertTrue(r['local_render_repeatable']);self.assertFalse(r['canonical_byte_reproduction_passed']);self.assertEqual(len(r['canonical_rerender_mismatch_ids']),2);self.assertTrue(r['warnings']);self.assertFalse(strict['passed'])
if __name__=='__main__':unittest.main()
