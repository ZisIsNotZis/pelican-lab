"""Private local runner, reusing the original drawing harness."""
import os, shutil, sys
from pathlib import Path
from routes import P, TASK, HOST, requests, json, pool, jobs, generate, duel, pair_dirs, raster, judge
from study6 import backend

seeds = [30103,30211,30307,30403,30509,30631]
P.update(plain='It is.\n', thorough='Be thorough.\n', statement='You are meticulous.\n',
         declarative='You are thorough.\n')
keys = 'blank plain neutral craft thorough statement declarative'
lengths = [0,4,4,4,4,5,5]

def prepare(root=Path('art10'), arms=keys, sizes=lengths):
    backend()
    root.mkdir(exist_ok=True)
    for name in ('render.py','rubric.txt','compare.txt'):
        src = Path(name)
        dst = root/name
        if dst.exists():
            assert dst.read_bytes() == src.read_bytes()
        else:
            shutil.copyfile(src,dst)
    templates = {}
    for k,n in zip(arms.split(),sizes,strict=True):
        messages = [dict(role='system',content='Return only SVG.'),dict(role='user',content=P[k]+TASK)]
        prompt = requests.post(HOST+'/apply-template',json=dict(model='default',messages=messages,
                               reasoning_effort='none'),timeout=20).json()['prompt']
        tokens = requests.post(HOST+'/tokenize',json=dict(content=prompt,parse_special=True),timeout=20).json()['tokens']
        assert len(tokens)==40+n and 'Reasoning effort is set to off.' in prompt
        templates[k] = dict(prompt=prompt,tokens=tokens)
    dest = root/'templates.json'
    if dest.exists():
        assert json.loads(dest.read_text())==templates
    else:
        dest.write_text(json.dumps(templates))
    os.chdir(root)

def score(job):
    a,b,_ = pair_dirs(*job)
    if raster(a).exists() and raster(b).exists():
        duel(job)
    else:
        for d in (a,b):
            if raster(d).exists():
                for i in (0,1):
                    judge((d,i))

if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    prepare()
    if sys.argv[1]=='check':
        sys.exit()
    todo = list(jobs('syntax',seeds,keys,'none',16384))
    comparisons = [('syntax',s,'none',k,'blank') for s in seeds for k in keys.split()[1:]]
    comparisons += [('syntax',s,'none','craft','thorough') for s in seeds]
    for fn,batch in [(generate,todo),(score,comparisons)]:
        slots = requests.get(HOST+'/slots',timeout=10).json()
        workers = max(1,sum(not slot['is_processing'] for slot in slots))
        with ThreadPoolExecutor(workers) as ex:
            list(ex.map(fn,batch))
