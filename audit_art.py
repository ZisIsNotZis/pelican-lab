"""Reconstruct paired comparisons from the published gallery, without private data."""
import re
import zipfile
from collections import defaultdict
from statistics import mean

def gallery():
    with zipfile.ZipFile('third.zip') as z:
        html = z.read('third.html').decode()
        images = set(z.namelist())
    labels = dict(zip(['空题','Be meticulous.','Be concise.','It is.','Be meticulous（无句号）','It.','Be verbose.'],
                      ['blank','craft','short','plain','trim','filler3','verbose']))
    cards = {}
    for phase, seed, body in re.findall(r'<section><h3>(\w+) · (\d+)</h3>(.*?)</section>', html, re.S):
        for size, valid, label, detail in re.findall(r'<article data-n="(\d+)" data-valid="([01])"><b>(.*?)</b>(.*?)</article>', body, re.S):
            key = labels[label]
            path = f'mechanism/second/{phase}-{seed}-none-{key}/image.png'
            assert (path in images) == bool(int(valid))
            scores = {}
            for pos, opp, raw in re.findall(r'<p>([AB]) · 对手 (\w+) · 置信度 [^<]+<br>\[([0-4, ]+)\]', detail):
                pair = (opp,pos)
                if opp == 'long':  # Later extension, outside the original 81 drawings.
                    continue
                assert pair not in scores
                scores[pair] = tuple(map(int,raw.split(',')))
                assert len(scores[pair]) == 8
            ident = phase, seed, key
            assert ident not in cards
            cards[ident] = int(size), int(valid), scores
    assert len(cards) == 81 and sum(c[1] for c in cards.values()) == 80
    return cards

def pairs(cards):
    groups = defaultdict(list)
    for (phase,seed,left),(n,valid,scores) in cards.items():
        for right,pos in scores:
            if pos != 'A' or left not in ('craft','trim','short'):
                continue
            m,ok,other = cards[phase,seed,right]
            assert valid and ok
            diffs = [[x-y for x,y in zip(scores[right,a],other[left,b])]
                     for a,b in [('A','B'),('B','A')]]
            groups[phase,left,right].append((seed,n-m,diffs))
    assert sum(map(len,groups.values())) == 55
    return groups

if __name__ == '__main__':
    print('phase left right | pairs | wins | both win | opposite signs | ties in either | mean forward/reverse | longer | mean dimension deltas')
    for k,rows in pairs(gallery()).items():
        gaps = [(sum(a)*100/32,sum(b)*100/32) for _,_,(a,b) in rows]
        dims = [round(mean(col),2) for col in zip(*(d for _,_,ds in rows for d in ds))]
        print(*k,len(rows),sum(x+y>0 for x,y in gaps),sum(min(x,y)>0 for x,y in gaps),
              sum(x*y<0 for x,y in gaps),sum(x*y==0 for x,y in gaps),
              *[round(mean(col),2) for col in zip(*gaps)],sum(n>0 for _,n,_ in rows),dims)
