import fcntl,os
import requests,json,time,re,sys,base64,subprocess,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HOST=os.environ.get('PELICAN_HOST','').rstrip('/')
TASK='Draw a pelican riding a bicycle.'
P={'blank':'','space':'        \n','filler':'Table seven.\n','care':'Take care.\n','pride':'Take pride in your work.\n','raw':''}
P.update(identity='You care.\n',craft='Be meticulous.\n',noise='Xy zq.\n')
def ask(path,messages,seed,effort,limit):
 # Serialize identical jobs across processes without holding a shared queue lock.
 fd=os.open(path.parent,os.O_RDONLY)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX)
  return _ask_locked(path,messages,seed,effort,limit)
 finally:
  os.close(fd)
def _ask_locked(path,messages,seed,effort,limit):
 if path.exists(): return json.loads(path.read_text())
 req=dict(model='default',messages=messages,seed=seed,temperature=.7,top_p=.95,max_tokens=limit,reasoning_effort=effort,stream=False)
 t=time.time()
 r=requests.post(HOST+'/v1/chat/completions',json=req,timeout=900)
 if not r.ok: raise ValueError(r.status_code,r.text[:300])
 a=r.json()
 a['seconds']=round(time.time()-t,2)
 a['params']={k:v for k,v in req.items() if k!='messages'}
 tmp=path.with_suffix(".tmp")
 tmp.write_text(json.dumps(a,ensure_ascii=False,indent=2))
 tmp.replace(path)
 return a
def gen(args):
 phase,seed,effort,key=args
 d=Path('runs')/f'{phase}-{seed}-{effort}-{key}'
 d.mkdir(exist_ok=True)
 msg=[] if key=='raw' else [dict(role='system',content='Return only SVG.')]
 msg.append(dict(role='user',content=P[key]+TASK))
 (d/'messages.json').write_text(json.dumps(msg))
 a=ask(d/'output.json',msg,seed,effort,4096)
 s=a['choices'][0]['message']['content'] or ''
 m=re.search(r'<svg\b.*?</svg>',s,re.S)
 if m:(d/'original.svg').write_text(m[0])
 print(d,a['seconds'],a['usage'],bool(m),flush=True)
 return d
def pool(fn,jobs):
 with ThreadPoolExecutor(4) as ex:
  for x in ex.map(fn,jobs):pass
if __name__=='__main__':
 phase,seed,effort,*keys=sys.argv[1:]
 random.Random(int(seed)).shuffle(keys)
 pool(gen,[(phase,int(seed),effort,k) for k in keys])
