"""Paired descriptive contrasts. Never treat multiple rows per family as independent."""
import json,sys,zipfile
from pathlib import Path
from statistics import mean
from html import escape
from language_scores import visible,craft,ROOT
from part_scores import sign

GROUPS=[('language','数量',1),('parts','指定部件',2),('support','常规与反向',4),('layout','反向位置与承载',4)]

def build(folder):
    records=[]
    for name,label,size in GROUPS:
        with zipfile.ZipFile(folder/(name+'.zip')) as z:
            rows=json.loads(z.read('rows.json'))
        by={(r['n'],r['cue']):r for r in rows if r['effort']=='none'}
        for n in sorted({i for i,k in by}):
            a,b=by[n,'blank'],by[n,'en']
            assert b['user']=='Be meticulous\n'+a['user'] and a['seed']==b['seed']
            assert b['inputs']==a['inputs']+3
            scores=[None]*4
            if craft(a)!=None and craft(b)!=None:
                scores=[mean(j['answer']['scores'][i] for j in b['ratings'])-mean(j['answer']['scores'][i] for j in a['ratings']) for i in range(4)]
            records.append((label,n//size,a['user'],visible(b)-visible(a),scores))
    assert len(records)==70
    return records

def report(records):
    html=['''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>三个 token 改变了什么？</title>
<style>body{font:16px/1.6 system-ui;max-width:960px;margin:auto;padding:1rem;color:#14384b;background:#faf9f3}details{background:white;padding:1rem;margin:.6rem 0}summary{cursor:pointer}i{background:#087969;display:inline-block;height:12px}b{color:#a33d20}table{width:100%;text-align:right}td:first-child,th:first-child{text-align:left}</style>
<h1>三个 token 改变了什么？</h1><p>Be meticulous 对原题，固定 none 档。按对象族平均，展开看每一题。横条表示每族可见输出增加量，整行宽度代表 4000 token。工艺为两次单图评分的平均差，每项满分 4。正数偏向细致句。缺少完整数组的配对记为缺测。</p>
<p>26 族共 70 对。只比较同组两幅，评审题面随实验改变。工艺没有直接衡量是否完成任务。换色复验与其他推理档未重复计入。</p>''']
    families=[]
    for label,k in dict.fromkeys((r[0],r[1]) for r in records):
        group=[r for r in records if r[:2]==(label,k)]
        valid=[r for r in group if r[4][0]!=None]
        delta=mean(r[3] for r in group)
        scores=[mean(r[4][i] for r in valid) for i in range(4)] if valid else None
        families.append((delta,scores))
        quality=f'{sum(scores)*100/16:+.1f} 分' if scores else '缺测'
        html.append(f'<details><summary>{label} {k+1} · {delta:+.0f} token · 工艺 {quality} <br><i style="width:{abs(delta)/40:.1f}%"></i></summary>')
        for _,_,task,d,s in group:
            score=' / '.join(f'{x:+.1f}' for x in s) if s[0]!=None else '缺测'
            html.append(f'<p>{escape(task)}<br>{d:+} token · 辨识 / 几何 / 构图 / 完成度 {score}</p>')
        html.append('</details>')
    assert len(families)==26
    print('output by pair',sign([r[3] for r in records]),'by family',sign([r[0] for r in families]))
    scores=[s for d,s in families if s]
    print('usable pairs',sum(r[4][0]!=None for r in records))
    table='<table><tr><th>每族均值</th><th>提升</th><th>下降</th><th>持平</th><th>平均差</th></tr>'
    for name,d in zip(['可见 token','辨识','几何','构图','完成度','工艺 /100'],[[v for v,s in families]]+[[s[i] for s in scores] for i in range(4)]+[[sum(s)*100/16 for s in scores]]):
        w,l,p=sign(d)
        print(name,w,l,len(d)-w-l,round(mean(d),3))
        table+=f'<tr><td>{name}</td><td>{w}</td><td>{l}</td><td>{len(d)-w-l}</td><td>{mean(d):+.2f}</td></tr>'
    html.insert(1,table+'</table>')
    return ''.join(html)+'</html>'

if __name__=='__main__':
    flat=Path('layout.zip').exists()
    dest=Path('overview.html') if flat else ROOT/'docs/drawing/overview.html'
    content=report(build(Path('.') if flat else ROOT/'galleries'))
    if 'write' in sys.argv:dest.write_text(content)
    else:assert dest.read_text()==content
