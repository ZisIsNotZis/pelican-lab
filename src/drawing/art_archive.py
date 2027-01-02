"""Build public evidence from private art runs, or re-score the downloaded gallery."""
import json, re, sys, zipfile
from pathlib import Path
from collections import defaultdict
from statistics import mean
from math import comb

def extract(number):
    import art_screen as screen
    import art_confirm as confirm
    from inference import read, parse_pair, parse, raster
    base = Path(f'art{number}')
    plan = list(confirm.comparisons)
    if number == 14:
        from combination import comparisons,texts
        plan=list(comparisons)
    if number == 13:
        from placement import comparisons,texts
        plan=list(comparisons)
    if number == 12:
        from art_compress import comparisons
        plan=list(comparisons)
    if number == 10:
        plan = [('syntax',s,'none',k,'blank') for s in screen.seeds for k in screen.keys.split()[1:]]
        plan += [('syntax',s,'none','craft','thorough') for s in screen.seeds]
    seen, images, data = {}, {}, []
    def receipt(f,seed,limit):
        a = read(f)
        assert a['params']==dict(model='default',seed=seed,temperature=.7,top_p=.95,
                                 max_tokens=limit,reasoning_effort='none',stream=False)
        assert a['choices'][0]['finish_reason']=='stop', f
        seen[str(f)] = [a['usage']['prompt_tokens'],a['usage']['completion_tokens'],a['seconds']]
        return a
    for phase,s,eff,k,ref in plan:
        stem = f'{phase}-{s}-{eff}-'
        cards,dirs = [],[]
        for key in (k,ref):
            d = base/'second'/(stem+key)
            dirs.append(d)
            f = d/'output.json'
            receipt(f,s,16384)
            if number in (13,14):
                user=texts[key]
                prompt=user.replace(screen.TASK,'[题目]') if key=='last' else user[:-len(screen.TASK)]
            else:
                prompt=screen.P[key]
                user=prompt+screen.TASK
            assert read(d/'messages.json') == [dict(role='system',content='Return only SVG.'),
                                                dict(role='user',content=user)]
            n,out,sec = seen[str(f)]
            assert n==len(read(base/'templates.json')[key]['tokens'])
            name = ''
            for file in ('image.png','blind.png'):
                if (d/file).exists():
                    path = f'images/{d.name}-{file}'
                    images[path] = (d/file).read_bytes()
                    if file=='image.png':
                        name = path
            cards.append(dict(key=key,prompt=prompt.rstrip(),image=name,tokens=n-40,output=out,
                              seconds=sec,blind=path if (d/'blind.png').exists() else ''))
        ratings = []
        for i,order in enumerate(('forward','reverse')):
            if all(c['image'] for c in cards):
                f = base/'duels'/(stem+k+'-'+ref)/(order+'.json')
                j = parse_pair(receipt(f,(70711,80621)[i],768))
                a,b = (j['B'],j['A']) if i else (j['A'],j['B'])
                mode = 'BA' if i else 'AB'
            else:
                a,b = [0]*8,[0]*8
                j = dict(reason='',confidence=0)
                mode = 'invalid'
                for idx,d in enumerate(dirs):
                    if raster(d).exists():
                        j = parse(receipt(d/f'judge{i}.json',(7133,8521)[i],512))
                        mode = 'B' if idx else 'A'
                        if idx: b = j['scores']
                        else: a = j['scores']
            assert 0<=j['confidence']<=1
            ratings.append(dict(a=a,b=b,reason=j['reason'],confidence=j['confidence'],mode=mode))
        data.append(dict(round=number,seed=s,left=cards[0],right=cards[1],ratings=ratings))
    assert set(seen)=={str(p) for p in base.glob('*/*/*.json') if 'legacy011' not in p.parts and p.name not in ('messages.json','template.json')}
    return data,images,seen

