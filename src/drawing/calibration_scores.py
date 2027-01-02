"""Audit published calibration data using only the Python standard library."""
import json,sys,zipfile,csv,random
from pathlib import Path
from collections import Counter
from calibrate import STORE,ROOT,READ,JUDGE,jobs

def check_points(z):
    names=sorted(Path(n).stem for n in z.namelist() if n.endswith('.png'))
    random.Random(16283).shuffle(names)
    votes={}
    for reader in 'ab':
        rows=list(csv.DictReader(z.read(reader+'.csv').decode().splitlines()))
        assert len(rows)==len(names)==32
        for r in rows:
            key=names[int(r['id'])]
            y,l,h,radius=[float(r[k]) for k in ('torso','left','right','radius')]
            gap=(l+h)/2-y
            label='unknown' if min(y,l,h,radius)<0 else ('level' if abs(gap)<=radius/4 else 'above' if gap>0 else 'below')
            votes.setdefault(key,[]).append(label)
    assert all(len(v)==2 for v in votes.values())
    print('point controls',Counter((k[:-1],*v) for k,v in votes.items() if not k.startswith('real')))
    print('point history',Counter(tuple(v) for k,v in votes.items() if k.startswith('real')))

def export():
    records=[]
    pics={p.stem:p for p in STORE.glob('*.png')}
    assert len(pics)==32
    for key,method,i in jobs(pics):
        a=json.loads((STORE/f'{key}-{method}-{i}.json').read_text())
        assert a['params']['seed']==(91103,92311)[i]
        raw=a['choices'][0]['message']['content']
        try:
            j=json.loads(raw[raw.index('{'):raw.rindex('}')+1])
        except (ValueError,TypeError):j={'invalid':True}
        records.append(dict(id=key,method=method,rep=i,result=j,stop=a['choices'][0]['finish_reason'],
                            tokens=a['usage']['total_tokens'],seconds=a['seconds']))
    assert len(records)==94
    with zipfile.ZipFile(ROOT/'galleries/calibration.zip','w',zipfile.ZIP_DEFLATED) as z:
        for reader in 'ab':
            z.write(STORE/'points'/(reader+'.csv'),reader+'.csv')
        z.writestr('records.json',json.dumps(records))
        z.writestr('readers.json',json.dumps([READ,JUDGE]))
        for k,p in pics.items():z.write(p,k+'.png')
        from html import escape
        parts=['''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
        <title>位置与动作校准</title><style>body{font:16px/1.6 system-ui;margin:auto;max-width:950px;padding:1rem}article{display:flex;flex-wrap:wrap;align-items:center;border-top:1px solid #aaa}img{max-width:min(100%,380px)}div{flex:1;min-width:min(100%,320px);overflow-wrap:anywhere}</style>
        <h1>鸟在车上方，就一定是鸟骑车吗？</h1><p>前十五幅是程序控制图，其后是历史生成图。above / below / level 表示躯干相对轮轴的高度。点击展开每次解读。</p>''']
        for k in sorted(pics,key=lambda x:(x.startswith('real'),x)):
            parts.append(f'<article><img alt="{k}" src="{k}.png"><div><h2>{k}</h2>')
            for r in records:
                if r['id']!=k:continue
                j=r['result']
                s=' · '.join(str(j.get(t,'?')) for t in (['height','contact'] if r['method']=='position' else ['action','rider','mount']))
                parts.append(f'<details><summary>{escape(s)}</summary>{escape(str(j))}</details>')
            parts.append('</div></article>')
        z.writestr('index.html',''.join(parts))

def audit(folder):
    with zipfile.ZipFile(folder/'calibration.zip') as z:
        rows=json.loads(z.read('records.json'))
        assert len(rows)==94 and z.testzip() is None
        check_points(z)
    hist=json.loads(zipfile.ZipFile(folder/'relations.zip').read('records.json'))
    heights=Counter();contacts=Counter();actions=Counter();pairs={};real=Counter()
    for r in rows:
        j,k=r['result'],r['id']
        height=j.get('height','invalid')
        if k.startswith('real'):
            img=hist[int(k[4:])]
            real[img['task'],height,j.get('contact','invalid')]+=1
            continue
        kind=k[:-1]
        if r['method']=='action':
            actions[kind,j.get('action','invalid'),j.get('rider','invalid')]+=1
            continue
        gold={'upper':'above','lower':'below','air':'above','sky':'below','side':'level'}[kind]
        touch='yes' if kind in ('upper','lower') else 'no'
        heights[gold,height]+=1
        contacts[touch,j.get('contact','invalid')]+=1
        pairs.setdefault(k,[]).append(height)
    print('height',heights,'agreement',sum(a==b for a,b in pairs.values()))
    print('contact',contacts,'old action',actions,'history',real)
    print('tokens',sum(r['tokens'] for r in rows),'stops',Counter(r['stop'] for r in rows))
if __name__=='__main__':
    if sys.argv[1:]==['export']:export()
    audit(Path('.') if Path('calibration.zip').exists() else ROOT/'galleries')
