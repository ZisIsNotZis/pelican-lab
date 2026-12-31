"""All contrasts are clustered on the base problem, never on individual replies."""
from collections import Counter
import numpy as np
from scipy.stats import t
from study7 import CASES, STATES, LIMITS, ARMS, DOMAINS


def contrasts(rows, metric='number', states=('right','wrong'), base='blank'):
    hits = {(r['name'],r['limit'],r['arm'],r['state']):int(r[metric]=='hit')
            for r in rows if not r['run']}
    def advantage(name,limit):
        return sum(hits[name,limit,'medium',s]-hits[name,limit,base,s] for s in states)/len(states)
    return {name:advantage(name,8192)-advantage(name,4096) for name in CASES}


def estimate(delta):
    x = np.array([[v for k,v in delta.items() if k.startswith(domain+'/')] for domain in DOMAINS])
    n = x.size
    avg = x.mean()
    se = x.std(ddof=1)/np.sqrt(n)
    rng = np.random.default_rng(707)
    boot = np.mean([rng.choice(group,(20000,len(group))).mean(axis=1) for group in x],axis=0)
    return dict(mean=avg, se=se, ci=avg+np.array([-1,1])*t.ppf(.975,n-1)*se,
                boot=np.quantile(boot,[.025,.975]), upper=avg+t.ppf(.95,n-1)*se,
                p=t.sf(avg/se,n-1) if se else None)


def report(rows):
    main = [r for r in rows if not r['run']]
    replay = [r for r in rows if r['run']]
    assert len(main)==720 and len(replay)==80
    index = {(r['name'],r['arm'],r['state'],r['limit']):r for r in main}
    for arm in ARMS:
        print('extra',arm,Counter(r['prompt']-index[r['name'],'blank',r['state'],r['limit']]['prompt']
                                  for r in main if r['arm']==arm))
    for limit in LIMITS:
        for arm in ARMS:
            g = [r for r in main if r['limit']==limit and r['arm']==arm]
            print(limit,arm,Counter(r['finish'] for r in g),
                  {m:sum(r[m]=='hit' for r in g) for m in ('raw','clean','bold','number')})
            for s in STATES:
                print(s,Counter(r['number'] for r in g if r['state']==s))
            print('cost', {m:round(sum(r[m] for r in g),2) for m in
                          ('budget','empty','prompt','reason','output','cost','seconds','service_ms')},
                  'failed',sum(r['cost'] for r in g if r['raw']!='hit'))
    for metric,states,base in [('number',('right','wrong'),'blank'),('raw',('right','wrong'),'blank'),
                               ('number',('right','wrong'),'neutral'),('number',('none',),'blank'),
                               ('number',('right',),'blank'),('number',('wrong',),'blank')]:
        delta=contrasts(main,metric,states,base)
        print(metric,states,base,estimate(delta), Counter(delta.values()))
        print('domains',{d:np.mean([v for k,v in delta.items() if k.startswith(d+'/')]) for d in DOMAINS})
    for limit in LIMITS:
        pairs=[(r,index[r['name'],r['arm'],r['state'],limit]) for r in replay if r['limit']==limit]
        print('replay',limit,len(pairs), 'changed value, correctness, budget',
              sum(a['value']!=b['value'] for a,b in pairs),
              sum((a['number']=='hit')!=(b['number']=='hit') for a,b in pairs),
              sum(a['budget']!=b['budget'] for a,b in pairs))
    for group in [main,replay]:
        print(len(group), {k:round(sum(r[k] for r in group),2) for k in
                           ('prompt','reason','output','cost','seconds','service_ms')})
