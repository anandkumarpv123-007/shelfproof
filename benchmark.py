"""ShelfProof: deterministic, counterfactual visual inventory benchmark."""
from __future__ import annotations
import copy, hashlib, io, json, random
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

VERSION = '1.0.0'
ROOT = Path(__file__).resolve().parent
FONT = ROOT / 'assets' / 'DejaVuSans.ttf'
COLORS = ['#64b5b0', '#e4ad6d', '#9da5d7', '#d894a5', '#abc68c', '#7fb1d4', '#d7bd73', '#b7a29b']
FAMILIES = ['count', 'restock', 'price_binding', 'misplacement', 'inventory_value', 'spatial']

def font(size):
    try: return ImageFont.truetype(str(FONT), size)
    except OSError: return ImageFont.truetype('DejaVuSans.ttf', size)

def generate(seed=42, difficulty='standard'):
    if difficulty not in ('standard', 'dense', 'shifted'): raise ValueError('Unknown difficulty')
    r = random.Random(int(seed))
    codes = r.sample([f'{a}{b}' for a in 'KMPQRT' for b in range(10,99)],8)
    slots=[]
    for i,sku in enumerate(codes):
        count=r.randint(1,6) if difficulty != 'dense' else r.randint(4,8)
        units=[sku]*count
        if i>0 and r.random()<.5: units[-1]=codes[i-1]
        slots.append({'slot':i+1,'sku':sku,'price':r.randint(19,249),'minimum':r.randint(3,8),'units':units})
    # Pair intervention removes exactly one visible instance of the queried SKU.
    target_index=r.choice([0,1,2,4,5,6])
    slots[target_index]['units'][0]=codes[target_index]
    base={'seed':int(seed),'difficulty':difficulty,'slots':slots,'target':codes[target_index],'target_slot':target_index+1,'version':VERSION}
    changed=copy.deepcopy(base)
    changed['slots'][target_index]['units'][0]=codes[target_index+1]
    return base,changed

def answers(scene):
    slots=scene['slots']; counts=Counter(u for s in slots for u in s['units']); t=scene['target']
    prices={s['sku']:s['price'] for s in slots}; mins={s['sku']:s['minimum'] for s in slots}
    # Slot 2 is to the right of slot 1; target is the SKU printed on slot 1's tag.
    index=next(i for i,s in enumerate(slots) if s['sku']==t)
    return {
      'count': counts[t],
      'restock':max(0,mins[t]-counts[t]),
      'price_binding':prices[t],
      'misplacement':sum(u!=s['sku'] for s in slots for u in s['units']),
      'inventory_value':counts[t]*prices[t],
      'spatial':slots[index+1]['sku'],
    }

def questions(scene):
    t=scene['target']
    return [
      {'id':'count','question':f'How many individual boxes marked {t} are visible across the entire shelf? Count boxes, not shelf tags.','answer_type':'integer'},
      {'id':'restock','question':f'For {t}, how many additional units are needed to meet its MIN on the shelf tag? Count all boxes marked {t}, even in other slots. Return max(0, MIN minus visible count).','answer_type':'integer'},
      {'id':'price_binding','question':f'What is the unit price in INR on the shelf tag assigned to {t}?','answer_type':'integer'},
      {'id':'misplacement','question':'Across all slots, how many boxes have a printed SKU different from the shelf tag immediately below their own slot?','answer_type':'integer'},
      {'id':'inventory_value','question':f'What is the total value in INR of all visible boxes marked {t}, using its assigned shelf-tag price?','answer_type':'integer'},
      {'id':'spatial','question':f'Which SKU is on the shelf tag immediately to the right of the tag assigned to {t}, in the same row? Return the SKU string.','answer_type':'string'}
    ]

