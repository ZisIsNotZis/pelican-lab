"""Read only completed blind scores. No generation or network access."""
from collections import Counter
from hashlib import sha256
from statistics import mean
import json
from relations import CUES,TASKS,STORE,plan,directory,message,parse

def expected(task):
    return {'pb':(1,1,'riding','pelican','bicycle'),
            'bp':(1,1,'riding','bicycle','pelican'),
            'pp':(2,0,'riding','pelican','pelican'),
            'bb':(0,2,'riding','bicycle','bicycle'),
            'fg':(1,1,'fighting','none','none')}[task]

def code(j):
    a=j['action']
    return (j['pelicans'],j['bicycles'],a,
            j['rider'] if a=='riding' else 'none', j['mount'] if a=='riding' else 'none')

def read_raw():
    data=[]
    def load(f):
        return json.loads(f.read_text())
    for job in plan():
        d=STORE/directory(job)
        task,arm=job[3][:2],job[3][2:]
        assert load(d/'messages.json')==[dict(role='system',content='Return only SVG.'),dict(role='user',content=message(job))]
        a=load(d/'output.json')
        assert a['params']['seed']==job[1]
        image=d/'image.png'
        score=[]
        usage=[]
        for i in range(2 if image.exists() else 0):
            j=load(d/f'judge{i}.json')
            score.append(parse(j))
            usage.append(j['usage']['total_tokens'])
        data.append(dict(task=task,arm=arm,block=int(job[0][-1]),seed=job[1],scores=score,
                         image=sha256(image.read_bytes()).hexdigest() if image.exists() else None,
                         output=a['usage']['completion_tokens'],input=a['usage']['prompt_tokens'],
                         seconds=a['seconds'],finish=a['choices'][0]['finish_reason'],judge_tokens=usage))
    return data

def verdict(r):
    labels=list(map(code,r['scores']))
    if not labels:return 'invalid'
    if labels[0]!=labels[1]:return 'disagree'
    return next((t for t in TASKS if expected(t)==labels[0]),'other')

def summary(data):
    assert len(data)==45
    original=[r for r in data if r['block']!=2]
    complete=[r for r in original if r['scores']]
    print('main valid',len(complete),'role agreement',
          sum(code(r['scores'][0])[2:]==code(r['scores'][1])[2:] for r in complete))
    for task in TASKS:
        for arm in CUES:
            rs=sorted([r for r in data if (r['task'],r['arm'])==(task,arm)],key=lambda x:x['block'])
            assert [r['block'] for r in rs]==[0,1,2]
            print(task,arm,[verdict(r) for r in rs],[r['output'] for r in rs])
    for arm in CUES:
        rs=[r for r in original if r['arm']==arm]
        print(arm,'correct',sum(verdict(r)==r['task'] for r in rs),'recognized',Counter(verdict(r) for r in rs),
              'mean output',mean(r['output'] for r in rs),'craft on valid',
              [round(mean(dim),2) for dim in zip(*(j['scores'] for r in rs for j in r['scores'] if j['scores'] is not None))])
    groups={(r['task'],r['arm'],r['block']):r for r in data}
    print('replay equality and decoded label equality',
          Counter((r['image']==groups[r['task'],r['arm'],0]['image'],verdict(r)==verdict(groups[r['task'],r['arm'],0])) for r in data if r['block']==2))
    print('stops',Counter(r['finish'] for r in data),'total tokens',sum(r['input']+r['output']+sum(r['judge_tokens']) for r in data))

if __name__=='__main__':
    import zipfile,sys
    from pathlib import Path
    with zipfile.ZipFile(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'galleries/relations.zip') as z:
        data=json.loads(z.read('records.json'))
        for r in data:
            if r['image']:assert sha256(z.read(r['image_path'])).hexdigest()==r['image']
        summary(data)
        for t in TASKS:
            print(t,Counter((r['audit']['action'],r['audit']['rider'],r['audit']['mount']) for r in data if r['task']==t and r['image']))
