"""Last independent compression test. Uses the upgraded engine."""
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import art_screen as screen
from rejudge11 import check

seeds=list(range(51007,52307,100))
keys='blank filler3 trim craft'
screen.P.update(filler3='It.\n',trim='Be meticulous\n')
comparisons=[('compact',s,'none',a,b) for s in seeds
             for a,b in [('trim','blank'),('trim','filler3'),('craft','blank'),('trim','craft')]]
if __name__=='__main__':
    screen.backend=check
    screen.prepare(Path('art12'),keys,[0,3,3,4])
    if sys.argv[1:]!=['run']:sys.exit()
    for fn,batch in [(screen.generate,list(screen.jobs('compact',seeds,keys,'none',16384))),
                     (screen.score,comparisons)]:
        check()
        slots=screen.requests.get(screen.HOST+'/slots',timeout=30).json()
        with ThreadPoolExecutor(max(1,sum(not slot['is_processing'] for slot in slots))) as ex:
            list(ex.map(fn,batch))
    check()
