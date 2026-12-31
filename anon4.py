from transfer import *
import re,secrets
def units(k,s):
 if k in ('screen_notice','clinic_reply','apology_letter','schedule_change'):return len(re.sub(r'[\s*#_\x60]','',s))
 return len(re.findall(r"[\w$]+(?:[’'.,:-]\w+)*",s))
if __name__=='__main__':
 file=Path('writing_ids.json');keys=json.loads(file.read_text()) if file.exists() else {}
 for p in root.glob('writing/*/*/*/*/output.json'):
  keys.setdefault(str(p),secrets.token_hex(4))
 out=Path('/tmp/pelican-writing-review');out.mkdir(exist_ok=True)
 for p,uid in keys.items():
  k=p.split('/')[2];a=json.loads(Path(p).read_text());s=a['choices'][0]['message'].get('content') or ''
  dest=out/(k+'-'+uid+'.txt')
  if not dest.exists():dest.write_text(str(units(k,s))+'\n'+s)
 tmp=file.with_suffix('.part');tmp.write_text(json.dumps(keys,indent=1));tmp.replace(file)
 print(len(keys))
