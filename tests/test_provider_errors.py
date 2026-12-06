import io,json,unittest,urllib.error
from unittest.mock import patch
from providers import normalize_gemini_model,request_spec,call_model,safe_provider_error
class ProviderErrorTests(unittest.TestCase):
 def test_model_normalization(self):
  for model in ('gemini-2.5-flash','models/gemini-2.5-flash',' "models/gemini-2.5-flash" ','`gemini-2.5-flash`'):
   self.assertEqual(normalize_gemini_model(model),'gemini-2.5-flash')
   url,_,_=request_spec('gemini',model,'DUMMY',{'questions':[]},None)
   self.assertTrue(url.endswith('/models/gemini-2.5-flash:generateContent'));self.assertNotIn('%2F',url)
 def test_invalid_model(self):
  for model in ('','https://example/models/gemini','../gemini','gemini flash'):
   with self.assertRaises(ValueError):normalize_gemini_model(model)
 def test_actionable_error_without_key(self):
  key='DUMMY_SECRET';body={'error':{'status':'NOT_FOUND','message':'Requested model not found. key='+key}}
  exc=urllib.error.HTTPError('https://example.invalid',404,'Not found',{},io.BytesIO(json.dumps(body).encode()))
  with patch('urllib.request.urlopen',side_effect=exc):
   with self.assertRaises(RuntimeError) as ctx:call_model('gemini','models/gemini-2.5-flash',key,{'questions':[]},None)
  msg=str(ctx.exception);self.assertIn('NOT_FOUND',msg);self.assertIn('Requested model not found',msg);self.assertNotIn(key,msg)
 def test_html_omitted(self):
  exc=urllib.error.HTTPError('https://example.invalid',404,'Not found',{},io.BytesIO(b'<html>private proxy</html>'))
  self.assertNotIn('private proxy',safe_provider_error(exc,'dummy'))
 def test_bounded_error(self):
  exc=urllib.error.HTTPError('https://example.invalid',404,'Not found',{},io.BytesIO(json.dumps({'error':{'message':'x'*10000}}).encode()))
  self.assertLessEqual(len(safe_provider_error(exc,'dummy')),1400)
if __name__=='__main__':unittest.main()
