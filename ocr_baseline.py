"""Image-only OCR baseline with a disclosed fixed-layout prior. No scene/oracle input."""
import argparse,csv,datetime,hashlib,io,json,re,shutil,subprocess,tempfile,time
from collections import Counter
from pathlib import Path
from PIL import Image
from benchmark import ROOT,score,FAMILIES
CODE=re.compile(r'^[KMPQRT][0-9]{2}$')

def read_pixels(image_bytes):
    im=Image.open(io.BytesIO(image_bytes)).convert('RGB')
    if im.size!=(1440,1000):
        # Known synthetic camera condition. This prior is disclosed, not inferred from answers.
        im=im.rotate(-1.1,resample=Image.Resampling.BICUBIC,expand=False,fillcolor='white')
        x=(im.width-1440)//2;y=(im.height-1000)//2;im=im.crop((x,y,x+1440,y+1000))
    sheet=Image.new('RGB',(2200,8*120),'white')
    for i in range(8):
        x=35+(i%4)*350;y=143+(i//4)*408
        crops=[]
        for j in range(8):
            bx=x+18+(j%4)*76;by=y+62+(j//4)*97
            crops.append(im.crop((bx+5,by+27,bx+62,by+57)))
        crops.extend([im.crop((x+21,y+285,x+113,y+322)),im.crop((x+198,y+288,x+312,y+322)),im.crop((x+61,y+326,x+94,y+350))])
        for c,crop in enumerate(crops):
            crop.thumbnail((175,85))
            scale=min(175/crop.width,85/crop.height)
            crop=crop.resize((int(crop.width*scale),int(crop.height*scale)))
            sheet.paste(crop,(c*200+8,i*120+12))
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'contact.png';sheet.save(p)
        out=subprocess.run(['tesseract',str(p),'stdout','--psm','6','tsv'],capture_output=True,text=True,timeout=30,check=True)
        full=Path(td)/'original.png';im.save(full)
        tag_out=subprocess.run(['tesseract',str(full),'stdout','--psm','11','tsv'],capture_output=True,text=True,timeout=30,check=True)
    cells={}
    for row in csv.DictReader(io.StringIO(out.stdout),delimiter='\t'):
        if row['level']!='5' or not row['text'].strip():continue
        cx=int(row['left'])+int(row['width'])/2;cy=int(row['top'])+int(row['height'])/2
        r=int(cy//120);c=int(cx//200)
        cells.setdefault((r,c),[]).append(row['text'].strip())
    tags=[{'sku':None,'price':None,'minimum':None} for _ in range(8)]
    for row in csv.DictReader(io.StringIO(tag_out.stdout),delimiter='\t'):
        if row['level']!='5':continue
        text=row['text'].strip().upper();cx=int(row['left'])+int(row['width'])/2;cy=int(row['top'])+int(row['height'])/2
        band=0 if cy<540 else 1; top=143+band*408; col=int((cx-35)//350)
        if col not in range(4) or not top+280<cy<top+358:continue
        i=band*4+col;local_x=cx-(35+col*350)
        if CODE.fullmatch(text) and local_x<140:tags[i]['sku']=text
        elif text.isdecimal():
            if cy<top+325 and local_x>190:tags[i]['price']=int(text)
            elif cy>top+325 and 50<local_x<110:tags[i]['minimum']=int(text)
    slots=[]
    for i in range(8):
        units=[]
        for j in range(8):
            code=''.join(cells.get((i,j),[])).upper()
            if CODE.fullmatch(code):units.append(code)
        slots.append({**tags[i],'units':units})
    return slots,{'recognized_box_codes':sum(len(s['units']) for s in slots),'recognized_shelf_tags':sum(s['sku'] is not None for s in slots),'ocr_tsv':out.stdout,'tag_ocr_tsv':tag_out.stdout}

def solve(image_bytes,questions):
    target=re.search(r'boxes marked ([KMPQRT][0-9]{2})',questions[0]['question']).group(1)
    slots,evidence=read_pixels(image_bytes);counts=Counter(u for s in slots for u in s['units'])
    assigned=next((i for i,s in enumerate(slots) if s['sku']==target),None)
    n=counts[target];s=slots[assigned] if assigned is not None else {}
    result={'count':n,'restock':max(0,s['minimum']-n) if s.get('minimum') is not None else None,'price_binding':s.get('price'),'misplacement':sum(u!=s['sku'] for s in slots if s['sku'] for u in s['units']) if all(s['sku'] for s in slots) else None,'inventory_value':n*s['price'] if s.get('price') is not None else None,'spatial':slots[assigned+1]['sku'] if assigned is not None and assigned%4<3 else None}
    return result,evidence

def main():
    p=argparse.ArgumentParser();p.add_argument('--data',default='data');p.add_argument('--out',default='runs/template_ocr.json');p.add_argument('--limit',type=int,default=0);a=p.parse_args()
    if not shutil.which('tesseract'):raise SystemExit('Install Tesseract OCR to run this optional baseline.')
    data=Path(a.data);public=json.loads((data/'tasks.json').read_text());preds={};evidence=[]
    if a.limit:public=public[:a.limit]
    for i,item in enumerate(public):
        image=(data/item['image']).read_bytes();started=time.monotonic();answer,record=solve(image,item['questions']);preds[item['id']]=answer
        evidence.append({'id':item['id'],'image_sha256':hashlib.sha256(image).hexdigest(),'answers':answer,'elapsed_seconds':round(time.monotonic()-started,3),**record})
        print(f"OCR {i+1}/{len(public)}: {item['id']}",flush=True)
    # Oracle is loaded only after every prediction has been generated.
    items=[t for t in json.loads((data/'oracle.json').read_text()) if t['id'] in preds]
    result=score(items,preds,'Tesseract + fixed-layout parsing','visual_baseline')
    result.update(id='template_ocr',timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),responses=evidence,engine=subprocess.run(['tesseract','--version'],capture_output=True,text=True).stdout.splitlines()[0],note='Actual image-only OCR run, not a frontier multimodal model. Uses fixed renderer crop geometry and known 1.1-degree camera correction. The solver receives PNG bytes and public questions only. Scene metadata and oracle are loaded only by the scorer, after prediction generation.')
    Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(json.dumps(result,indent=2));print(f"Accuracy: {result['correct']}/{result['total']}; paired count {result['paired_count_accuracy']}")
if __name__=='__main__':main()
