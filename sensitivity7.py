"""Post hoc checks. Preserve the prespecified contrasts in stats7."""
import json
from collections import Counter
from scipy.stats import t
import numpy as np
from study7 import CASES, PUBLIC, rows, LIMITS, DOMAINS, ARMS
from stats7 import contrasts, estimate

LOST = ('opt/sequence','count/multiset_word','flow/doors','count/book_order')


def check(rs):
    main = [r for r in rs if not r['run']]
    idx = {(r['name'],r['arm'],r['state'],r['limit']):r for r in main}
    replay = {(r['name'],r['arm'],r['state'],r['limit']):r for r in rs if r['run']}
    d = contrasts(main)
    replaced = [dict(replay.get(k,r),run=0) for k,r in idx.items()]
    print('substitute all matched replays',estimate(contrasts(replaced)))
    for label,drop in [('restart',LOST),('one missing number',['opt/sequence']),('exclude data/flow',
                        [k for k in d if k.split('/')[0] in ('data','flow')])]:
        x = [v for k,v in d.items() if k not in drop]
        print(label,len(x),np.mean(x),np.mean(x)+t.ppf(.95,len(x)-1)*np.std(x,ddof=1)/len(x)**.5)
    print('chronological limit counts')
    for group in np.array_split(sorted(rs,key=lambda r:r['start']),4):
        print(Counter(r['limit'] for r in group))
    for limit in LIMITS:
        for arm in ARMS:
            g=[r for r in main if r['limit']==limit and r['arm']==arm]
            print(limit,arm,'raw and number by domain',[(domain,*[sum(r['domain']==domain and (r[m] if m=='budget' else r[m]=='hit')
                    for r in g) for m in ('raw','number','budget')]) for domain in DOMAINS])
            if arm=='neutral':
                for lake in [False,True]:
                    z=[r for r in g if r['lake']==lake and r['state']!='none']
                    print('lake',lake,len(z),sum(r['number']=='hit' for r in z))
        for base in ['blank','neutral']:
            for m in ('reason','budget','number','raw'):
                pairs=[(r,idx[name,base,s,b]) for (name,a,s,b),r in idx.items()
                       if a=='medium' and b==limit]
                v=lambda r: int(r[m]=='hit') if m in ('number','raw') else int(r[m])
                diffs = {k:np.mean([v(r)-v(o) for r,o in pairs if r['name']==k]) for k in d}
                print(limit,base,m, round(np.mean(list(diffs.values())),4),
                      'CI',estimate(diffs)['ci'],Counter(np.sign(x) for x in diffs.values()))
    print('number recovery', Counter((r['run'],r['number']) for r in rs))
    print('elapsed',max(r['start']+r['seconds'] for r in rs))


def draft_gap(rs):
    """Exploratory interaction of the external draft line and the prefix."""
    for limit in LIMITS:
        for metric in ('raw','bold','number'):
            effects = {}
            for arm in ARMS:
                effects[arm] = {name:sum((-.5 if r['state']!='none' else 1)*(r[metric]=='hit')
                                     for r in rs if not r['run'] and r['limit']==limit
                                     and r['arm']==arm and r['name']==name) for name in CASES}
            delta={k:effects['medium'][k]-effects['blank'][k] for k in CASES}
            print('autonomous minus candidate',limit,metric,
                  {a:np.mean(list(g.values())) for a,g in effects.items()},
                  'interaction',estimate(delta)['mean'],estimate(delta)['ci'])


if __name__=='__main__':
    data = list(rows(json.loads(PUBLIC.read_text())))
    check(data)
    draft_gap(data)
