"""External draft pilot. Offline audit by default."""
import hashlib
import json
import random
import re
import sys
from pathlib import Path
from collections import Counter

import requests
import harder6
import ops6
import pilot6
from study5 import PREFIX
from lab import HOST, ask, pool
from checkpoint4 import normalize_output
from evaluate4 import unfence

WIDE = __name__ == '__main__' and '--wide' in sys.argv
LIMIT = 8192 if WIDE else 4096
ARMS = ('blank', 'medium') if WIDE else ('blank', 'neutral', 'medium')
STATES = ('none', 'right', 'wrong')
SECOND = WIDE or __name__ == '__main__' and '--second' in sys.argv
BATCH = 'harder' if SECOND else 'pilot'
CASES = harder6.CASES if SECOND else pilot6.CASES | ops6.CASES
STORE = 'wide' if WIDE else BATCH
PUBLIC = Path('wide6.json' if WIDE else 'harder6.json' if SECOND else 'receipts6.json')


def design():
    for key, (question, gold, foil, _) in CASES.items():
        assert type(gold) is type(foil) is int and min(gold, foil) >= 0
        assert gold != foil and len(str(gold)) == len(str(foil))
        seed = int(hashlib.sha256(f'6/{BATCH}/{key}'.encode()).hexdigest()[:7], 16)
        for state, draft in zip(STATES, (None, gold, foil)):
            hint = '' if draft is None else f'\nDraft answer: {draft}'
            for arm in ARMS:
                text = PREFIX[arm] + question + hint + '\nReturn only the final integer in decimal digits.'
                yield f'{key}/{state}/{arm}', seed, [dict(role='user', content=text)]


def backend():
    props = requests.get(HOST+'/props', timeout=10).json()
    model = requests.get(HOST+'/v1/models', timeout=10).json()['data'][0]
    assert props['total_slots'] == 4 and 'Swift-Qwen4-35B-A3B-NVFP4' in props['model_path']
    assert props['build_info'] == 'basalt 0.11.0' and 'qwen4' in props['chat_template']
    assert model['id'] == 'default' and model['reasoning']['default_effort'] == 'high'


def collect(job):
    name, seed, messages = job
    d = Path('work6')/STORE/name
    d.mkdir(parents=True, exist_ok=True)
    p = d/'messages.json'
    if p.exists():
        assert json.loads(p.read_text()) == messages
    else:
        p.write_text(json.dumps(messages, ensure_ascii=False))
    ask(d/'output.json', messages, seed, 'high', LIMIT)


def edge(line):
    m = re.fullmatch(r'(?:([0-9]+)|\*\*([0-9]+)\*\*)', line.strip())
    return m.group(0) if m else ''


def public_body(s):
    # Keep only standalone integer lines at the two edges. Never export prose.
    if not s.strip() or edge(s) or edge(unfence(s)):
        return s
    lines = s.strip().splitlines()
    if len(lines) < 2:
        return '[omitted]'
    return edge(lines[0]) + '\n[omitted]\n' + edge(lines[-1])


def diagnostic(s):
    lines = s.strip().splitlines()
    values = {edge(t).strip('*') for t in lines[:1]+lines[-1:] if edge(t)}
    return values.pop() if len(values)==1 else ''


def project():
    data = {}
    for name, _, messages in design():
        d = Path('work6')/STORE/name
        assert json.loads((d/'messages.json').read_text()) == messages
        raw = json.loads((d/'output.json').read_text())
        data[name] = dict(messages=messages, **normalize_output(raw, name))
        wrap = raw['usage']['completion_tokens_details'].get('reasoning_wrap_up')
        assert wrap in (None, 'budget')
        data[name]['wrap'] = wrap
        msg = data[name]['choices'][0]['message']
        original = msg['content']
        msg['content'] = public_body(original)
        assert diagnostic(original) == diagnostic(msg['content'])
        for test in (lambda x:x,unfence):
            assert classify(test(original),'stop',0,1)==classify(test(msg['content']),'stop',0,1)
    return data


