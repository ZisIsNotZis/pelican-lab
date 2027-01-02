"""Offline audit. The export option requires the private first three runs."""
import json,sys
from pathlib import Path
from collections import defaultdict
from statistics import mean

task='Draw a pelican riding a bicycle.'
def export():
    rows=[]
    templates={}
    for folder in ['runs','second','mechanism/second']:
        for f in sorted(Path(folder).glob('*/template.json')):
            d=f.parent
            msg=json.loads((d/'messages.json').read_text())
            a=json.loads((d/'output.json').read_text())
            rendered=json.loads(f.read_text())['prompt']
            assert msg[-1]['content'].endswith(task)
            assert msg[-1]['content'] in rendered
            prefix=msg[-1]['content'][:-len(task)]
            config=a['params']['reasoning_effort']+('-raw' if len(msg)==1 else '')
            template=rendered.replace(msg[-1]['content'],'{user}')
            assert templates.setdefault(config,template)==template
            u=a['usage']
            rows.append(dict(id=d.name,config=config,prefix=prefix,input=u['prompt_tokens'],
                output=u['completion_tokens'],reasoning=u['completion_tokens_details']['reasoning_tokens'],
                valid=(d/'image.png').exists(),stop=a['choices'][0]['finish_reason']))
    from judge import parse
    for r in rows:
        d=Path('runs')/r['id']
        if d.is_dir() and r['valid']:
            r['absolute']=[parse(json.loads(f.read_text()))['scores'] for f in sorted(d.glob('judge?.json'))]
    assert len(rows)==257
    import os
    from inference import paired
    for r in rows:
        phase,seed,eff,k=r['id'].split('-')
        if k=='blank' or phase not in ('wide','test','letter','micro','effort','trim','rep'):continue
        if phase=='rep' and k!='craft' or phase=='trim' and k!='trim': continue
        root=Path.cwd()
        try:
            if phase in ('effort','trim','rep'):os.chdir('mechanism')
            reverse=phase in ('test','letter') and k=='match'
            args=('blank',k) if reverse else (k,'blank')
            vals=paired(phase,seed,eff,*args)
            if vals is not None:r['gap']=[-v if reverse else v for v in vals]
        finally: os.chdir(root)
    Path('prompt_evidence.json').write_text(json.dumps(dict(task=task,templates=templates,rows=rows),indent=1))

if __name__=='__main__':
    if sys.argv[1:]==['export']:export()
    data=json.loads(Path('prompt_evidence.json').read_text())
    print(data['templates'])
    groups=defaultdict(list)
    for row in data['rows']:
        groups[row['config'],row['prefix']].append(row)
    for key,rs in sorted(groups.items()):
        print(key,len(rs),sum(r['valid'] for r in rs),sorted({r['input'] for r in rs}),
              round(mean(r['reasoning'] for r in rs),1),round(mean(r['output'] for r in rs),1))
