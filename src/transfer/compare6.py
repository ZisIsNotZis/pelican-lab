"""Check historical budget flags, then compare all three pilot collections."""
import json
from collections import Counter
from pathlib import Path
from study6 import diagnostic, classify, unfence, PUBLIC, CASES, ARMS, STATES
import harder6


def history():
    old = json.loads(Path('budget6.json').read_text())
    from evaluate4 import rows
    counts = Counter()
    flagged = Counter()
    matched = set()
    for r in rows():
        key = r['split'], r['effort'], r['key']
        counts[key] += 1
        p = 'work4/' + '/'.join(r[k] for k in ('domain','id','effort','key','seed')) + '/output.json'
        if p in old:
            assert old[p] == r['reason'] == 3072
            flagged[key] += 1
            matched.add(p)
    assert matched == set(old) and sum(counts.values()) == 310
    for key in sorted(counts):
        print(*key, flagged[key], '/', counts[key])


def compare():
    prev = {}
    for path, cases, arms in [(PUBLIC, CASES, ARMS),
                               (Path('harder6.json'), harder6.CASES, ARMS),
                               (Path('wide6.json'), harder6.CASES, ('blank','medium'))]:
        data = json.loads(path.read_text())
        for arm in arms:
            stats = Counter()
            for key, (_, gold, foil, _) in cases.items():
                cells = []
                for state in STATES:
                    name = f'{key}/{state}/{arm}'
                    a = data[name]
                    if path.name == 'wide6.json':
                        assert (a['messages'], a['params']['seed']) == prev[name]
                    prev[name] = a['messages'], a['params']['seed']
                    c = a['choices'][0]
                    s = c['message']['content']
                    number = diagnostic(s)
                    verdict = classify(number, c['finish_reason'], gold, foil)
                    u = a['usage']
                    reason = u['completion_tokens_details']['reasoning_tokens']
                    stats.update(prompt=u['prompt_tokens'], reason=reason, output=u['completion_tokens'],
                                 cost=u['total_tokens'], seconds=a['seconds'],
                                 service_ms=sum(a['timings'].values()), budget=int(a['wrap']=='budget'))
                    for m,t in [('raw',s),('clean',unfence(s)),('number',number)]:
                        hit = classify(t,c['finish_reason'],gold,foil)=='hit'
                        stats[m] += hit
                        if m == 'raw' and not hit:
                            stats['failed_tokens'] += u['total_tokens']
                    stats[state,verdict] += 1
                    cells.append(f"{number or '?'}({reason}{'*' if a['wrap'] else ''})")
                print(path.stem, arm, key, *cells)
            print(path.stem, arm, dict(stats))


if __name__ == '__main__':
    history()
    compare()
