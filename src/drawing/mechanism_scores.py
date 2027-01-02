"""Paired functional feature validation and export."""
from pathlib import Path
from statistics import mean
import json,sys,zipfile,hashlib,re
from html import escape
CONFIRM='confirm' in sys.argv
if CONFIRM:
    from confirmation_probe import STORE,ITEMS,TASKS,CUES,plan,question,folder
else:
    from mechanism_probe import STORE,ITEMS,TASKS,CUES,plan,question,folder
from language_scores import craft,visible,parse,ROOT
from part_scores import sign

def order(n,side):
    import random
    ids=list(range(16))
    random.Random(29053).shuffle(ids)
    return ['blank','new'][::-1 if (ids.index(n)%2)^side else 1]

def anonymize():
    for side in (0,1):
        dest=STORE/f'audit{side}'
        dest.mkdir(exist_ok=True)
        mapping={}
        for r in plan():
            pic=folder(r)/'image.png'
            if r['n']%2!=side or not pic.exists():continue
            raw=pic.read_bytes()
            key=hashlib.sha256(raw).hexdigest()[:16]
            (dest/(key+'.png')).write_bytes(raw)
            mapping[key]=ITEMS[r['n']]
        (dest/'items.json').write_text(json.dumps(mapping,sort_keys=True))
        print(side,len(mapping))
        if CONFIRM:
            dest=STORE/f'compare{side}'
            dest.mkdir(exist_ok=True)
            jobs={}
            for n,(task,_) in enumerate(TASKS):
                key=hashlib.sha256(f'order29/{side}/{n}'.encode()).hexdigest()[:16]
                jobs[key]=task
                for i,k in enumerate(order(n,side)):
                    path=folder(next(r for r in plan() if r['n']==n and r['cue']==k))/'image.png'
                    if path.exists():(dest/f'{key}-{i+1}.png').write_bytes(path.read_bytes())
            (dest/'pairs.json').write_text(json.dumps(jobs,sort_keys=True))

def reads(r):
    if not r['image']:return [[0]*4]*3
    scores=[j['answer'].get('parts') for j in r['ratings']]+[r['anonymous']]
    assert len(scores)==3 and all(isinstance(v,list) and len(v)==4 and all(type(x)==int and x in (-1,0,1) for x in v) for v in scores), (r['key'],scores)
    return scores

def total(r,t=3):
    return sum(col.count(1)>=t for col in zip(*reads(r)))

def export(path):
    rows=plan()
    html=['''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>多写与功能部件</title>
<style>body{font:16px/1.55 system-ui;background:#f4f4ef;max-width:1500px;margin:auto;padding:1rem;color:#163343}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:10px}img{width:100%}article{background:white;padding:10px;overflow-wrap:anywhere}summary{cursor:pointer}a{margin-right:12px}</style>
<h1>多写与功能部件</h1><p>每题只换开头，模型看不到下列清单。三行依次为两次 Qwen 和一次匿名核查。1 表示清楚，0 缺失或不正确，−1 不确定。三方全选 1 才计入确认项。点图可放大。</p>''']
    html.extend(f'<a href="#f{i}">{s}</a>' for i,(s,_) in enumerate(ITEMS))
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for n,(task,items) in enumerate(TASKS):
            html.append(f'<h2 id="f{n}">{task}</h2><ol>'+''.join(f'<li>{s}</li>' for s in items)+'</ol><section>')
            for k,cue in CUES.items():
                r=next(x for x in rows if x['n']==n and x['cue']==k)
                d=folder(r)
                a=json.loads((d/'output.json').read_text())
                assert json.loads((d/'messages.json').read_text())==[dict(role=t,content=r[t]) for t in ['system','user']]
                u=a['usage']
                r.update(params=a['params'],inputs=u['prompt_tokens'],output=u['completion_tokens'],
                         reason=u['completion_tokens_details']['reasoning_tokens'],seconds=a['seconds'],
                         ratings=[],finish=a['choices'][0]['finish_reason'],image=None)
                html.append(f'<article><b>{cue or "原题"}</b> · {visible(r)} token')
                if (d/'image.png').exists():
                    raw=(d/'image.png').read_bytes()
                    r.update(image=r['key']+'.png',digest=hashlib.sha256(raw).hexdigest())
                    z.writestr(r['image'],raw)
                    r['anonymous']=json.loads((STORE/f'audit{n%2}'/'counts.json').read_text())[r['digest'][:16]]
                    if (d/'blind.png').exists():
                        raw=(d/'blind.png').read_bytes()
                        r['blind']=r['key']+'-blind.png'
                        z.writestr(r['blind'],raw)
                    r['rated']=hashlib.sha256(raw).hexdigest()
                    for i in (0,1):
                        j=json.loads((d/f'{r["rated"]}-{i}.json').read_text())
                        r['ratings'].append(dict(parse(j),finish=j['choices'][0]['finish_reason']))
                    html.append(f"""<a href="{r['image']}"><img loading="lazy" src="{r['image']}" alt="{task}"></a>
确认 {total(r)}/4 · 多数 {total(r,2)}/4<pre>{chr(10).join(map(str,reads(r)))}</pre>
<details><summary>评分依据</summary>{escape(str(r['ratings']))}</details>""")
                else:html.append('未成图')
                html.append('</article>')
            html.append('</section>')
            if CONFIRM:
                r=next(r for r in rows if r['n']==n and r['cue']=='new')
                r['comparisons']=[]
                for side in (0,1):
                    key=hashlib.sha256(f'order29/{side}/{n}'.encode()).hexdigest()[:16]
                    result=json.loads((STORE/f'compare{side}'/'votes.json').read_text())[key]
                    assert result[0] in (0,1,2) and isinstance(result[1],str)
                    sequence=order(n,side)
                    for i,k in enumerate(sequence):
                        item=next(a for a in rows if a['n']==n and a['cue']==k)
                        if item['image']:
                            assert hashlib.sha256((STORE/f'compare{side}'/f'{key}-{i+1}.png').read_bytes()).hexdigest()==item['digest']
                    r['comparisons'].append(dict(order=sequence,winner=result[0],reason=result[1]))
                html.append('<details><summary>两位匿名核查者的交付选择（blank 为原题，new 为新词，0 为平局）</summary>'+escape(str(r['comparisons']))+'</details>')
        data=json.dumps(rows,ensure_ascii=False)
        assert not re.search(r'192\.168\.|Bearer |/home/|https?://',data,re.I)
        z.writestr('rows.json',data)
        for name in ['templates.json','questions.json']:z.write(STORE/name,name)
        z.writestr('index.html',''.join(html)+'</html>')

