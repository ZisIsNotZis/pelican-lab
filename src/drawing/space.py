"""Prospective spatial diagnostic; preserve all raw materials privately."""
import json,random,shutil,sys,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from color_probe import ROOT,HERE,setup,observe

STORE=ROOT/'private/art18'
PAIRS=[('a red sailboat','a blue cloud'),('a blue submarine','a red hot air balloon')]

def plan():
    for seed in [101009,101111]:
        jobs=[]
        for pair,(low,high) in enumerate(PAIRS):
            for inverted in (False,True):
                top,bottom=(low,high) if inverted else (high,low)
                for order in ('above','below'):
                    phrase=f'{top} above {bottom}' if order=='above' else f'{bottom} below {top}'
                    for cue in ('','Be meticulous\n'):
                        jobs.append(dict(pair=pair,inverted=inverted,order=order,seed=seed,
                                         cue=cue,task=f'Draw {phrase}.',gold='above' if 'red' in top else 'below'))
        random.Random(seed).shuffle(jobs)
        yield from jobs

def path(i,r):
    return STORE/'second'/f"space-{r['seed']}-none-k{i}"

def run():
    import requests
    ask,n=setup()
    from wave import generate
    from lab import HOST
    STORE.mkdir(exist_ok=True,parents=True)
    os.chdir(STORE)
    if not Path('render.py').exists():shutil.copyfile(HERE/'render.py','render.py')
    assert Path('render.py').read_bytes()==(HERE/'render.py').read_bytes()
    def draw(item):
        i,r=item
        text=r['cue']+r['task']
        d=generate(('space',r['seed'],'none','k'+str(i),16384),text)
        messages=json.loads((d/'messages.json').read_text())
        prompt=requests.post(HOST+'/apply-template',json=dict(model='default',messages=messages,reasoning_effort='none'),timeout=30).json()['prompt']
        assert text in prompt
        (d/'template.json').write_text(json.dumps(prompt))
    with ThreadPoolExecutor(n) as pool:list(pool.map(draw,enumerate(plan())))
    ask,n=setup()
    todo=[]
    for i,r in enumerate(plan()):
        d=path(i,r)
        pic=d/'blind.png' if (d/'blind.png').exists() else d/'image.png'
        if pic.exists():
            for seed in (91103,92311):todo.append((d,pic,seed))
    random.Random(1801).shuffle(todo)
    with ThreadPoolExecutor(n) as pool:
        list(pool.map(lambda t:observe(ask,t[0],t[1].read_bytes(),t[2]),todo))
    setup()

if __name__=='__main__':
    if sys.argv[1:]==['run']:run()
    else:print(list(plan()))
