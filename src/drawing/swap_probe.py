"""Color reversal on all counter-conventional support prompts."""
import random,sys
import support_probe as source
from support_probe import FAMILIES,CUES,base
STORE=base.ROOT/'private/art24'
def swap(s):
    return s.replace('red ','TEMP ').replace('blue ','red ').replace('TEMP ','blue ')
TASKS=[(swap(t),'blue' if color=='red' else 'red') for t,color in source.TASKS]
def plan():
    rows=[dict(r,user=swap(r['user'])) for r in source.plan() if r['n']%4>=2]
    random.Random(2401).shuffle(rows)
    return rows
def question(n):return source.question(n).replace(source.TASKS[n][0],TASKS[n][0])
def folder(r):return STORE/'second'/source.folder(r).name
if __name__=='__main__':
    for k in ('STORE','CUES','TASKS','plan','folder','question'):setattr(base,k,globals()[k])
    if sys.argv[1:] in (['check'],['run']):base.run(sys.argv[1],suffix=True)