def render(scene, *, erase=False):
    im=Image.new('RGB',(1440,1000),'#eef1f0'); d=ImageDraw.Draw(im)
    d.rectangle((0,0,1440,112),fill='#142d35')
    d.text((40,24),'AISLE 04   /   STOCK AUDIT',fill='white',font=font(30))
    d.text((40,70),'Each rectangle is one box. Shelf tags show assigned SKU, unit price and MIN.',fill='#c8d6d7',font=font(19))
    palette={s['sku']:COLORS[i] for i,s in enumerate(scene['slots'])}
    for i,s in enumerate(scene['slots']):
        x=35+(i%4)*350; y=143+(i//4)*408
        d.rounded_rectangle((x,y,x+325,y+370),radius=10,fill='#dde3e1',outline='#bdc9c5',width=2)
        d.text((x+14,y+10),f'SLOT {i+1:02}',fill='#637a79',font=font(16))
        for j,u in enumerate(s['units']):
            # No overlapping boxes; every code is fully visible at all supported densities.
            bx=x+18+(j%4)*76; by=y+62+(j//4)*97
            d.rounded_rectangle((bx+3,by+4,bx+70,by+86),radius=5,fill='#bac5c3')
            d.rounded_rectangle((bx,by,bx+67,by+82),radius=5,fill=palette[u],outline='#526963',width=2)
            d.rectangle((bx+4,by+26,bx+63,by+58),fill='#fffdf8')
            d.text((bx+7,by+31),u,fill='#17282a',font=font(19))
            d.line((bx+15,by+12,bx+52,by+12),fill='#ffffff',width=2)
        d.rectangle((x+12,y+280,x+313,y+358),fill='#fffdf5',outline='#aab7af',width=1)
        d.text((x+23,y+287),s['sku'],fill='#142d35',font=font(27))
        d.text((x+153,y+290),f"INR {s['price']}",fill='#142d35',font=font(23))
        d.text((x+24,y+327),f"MIN {s['minimum']} units",fill='#50605b',font=font(18))
    d.text((40,975),'Visible stock only  |  One SKU per box  |  Prices are per unit',fill='#61716f',font=font(15))
    if scene['difficulty']=='shifted':
        im=im.rotate(1.1,resample=Image.Resampling.BICUBIC,expand=True,fillcolor='#e5e6df')
        im=ImageEnhance.Brightness(im).enhance(.9)
    if erase: im=Image.new('RGB',im.size,'#e9eeeb')
    b=io.BytesIO(); im.save(b,format='PNG'); return b.getvalue()

def scene_id(seed,difficulty,variant): return f'{difficulty}-{seed}-{variant}'

def make_dataset(out, seeds, difficulties=('standard','dense','shifted')):
    out=Path(out); (out/'images').mkdir(parents=True,exist_ok=True)
    public=[]; private=[]; hashes=[]
    for difficulty in difficulties:
        for seed in seeds:
            for v,scene in zip(('base','changed'),generate(seed,difficulty)):
                sid=scene_id(seed,difficulty,v); image=render(scene); name=f'images/{sid}.png'
                (out/name).write_bytes(image); digest=hashlib.sha256(image).hexdigest()
                common={'id':sid,'pair_id':f'{difficulty}-{seed}','variant':v,'seed':seed,'difficulty':difficulty,'image':name,'image_sha256':digest,'questions':questions(scene)}
                public.append(common); private.append({**common,'answers':answers(scene),'scene':scene})
                hashes.append(digest)
    (out/'tasks.json').write_text(json.dumps(public,indent=2))
    (out/'oracle.json').write_text(json.dumps(private,indent=2))
    manifest={'benchmark':'ShelfProof','version':VERSION,'scenes':len(public),'questions':len(public)*6,'pairs':len(public)//2,'unique_image_hashes':len(set(hashes)),'difficulties':list(difficulties),'intervention':'Replace one target-SKU box with the SKU of the next slot; geometry and all tags remain fixed.','oracle':'Structured scene + independently implemented validator. No evaluated model is used as an answer source.'}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    return manifest

def independent_validate(scene, expected):
    """Separate loop-based implementation; does not call answers()."""
    t=scene['target']; n=0; wrong=0; price=None; minimum=None; right=None
    for row in scene['slots']:
        if row['sku']==t:
            price=row['price']; minimum=row['minimum']
            right=scene['slots'][row['slot']]['sku']
        for box in row['units']:
            if box==t:n+=1
            if box!=row['sku']:wrong+=1
    actual=dict(count=n,restock=max(0,minimum-n),price_binding=price,misplacement=wrong,inventory_value=n*price,spatial=right)
    return actual==expected

def parse_response(raw):
    if isinstance(raw,dict): obj=raw
    else:
        raw=raw.strip()
        if raw.startswith('```'):
            raw=raw.split('\n',1)[-1].rsplit('```',1)[0]
        obj=json.loads(raw)
    if not isinstance(obj,dict): raise ValueError('Response must be a JSON object')
    obj=obj.get('answers',obj)
    if not isinstance(obj,dict): raise ValueError('answers must be an object')
    return obj

def correct(pred,truth):
    if isinstance(truth,int):
        if isinstance(pred,bool) or pred is None:return False
        try:return Decimal(str(pred))==Decimal(truth) and Decimal(str(pred)).is_finite()
        except (InvalidOperation,ValueError):return False
    return isinstance(pred,str) and pred.strip().upper()==truth.upper()

def score(items, predictions, name='external model', kind='real_model'):
    rows=[]; per={k:{'correct':0,'total':0} for k in FAMILIES}; pairs={}; missing=0
    for item in items:
        pred=predictions.get(item['id'],{})
        if not isinstance(pred,dict):pred={}
        flags={k:correct(pred.get(k),v) for k,v in item['answers'].items()}
        missing+=sum(k not in pred for k in FAMILIES)
        for k,ok in flags.items():per[k]['total']+=1;per[k]['correct']+=ok
        row={'id':item['id'],'pair_id':item['pair_id'],'variant':item['variant'],'difficulty':item['difficulty'],'expected':item['answers'],'predicted':pred,'correct':flags}
        rows.append(row);pairs.setdefault(item['pair_id'],{})[item['variant']]=row
    paired=0; pair_total=0; delta_ok=0; delta_total=0
    for p in pairs.values():
        if set(p)!={'base','changed'}:continue
        pair_total+=1
        paired+=all(p[v]['correct']['count'] for v in ('base','changed'))
        try:
            a=p['base']['predicted']['count'];b=p['changed']['predicted']['count']
            if isinstance(a,bool) or isinstance(b,bool):raise ValueError()
            delta_ok+=Decimal(str(b))-Decimal(str(a))==-1
        except (KeyError,InvalidOperation,TypeError,ValueError):pass
        delta_total+=1
    n=sum(v['total'] for v in per.values());c=sum(v['correct'] for v in per.values())
    # Wilson 95% interval for descriptive question accuracy. Questions within scenes are correlated.
    z=1.96; ph=c/n if n else 0; den=1+z*z/n if n else 1
    center=(ph+z*z/(2*n))/den if n else 0
    margin=z*((ph*(1-ph)/n+z*z/(4*n*n))**.5)/den if n else 0
    return {'model':name,'kind':kind,'accuracy':ph,'correct':c,'total':n,'missing_answers':missing,'paired_count_accuracy':paired/pair_total if pair_total else None,'count_delta_accuracy':delta_ok/delta_total if delta_total else None,'complete_pairs':pair_total,'per_family':per,'per_difficulty':{d:{'correct':sum(sum(r['correct'].values()) for r in rows if r['difficulty']==d),'total':sum(6 for r in rows if r['difficulty']==d)} for d in sorted({r['difficulty'] for r in rows})},'wilson_95_descriptive':[max(0,center-margin),min(1,center+margin)],'interval_note':'Question-level descriptive interval; within-scene correlation means this is not a population confidence claim.','rows':rows}
