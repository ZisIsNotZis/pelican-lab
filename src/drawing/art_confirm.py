"""Independent confirmation. Run check before explicitly requesting run."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from art_screen import P, prepare, jobs, generate, score, requests, HOST

seeds = list(range(41003,42303,100))
keys = 'blank plain thorough careful'
P['careful'] = 'Be careful.\n'
comparisons = [('verify',s,'none',k,ref) for s in seeds
               for k in ('thorough','careful') for ref in ('blank','plain')]

if __name__ == '__main__':
    prepare(Path('art11'),keys,[0,4,4,4])
    if sys.argv[1:] != ['run']:
        sys.exit()
    for fn,batch in [(generate,list(jobs('verify',seeds,keys,'none',16384))), (score,comparisons)]:
        slots = requests.get(HOST+'/slots',timeout=10).json()
        workers = max(1,sum(not slot['is_processing'] for slot in slots))
        with ThreadPoolExecutor(workers) as ex:
            list(ex.map(fn,batch))
