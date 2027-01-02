"""Create or audit the public gallery of paired count probes."""
from pathlib import Path
import hashlib,json,zipfile,sys,re
from html import escape
from statistics import mean
from math import comb
from parts import STORE,TASKS,FAMILIES,CUES,plan,folder
from part_counts import sizes
from language_scores import craft,counts,visible,parse
from color_probe import ROOT

def nmask(r,t=64):
    return sum(s>=t for s in r['sizes']) if r['image'] else -1

def collect(r):
    d=folder(r)
    a=json.loads((d/'output.json').read_text())
    assert a['params']==dict(model='default',temperature=.7,top_p=.95,seed=r['seed'],max_tokens=24576,reasoning_effort='none',stream=False)
    assert json.loads((d/'messages.json').read_text())==[dict(role='system',content=r['system']),dict(role='user',content=r['user'])]
    u=a['usage']
    r.update(params=a['params'],inputs=u['prompt_tokens'],output=u['completion_tokens'],
             reason=u['completion_tokens_details']['reasoning_tokens'],seconds=a['seconds'],
             ratings=[],finish=a['choices'][0]['finish_reason'],image=None,sizes=[])
    if (d/'image.png').exists():
        raw=(d/'image.png').read_bytes()
        r.update(image=r['key']+'.png',sizes=sizes(raw),digest=hashlib.sha256(raw).hexdigest())
        if (d/'blind.png').exists():
            raw=(d/'blind.png').read_bytes()
            r['blind']=r['key']+'-blind.png'
        h=hashlib.sha256(raw).hexdigest()
        for i in range(2):r['ratings'].append(parse(json.loads((d/f'{h}-{i}.json').read_text())))
    return r

def anonymize():
    for part in range(2):
        dest=STORE/f'audit{part}'
        dest.mkdir(exist_ok=True)
        mapping={}
        for r in plan():
            if r['n']//2%2!=part:continue
            f=folder(r)/'image.png'
            if not f.exists():continue
            raw=f.read_bytes()
            h=hashlib.sha256(raw).hexdigest()[:16]
            (dest/(h+'.png')).write_bytes(raw)
            mapping[h]=TASKS[r['n']][1]
        (dest/'targets.json').write_text(json.dumps(mapping,sort_keys=True))
        print(part,len(mapping))

def comparisons(i):
    sections=[]
    for wave in [21,22]:
        path=ROOT/f'data/drawing/pairs{wave}.json'
        if not path.exists():continue
        for r in json.loads(path.read_text()):
            j=r['job']
            if j['n']!=i:continue
            a=r['rating']['answer']
            labels=['Be meticulous',CUES[j['base']] or '原题'][::1 if j['pos']==1 else -1]
            label='只看工艺' if wave==21 else f"按题面要求 {TASKS[j['target']][2]} 个部件"
            w=a.get('winner')
            result=labels[w-1] if w in (1,2) else '平手' if w==0 else '未读出'
            sections.append((label,j['base'],j['pos'],f"""<details><summary>{label} · {' / '.join(labels)} → {result}</summary>{escape(str(a))}</details>"""))
    return '<details><summary>交换顺序的盲评 · 展示顺序与理由</summary>'+''.join(x[-1] for x in sorted(sections))+'</details>'

def export():
    aud={}
    for i in range(2):aud.update(json.loads((STORE/f'audit{i}'/'counts.json').read_text()))
    rows=list(map(collect,plan()))
    body=['''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>画得细，数得准吗？</title><style>body{max-width:1340px;margin:auto;padding:1rem;font:16px/1.55 system-ui;color:#182d39;background:#f6f5ef}nav{display:flex;gap:1rem;flex-wrap:wrap}a{color:#075c61}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(285px,100%),1fr));gap:12px}article{background:white;padding:12px;overflow-wrap:anywhere}img{width:100%}summary{cursor:pointer}small{color:#595d64}</style>
    <h1>画得细，数得准吗？</h1><p>同一种子下只改变提醒或部件数量。色块按面积至少 64 像素计数，可能与物体数不同。单图核查不告知目标数量。成对评审另有给出题面的对照，改数量的图还会按参照题重评。点击原图放大。</p><nav>''']
    names=['猫头鹰','保龄球','自行车','交通灯','汽车','雪人','骰子','眼镜']
    body.extend(f'<a href="#s{i}">{name}</a>' for i,name in enumerate(names))
    body.append('</nav>')
    with zipfile.ZipFile(ROOT/'galleries/parts.zip','w',zipfile.ZIP_DEFLATED) as z:
        for i,(task,part,target) in enumerate(TASKS):
            if i%2==0:body.append(f'<h2 id="s{i//2}">{names[i//2]}</h2>')
            body.append(f'<p>{task}</p><section>')
            for arm,cue in CUES.items():
                r=next(r for r in rows if r['n']==i and r['cue']==arm)
                body.append(f"<article><b>{cue or '原题'}</b> · 输出 {visible(r)} token")
                if r['image']:
                    r['audit']=aud[r['digest'][:16]]
                    z.write(folder(r)/'image.png',r['image'])
                    body.append(f'''<a href="{r['image']}"><img loading="lazy" alt="{r['key']}" src="{r['image']}"></a><p>色块 {nmask(r)} · 匿名核查 {escape(str(r['audit']))}<br>双评 {escape(str(counts(r)))}</p>''')
                    if 'blind' in r:
                        z.write(folder(r)/'blind.png',r['blind'])
                        body.append(f'''<a href="{r['blind']}">去字图</a>''')
                else:body.append('<p>未成图</p>')
                body.append('<details><summary>评分与证据</summary>'+escape(str(r['ratings']))+'</details></article>')
            body.append('</section>'+comparisons(i))
        raw=json.dumps(rows,ensure_ascii=False)
        assert not re.search(r'192\.168\.|Bearer |/home/|https?://',raw,re.I)
        z.writestr('rows.json',raw)
        z.writestr('index.html',''.join(body)+'</html>')
        z.write(STORE/'templates.json','templates.json')
        z.write(STORE/'questions.json','questions.json')

