"""Anonymous structure checks against the public gallery."""
import csv,json,random,zipfile
from collections import defaultdict,Counter
from statistics import mean

def read(path):
    with open(path) as f: rows=list(csv.DictReader(f))
    assert len(rows)==52 and {int(r['id']) for r in rows}==set(range(52))
    return {int(r['id']):r for r in rows}

def audit():
    z=zipfile.ZipFile('pelicans.zip')
    names=sorted(n for n in z.namelist() if n.startswith('images/verify') and n.endswith('image.png'))
    assert len(names)==52
    random.Random(89155).shuffle(names)
    a,b=read('visual_a.csv'),read('visual_b.csv')
    ratings=defaultdict(list)
    for p in json.loads(z.read('pairs.json')):
        if p['round']!=11:continue
        for side,key in [('left','a'),('right','b')]:
            for r in p['ratings']:ratings[p[side]['image']].append(r[key])
    assert set(names)==set(ratings) and all(len(v)==4 for v in ratings.values())
    for field,dim in [('legs',1),('contact',3),('drive',2)]:
        counts=defaultdict(Counter)
        scores=defaultdict(list)
        for i,name in enumerate(names):
            x,y=a[i][field],b[i][field]
            assert {x,y}<={'0','1','?'}
            label=x if x==y else '?'
            counts[name.split('-')[-2]][label]+=1
            scores[label].append(mean(r[dim] for r in ratings[name]))
        print(field,dict(counts),{k:(len(v),round(mean(v),2)) for k,v in scores.items()})
        print('same clear',sum(len(scores[k]) for k in '01'),'opposite',sum({a[i][field],b[i][field]}=={'0','1'} for i in a))
    print('41403 blank',names.index('images/verify-41403-none-blank-image.png'))
if __name__=='__main__':audit()
