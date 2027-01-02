"""Frozen paired drawing and part-count diagnostic."""
import random,sys
from pathlib import Path
import language_probe as base
STORE=base.ROOT/'private/art20'
CUES=dict(blank='',neutral='It.',en='Be meticulous',exact='Be exact')
FAMILIES=[
 ('a front-facing owl','eyes',2,3),
 ('a white bowling ball','finger holes',3,4),
 ('a side view of a bicycle','wheels',2,3),
 ('a vertical traffic signal','lamps',3,5),
 ('a front-facing car','headlights',2,1),
 ('a snowman','buttons',3,7),
 ('a single die face','pips',5,8),
 ('a pair of eyeglasses','lenses',2,4)]
TASKS=[]
for subject,part,n,m in FAMILIES:
    for count in (n,m):
        noun=part if count!=1 else 'headlight'
        text=f'Draw {subject} with {count} separate solid magenta {noun}. Use no magenta elsewhere.'
        TASKS.append((text,'magenta '+part,count))

def plan():
    jobs=[]
    for n,(text,obj,target) in enumerate(TASKS):
        for arm,cue in CUES.items():
            jobs.append(dict(key=f'{n}-none-{arm}',n=n,seed=120091+101*(n//2),effort='none',
                             cue=arm,system=base.FORMAT,user=(cue+'\n' if cue else '')+text))
    random.Random(20071).shuffle(jobs)
    return jobs

def folder(r):
    return STORE/'second'/f"count-{r['seed']}-none-{r['cue']}-{r['n']}"

if __name__=='__main__':
    base.STORE=STORE
    base.CUES=CUES
    base.TASKS=TASKS
    base.plan=plan
    base.folder=folder
    if sys.argv[1:] in (['run'],['check']):base.run(sys.argv[1],suffix=True)
