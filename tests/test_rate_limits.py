import io,json,unittest,urllib.error
from unittest.mock import patch
from providers import retry_delay,call_model
class RateLimitTests(unittest.TestCase):
 def error(self,code=429,headers=None,message='Please retry in 19.8s.'):
  return urllib.error.HTTPError('https://example.invalid',code,'Error',headers or {},io.BytesIO(json.dumps({'error':{'message':message}}).encode()))
 def test_honors_provider_hint(self):
  with patch('providers.random.uniform',return_value=.5):self.assertAlmostEqual(retry_delay(self.error(),'Please retry in 19.8s.',0),20.3)
 def test_honors_retry_after_header(self):
  with patch('providers.random.uniform',return_value=.5):self.assertEqual(retry_delay(self.error(headers={'Retry-After':'30'}),'',0),30.5)
 def test_long_advice_not_shortened_into_retry(self):self.assertIsNone(retry_delay(self.error(headers={'Retry-After':'3600'}),'',0))
 def test_retry_429_then_success(self):
  success=io.BytesIO(json.dumps({'candidates':[{'content':{'parts':[{'text':'{"count":1}'}]}}],'modelVersion':'version-returned'}).encode())
  with patch('providers.pace_gemini'),patch('providers.time.sleep') as sleep,patch('providers.random.uniform',return_value=.5),patch('urllib.request.urlopen') as urlopen:
   context=unittest.mock.MagicMock();context.__enter__.return_value=success;urlopen.side_effect=[self.error(),context]
   r=call_model('gemini','test-model','DUMMY',{'questions':[]},None)
   sleep.assert_called_once_with(20.3);self.assertEqual(r['answers']['count'],1);self.assertEqual(r['http_attempts'],2);self.assertEqual(r['provider_model_version'],'version-returned')
 def test_does_not_retry_404(self):
  with patch('providers.pace_gemini'),patch('providers.time.sleep') as sleep,patch('urllib.request.urlopen',side_effect=self.error(code=404)) as urlopen:
   with self.assertRaises(RuntimeError):call_model('gemini','test-model','DUMMY',{'questions':[]},None)
   self.assertEqual(urlopen.call_count,1);sleep.assert_not_called()
 def test_retry_exhaustion_bounded(self):
  with patch('providers.pace_gemini'),patch('providers.time.sleep'),patch('urllib.request.urlopen',side_effect=[self.error() for _ in range(4)]) as urlopen:
   with self.assertRaises(RuntimeError):call_model('gemini','test-model','DUMMY',{'questions':[]},None)
   self.assertEqual(urlopen.call_count,4)
if __name__=='__main__':unittest.main()
