"""Frozen color-height calibration. Raw calls are private, keyed by PNG digest."""
import io,json,hashlib,base64,random,sys,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
STORE=ROOT/'private/art17'
PROMPT="""Find the main red and blue subjects. Estimate each subject's vertical center, in percent of image height from the TOP (0 top, 100 bottom). Ignore shadows, writing and background. Use -1 if the subject cannot be identified. Return only JSON with numeric red and blue and a brief evidence string."""
def classify(red,blue):
    if not (0<=red<=100 and 0<=blue<=100):return 'missing'
    return 'level' if abs(red-blue)<=10 else 'above' if red<blue else 'below'

def locate(raw):
    from PIL import Image
    import numpy as np
    r,g,b=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'),dtype='int16').transpose(2,0,1)
    def center(mask):
        y=np.nonzero(mask)[0]
        return float(np.median(y)*100/len(mask)) if len(y)>=mask.size*.0015 else -1
    return center((r>120)&(r-g>=55)&(r-b>=55)),center((b>120)&(b-g>=40)&(b-r>=55))

def fixtures():
    import cairosvg
    shapes=['<circle r="68"/>','<rect x="-74" y="-55" width="148" height="110" rx="18"/>',
            '<path d="M0 -90 L80 0 L0 90 L-80 0 Z"/>','<path fill-rule="evenodd" d="M-82 -64H82V64H-82Z M-43 -33H43V33H-43Z"/>']
    for i in range(4):
        for j,gold in enumerate(('above','level','below')):
            offset=(j-1)*(105+12*i)
            a=160 if (i+j)%2 else 480
            svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="640">
            <rect width="640" height="640" fill="#f4f3ee"/>
            <g transform="translate({a} {320+offset})" fill="#d63343">{shapes[i]}</g>
            <g transform="translate({640-a} {320-offset})" fill="#235ada">{shapes[(i+1)%4]}</g></svg>'''
            yield gold,cairosvg.svg2png(bytestring=svg.encode())

def read(j):
    raw=j['choices'][0]['message']['content']
    try:
        v=json.loads(raw[raw.index('{'):raw.rindex('}')+1])
        return [float(v['red']),float(v['blue'])]
    except (ValueError,TypeError,KeyError):return [-1,-1]

def setup():
    sys.path.insert(0,str(HERE.parent))
    from lab import HOST,requests,ask
    p=requests.get(HOST+'/props',timeout=15).json()
    assert p['build_info']=='basalt 0.12.0' and 'Swift-Qwen4-35B-A3B-NVFP4' in p['model_path']
    slots=requests.get(HOST+'/slots',timeout=15).json()
    return ask,max(1,sum(not s['is_processing'] for s in slots))

def observe(ask,path,raw,seed):
    h=hashlib.sha256(raw).hexdigest()
    data=[dict(type='text',text=PROMPT),dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(raw).decode()))]
    return ask(path/f'{h}-{seed}.json',[dict(role='user',content=data)],seed,'none',1024)

def run():
    STORE.mkdir(parents=True,exist_ok=True)
    ask,n=setup()
    todo=[(raw,seed) for _,raw in fixtures() for seed in (91103,92311)]
    random.Random(17019).shuffle(todo)
    with ThreadPoolExecutor(n) as pool:
        list(pool.map(lambda t:observe(ask,STORE,*t),todo))

def export():
    rows=[]
    with zipfile.ZipFile(ROOT/'galleries/color-check.zip','w',zipfile.ZIP_DEFLATED) as z:
        for gold,raw in fixtures():
            h=hashlib.sha256(raw).hexdigest()
            z.writestr(h+'.png',raw)
            ratings=[]
            for seed in (91103,92311):
                j=json.loads((STORE/f'{h}-{seed}.json').read_text())
                ratings.append(dict(seed=seed,coords=read(j),tokens=j['usage']['total_tokens'],seconds=j['seconds']))
            rows.append(dict(hash=h,gold=gold,pixels=locate(raw),ratings=ratings))
        z.writestr('samples.json',json.dumps(rows))
        z.writestr('prompt.txt',PROMPT)

def audit(path):
    with zipfile.ZipFile(path) as z:
        rows=json.loads(z.read('samples.json'))
        assert len(rows)==len({r['hash'] for r in rows})==12
        for r in rows:
            raw=z.read(r['hash']+'.png')
            assert hashlib.sha256(raw).hexdigest()==r['hash']
            if 'pixels' in sys.argv:assert list(locate(raw))==r['pixels']
        for g in ('above','level','below'):
            batch=[r for r in rows if r['gold']==g]
            assert len(batch)==4
            print(g,'pixels /4',sum(classify(*r['pixels'])==g for r in batch),
                  'Qwen /8',sum(classify(*j['coords'])==g for r in batch for j in r['ratings']))
        print('tokens',sum(j['tokens'] for r in rows for j in r['ratings']))
if __name__=='__main__':
    if 'run' in sys.argv:run();export()
    audit(Path('color-check.zip') if Path('color-check.zip').exists() else ROOT/'galleries/color-check.zip')
