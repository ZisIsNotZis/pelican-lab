"""Reconcile all cross-task cost totals from public receipts without generation."""
import json
from pathlib import Path
from zipfile import ZipFile

def all_inputs():
    with ZipFile('checkpoint.zip') as z:
        yield 'four', [json.loads(z.read(n)) for n in z.namelist()
                       if n.startswith('work4/') and n.endswith('/output.json')]
    for f in ['receipts5','receipts6','harder6','wide6','receipts7','receipts8','receipts9']:
        yield f, list(json.loads(Path(f+'.json').read_text()).values())


def totals(group):
    u = [a['usage'] for a in group]
    assert all(r['prompt_tokens']+r['completion_tokens']==r['total_tokens'] for r in u)
    return [len(u),sum(r['prompt_tokens'] for r in u),
            sum(r['completion_tokens_details']['reasoning_tokens'] for r in u),
            sum(r['completion_tokens'] for r in u),sum(r['total_tokens'] for r in u),
            round(sum(a['seconds'] for a in group),2),
            round(sum(sum(a['timings'].values()) for a in group)/1000,2)]


if __name__=='__main__':
    print('receipts input reasoning completion total client_seconds service_seconds')
    all_rows=[]
    for (k,group),expected in zip(all_inputs(),[310,72,72,54,36,800,240,288],strict=True):
        assert len(group)==expected
        print(k,*totals(group))
        all_rows.extend(group)
    print('total',*totals(all_rows))
