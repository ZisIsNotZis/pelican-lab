"""Score only a complete, frozen screen. No API calls."""
from pathlib import Path
from statistics import mean
from collections import Counter
import os
from art_screen import keys, lengths, seeds, P, TASK
from inference import paired, read, parse_pair, pair_dirs, raster

def results():
    os.chdir('art10')
    arms = keys.split()
    totals = Counter()
    for k,n in zip(arms,lengths,strict=True):
        rows = []
        for s in seeds:
            d = Path('second')/f'syntax-{s}-none-{k}'
            a = read(d/'output.json')
            assert read(d/'messages.json') == [dict(role='system',content='Return only SVG.'),dict(role='user',content=P[k]+TASK)]
            assert a['params']['seed']==s and a['params']['reasoning_effort']=='none'
            u = a['usage']
            rows.append((raster(d).exists(),u['prompt_tokens'],u['completion_tokens'],a['seconds'],a['choices'][0]['finish_reason']))
        valid,inputs,outputs,seconds,stop = zip(*rows)
        print(k,sum(valid),set(inputs),round(mean(outputs)),round(sum(seconds),1),Counter(stop))
    for k,ref in [(k,'blank') for k in arms[1:]]+[('craft','thorough')]:
        gaps,dimensions = [],[]
        for s in seeds:
            args = ('syntax',s,'none',k,ref)
            g = paired(*args)
            assert g is not None and len(g)==2
            gaps.append(g)
            a,b,d = pair_dirs(*args)
            if raster(a).exists() and raster(b).exists():
                for i,f in enumerate(('forward','reverse')):
                    j = parse_pair(read(d/(f+'.json')))
                    dimensions.append([(x-y)*(-1)**i for x,y in zip(j['A'],j['B'])])
        print(k,ref,'paired',list(map(mean,gaps)),'mean',round(mean(map(mean,gaps)),2),
              'wins',sum(x+y>0 for x,y in gaps),'both',sum(min(g)>0 for g in gaps),
              'flip',sum(x*y<0 for x,y in gaps),'order',[round(mean(c),2) for c in zip(*gaps)],
              'dims',[round(mean(c),2) for c in zip(*dimensions)])
    for p in [*Path('second').glob('*/output.json'),*Path('second').glob('*/judge?.json'),*Path('duels').glob('*/*.json')]:
        a = read(p)
        totals.update(calls=1,seconds=a['seconds'],inputs=a['usage']['prompt_tokens'],outputs=a['usage']['completion_tokens'])
    print(totals)

if __name__=='__main__':
    results()
