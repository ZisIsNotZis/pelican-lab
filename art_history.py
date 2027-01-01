"""Build historical comparison rows from individual observations."""
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from html import escape

def history():
    data=json.loads(Path('prompt_evidence.json').read_text())
    groups=defaultdict(list)
    for r in data['rows']:
        if 'gap' in r:
            groups[r['input']-40,r['prefix'],r['id'].split('-')[0]].append(mean(r['gap']))
    rows=[]
    for (n,p,phase),ds in sorted(groups.items()):
        label=escape(p.strip().replace('\n',' / ') or '仅换行')
        delta=mean(ds)
        start=50+min(delta,0)/2
        color='#236b4d' if delta>0 else '#b45832'
        rows.append(f'<tr><td>+{n}</td><td>{label}</td><td>{sum(d>0 for d in ds)}/{len(ds)}</td>'
                    f'<td>{delta:+.2f}</td><td><div class="axis"><i style="left:{start}%;width:{abs(delta)/2}%;background:{color}"></i></div></td></tr>')
    return ''.join(rows)
