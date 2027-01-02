from evaluate4 import *
from collections import Counter
from scipy.stats import binomtest
import numpy as np
def paired(rs,key,measure='strict',subset=None):
 def get(a):return {(r['domain'],r['id'],r['seed']):r for r in rs if r['key']==a and (not subset or r['domain'] in subset)}
 b,c=get('blank'),get(key)
 assert b.keys()==c.keys()
 delta={i:int(c[i][measure]==1)-int(b[i][measure]==1) for i in b}
 w,l=sum(d==1 for d in delta.values()),sum(d==-1 for d in delta.values())
 p=binomtest(w,w+l,alternative='greater').pvalue if w+l else 1.
 # Paired task bootstrap, domains kept balanced. Descriptive for this task set.
 rng=np.random.default_rng(725)
 samples=np.concatenate([rng.choice([delta[i] for i in delta if i[0]==f],size=(10000,sum(i[0]==f for i in delta))) for f in sorted(set(i[0] for i in delta))],axis=1)
 return dict(w=w,l=l,p=p,lohi=np.round(np.percentile(samples.mean(axis=1),[2.5,97.5])*100,1).tolist(),gains=[i[1] for i,d in delta.items() if d>0],loss=[i[1] for i,d in delta.items() if d<0])
def report(rs):
 for key in sorted({r['key'] for r in rs}):
  a=[r for r in rs if r['key']==key];n=len(a)
  if not n:continue
  t=lambda k:sum(r[k] for r in a)
  cost=t('prompt')+t('completion'); ok=sum(r['strict']==1 for r in a)
  print(key,n,ok,sum(r['score']==1 for r in a),round(t('strict')/n,3),round(t('score')/n,3),cost,round(cost/ok) if ok else '-',*[round(t(k)/n,1) for k in ('prompt','completion','reason','gpu_ms','seconds')],Counter(r['finish'] for r in a))
  if key!='blank':
   for m in ('strict','score'): print(m,paired(rs,key,m))
 for f in sorted({r['domain'] for r in rs}):
  print(f,[(k,sum(r['strict']==1 for r in rs if r['domain']==f and r['key']==k),sum(r['score']==1 for r in rs if r['domain']==f and r['key']==k)) for k in sorted({r['key'] for r in rs})])
if __name__=='__main__':
 rs=list(rows());summarize(rs)
 rs=[r for r in rs if r['split']=='test' and r['effort']=='high']
 report(rs)
