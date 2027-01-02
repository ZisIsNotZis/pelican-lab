"""Independent budget interaction study. Default command is offline."""
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import count7, flow7, opt7, data7
from study6 import backend, ask, pool, PREFIX, STATES, edge, diagnostic, classify, unfence, public_body
from checkpoint4 import normalize_output

DOMAINS = dict(count=count7, flow=flow7, opt=opt7, data=data7)
CASES = {f'{d}/{k}':v for d,m in DOMAINS.items() for k,v in m.CASES.items()}
ARMS = ('blank','neutral','medium')
LIMITS = (4096,8192)
LAKE = 'There is a small blue lake near the village. A narrow road goes along the shore and ends at the old stone bridge.\n'
PUBLIC = Path('receipts7.json')


def design():
    rng = random.Random(74131)
    jobs = []
    for domain, module in DOMAINS.items():
        keys = sorted(module.CASES)
        rng.shuffle(keys)
        for i,key in enumerate(keys):
            name = f'{domain}/{key}'
            seed = int(hashlib.sha256(f'7/{name}'.encode()).hexdigest()[:7],16)
            question,gold,foil,_ = CASES[name]
            # One copy of every cell per domain, then rotate the tenth slot.
            cell = i if i < 9 else (4*list(DOMAINS).index(domain))%9
            repeat = (ARMS[cell%3],STATES[cell//3])
            for arm in ARMS:
                prefix = LAKE if arm=='neutral' and i<5 else PREFIX[arm]
                for state,draft in zip(STATES,(None,gold,foil)):
                    hint = '' if draft is None else f'\nDraft answer: {draft}'
                    text = prefix+question+hint+'\nReturn only the final integer in decimal digits.'
                    for limit in LIMITS:
                        for run in range(1+int((arm,state)==repeat)):
                            jobs.append((f'{name}/{arm}/{state}/{limit}/{run}',seed,limit,text))
    rng.shuffle(jobs)
    return jobs


def collect(job):
    key,seed,limit,text = job
    d = Path('work7')/key
    d.mkdir(exist_ok=True,parents=True)
    p = d/'messages.json'
    messages = [dict(role='user',content=text)]
    if p.exists():
        assert json.loads(p.read_text())==messages
    else:
        p.write_text(json.dumps(messages,ensure_ascii=False))
    if not (d/'output.json').exists():
        (d/'started').write_text(str(time.time()))
    ask(d/'output.json',messages,seed,'high',limit)


def measures(s,finish,gold,foil):
    return {k:classify(v,finish,gold,foil) for k,v in
            [('raw',s),('clean',unfence(s)),('bold',edge(s).strip('*')),('number',diagnostic(s))]}


def project():
    data = {}
    for key,seed,limit,text in design():
        d = Path('work7')/key
        assert json.loads((d/'messages.json').read_text())==[dict(role='user',content=text)]
        a = json.loads((d/'output.json').read_text())
        c = a['choices'][0]
        original = c['message']['content'] or ''
        short = public_body(original)
        _,gold,foil,_ = CASES[key.rsplit('/',4)[0]]
        assert measures(original,c['finish_reason'],gold,foil)==measures(short,c['finish_reason'],gold,foil)
        assert diagnostic(original)==diagnostic(short)
        c['message']['content'] = short
        result = normalize_output(a,key)
        result['wrap'] = a['usage']['completion_tokens_details'].get('reasoning_wrap_up')
        result['input_sha256'] = hashlib.sha256(text.encode()).hexdigest()
        result['start'] = float((d/'started').read_text())
        data[key] = result
    start = min(a['start'] for a in data.values())
    for a in data.values():
        a['start'] = round(a['start']-start,3)
    return data


def rows(data):
    jobs = design()
    assert set(data)=={j[0] for j in jobs}
    for key,seed,limit,text in jobs:
        domain,task,arm,state,_,run = key.split('/')
        name = domain+'/'+task
        _,gold,foil,_ = CASES[name]
        a = data[key]
        assert a['params']==dict(model='default',seed=seed,temperature=.7,top_p=.95,
                                 max_tokens=limit,reasoning_effort='high')
        assert a['input_sha256']==hashlib.sha256(text.encode()).hexdigest()
        c,u = a['choices'][0],a['usage']
        assert u['total_tokens']==u['prompt_tokens']+u['completion_tokens']
        s = c['message']['content']
        assert a['wrap'] in (None,'budget')
        yield dict(name=name,domain=domain,arm=arm,state=state,limit=limit,run=int(run),
            prompt=u['prompt_tokens'],reason=u['completion_tokens_details']['reasoning_tokens'],
            output=u['completion_tokens'],cost=u['total_tokens'],seconds=a['seconds'],
            service_ms=sum(a['timings'].values()),budget=a['wrap']=='budget',start=a['start'],
            empty=not s.strip(),finish=c['finish_reason'],value=diagnostic(s),body=s,
            lake=text.startswith(LAKE),**measures(s,c['finish_reason'],gold,foil))


def smoke():
    for m in DOMAINS.values():
        m.verify()
        assert len(m.CASES)==10
    for q,g,f,note in CASES.values():
        assert q and note and type(g) is type(f) is int and min(g,f)>=0
        assert len(str(g))==len(str(f)) and g!=f, (q,g,f)
    jobs = design()
    assert len(CASES)==40 and len(set(j[0] for j in jobs))==len(jobs)==800
    for s in ['23','**23**','**23**\nexplanation','22\ntext\n23','', 'unreadable','```\n23\n```']:
        assert measures(s,'stop',23,22)==measures(public_body(s),'stop',23,22)


if __name__=='__main__':
    smoke()
    mode = sys.argv[1] if len(sys.argv)>1 else 'audit'
    if mode=='run':
        backend()
        pool(collect, design())
        backend()
    elif mode=='export':
        data=project()
        assert len(list(rows(data)))==800
        with PUBLIC.open('x') as f:
            json.dump(data,f,ensure_ascii=False,separators=(',',':'))
    elif mode=='audit':
        from stats7 import report
        report(list(rows(json.loads(PUBLIC.read_text()))))
    elif mode!='smoke':
        raise SystemExit('expected smoke, run, export or audit')
