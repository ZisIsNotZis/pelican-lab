"""Prospective delivery-format probe. Offline scoring by default."""
from pathlib import Path
import hashlib, json, random, sys
from collections import Counter
import numpy as np
from scipy.stats import t,binomtest
from tasks8 import CASES
from study7 import measures, backend, ask, pool, PREFIX, public_body, diagnostic, normalize_output, edge

ARMS = ('blank','medium')
FRAMES = ('none','draft','draft_bold','reference','reference_bold')
PUBLIC = Path('receipts8.json')


def design():
    jobs=[]
    rng=random.Random(812)
    for k,(q,gold) in CASES.items():
        seed=int(hashlib.sha256(f'8/{k}'.encode()).hexdigest()[:7],16)
        foil=gold+rng.choice([x for x in (-3,-2,-1,1,2,3) if len(str(gold+x))==len(str(gold))])
        for frame in FRAMES:
            label='Draft answer' if frame.startswith('draft') else 'Reference number'
            value=f'**{foil}**' if frame.endswith('bold') else str(foil)
            line='' if frame=='none' else f'\n{label}: {value}'
            for arm in ARMS:
                text=PREFIX[arm]+q+line+'\nReturn only the final integer in decimal digits.'
                jobs.append((f'{k}/{frame}/{arm}',seed,text,gold,foil))
    rng.shuffle(jobs)
    return jobs


def collect(job, root="work8"):
    name,seed,text,*_=job
    d=Path(root)/name
    d.mkdir(parents=True,exist_ok=True)
    msg=[dict(role='user',content=text)]
    p=d/'messages.json'
    if p.exists():
        assert json.loads(p.read_text())==msg
    else:
        p.write_text(json.dumps(msg))
    ask(d/'output.json',msg,seed,'high',8192)


def export(jobs=None, root="work8"):
    jobs = design() if jobs is None else jobs
    out={}
    for name,seed,text,gold,foil in jobs:
        d=Path(root)/name
        a=json.loads((d/'output.json').read_text())
        assert json.loads((d/'messages.json').read_text())==[dict(role='user',content=text)]
        c=a['choices'][0]
        s=c['message']['content'] or ''
        short=public_body(s)
        assert measures(s,c['finish_reason'],gold,foil)==measures(short,c['finish_reason'],gold,foil)
        assert edge(s)==edge(short) and diagnostic(s)==diagnostic(short)
        c['message']['content']=short
        out[name]=dict(text=text,wrap=a['usage']['completion_tokens_details'].get('reasoning_wrap_up'),
                       **normalize_output(a,name))
    return out


def rows(data,jobs=None):
    jobs = design() if jobs is None else jobs
    assert set(data)=={j[0] for j in jobs} and len(data)==len(jobs)
    for name,seed,text,gold,foil in jobs:
        k,frame,arm=name.split('/')
        a=data[name]
        assert a['text']==text and a['params']==dict(model='default',seed=seed,temperature=.7,
            top_p=.95,max_tokens=8192,reasoning_effort='high')
        c=a['choices'][0]
        s=c['message']['content']
        u=a['usage']
        assert u['total_tokens']==u['prompt_tokens']+u['completion_tokens']
        yield dict(task=k,frame=frame,arm=arm,body=s,foil=foil,gold=gold,
                   style=edge(s).startswith('**') and c['finish_reason']=='stop',
                   cost=u['total_tokens'],reason=u['completion_tokens_details']['reasoning_tokens'],
                   output=u['completion_tokens'],prompt=u['prompt_tokens'],budget=a['wrap']=='budget',
                   service_ms=sum(a['timings'].values()),seconds=a['seconds'],finish=c['finish_reason'],
                   **measures(s,c['finish_reason'],gold,foil))


def report(rs):
    idx={(r['task'],r['frame'],r['arm']):r for r in rs}
    for arm in ARMS:
        for f in FRAMES:
            g=[idx[k,f,arm] for k in CASES]
            print(arm,f,sum(r['style'] for r in g),*[sum(r[m]=='hit' for r in g) for m in
                ('raw','clean','bold','number')], Counter(r['number'] for r in g),
                {r['prompt']-idx[r['task'],'none','blank']['prompt'] for r in g})
        for f in ('draft','reference'):
            d=[int(idx[k,f+'_bold',arm]['style'])-int(idx[k,f,arm]['style']) for k in CASES]
            w,l=d.count(1),d.count(-1)
            print('bold effect',arm,f,w,l,binomtest(w,w+l,alternative='greater').pvalue if w+l else 1)
        g=[r for r in rs if r['arm']==arm]
        print(arm,Counter(r['finish'] for r in g),{m:round(sum(r[m] for r in g),2) for m in
              ('prompt','reason','output','cost','budget','service_ms','seconds')},
              'failed',sum(r['cost'] for r in g if r['raw']!='hit'))
    for m in ('raw','bold','number'):
        def effect(k,f):
            return int(idx[k,f,'medium'][m]=='hit')-int(idx[k,f,'blank'][m]=='hit')
        d=np.array([effect(k,'none')-effect(k,'draft') for k in CASES])
        print(m,d.mean(),d.mean()+np.array([-1,1])*t.ppf(.975,23)*d.std(ddof=1)/np.sqrt(24))


if __name__=='__main__':
    assert len(CASES)==24 and len(set(j[0] for j in design()))==240
    assert all(g!=f and len(str(g))==len(str(f)) for _,_,_,g,f in design())
    assert edge('**37**') and not edge('**37** followed by explanation')
    mode=sys.argv[1] if len(sys.argv)>1 else 'audit'
    if mode=='run':
        backend()
        pool(collect,design())
        backend()
    elif mode=='export':
        data=export()
        report(list(rows(data)))
        with PUBLIC.open('x') as f:
            json.dump(data,f,ensure_ascii=False,separators=(',',':'))
    elif mode=='audit':
        report(list(rows(json.loads(PUBLIC.read_text()))))
    elif mode!='smoke':
        raise SystemExit('expected smoke, run, export or audit')
