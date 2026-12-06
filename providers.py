"""Model adapters. Credentials are never saved to results or placed in URLs."""
import base64,json,os,re,time,threading,random,urllib.request,urllib.error
from email.utils import parsedate_to_datetime
from datetime import datetime,timezone
from urllib.parse import urlparse,quote
from benchmark import parse_response

_GEMINI_LOCK=threading.Lock()
_GEMINI_NEXT_REQUEST=0.0
GEMINI_INTERVAL_SECONDS=6.0

def pace_gemini():
    global _GEMINI_NEXT_REQUEST
    with _GEMINI_LOCK:
        delay=max(0.0,_GEMINI_NEXT_REQUEST-time.monotonic())
        if delay:time.sleep(delay)
        _GEMINI_NEXT_REQUEST=time.monotonic()+GEMINI_INTERVAL_SECONDS

def retry_delay(exc,detail,attempt):
    hints=[float(2**attempt)]
    header=exc.headers.get('Retry-After') if exc.headers else None
    if header:
        try:hints.append(float(header))
        except ValueError:
            try:hints.append((parsedate_to_datetime(header)-datetime.now(timezone.utc)).total_seconds())
            except (ValueError,TypeError,OverflowError):pass
    match=re.search(r'retry (?:in|after)\s+(\d+(?:\.\d+)?)\s*s',detail,re.I)
    if match:hints.append(float(match.group(1)))
    delay=max(hints)
    if delay>60:return None
    return min(60,delay+random.uniform(.2,.8))

def normalize_gemini_model(model):
    model=str(model).strip().strip("`\"'")
    if model.startswith('models/'):model=model[len('models/'):]
    if not re.fullmatch(r'[A-Za-z0-9._-]+',model):
        raise ValueError('Enter a Gemini model ID such as gemini-2.5-flash, not a URL.')
    return model

def safe_provider_error(exc,key):
    """Keep bounded structured details, excluding raw HTML and credentials."""
    try:
        obj=json.loads(exc.read(65536).decode('utf-8','replace'))
        error=obj.get('error',{})
        if not isinstance(error,dict):return 'No structured error details.'
        text=(str(error.get('status',error.get('type','')))+': '+str(error.get('message',''))).strip(': ')
        if key:text=text.replace(key,'[REDACTED]')
        text=re.sub(r'AIza[A-Za-z0-9_-]{20,}','[REDACTED]',text)
        text=re.sub(r'(?i)([?&](?:key|api_key)=)[^&\s]+',r'\1[REDACTED]',text)
        text=re.sub(r'data:[^,\s]+;base64,[A-Za-z0-9+/=]+','[IMAGE OMITTED]',text)
        return ' '.join(text.split())[:1400] or 'No structured error details.'
    except (ValueError,TypeError,AttributeError,OSError):
        return 'Provider returned no structured JSON error details.'

def prompt_for(item):
    qs=json.dumps(item['questions'])
    return ('You are auditing a synthetic retail shelf image. Read actual box codes and shelf tags carefully. '
      'Each rectangular package is one unit. Shelf tags are not units. Boxes can be misplaced. '
      'Count the requested SKU across ALL slots. A tag belongs to the slot immediately above it. '
      'Answer ONLY a JSON object mapping these six question IDs to integer answers or a SKU string. '
      'Do not include explanations. If visual evidence is unavailable, use null rather than inventing answers. '
      'Questions: '+qs)

def request_spec(provider,model,key,item,image,base_url='',ablation='normal'):
    prompt=prompt_for(item); b64=base64.b64encode(image).decode() if image else ''
    if provider=='gemini':
        model=normalize_gemini_model(model)
        parts=[{'text':prompt}]
        if image:parts.append({'inline_data':{'mime_type':'image/png','data':b64}})
        return ('https://generativelanguage.googleapis.com/v1beta/models/'+quote(model,safe='-._')+':generateContent',
          {'x-goog-api-key':key}, {'contents':[{'parts':parts}],'generationConfig':{'temperature':0,'maxOutputTokens':2048,'responseMimeType':'application/json'}})
    if provider=='anthropic':
        content=[]
        if image:content.append({'type':'image','source':{'type':'base64','media_type':'image/png','data':b64}})
        content.append({'type':'text','text':prompt})
        return ('https://api.anthropic.com/v1/messages',{'x-api-key':key,'anthropic-version':'2023-06-01'}, {'model':model,'max_tokens':2048,'temperature':0,'messages':[{'role':'user','content':content}]})
    if provider!='openai':raise ValueError('Unsupported provider')
    base_url=(base_url or 'https://api.openai.com/v1').rstrip('/')
    parsed=urlparse(base_url)
    if parsed.scheme!='https' or not parsed.netloc or parsed.username or parsed.password:raise ValueError('Use an HTTPS API base URL with no credentials in URL')
    content=[{'type':'text','text':prompt}]
    if image:content.append({'type':'image_url','image_url':{'url':'data:image/png;base64,'+b64}})
    return (base_url+'/chat/completions',{'Authorization':'Bearer '+key},{'model':model,'messages':[{'role':'user','content':content}],'max_completion_tokens':2048})

def call_model(provider,model,key,item,image,base_url=''):
    url,headers,body=request_spec(provider,model,key,item,image,base_url)
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={'Content-Type':'application/json',**headers},method='POST')
    started=time.monotonic()
    # Retry rate limits and transient server errors only; do not retry invalid credentials.
    for attempt in range(4):
        if provider=='gemini':pace_gemini()
        try:
            with urllib.request.urlopen(req,timeout=100) as response:obj=json.load(response)
            break
        except urllib.error.HTTPError as exc:
            detail=safe_provider_error(exc,key)
            if exc.code in (429,500,502,503,504) and attempt<3:
                delay=retry_delay(exc,detail,attempt)
                if delay is not None:
                    time.sleep(delay)
                    continue
            requested=normalize_gemini_model(model) if provider=='gemini' else str(model)
            raise RuntimeError(f'Provider HTTP {exc.code} [{provider}, model={requested}]. {detail}') from None
        except urllib.error.URLError:
            raise RuntimeError('Provider network connection failed. Check internet access and endpoint.') from None
    if provider=='gemini':
        candidates=obj.get('candidates',[])
        if not candidates:raise ValueError('Provider returned no answer (possibly blocked).')
        raw=''.join(p.get('text','') for p in candidates[0].get('content',{}).get('parts',[]) if not p.get('thought'))
        usage=obj.get('usageMetadata',{})
    elif provider=='anthropic':
        raw=''.join(p.get('text','') for p in obj.get('content',[]) if p.get('type')=='text');usage=obj.get('usage',{})
    else:
        raw=obj['choices'][0]['message'].get('content') or '';usage=obj.get('usage',{})
    try: parsed=parse_response(raw);error=None
    except (json.JSONDecodeError,ValueError):parsed={};error='invalid_json'
    return {'answers':parsed,'raw':raw,'usage':usage,'elapsed_seconds':round(time.monotonic()-started,3),'parse_error':error,'http_attempts':attempt+1,'provider_model_version':obj.get('modelVersion',obj.get('model')),'request_settings':body.get('generationConfig',{'max_tokens':body.get('max_tokens',body.get('max_completion_tokens'))}),'gemini_min_interval_seconds':GEMINI_INTERVAL_SECONDS if provider=='gemini' else None}