def audit(path):
    with zipfile.ZipFile(path) as z:
        rows=json.loads(z.read('rows.json'))
        assert len(rows)==len(TASKS)*len(CUES) and z.testzip() is None
        templates=json.loads(z.read('templates.json'))
        assert json.loads(z.read('questions.json'))==[question(i) for i in range(len(TASKS))]
        for r,t in zip(rows,plan()):
            assert all(r[k]==v for k,v in t.items())
            assert r['params']==dict(model='default',temperature=.7,top_p=.95,seed=t['seed'],max_tokens=24576,reasoning_effort='none',stream=False)
            assert len(templates[r['key']]['tokens'])==r['inputs']
            if r['image']:
                assert hashlib.sha256(z.read(r['image'])).hexdigest()==r['digest']
                assert hashlib.sha256(z.read(r.get('blind',r['image']))).hexdigest()==r['rated']
                assert [j['seed'] for j in r['ratings']]==[91103,92311]
    valid=[r for r in rows if r['image']]
    triples=[tuple(x==1 for x in v) for r in valid for v in zip(*reads(r))]
    print('valid',len(valid),'items',len(triples),'Qwen agree',sum(a==b for a,b,c in triples),'both vs audit',sum((a and b)==c for a,b,c in triples))
    print('finishes',set(r['finish'] for r in rows),set(j['finish'] for r in rows for j in r['ratings']),
          'tokens',sum(r['inputs']+r['output']+sum(j['tokens'] for j in r['ratings']) for r in rows))
    groups={c:sorted([r for r in rows if r['cue']==c],key=lambda r:r['n']) for c in CUES}
    for c,g in groups.items():
        assert all(a['inputs']-b['inputs']==3*bool(CUES[c]) for a,b in zip(g,groups['blank']))
        scores=[craft(r) for r in g if craft(r)!=None]
        print(c,[total(r) for r in g],sum(map(total,g)),sum(total(r,2) for r in g),round(mean(map(visible,g)),1),round(mean(r['seconds'] for r in g),2),len(scores),round(mean(scores),2) if scores else None)
    if CONFIRM:
        from collections import Counter
        for b in ('blank','neutral'):
            for f in (total,visible):
                d=[f(r)-f(a) for r,a in zip(groups['new'],groups[b])]
                print(b,f.__name__,d,'family',sign([x+y for x,y in zip(d[:8],d[8:])]))
        outcomes=[]
        for r in groups['new']:
            votes=[]
            for side,a in enumerate(r['comparisons']):
                assert a['order']==order(r['n'],side) and a['winner'] in (0,1,2)
                votes.append(a['order'][a['winner']-1] if a['winner'] else 'tie')
            outcomes.append(votes[0] if votes[0]==votes[1] else 'split')
        print('delivery',outcomes,Counter(outcomes))
        return
    for c in ('en','new'):
        for b in ('blank','neutral','verbose'):
            print(c,b,'features',sign([total(x)-total(y) for x,y in zip(groups[c],groups[b])]),'length',sign([visible(x)-visible(y) for x,y in zip(groups[c],groups[b])]))

if __name__=='__main__':
    if 'anonymize' in sys.argv:anonymize()
    else:
        name='confirmation.zip' if CONFIRM else 'features.zip'
        path=Path(name) if Path(name).exists() else ROOT/'galleries'/name
        if 'export' in sys.argv:export(path)
        audit(path)
