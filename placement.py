"""Prospective position, repetition and composition probes."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os,sys,json,shutil
from art_screen import TASK,generate,jobs,score,requests,HOST
from rejudge11 import check

seeds=range(61001,61601,100)
cue='Be meticulous'
single=cue+'\n'+TASK
texts=dict(single=single,last=TASK+'\n'+cue,repeat=cue+'\n'+single,
           mix='Be thorough\n'+single,extra='It is\n'+single)
edges=[('last','single'),('repeat','single'),('mix','single'),('repeat','extra'),('mix','extra')]
comparisons=[('place',s,'none',a,b) for s in seeds for a,b in edges]

def draw(job):
    return generate(job,texts[job[3]])

if __name__=='__main__':
    check()
    d=Path('art13')
    d.mkdir(exist_ok=True)
    for name in ['render.py','compare.txt','rubric.txt']:
        if not (d/name).exists():shutil.copyfile(name,d/name)
        assert (d/name).read_bytes()==Path(name).read_bytes()
    templates={}
    for key,t in texts.items():
        messages=[dict(role='system',content='Return only SVG.'),dict(role='user',content=t)]
        p=requests.post(HOST+'/apply-template',json=dict(model='default',messages=messages,reasoning_effort='none'),timeout=20).json()['prompt']
        ids=requests.post(HOST+'/tokenize',json=dict(content=p,parse_special=True),timeout=20).json()['tokens']
        assert t in p and len(ids)==(43 if key in ('last','single') else 46)
        templates[key]=dict(prompt=p,tokens=ids)
    f=d/'templates.json'
    if f.exists():assert json.loads(f.read_text())==templates
    else:f.write_text(json.dumps(templates))
    if sys.argv[1:]!=['run']:sys.exit()
    os.chdir(d)
    for fn,batch in [(draw,list(jobs('place',seeds,' '.join(texts),'none',16384))),(score,comparisons)]:
        check()
        slots=requests.get(HOST+'/slots',timeout=30).json()
        with ThreadPoolExecutor(max(1,sum(not s['is_processing'] for s in slots))) as ex:
            list(ex.map(fn,batch))
    check()
