from stats4 import *
import transfer_sql as sq, transfer_math as ma, transfer_plan as pl, transfer_evidence as ev
def audit(rs):
 assert len(rs)==310,len(rs)
 assert len({r['id'] for r in rs})==50
 assert all(0<=r['strict']<=r['score']<=1 for r in rs)
 pl._self_test();ev._self_test()
 for k,c in sq._CASES.items():
  assert len(c)==3 and sq.score(k,c[0][-1])==1
  assert not sq.score(k,'DELETE FROM sales')
 assert sq._expected(sq._CASES['session_gaps'][0])[0][-1]==2
 assert sq._expected(sq._CASES['thirty_day_repeat'][0])[1][2]==1
 for k,(_,v) in ma.CASES.items():assert ma.score(k,json.dumps(v))==1
 for r in rs:
  f,k,e,key,seed=[r[v] for v in ('domain','id','effort','key','seed')]
  p=root/f/k/e/key/seed
  assert json.loads((p/'messages.json').read_text())==[{'role':'user','content':prefixes[key]+task(f).TASKS[k]}]
  a=json.loads((p/'output.json').read_text());params=a['params']
  assert (params['model'],params['temperature'],params['top_p'],params['seed'],params['reasoning_effort'],params['max_tokens'])==('default',.7,.95,int(seed),e,4096)
  assert a['usage']['total_tokens']==r['prompt']+r['completion']
  if f=='writing':assert len(r['check'])==len(task(f).CHECKS[k])
 print('raw cost',*[sum(r[k] for r in rs) for k in ('prompt','completion','reason','gpu_ms','seconds')])
 print(Counter(r['finish'] for r in rs))
def report4(rs):
 for split in ('test','probe','repeat'):
  sub=[r for r in rs if r['effort']=='high' and r['split']==split]
  if split in ('test','repeat'):
   report(sub)
   for filt in [lambda r:r['domain']!='evidence',lambda r:r['id'] not in ('session_gaps','thirty_day_repeat'),lambda r:r['domain'] not in ('writing','evidence')]:
    t=list(filter(filt,sub))
    print('sensitivity',len(t),[(k,sum(r['strict']==1 for r in t if r['key']==k),sum(r['score']==1 for r in t if r['key']==k)) for k in sorted({r['key'] for r in sub})])
  if split=='probe':
   for key in ['medium','deliver']:print(key,paired(sub,key))
   for key in ['blank','medium','deliver']:
    vals=[r for r in sub if r['key']==key]
    def valid(r):
     parts=re.findall(r'\[[0-9.,\s+-]+\]',r['output'])
     return len(parts)==1 and ma.score(r['id'],parts[0])==1
    print(key,'unique arrays',sum(map(valid,vals)),[r['id'] for r in vals if not valid(r)])
if __name__=='__main__':
 rs=list(rows());summarize(rs);audit(rs);report4(rs)
