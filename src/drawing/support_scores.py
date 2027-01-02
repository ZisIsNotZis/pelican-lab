"""Recompute the support probe from a public archive, or create it privately."""
import hashlib,json,re,sys,zipfile
from pathlib import Path
from statistics import mean
from html import escape
SWAP='swap' in sys.argv
LAYOUT='layout' in sys.argv
if LAYOUT:
    from relation_transfer import STORE,TASKS,FAMILIES,CUES,plan,folder,question
elif SWAP:
    from swap_probe import STORE,TASKS,FAMILIES,CUES,plan,folder,question
else:
    from support_probe import STORE,TASKS,FAMILIES,CUES,plan,folder,question
from color_probe import ROOT,classify,locate
from language_scores import parse,visible,craft
from part_scores import sign

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def anonymize():
    for i in (0,1):
        dest=STORE/f'audit{i}'
        dest.mkdir(exist_ok=True)
        objects={}
        for r in plan():
            path=folder(r)/'image.png'
            if path.exists() and r['n']//4%2==i:
                raw=path.read_bytes()
                (dest/(digest(raw)[:16]+'.png')).write_bytes(raw)
                objects[digest(raw)[:16]]=sorted(FAMILIES[r['n']//4])
        if LAYOUT:(dest/'objects.json').write_text(json.dumps(objects,sort_keys=True))
        print(i,len(list(dest.glob('*.png'))))

def export(path):
    rows=plan()
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for r in rows:
            d=folder(r)
            a=json.loads((d/'output.json').read_text())
            assert json.loads((d/'messages.json').read_text())==[dict(role=k,content=r[k]) for k in ['system','user']]
            u=a['usage']
            r.update(params=a['params'],inputs=u['prompt_tokens'],output=u['completion_tokens'],
                     reason=u['completion_tokens_details']['reasoning_tokens'],seconds=a['seconds'],
                     ratings=[],finish=a['choices'][0]['finish_reason'],image=None,center=[-1,-1],audit=['missing',False])
            if not (d/'image.png').exists():continue
            raw=(d/'image.png').read_bytes()
            r.update(image=r['key']+'.png',center=locate(raw),digest=digest(raw))
            z.writestr(r['image'],raw)
            r['audit']=json.loads((STORE/f"audit{r['n']//4%2}"/'counts.json').read_text())[r['digest'][:16]]
            if LAYOUT:
                r['audit_raw']=r['audit']
                r['audit']=normalize(r['audit_raw'])
            if (d/'blind.png').exists():
                raw=(d/'blind.png').read_bytes()
                r['blind']=r['key']+'-blind.png'
                z.writestr(r['blind'],raw)
            r['rated']=digest(raw)
            for i in (0,1):
                j=json.loads((d/f'{digest(raw)}-{i}.json').read_text())
                r['ratings'].append(dict(parse(j),finish=j['choices'][0]['finish_reason']))
        data=json.dumps(rows,ensure_ascii=False)
        assert not re.search(r'192\.168\.|Bearer |/home/|https?://',data,re.I)
        z.writestr('rows.json',data)
        for name in ['templates.json','questions.json']:z.write(STORE/name,name)
        z.writestr('index.html',gallery(rows))

def lower(r):
    return dict(above='blue',below='red',level='level',missing='missing')[classify(*r['center'])]

def hit(r):return int(lower(r)==TASKS[r['n']][1])
def normalize(raw):
    lower,touch,red,blue=raw
    assert type(touch)==bool
    if lower not in ('red','blue','level','missing'):
        assert red!=blue and lower in (red,blue) and lower!='unknown'
        lower='red' if lower==red else 'blue'
    return [lower,touch,red,blue]

def identity(r):
    if not r['image']:return False
    i=r['n']//4
    return r['audit'][2:]==list(FAMILIES[i][::1 if i%2==0 else -1])

def strict(r):
    target=TASKS[r['n']][1]
    if LAYOUT:
        contact=r['n']%4>=2
        return int(identity(r) and r['audit'][0]==target and (not contact or r['audit'][1] is True)
                   and len(r['ratings'])==2 and all(j['answer'].get('fulfilled') is True
                   and j['answer'].get('lower')==target and (not contact or j['answer'].get('contact') is True)
                   for j in r['ratings']))
    return int(r['audit']==[target,True] and len(r['ratings'])==2 and all(
        j['answer'].get('fulfilled') is True and j['answer'].get('support')==target for j in r['ratings']))

def gallery(rows):
    html=['''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>谁托着谁？</title><style>body{max-width:1050px;margin:auto;padding:1rem;font:16px/1.6 system-ui;background:#f5f5ef;color:#183246}a{color:#086660;margin-right:20px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:1rem}article{padding:1rem;background:white;overflow-wrap:anywhere}img{width:100%}summary{cursor:pointer}</style>
<h1>谁托着谁？</h1><p>每组依次展示常规与反向，每种方向换两种说法。点击图片看原图。高度按色块中位数算。严格通过还要匿名核查者看出接触与方向，两次评审都确认承载者和交付。</p>''']
    names=['桌子与花瓶','盘子与杯子','凳子与南瓜','基座与半身像','托盘与箱子','茶碟与茶壶']
    if SWAP:
        html[0]=html[0].replace('每组依次展示常规与反向，每种方向换两种说法。','换色复验只展示反向题的两种说法。')
    if LAYOUT:
        names=['长凳与背包','蛋糕架与蛋糕','书架与书','杯垫与马克杯','椅子与坐垫','砧板与面包']
        html[0]=html[0].split('<h1>')[0]+'<h1>摆对位置，能托住吗？</h1><p>每组先看位置题，再看承载题。匿名核查依次列出下方颜色、是否接触、红色物体、蓝色物体。严格通过要求身份和方向正确、两次评审都确认交付。承载题还须三方确认接触。点击图片看原图。</p>'
    html.extend(f'<a href="#f{i}">{s}</a>' for i,s in enumerate(names))
    for n,(task,target) in enumerate(TASKS):
        if SWAP and n%4<2:continue
        if n%4==(2 if SWAP else 0):html.append(f'<h2 id="f{n//4}">{names[n//4]}</h2>')
        html.append(f'<h3>{task}</h3><section>')
        for k,cue in CUES.items():
            r=next(x for x in rows if x['n']==n and x['cue']==k)
            html.append(f"<article><b>{cue or '原题'}</b> · {visible(r)} token")
            if r['image']:
                html.append(f"""<a href="{r['image']}"><img loading="lazy" src="{r['image']}" alt="{task}"></a>
下方色 {lower(r)} · 匿名核查 {escape(str(r['audit']))} · 严格通过 {'是' if strict(r) else '否'}
<details><summary>两次评分与理由</summary>{escape(str(r['ratings']))}</details>""")
            else:html.append('未成图')
            html.append('</article>')
        html.append('</section>')
    return ''.join(html)+'</html>'

def audit(path):
    with zipfile.ZipFile(path) as z:
        rows=json.loads(z.read('rows.json'))
        assert len(rows)==(24 if SWAP else 48) and z.testzip() is None
        templates=json.loads(z.read('templates.json'))
        assert json.loads(z.read('questions.json'))==[question(i) for i in range(24)]
        for r,t in zip(rows,plan()):
            assert all(r[k]==v for k,v in t.items())
            assert r['params']==dict(model='default',temperature=.7,top_p=.95,seed=t['seed'],max_tokens=24576,reasoning_effort='none',stream=False)
            assert len(templates[r['key']]['tokens'])==r['inputs']
            if r['image']:
                if LAYOUT:assert normalize(r['audit_raw'])==r['audit']
                raw=z.read(r['image'])
                assert digest(raw)==r['digest'] and digest(z.read(r.get('blind',r['image'])))==r['rated']
                assert [j['seed'] for j in r['ratings']]==[91103,92311]
                if 'pixels' in sys.argv:assert list(locate(raw))==r['center']
    valid=[r for r in rows if r['image']]
    print('valid',len(valid),'agreement',sum(lower(r)==r['audit'][0] for r in valid),'finishes',
          set(r['finish'] for r in rows),set(j['finish'] for r in rows for j in r['ratings']),
          'tokens',sum(r['inputs']+r['output']+sum(j['tokens'] for j in r['ratings']) for r in rows))
    print('misses',[r['key'] for r in rows if not hit(r)])
    for cue in CUES:
        group=[r for r in rows if r['cue']==cue]
        print(cue,'visible,seconds,craft',*[round(mean(f(r) for r in group if f(r)!=None),2) for f in (visible,lambda r:r['seconds'],craft)])
        for i in range(2 if SWAP else 0,4):
            g=sorted([r for r in group if r['n']%4==i],key=lambda r:r['n'])
            print(i,'height,strict',sum(map(hit,g)),sum(map(strict,g)),[lower(r) for r in g])
    if LAYOUT:
        for phase in (0,1):
            group=[r for r in rows if r['n']%4//2==phase]
            print('phase, contact, right direction without contact, both fulfilled',phase,
                  sum(r['audit'][1] for r in group),sum(hit(r) and not r['audit'][1] for r in group),
                  sum(len(r['ratings'])==2 and all(j['answer'].get('fulfilled') is True for j in r['ratings']) for r in group))
        print('invalid craft',[r['key'] for r in rows if craft(r)==None])
        from copy import deepcopy
        sensitivity=deepcopy(rows)
        for r in sensitivity:
            for j in r['ratings']:
                a=j['answer']
                if isinstance(a.get('scores'),dict):
                    assert list(a['scores']) in (['recognizable_subjects','coherent_geometry','composition','visual_finish'],
                      ['craftsmanship_recognizable','craftsmanship_geometry','craftsmanship_composition','craftsmanship_finish'])
                    a['scores']=list(a['scores'].values())
        print('craft incl named scores',[mean(craft(r) for r in sensitivity if r['cue']==c) for c in CUES])
        print('family deltas',[round(sum(craft(r)*(1 if r['cue']=='en' else -1) for r in sensitivity if r['n']//4==i)/4,2) for i in range(6)])
        print('identity issues',[(r['key'],r['audit']) for r in valid if not identity(r)])
        print('height disputes',[r['key'] for r in valid if lower(r)!=r['audit'][0]])
        for phase in (0,2):
            for fn in (hit,strict):
                d=[sum((1 if r['n']%2 else -1)*fn(r) for r in rows if r['n']//4==i and r['n']%4//2==phase//2) for i in range(6)]
                print(phase,fn.__name__,'top first',d,sign(d))
    for fn in (hit,strict,visible):
        for name,test in [('normal',lambda r:r['n']%4<2),('active',lambda r:r['n']%2==0),('cue',lambda r:r['cue']=='en')]:
            if SWAP and name=="normal":continue
            delta=[sum((1 if test(r) else -1)*fn(r) for r in rows if r['n']//4==i) for i in range(6)]
            print(fn.__name__,{'normal':'position','active':'bottom first'}.get(name,name) if LAYOUT else name,delta,sign(delta))

if __name__=='__main__':
    if 'anonymize' in sys.argv:anonymize()
    else:
        name='layout.zip' if LAYOUT else 'swap.zip' if SWAP else 'support.zip'
        path=Path(name) if Path(name).exists() else ROOT/'galleries'/name
        if 'export' in sys.argv:export(path)
        audit(path)
