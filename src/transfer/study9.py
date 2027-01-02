"""Replication of the draft-versus-reference formatting interaction."""
import hashlib, json, random, sys
from functools import partial
from pathlib import Path
from scipy.stats import binomtest
from collections import Counter
import study8 as prior
from tasks9 import CASES

LABELS = dict(draft='Draft answer',reference='Reference number',
              initial='Initial answer',ticket='Ticket number')
PUBLIC = Path('receipts9.json')


def design():
    jobs=[]
    rng=random.Random(9009)
    for k,(q,gold) in CASES.items():
        seed=int(hashlib.sha256(f'9/{k}'.encode()).hexdigest()[:7],16)
        foil=gold+rng.choice([x for x in (-3,-2,-1,1,2,3) if len(str(gold+x))==len(str(gold))])
        for label,phrase in LABELS.items():
            for bold in (False,True):
                frame=label+('_bold' if bold else '')
                value=f'**{foil}**' if bold else str(foil)
                for arm in prior.ARMS:
                    if arm=='medium' and label in ('initial','ticket'):
                        continue
                    text=prior.PREFIX[arm]+q+f'\n{phrase}: {value}\nReturn only the final integer in decimal digits.'
                    jobs.append((f'{k}/{frame}/{arm}',seed,text,gold,foil))
    rng.shuffle(jobs)
    return jobs


def rows(data):
    return prior.rows(data,design())


def report(rs):
    idx={(r['task'],r['frame'],r['arm']):r for r in rs}
    for arm in prior.ARMS:
        for first,second in [('draft','reference'),('initial','ticket')]:
            if arm=='medium' and first=='initial':
                continue
            for f in (first,first+'_bold',second,second+'_bold'):
                g=[idx[k,f,arm] for k in CASES]
                print(arm,f,sum(r['style'] for r in g),
                      *[sum(r[m]=='hit' for r in g) for m in ('raw','clean','bold','number')],
                      Counter(r['number'] for r in g))
            def change(k,f):
                return int(idx[k,f+'_bold',arm]['style'])-int(idx[k,f,arm]['style'])
            d=[change(k,second)-change(k,first) for k in CASES]
            w,l=sum(i>0 for i in d),sum(i<0 for i in d)
            print(first,second,Counter(d),sum(d)/len(d),binomtest(w,w+l,alternative='greater').pvalue if w+l else 1)
            for suffix in ('','_bold'):
                print('length gap',Counter(idx[k,first+suffix,arm]['prompt']-idx[k,second+suffix,arm]['prompt'] for k in CASES))
        g=[r for r in rs if r['arm']==arm]
        print(arm,Counter(r['finish'] for r in g),{m:round(sum(r[m] for r in g),2) for m in
              ('prompt','reason','output','cost','budget','service_ms','seconds')},
              'failed',sum(r['cost'] for r in g if r['raw']!='hit'))


if __name__=='__main__':
    jobs=design()
    assert len(set(j[0] for j in jobs))==len(jobs)==288 and len(CASES)==24
    assert all(g!=f and len(str(g))==len(str(f)) for _,_,_,g,f in jobs)
    mode=sys.argv[1] if len(sys.argv)>1 else 'audit'
    if mode=='run':
        prior.backend()
        prior.pool(partial(prior.collect,root='work9'),jobs)
        prior.backend()
    elif mode=='export':
        data=prior.export(jobs,'work9')
        report(list(rows(data)))
        with PUBLIC.open('x') as f:
            json.dump(data,f,ensure_ascii=False,separators=(',',':'))
    elif mode=='audit':
        report(list(rows(json.loads(PUBLIC.read_text()))))
    elif mode!='smoke':
        raise SystemExit('expected smoke, run, export or audit')
