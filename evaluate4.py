from transfer import *
import re,statistics as st
from math import comb
from collections import defaultdict
def unfence(s):
 m=re.fullmatch(r'\s*```(?:json|sql|sqlite)?[ \t]*\r?\n(.*?)\n[ \t]*```\s*',s,re.S|re.I)
 return m[1].strip() if m else s
def result(p):
 _,f,k,e,key,seed,_=p.parts
 a=json.loads(p.read_text());u=a['usage']; c=a['choices'][0];s=c['message'].get('content') or ''
 meta=a['timings']
 row=dict(domain=f,id=k,effort=e,key=key,seed=seed,output=s,finish=c['finish_reason'],prompt=u['prompt_tokens'],completion=u['completion_tokens'],reason=u['completion_tokens_details']['reasoning_tokens'],seconds=a['seconds'],gpu_ms=round(meta['prompt_ms']+meta['predicted_ms'],2))
 if f=='writing':
  ids=json.loads(Path('writing_ids.json').read_text()) if Path('writing_ids.json').exists() else {}
  grades=json.loads(Path('writing_scores.json').read_text()) if Path('writing_scores.json').exists() else {}
  grade=grades.get(ids.get(str(p)))
  if grade is None:return
  row.update(strict=st.mean(grade),score=st.mean(grade),check=grade)
 else:
  score=task(f).score
  raw=score(k,s) if s and c['finish_reason']=='stop' else 0
  val=score(k,unfence(s)) if s and c['finish_reason']=='stop' and s!=unfence(s) else raw
  row.update(strict=raw,score=val)
 i=list(task(f).TASKS).index(k);row['split']='pilot' if i<2 else ('test' if i<8 else 'probe')
 if int(seed)==int(hashlib.sha256(f"{f}/{k}/1".encode()).hexdigest()[:7],16):row["split"]="repeat"
 return row
def rows():
 for p in sorted(root.glob('*/*/*/*/*/output.json')):
  r=result(p)
  if r:yield r
def summarize(rs):
 groups=defaultdict(list)
 for r in rs:groups[r['split'],r['effort'],r['key']].append(r)
 for key,g in sorted(groups.items()):
  print(*key,len(g),sum(r['strict']==1 for r in g),sum(r['score']==1 for r in g),*[round(st.mean(r[k] for r in g),3) for k in ('score','prompt','completion','reason','gpu_ms')])
if __name__=='__main__':summarize(rows())
