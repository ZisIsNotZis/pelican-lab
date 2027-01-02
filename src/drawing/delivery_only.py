"""Matched readout of delivery alone versus detail/structure/delivery."""
import json,sys,re,zipfile
from collections import Counter
from pathlib import Path
import detail_pairs as old
from detail_pairs import pairs,ROOT,parse,sign,classify
from language_scores import craft

def file(name):
    return Path(name) if Path(name).exists() else ROOT/'data/drawing'/name

def plan():
    jobs=[]
    for j,pics in old.plan():
        prompt=j['prompt'].split('Judge independently:')[0]+'Judge delivery = '+j['prompt'].split('; delivery = ')[1]
        prompt=prompt.replace('structure or delivery','delivery').replace('For each use','Use').replace('detail, structure, delivery','delivery')
        jobs.append((dict(j,prompt=prompt),pics))
    return jobs

def strict(r,layout):
    color=('blue' if r['n']//4%2==0 else 'red')
    if not layout and r['n']%4<2:color='red' if color=='blue' else 'blue'
    a=r['audit']
    need=not layout or r['n']%4>=2
    if layout:
        from relation_transfer import FAMILIES
        i=r['n']//4
        if a[2:]!=list(FAMILIES[i][::1 if i%2==0 else -1]):return False
    return a[0]==color and (not need or a[1] is True) and len(r['ratings'])==2 and all(
        v.get('fulfilled') is True and v.get('lower' if layout else 'support')==color and
        (not layout or not need or v.get('contact') is True) for v in (j['answer'] for j in r['ratings']))

def audit(jobs,rows):
    prev=json.loads(file('pairs26.json').read_text())
    assert len(jobs)==len(rows)==len(prev)==140
    answers={}
    for (j,_),r,b in zip(jobs,rows,prev):
        assert j==r['job'] and j['seed']==r['rating']['seed'] and r['params']==b['params']
        assert all(j[k]==v for k,v in b['job'].items() if k!='prompt')
        answers.setdefault((j['group'],j['family'],j['n']),{})[j['pos']]=[b['rating']['answer'].get('detail'),b['rating']['answer'].get('delivery'),r['rating']['answer'].get('delivery')]
    results={k:tuple(classify([v[1][i],v[2][i]]) for i in range(3)) for k,v in answers.items()}
    print('tokens',sum(r['rating']['tokens'] for r in rows),Counter(r['finish'] for r in rows))
    print('changes',Counter((a,b) for d,a,b in results.values()))
    print('detail winners',Counter(b for d,a,b in results.values() if d=='win'))
    score={'win':1,'loss':-1}
    for mode in ('old','new','difference'):
        diffs=Counter()
        for (g,f,n),(d,a,b) in results.items():
            x,y=score.get(a,0),score.get(b,0)
            diffs[g,f]+={'old':x,'new':y,'difference':x-y}[mode]
        assert len(diffs)==26
        print(mode,sum(diffs.values()),sign(list(diffs.values())))
    checks=Counter()
    equal=Counter()
    for g,label,size in old.GROUPS:
        path=Path(g+'.zip')
        with zipfile.ZipFile(path if path.exists() else ROOT/'galleries'/path) as z:
            by={(r['n'],r['cue']):r for r in json.loads(z.read('rows.json')) if r['effort']=='none'}
        print(g,Counter(b for (name,f,n),(d,a,b) in results.items() if name==g))
        for (name,f,n),(d,a,b) in results.items():
            if name!=g:continue
            x,y=by[n,'en'],by[n,'blank']
            if craft(x)!=None and craft(x)==craft(y):equal[b]+=1
            if g in ('support','layout'):checks[strict(x,g=='layout'),strict(y,g=='layout'),b]+=1
    print('equal craft',equal,'strict',checks)
    return results

if __name__=='__main__':
    pairs.STORE=ROOT/'private/art28'
    path=file('pairs28.json')
    jobs=plan()
    if 'smoke' in sys.argv:
        print(jobs[0][0]['prompt'])
        pairs.run(jobs[:1])
        print(parse(json.loads(pairs.receipt(jobs[0][0]).read_text())))
    else:
        if 'run' in sys.argv:
            pairs.run(jobs)
            rows=[]
            for j,_ in jobs:
                a=json.loads(pairs.receipt(j).read_text())
                rows.append(dict(job=j,rating=parse(a),finish=a['choices'][0]['finish_reason'],params=a['params']))
            data=json.dumps(rows,ensure_ascii=False,indent=2)
            assert not re.search(r'192\.168\.|Bearer |/home/|https?://',data,re.I)
            path.write_text(data)
        audit(jobs,json.loads(path.read_text()))