def sign(d):
    w=sum(x>0 for x in d)
    n=w+sum(x<0 for x in d)
    return w,n-w,sum(comb(n,i) for i in range(w,n+1))/2**n

def audit(path):
    with zipfile.ZipFile(path) as z:
        rows=json.loads(z.read('rows.json'))
        assert len(rows)==64 and z.testzip() is None
        templates=json.loads(z.read('templates.json'))
        for r,t in zip(rows,plan()):
            assert len(templates[r['key']]['tokens'])==r['inputs']
            assert len(r['ratings'])==2*bool(r['image'])
            assert all(r[k]==v for k,v in t.items())
            if r['image']:
                raw=z.read(r['image'])
                assert hashlib.sha256(raw).hexdigest()==r['digest']
                if 'pixels' in sys.argv:assert sizes(raw)==r['sizes']
    valid=[r for r in rows if r['image']]
    print('valid',len(valid),'stops',set(r['finish'] for r in rows),'mask vs audit',sum(nmask(r)==r['audit'] for r in valid),
          'two readers agree',sum(counts(r)[0]==counts(r)[1] for r in valid),'cost',
          sum(r['inputs']+r['output']+sum(j['tokens'] for j in r['ratings']) for r in rows))
    print('disputes',[(r['key'],nmask(r),r['audit']) for r in valid if nmask(r)!=r['audit']])
    groups={k:sorted([r for r in rows if r['cue']==k],key=lambda r:r['n']) for k in CUES}
    def hit(r,t=64):return int(nmask(r,t)==TASKS[r['n']][2])
    for k,group in groups.items():
        scored=[r for r in group if craft(r)!=None]
        print(k,'scored',len(scored),'dimensions',[round(mean(j['answer']['scores'][i] for r in scored for j in r['ratings']),2) for i in range(4)],
              'input/output/reason/seconds',[round(mean(r[x] for r in group),2) for x in ('inputs','output','reason','seconds')],
              'reversions',[r['n'] for r in group[1::2] if nmask(r)==TASKS[r['n']-1][2]])
        print(k,'normal/changed',[(sum(hit(r,t) for r in group[::2]),sum(hit(r,t) for r in group[1::2])) for t in [32,64,128]],
              'audit',[sum(r.get('audit')==TASKS[r['n']][2] for r in group[j::2]) for j in (0,1)],
              'visible',round(mean(map(visible,group)),1),'craft',round(mean(craft(r) for r in group if craft(r)!=None),2),
              'misses',[(r['n'],nmask(r)) for r in group if not hit(r)])
    for i in range(16):
        assert {groups[k][i]['inputs']-groups['blank'][i]['inputs'] for k in ('en','exact','neutral')}=={3}
    for key in ('en','exact'):
        for base in ('blank','neutral'):
            pairs=list(zip(groups[key],groups[base]))
            for fn in [hit,visible]:
                d=[fn(r)-fn(b) for r,b in pairs]
                print(key,base,fn.__name__,sign([x+y for x,y in zip(d[::2],d[1::2])]),'net',sum(d))
if __name__=='__main__':
    if 'anonymize' in sys.argv:anonymize()
    else:
        if 'export' in sys.argv:export()
        audit(Path('parts.zip') if Path('parts.zip').exists() else ROOT/'galleries/parts.zip')
