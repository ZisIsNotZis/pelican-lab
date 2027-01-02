"""Export the first relation pilot. Original SVG and reasoning remain private."""
import csv, json, random, zipfile, re
from html import escape
from pathlib import Path
from relations import TASKS,STORE,ROOT,plan,directory,JUDGE
from relation_scores import read_raw,verdict

def publish():
    data=read_raw()
    paths=[STORE/directory(j) for j in plan()]
    indices=[i for i,r in enumerate(data) if r['image']]
    random.Random(859151).shuffle(indices)
    with (STORE/'anon/a.csv').open() as f:
        audit={int(r['id']):r for r in csv.DictReader(f)}
    assert len(indices)==len(audit)==44
    for i,idx in enumerate(indices):
        assert (paths[idx]/'image.png').read_bytes()==(STORE/f'anon/{i:02}.png').read_bytes() or (paths[idx]/'blind.png').read_bytes()==(STORE/f'anon/{i:02}.png').read_bytes()
        data[idx]['audit']=audit[i]
    body=['''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>谁在骑谁？</title><style>body{margin:auto;max-width:1160px;padding:1rem;font:16px/1.6 system-ui;background:#f6f4ef;color:#193932}nav{display:flex;flex-wrap:wrap;gap:1em}a{color:#05685e}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px}article{background:white;padding:14px;border-radius:10px;overflow-wrap:anywhere}img{width:100%;display:block}summary{cursor:pointer}small{color:#53645f}</style>
<h1>谁在骑谁？</h1><p>第十五轮 · 每行依次是原题、中性句、细致提示。独立样本使用两个种子，最后一行重发第一组请求。点击图片查看原件。</p>
<p>Qwen 评委只看去字图，Luna 独立匿名核查。双评不一致时保留分歧。动作判断未达校准线，不能据此选冠军。四项分数依次为主体可辨性、空间、构图、完成度，各 0–4。</p>''']
    titles=dict(pb='鹈鹕骑车',bp='车骑鹈鹕',pp='鹈鹕骑鹈鹕',bb='车骑车',fg='鹈鹕与车打架',other='其他或不明',invalid='未成图',disagree='两次判断不同')
    body.append('<nav>'+''.join(f'<a href="#{k}">{titles[k]}</a>' for k in TASKS)+'</nav>')
    with zipfile.ZipFile(ROOT/'galleries/relations.zip','w',zipfile.ZIP_DEFLATED) as z:
        for task in ['bp','pb','pp','bb','fg']:
            body.append(f'<h2 id="{task}">{titles[task]} · {TASKS[task]}</h2>')
            for block in range(3):
                body.append(f'<h3>{["种子 81013","种子 82129","重发 81013"][block]}</h3><section>')
                for arm,label in [('blank','原题'),('neutral','It.'),('trim','Be meticulous')]:
                    idx=next(i for i,r in enumerate(data) if (r['task'],r['arm'],r['block'])==(task,arm,block))
                    r=data[idx]
                    body.append(f'<article><b>{label}</b> · {r["output"]} token')
                    if r['image']:
                        for name in ['image','blind']:
                            file=paths[idx]/(name+'.png')
                            if file.exists():
                                dest=f'{name}/{idx}.png'
                                z.write(file,dest)
                                r[name+'_path']=dest
                                if name=='image':body.append(f'<a href="{dest}"><img alt="{task} {label}" src="{dest}"></a>')
                                else:body.append(f'<a href="{dest}">评委所见</a>')
                        body.append(f'<p>双评 · {titles[verdict(r)]}</p><details><summary>看证据与分歧</summary>')
                        for j in [*r['scores'],r['audit']]:
                            info={k:v for k,v in j.items() if k not in ('note','evidence','id')}
                            body.append('<p>'+escape(j.get('note',j.get('evidence','')))+'</p><small>'+escape(json.dumps(info))+'</small>')
                        body.append('</details>')
                    else:body.append('<p>未成图 · XML 属性重复</p>')
                    body.append('</article>')
                body.append('</section>')
        raw=json.dumps(data,ensure_ascii=False)
        assert not re.search(r'192\.168\.|Bearer |/home/|https?://',raw,re.I)
        z.writestr('records.json',raw)
        z.writestr('judge.txt',JUDGE)
        z.writestr('index.html',''.join(body)+'</html>')
if __name__=='__main__':publish()
