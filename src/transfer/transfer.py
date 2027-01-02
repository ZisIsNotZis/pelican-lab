import importlib,sys,json,random,time,requests,hashlib
from pathlib import Path
from lab import ask,pool,HOST
from prefix4 import prefixes
root=Path('work4')
def task(f):return importlib.import_module('transfer_'+f)
def jobs(domains,indices,keys,effort,repeat=0):
 jobs=[]
 for domain in domains:
  for i in indices:
   k=list(task(domain).TASKS)[i]
   seed=int(hashlib.sha256(f'{domain}/{k}/{repeat}'.encode()).hexdigest()[:7],16)
   for key in keys:jobs.append((domain,k,key,effort,seed))
 random.Random(45271).shuffle(jobs)
 return jobs
def one(job):
 f,k,key,e,seed=job
 d=root/f/k/e/key/str(seed)
 d.mkdir(exist_ok=True,parents=True)
 msg=[dict(role='user',content=prefixes[key]+task(f).TASKS[k])]
 m=d/'messages.json'
 if m.exists():assert json.loads(m.read_text())==msg
 else:m.write_text(json.dumps(msg,ensure_ascii=False))
 for attempt in range(3):
  try:
   a=ask(d/'output.json',msg,seed,e,4096)
   break
  except (ValueError,requests.RequestException):
   if attempt==2:raise
   time.sleep(3)
 print(d,a['seconds'],a['usage']['completion_tokens'],a['choices'][0]['finish_reason'],flush=True)
if __name__=='__main__':
 f,ix,keys,e,*r=sys.argv[1:]
 pool(one,jobs(f.split(','),range(*map(int,ix.split(':'))),keys.split(','),e,int(r[0]) if r else 0))
