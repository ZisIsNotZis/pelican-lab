"""Audit language and configuration effects. Public files require only the standard library."""
import sys,json,hashlib,zipfile,re
from html import escape
from pathlib import Path
from statistics import mean
from language_probe import STORE,ROOT,TASKS,plan,folder,question,CUES
def parse(j):
    s=j['choices'][0]['message']['content']
    try:
        a=json.loads(s[s.index('{'):s.rindex('}')+1])
        if not isinstance(a,dict):raise ValueError()
    except (ValueError,TypeError):a={'invalid':True}
    return dict(answer=a,seed=j['params']['seed'],tokens=j['usage']['total_tokens'],seconds=j['seconds'])
def take(r):
    d=folder(r)
    raw=json.loads((d/'output.json').read_text())
    assert raw['params']==dict(model='default',temperature=.7,top_p=.95,seed=r['seed'],max_tokens=24576,reasoning_effort=r['effort'],stream=False)
    assert json.loads((d/'messages.json').read_text())==[dict(role='system',content=r['system']),dict(role='user',content=r['user'])]
    u=raw['usage']
    r.update(inputs=u['prompt_tokens'],output=u['completion_tokens'],reason=u['completion_tokens_details']['reasoning_tokens'],
             seconds=raw['seconds'],finish=raw['choices'][0]['finish_reason'],ratings=[],image=None)
    if (d/'image.png').exists():
        r['image']=r['key']+'.png'
        key=hashlib.sha256((d/'image.png').read_bytes()).hexdigest()[:12]
        r['anonymous']=json.loads((STORE/f"blind{r['n']%2}/counts.json").read_text())[key]
        pic=d/'image.png'
        if (d/'blind.png').exists():
            r['blind']=r['key']+'-blind.png'
            pic=d/'blind.png'
        r['hash']=hashlib.sha256(pic.read_bytes()).hexdigest()
        for i in range(2):
            r['ratings'].append(parse(json.loads((d/f"{r['hash']}-{i}.json").read_text())))
    return r
def counts(r):
    return [j['answer'].get('count') for j in r['ratings']]
def good(r):
    return counts(r)==[TASKS[r['n']][2]]*2
def craft(r):
    scores=[j['answer'].get('scores') for j in r['ratings']]
    if len(scores)==2 and all(isinstance(s,list) and len(s)==4 and all(type(x)==int and 0<=x<=4 for x in s) for s in scores):
        return mean(sum(s)*100/16 for s in scores)
    return None
def visible(r):return r['output']-r['reason']
def export():
    rows=list(map(take,plan()))
    templates=json.loads((STORE/'templates.json').read_text())
    body=['''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>画了多少，画对多少？</title><style>body{margin:auto;padding:1rem;max-width:1120px;font:16px/1.55 system-ui;background:#f7f4ec;color:#193c31}
    section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:12px}
    article{padding:1rem;background:white;overflow-wrap:anywhere}img{width:100%}summary{cursor:pointer}nav{display:flex;flex-wrap:wrap;gap:1rem}a{color:#18584b}</style>
    <h1>画了多少，画对多少？</h1><p>同一题和种子下比较提醒、消息位置与推理档。两位评委只知道数什么，不知道目标数。分歧保留原值。可见输出估计取输出减推理 token。</p><nav>''']
    names=['蜡烛','斑点','花朵','船帆','苹果','章鱼腕']
    body.extend(f'<a href="#t{i}">{name}</a>' for i,name in enumerate(names))
    body.append('</nav>')
    labels=dict(blank='原题',neutral='It.',en='Be meticulous',zh='请一丝不苟',system='英文短句放系统',long='英文长版')
    with zipfile.ZipFile(ROOT/'galleries/language.zip','w',zipfile.ZIP_DEFLATED) as z:
        for n,(task,obj,target) in enumerate(TASKS):
            body.append(f'<h2 id="t{n}">{names[n]} · {task}</h2>')
            for e in ['none','low','high']:
                body.append(f'<h3>推理档 {e}</h3><section>')
                for r in sorted([x for x in rows if x['n']==n and x['effort']==e],key=lambda r:list(CUES).index(r['cue'])):
                    body.append(f"<article><b>{labels[r['cue']]}</b> · 双评计数 {escape(str(counts(r)))} · 匿名核查 {r.get('anonymous','—')}")
                    if r['image']:
                        z.write(folder(r)/'image.png',r['image'])
                        body.append(f'''<a href="{r['image']}"><img loading="lazy" src="{r['image']}" alt="{r['key']}"></a>''')
                        if r.get('blind'):
                            z.write(folder(r)/'blind.png',r['blind'])
                            body.append(f'''<a href="{r['blind']}">去字图</a>''')
                    else:body.append('<p>未成图</p>')
                    body.append(f"<p>输入 {r['inputs']} · 推理 {r['reason']} · 可见 {visible(r)}</p><details><summary>完整题面与评审</summary>{escape(templates[r['key']]['prompt'])}")
                    for j in r['ratings']:body.append('<p>'+escape(str(j['answer']))+'</p>')
                    body.append('</details></article>')
                body.append('</section>')
        raw=json.dumps(rows,ensure_ascii=False)
        assert not re.search(r'192\.168\.|Bearer |/home/|https?://',raw,re.I)
        z.writestr('index.html',''.join(body))
        z.writestr('rows.json',raw)
        z.writestr('templates.json',json.dumps(templates))
        z.writestr('judges.json',json.dumps([question(i) for i in range(len(TASKS))]))
def summary(rows):
    valid=[r for r in rows if r['image']]
    print('valid',len(valid),'agree',sum(len(set(counts(r)))==1 and type(counts(r)[0])==int for r in valid),'craft',sum(craft(r)!=None for r in valid))
    identical=[r for r in valid if len(set(counts(r)))==1 and type(counts(r)[0])==int]
    print('same as anonymous',sum(counts(r)[0]==r['anonymous'] for r in identical),len(identical))
    print('stops',set(r['finish'] for r in rows),'tokens',sum(r['inputs']+r['output']+sum(j['tokens'] for j in r['ratings']) for r in rows))
    for e in ('none','low','high'):
        groups={a:sorted([r for r in rows if r['effort']==e and r['cue']==a],key=lambda r:r['n']) for a in CUES}
        for a,group in groups.items():
            if not group:continue
            base=groups['blank']
            matches=[(r,b) for r,b in zip(group,base) if craft(r)!=None and craft(b)!=None]
            print(e,a,'correct',sum(map(good,group)),'valid',sum(bool(r['image']) for r in group),
                  'inputs+',group[0]['inputs']-base[0]['inputs'],'reason/visible/s',
                  *[round(mean(values),1) for values in ([r['reason'] for r in group],list(map(visible,group)),[r['seconds'] for r in group])],
                  'longer',sum(visible(r)>visible(b) for r,b in zip(group,base)),
                  'craft delta',round(mean(craft(r)-craft(b) for r,b in matches),1) if matches else None,
                  'counts',list(map(counts,group)))
def audit(file):
    with zipfile.ZipFile(file) as z:
        rows=json.loads(z.read('rows.json'))
        assert z.testzip() is None and len(rows)==len(plan())
        for r,t in zip(rows,plan()):
            assert all(r[k]==v for k,v in t.items())
            if r['image']:
                assert hashlib.sha256(z.read(r.get('blind',r['image']))).hexdigest()==r['hash']
        summary(rows)
if __name__=='__main__':
    if 'export' in sys.argv:export()
    audit(Path('language.zip') if Path('language.zip').exists() else ROOT/'galleries/language.zip')
