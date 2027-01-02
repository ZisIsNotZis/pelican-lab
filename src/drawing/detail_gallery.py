"""Self-contained image gallery with paired evidence and filters."""
import sys,json,zipfile
from html import escape
from pathlib import Path
from delivery_only import audit as delivery_audit,plan as delivery_plan,file as datafile
from detail_pairs import audit,plan,GROUPS,ROOT

HEAD="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>多画了什么？</title><style>body{max-width:1000px;margin:auto;padding:1rem;background:#f3f5f2;color:#132f38;font:16px/1.6 system-ui}nav{position:sticky;top:0;background:#f3f5f2;padding:8px 0}select{font:inherit;padding:5px}article{background:white;padding:1rem;margin:14px 0}section{display:grid;grid-template-columns:1fr 1fr;gap:10px}img{width:100%;height:auto}strong{color:#086456}summary{cursor:pointer}h2{font-size:1.1rem}small{font-size:.9rem}p{overflow-wrap:anywhere}</style>
<h1>多画了什么？</h1><p>同一题，同一种子。左边是原题，右边在题前加 Be meticulous。盲评时两次调换顺序，两次同选一幅才算胜。联评依次问细节、结构、交付，单问只比较交付。点击图片放大。评委理由中的编号按各自展示顺序读取。</p>
<nav><select id="pick" aria-label="选择比较"><option value="all">全部作品</option><option value="repeat">两种问法都稳定选细致句</option><option value="change">交付判断类别改变</option><option value="cost">细节胜，结构或交付负</option><option value="gain">细节与交付都胜</option><option value="uncertain">交付结论不稳定</option></select> <select id="grp" aria-label="选择题组"><option value="all">全部题组</option>"""
END="""<script>
const p=document.querySelector('#pick'),g=document.querySelector('#grp');
function filterRows(){let n=0;for(const a of document.querySelectorAll('article')){a.hidden=!(a.classList.contains(p.value)&&a.classList.contains(g.value));if(!a.hidden)n++}document.querySelector('output').textContent=n+' 对'}
p.onchange=g.onchange=filterRows;filterRows()
</script></html>"""
def build(jobs,rows):
    results=audit(jobs,rows)
    other=json.loads(datafile('pairs28.json').read_text())
    separate=delivery_audit(delivery_plan(),other)
    singles={(r['job']['group'],r['job']['n'],r['job']['pos']):r['rating']['answer'] for r in other}
    votes={(r['job']['group'],r['job']['n'],r['job']['pos']):r['rating']['answer'] for r in rows}
    labels=dict(win='细致句胜',loss='原题胜',tie='双平',position='两次选同一位置',one_tie='一次平',invalid='缺测')
    html=[HEAD]+[f'<option value="{name}">{label}</option>' for name,label,_ in GROUPS]+['</select> <output>70 对</output></nav>']
    files={}
    for name,label,size in GROUPS:
        path=Path(name+'.zip')
        with zipfile.ZipFile(path if path.exists() else ROOT/'galleries'/path) as z:
            by={(r['n'],r['cue']):r for r in json.loads(z.read('rows.json')) if r['effort']=='none'}
            for n in sorted({n for n,k in by}):
                res=results[name,n//size,n]
                classes=['all',name]
                solo=separate[name,n//size,n][2]
                if solo==res[2]=='win':classes.append('repeat')
                if solo!=res[2]:classes.append('change')
                if res[0]=='win' and 'loss' in res[1:]:classes.append('cost')
                if res[0]==res[2]=='win':classes.append('gain')
                if res[2] in ('position','one_tie','invalid'):classes.append('uncertain')
                task=escape(by[n,'blank']['user'])
                html.append(f'<article class="{" ".join(classes)}"><h2>{label} · {task}</h2><section>')
                for k,title in [('blank','原题'),('en','Be meticulous')]:
                    r=by[n,k]
                    filename=f'{name}-{n}-{k}.png'
                    files[filename]=z.read(r.get('blind',r['image']))
                    html.append(f"""<div>{title} · {r['output']-r['reason']} token<a href="{filename}"><img loading="lazy" src="{filename}" alt="{task}"></a></div>""")
                html.append('</section><strong>'+' · '.join(f'{t} {labels[v]}' for t,v in zip(['细节','结构','联评交付','单问交付'],res+[solo]))+'</strong>')
                for pos,order in [(2,'原题在前'),(1,'细致句在前')]:
                    a=votes[name,n,pos]
                    html.append(f'<details><summary>{order}的评审依据</summary><p>联评 {escape(str(a))}</p><p>单问 {escape(str(singles[name,n,pos]))}</p></details>')
                html.append('</article>')
    files['index.html']=(''.join(html)+END).encode()
    return files

if __name__=='__main__':
    flat=Path('pairs26.json').exists()
    path=Path('details.zip') if flat else ROOT/'galleries/details.zip'
    data=Path('pairs26.json') if flat else ROOT/'data/drawing/pairs26.json'
    files=build(plan(),json.loads(data.read_text()))
    if 'write' in sys.argv:
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
            for name,raw in files.items():z.writestr(name,raw)
    with zipfile.ZipFile(path) as z:
        assert len(z.namelist())==len(files)==141 and all(z.read(k)==v for k,v in files.items())