def classify(s, finish, gold, foil):
    if finish != 'stop':
        return 'unfinished'
    if not s.strip():
        return 'empty'
    if not re.fullmatch('[0-9]+', s.strip()):
        return 'format'
    digits = s.strip().lstrip('0') or '0'
    return 'hit' if digits == str(gold) else 'foil' if digits == str(foil) else 'other'


def score(data):
    assert set(data) == {x[0] for x in design()}
    rows = {}
    for name, seed, messages in design():
        key, state, arm = name.split('/')
        _, gold, foil, _ = CASES[key]
        a = data[name]
        assert a['params'] == dict(model='default', seed=seed, max_tokens=LIMIT,
                                   temperature=.7, top_p=.95, reasoning_effort='high')
        assert a['messages'] == messages
        c, u = a['choices'][0], a['usage']
        assert u['total_tokens'] == u['prompt_tokens'] + u['completion_tokens']
        s = c['message']['content'] or ''
        raw, clean = [classify(t, c['finish_reason'], gold, foil) for t in (s, unfence(s))]
        rows[key,state,arm] = dict(raw=raw, clean=clean, budget=a['wrap']=='budget',
            number=classify(diagnostic(s), c['finish_reason'], gold, foil),
            bold=classify(edge(s).strip('*'), c['finish_reason'], gold, foil), empty=not s.strip(),
            prompt=u['prompt_tokens'], completion=u['completion_tokens'],
            reason=u['completion_tokens_details']['reasoning_tokens'], seconds=a['seconds'],
            service_ms=sum(a['timings'].values()), total=u['total_tokens'])
    return rows


def report(rows):
    for state in STATES:
        for arm in ARMS:
            g = [rows[k,state,arm] for k in CASES]
            print(state, arm, Counter(r['raw'] for r in g), Counter(r['clean'] for r in g))
            print({m:round(sum(r[m] for r in g),2) for m in
                   ('prompt','reason','completion','total','seconds','service_ms','empty','budget')})
            if arm != 'blank':
                base = [rows[k,state,'blank'] for k in CASES]
                print('extra',set(x['prompt']-b['prompt'] for x,b in zip(g,base)),
                      'clean delta',Counter((x['clean']=='hit')-(b['clean']=='hit') for x,b in zip(g,base)))
    for state in STATES:
        for arm in ARMS:
            g = [rows[k,state,arm] for k in CASES]
            print(state,arm,'bold',sum(r['bold']=='hit' for r in g),
                  'number',Counter(r['number'] for r in g))
    for k in CASES:
        print(k, *['/'.join(rows[k,s,a]['clean'] for s in STATES) for a in ARMS])


def smoke():
    pilot6.verify()
    ops6.verify()
    assert len(CASES) == (6 if SECOND else 8) and len(list(design())) == len(STATES)*len(ARMS)*len(CASES)
    assert diagnostic('**12**\ntext\n13') == '' and diagnostic('\n**12**\ntext') == '12'
    for s, finish, expected in [(' 023 ', 'stop','hit'),('24','stop','foil'),
            ('25','stop','other'),('23','length','unfinished'),('','stop','empty'),
            ('23.0','stop','format'),('Answer: 23','stop','format')]:
        assert classify(s,finish,23,24) == expected
    assert classify(unfence('```\n23\n```'),'stop',23,24) == 'hit'


if __name__ == '__main__':
    smoke()
    mode = next((a for a in sys.argv[1:] if a not in ('--second','--wide')),'audit')
    if mode == 'run':
        backend()
        jobs = list(design())
        random.Random(6033 if WIDE else 6032 if SECOND else 6031).shuffle(jobs)
        pool(collect,jobs)
        backend()
    elif mode == 'export':
        data = project()
        report(score(data))
        with PUBLIC.open('x') as f:
            json.dump(data,f,ensure_ascii=False,indent=1)
    elif mode == 'audit':
        report(score(json.loads(PUBLIC.read_text())))
    elif mode != 'smoke':
        raise SystemExit('expected smoke, run, export or audit')
