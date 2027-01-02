"""Offline position and order summaries; export uses private calls."""
import csv,hashlib,json,sys,zipfile
from html import escape
from pathlib import Path
from statistics import mean
from color_probe import classify,locate,read,ROOT
from space import plan,path

def export():
    rows=[]
    page=['''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>船能在云上方吗？</title><style>body{font:16px/1.6 system-ui;color:#173539;margin:auto;max-width:980px;padding:1rem}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:18px}img{width:100%}article{background:#f2f6f7;padding:1rem}</style>
    <h1>船能在云上方吗？</h1><p>按相同题目和种子配对。位置以红色主体相对蓝色主体计，above 在上，below 在下。判读只核对颜色高度，不代表画对了物体。</p>''']
    with zipfile.ZipFile(ROOT/'galleries/space.zip','w',zipfile.ZIP_DEFLATED) as z:
        for i,r in enumerate(plan()):
            d=path(i,r)
            a=json.loads((d/'output.json').read_text())
            assert json.loads((d/'messages.json').read_text())==[dict(role='system',content='Return only SVG.'),dict(role='user',content=r['cue']+r['task'])]
            assert a['params']['seed']==r['seed']
            r.update(id=i,params=a['params'],seconds=a['seconds'],inputs=a['usage']['prompt_tokens'],
                     output=a['usage']['completion_tokens'],stop=a['choices'][0]['finish_reason'],
                     image=None,ratings=[],pixels=[-1,-1])
            if (d/'image.png').exists():
                raw=(d/'image.png').read_bytes()
                r['image']=f'{i}.png'
                z.writestr(r['image'],raw)
                if (d/'blind.png').exists():
                    raw=(d/'blind.png').read_bytes()
                    r['blind']=f'{i}-blind.png'
                    z.writestr(r['blind'],raw)
                r['hash']=hashlib.sha256(raw).hexdigest()
                r['pixels']=locate(raw)
                for seed in (91103,92311):
                    j=json.loads((d/f"{r['hash']}-{seed}.json").read_text())
                    r['ratings'].append(dict(coords=read(j),tokens=j['usage']['total_tokens'],seconds=j['seconds'],seed=seed))
            rows.append(r)
        z.writestr('rows.json',json.dumps(rows))
        for n,r in enumerate(sorted(rows,key=lambda x:(x['pair'],x['inverted'],x['seed'],x['order'],x['cue']))):
            if n%2==0:page.append(f"<h2>{escape(r['task'])}</h2><small>{r['seed']} · 目标 {r['gold']}</small><section>")
            img=f'''<a href="{r['image']}"><img src="{r['image']}" alt="编号 {r['id']}"></a>''' if r['image'] else '未成图'
            page.append(f'''<article><b>{r['cue'] or '原题'}</b> · {r['output']} token · #{r['id']}{img}<br>程序 {classify(*r['pixels'])} · 双评 {' / '.join(classify(*j['coords']) for j in r['ratings'])}</article>''')
            if n%2:page.append('</section>')
        z.writestr('index.html',''.join(page))

def audit(file):
    with zipfile.ZipFile(file) as z:
        rows=json.loads(z.read('rows.json'))
        assert len(rows)==32 and z.testzip() is None
        audit_file=Path('objects18.csv') if Path('objects18.csv').exists() else ROOT/'data/drawing/objects18.csv'
        with audit_file.open() as f: labels={r['hash']:r for r in csv.DictReader(f)}
        assert len(labels)==len(rows)
        for i,t in enumerate(plan()):
            r=rows[i]
            assert all(r[k]==v for k,v in t.items())
            if r['image']:
                raw=z.read(r.get('blind',r['image']))
                assert hashlib.sha256(raw).hexdigest()==r['hash']
                r['audit']=labels[hashlib.sha256(z.read(r['image'])).hexdigest()[:10]]
                if 'pixels' in sys.argv:assert list(locate(raw))==r['pixels']
            r['label']=classify(*r['pixels'])
            r['correct']=r['label']==r['gold']
            r['agree']=bool(r['image']) and len(r['ratings'])==2 and all(classify(*j['coords'])==r['label'] for j in r['ratings'])
    for pair in (0,1):
        group=[r for r in rows if r['pair']==pair]
        print('anonymous check',pair,sum(r['audit']['red_position']==r['gold'] for r in group),len(group))
    print('valid',sum(bool(r['image']) for r in rows),'agree',sum(r['agree'] for r in rows),
          'disagreements',[r['id'] for r in rows if not r['agree']],'stops',set(r['stop'] for r in rows))
    for pair in (0,1,None):
        for cue in (False,True,None):
            sub=[r for r in rows if (pair is None or pair==r['pair']) and (cue is None or bool(r['cue'])==cue)]
            print('pair',pair,'cue',cue,'n',len(sub),'normal / reverse / above / below',
                  [sum(r['correct'] for r in sub if r[key]==v) for key,v in [('inverted',False),('inverted',True),('order','above'),('order','below')]],
                  'output',round(mean(r['output'] for r in sub),1))
    print('misses',[(r['id'],r['label']) for r in rows if not r['correct']])
    print('tokens',sum(r['inputs']+r['output']+sum(j['tokens'] for j in r['ratings']) for r in rows))
if __name__=='__main__':
    if 'export' in sys.argv:export()
    audit(Path('space.zip') if Path('space.zip').exists() else ROOT/'galleries/space.zip')