def summarize(data):
    groups = defaultdict(list)
    for row in data:
        groups[row['round'],row['left']['key'],row['right']['key']].append(row)
    for key,rows in groups.items():
        gaps,dimensions = [],[]
        for row in rows:
            ds = [[x-y for x,y in zip(j['a'],j['b'],strict=True)] for j in row['ratings']]
            assert len(ds)==2 and all(len(d)==8 for d in ds)
            gaps.append([sum(d)*100/32 for d in ds])
            if row['left']['image'] and row['right']['image']:
                dimensions.extend(ds)
        diffs=list(map(mean,gaps))
        w,l = sum(d>0 for d in diffs),sum(d<0 for d in diffs)
        p = sum(comb(w+l,i) for i in range(w,w+l+1))/2**(w+l)
        valid = [sum(bool(r[side]['image']) for r in rows) for side in ('left','right')]
        order = list(map(mean,zip(*gaps)))
        print(*key,'valid',valid,'W/L',w,l,'mean',round(mean(diffs),3),'p',round(p,5),
              'passes comparison', (w==6 if key[0]==13 else p<=.05) and mean(diffs)>=6.25 and min(order)>0 and valid[0]>=valid[1],
              'order',order,'both',sum(min(g)>0 for g in gaps),'flip',sum(x*y<0 for x,y in gaps),
              'dims',[round(mean(c),2) for c in zip(*dimensions)],
              'nonwins',[(r['seed'],d) for r,d in zip(rows,diffs) if d<=0])
    for n in sorted({r['round'] for r in data}):
        cards = {(c['key'],r['seed']):c for r in data if r['round']==n for c in [r['left'],r['right']]}
        for k in sorted({k for k,s in cards}):
            group = [c for (key,s),c in cards.items() if key==k]
            print(n,k,len(group),round(mean(c['output'] for c in group),1),round(mean(c['seconds'] for c in group),1))

def interrupted():
    from inference import read,parse_pair
    out = {}
    for f in Path('art11/legacy011').glob('*/*.json'):
        r = read(f)
        j = parse_pair(r)
        out[f.parent.name+'/'+f.name] = dict(a=j['A'],b=j['B'],reason=j['reason'],
            confidence=j['confidence'],inputs=r['usage']['prompt_tokens'],
            outputs=r['usage']['completion_tokens'],seconds=r['seconds'])
    assert len(out)==78
    return out

def sensitivity(rows,old):
    pairs = []
    for row in rows:
        if row['round']!=11:
            continue
        name = f"verify-{row['seed']}-none-{row['left']['key']}-{row['right']['key']}"
        diffs = []
        for i,order in enumerate(('forward','reverse')):
            key = name+'/'+order+'.json'
            if key not in old:
                continue
            def gap(j): return (sum(j['a'])-sum(j['b']))*100/32
            diffs.append((gap(old[key])*(-1)**i,gap(row['ratings'][i])))
        if len(diffs)==2:
            pairs.append(list(map(mean,zip(*diffs))))
    print('overlap',len(pairs),'positive both',sum(min(g)>0 for g in pairs),
          'opposite',sum(a*b<0 for a,b in pairs),'ties either',sum(a*b==0 for a,b in pairs),
          'mean absolute change',mean(abs(a-b) for a,b in pairs),
          'prior cost',sum(r['inputs']+r['outputs'] for r in old.values()))

def build():
    data,images,costs = [],{},{}
    for n in (10,11,12,13,14):
        rows,pics,usage = extract(n)
        data.extend(rows)
        images.update(pics)
        costs.update(usage)
    raw = json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')
    assert not re.search(r'192\.168\.|Bearer |/home/|https?://',raw,re.I)
    from art_history import history
    page = Path('gallery11.html').read_text().replace('__HISTORY__',history())
    assert page.count('__DATA__')==1
    with zipfile.ZipFile('pelicans.zip','w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('index.html',page.replace('__DATA__',raw))
        z.writestr('pairs.json',raw)
        z.writestr('interrupted.json',json.dumps(interrupted()))
        z.writestr('costs.json',json.dumps(costs))
        for name,pic in images.items():
            z.writestr(name,pic)
        for f in ['rubric.txt','compare.txt','DESIGN10.md','DESIGN11.md','DESIGN12.md','DESIGN13.md','DESIGN14.md','POSITION.md','TWELFTH.md','ELEVENTH.md','LANGUAGE.md','STRUCTURE.md','prompt_evidence.json','visual_a.csv','visual_b.csv']:
            z.write(f)

if __name__=='__main__':
    if sys.argv[1:]==['build']:
        build()
    with zipfile.ZipFile('pelicans.zip') as z:
        rows = json.loads(z.read('pairs.json'))
        costs = json.loads(z.read('costs.json'))
        assert len(rows)==215 and not z.testzip()
        for n in (10,11,12,13,14):
            calls = [v for k,v in costs.items() if k.startswith(f'art{n}/')]
            print(n,len(calls),list(map(sum,zip(*calls))))
        sensitivity(rows,json.loads(z.read('interrupted.json')))
        summarize(rows)
