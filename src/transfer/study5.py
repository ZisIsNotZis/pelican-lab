"""Frozen JSON-object transfer experiment. Offline scoring is the default."""
import hashlib, json, random, sys
from pathlib import Path
from decimal import Decimal
from scipy.stats import binomtest
import plans5, records5, rules5
from prefix4 import prefixes
from evaluate4 import unfence
from lab import ask, pool
from checkpoint4 import normalize_output

PREFIX = dict(blank='', neutral='The blue notebook is on the wooden table. The table is by the window. The window looks out onto a quiet street.\n',
              medium=prefixes['medium'], private=prefixes['private'])
DOMAINS = dict(records=records5.CASES, rules=rules5.CASES, plans=plans5.CASES)
PUBLIC = Path('receipts5.json')

def design():
    for domain, cases in DOMAINS.items():
        assert len(cases) == 6
        for key, (task, gold) in cases.items():
            seed = int(hashlib.sha256(f'5/{domain}/{key}'.encode()).hexdigest()[:7],16)
            for arm, prefix in PREFIX.items():
                yield f'{domain}/{key}/{arm}', seed, [dict(role='user',content=prefix+task)], gold

def collect(job):
    name, seed, messages, _ = job
    d = Path('work5')/name
    d.mkdir(exist_ok=True, parents=True)
    p = d/'messages.json'
    if p.exists():
        assert json.loads(p.read_text()) == messages
    else:
        p.write_text(json.dumps(messages,ensure_ascii=False))
    ask(d/'output.json',messages,seed,'high',4096)

def project():
    out = {}
    for name, _, messages, _ in design():
        d = Path('work5')/name
        assert json.loads((d/'messages.json').read_text()) == messages
        out[name] = dict(messages=messages, **normalize_output(json.loads((d/'output.json').read_text()),name))
    return out

def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('duplicate key')
    return dict(pairs)

def reject(s):
    raise ValueError(s)

def parse(s):
    try:
        return json.loads(s, object_pairs_hook=unique, parse_float=Decimal, parse_constant=reject)
    except (ValueError, RecursionError, ArithmeticError):
        return None

def equal(a,b):
    if type(b) is int:
        return type(a) in (int,Decimal) and a == b
    if type(a) != type(b):
        return False
    if isinstance(b,dict):
        return a.keys()==b.keys() and all(equal(a[k],v) for k,v in b.items())
    if isinstance(b,list):
        return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b

def score(data):
    assert set(data)=={n for n,*_ in design()} and len(data)==72
    rows=[]
    for name,seed,messages,gold in design():
        domain,key,arm=name.split('/')
        a=data[name]
        assert a['messages']==messages
        assert a['params']==dict(model='default',temperature=.7,top_p=.95,max_tokens=4096,seed=seed,reasoning_effort='high')
        c=a['choices'][0]
        s=c['message']['content'] or ''
        u=a['usage']
        ok=c['finish_reason']=='stop'
        raw,clean=parse(s),parse(unfence(s))
        assert u['total_tokens']==u['prompt_tokens']+u['completion_tokens']
        rows.append(dict(domain=domain,id=key,arm=arm,task=DOMAINS[domain][key][0],gold=gold,
                         output=s,strict=ok and equal(raw,gold),clean=ok and equal(clean,gold),
                         parsed=isinstance(raw,dict),object_after=isinstance(clean,dict),
                         prompt=u['prompt_tokens'],reason=u['completion_tokens_details']['reasoning_tokens'],
                         completion=u['completion_tokens'],seconds=a['seconds'],finish=c['finish_reason'],
                         service_ms=a['timings']['prompt_ms']+a['timings']['predicted_ms']))
    return rows

def report(rows):
    arms={k:[r for r in rows if r['arm']==k] for k in PREFIX}
    for k,g in arms.items():
        print(k,'extra',set(r['prompt']-b['prompt'] for r,b in zip(g,arms['blank'])))
        print({m:round(sum(r[m] for r in g),2) for m in ('strict','clean','parsed','object_after','prompt','reason','completion','seconds','service_ms')})
        print('empty',sum(not r['output'].strip() for r in g),'unfinished',sum(r['finish']!='stop' for r in g))
        print('failed tokens',sum(r['prompt']+r['completion'] for r in g if not r['strict']))
        for d in DOMAINS:
            print(d,*[sum(r[m] for r in g if r['domain']==d) for m in ('strict','clean')])
        for base in (['blank','neutral'] if k=='medium' else ['blank']):
            for m in ('strict','clean'):
                delta=[r[m]-b[m] for r,b in zip(g,arms[base])]
                w,l=delta.count(1),delta.count(-1)
                print(m,base,w,l,binomtest(w,w+l,alternative='greater').pvalue if w+l else 1)
        print('clean failures',[r['id'] for r in g if not r['clean']])

def smoke():
    plans5.check_answers()
    assert len(list(design()))==72
    for _,_,_,gold in design():
        assert equal(parse(json.dumps(gold)),gold)
    assert not equal(parse('{"x":true}'),{'x':1})
    assert parse('{"x":1,"x":1}') is None and parse('{"x":NaN}') is None
    assert equal(parse(unfence('```json\n{"x":1.0}\n```')),{'x':1})
    assert parse(unfence('extra\n```json\n{}\n```')) is None

if __name__=='__main__':
    smoke()
    mode=sys.argv[1] if len(sys.argv)>1 else 'audit'
    if mode=='run':
        jobs=list(design())
        random.Random(51017).shuffle(jobs)
        pool(collect,jobs)
    elif mode=='export':
        data=project()
        report(score(data))
        with PUBLIC.open('x') as f:
            json.dump(data,f,ensure_ascii=False,indent=1)
    elif mode=='audit':
        report(score(json.loads(PUBLIC.read_text())))
    elif mode!='smoke':
        raise SystemExit('expected smoke, run, export or audit')
