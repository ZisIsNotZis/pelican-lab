"""Within-block measurements. A seed defines the block, never a guaranteed replay."""
from outcomes import *
from math import comb, sqrt
from scipy.stats import beta,t
from routes import pair_dirs

def sign_p(w,n,p=.5):
 return sum(comb(n,k)*p**k*(1-p)**(n-k) for k in range(w,n+1))
def power(n,p=.8):
 k=next((w for w in range(n+1) if sign_p(w,n)<=.05),n+1)
 return k,sign_p(k,n,p)
def ci(xs):
 m=mean(xs)
 if len(xs)<2:return (None,None)
 delta=t.ppf(.975,len(xs)-1)*stdev(xs)/sqrt(len(xs))
 return m-delta,m+delta
def summary(xs):
 n=len(xs);w=sum(x>0 for x in xs);l=sum(x<0 for x in xs);u=w+l
 return dict(n=n,estimate=mean(xs),median=median(xs),wins=w,losses=l,ties=n-u,p=sign_p(w,u),lo=ci(xs)[0],hi=ci(xs)[1],
  win_lo=0 if w==0 else beta.ppf(.025,w,l+1),win_hi=1 if l==0 else beta.ppf(.975,w+1,l),
  upper95=1 if l==0 else beta.ppf(.95,w+1,l))
def diffs(path):
 result=[]
 for rev in (0,1):
  f=path/('reverse.json' if rev else 'forward.json')
  if not f.exists():return None
  j=parse_pair(read(f)); result.append((1-2*rev)*(sum(j['A'])-sum(j['B']))*100/32)
 return result
def paired(phase,seed,effort,left,right):
 a,b,path=pair_dirs(phase,seed,effort,left,right)
 if not all((d/'output.json').exists() for d in (a,b)):return None
 if all(raster(d).exists() for d in (a,b)):return diffs(path)
 def vals(d):
  if not (d/'original.svg').exists() or (d/'invalid.txt').exists():return [0,0]
  return [sum(parse(read(f))['scores'])*100/32 for f in sorted(d.glob('judge?.json'))]
 result=[x-y for x,y in zip(vals(a),vals(b))]
 return result if len(result)==2 else None

def report(phase,seeds,effort,left,right):
 rows=[paired(phase,seed,effort,left,right) for seed in seeds]
 rows=[r for r in rows if r is not None]
 if not rows:return
 means=list(map(mean,rows))
 print(phase,left,right,rows,summary(means))
if __name__=='__main__':
 print('power',[(n,power(n)) for n in (5,13,16,18,24)])
 for key in 'own best pro neg self line noise'.split():report('wide',[1201,1297],'none',key,'blank')
