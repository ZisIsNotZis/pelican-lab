from judge import *
P.update(line='\n',own='Own it.\n',best='Do your best.\n',self='I care.\n',neg="Don't settle.\n",pro="You're a professional.\n")
def generate(job, user_text=None, system_text='Return only SVG.'):
 phase,seed,effort,key,limit=job
 d=Path('second')/f'{phase}-{seed}-{effort}-{key}'
 d.mkdir(parents=True,exist_ok=True)
 msg=[dict(role='system',content=system_text),dict(role='user',content=user_text if user_text is not None else P[key]+TASK)]
 (d/'messages.json').write_text(json.dumps(msg))
 a=ask(d/'output.json',msg,seed,effort,limit)
 s=a['choices'][0]['message']['content'] or ''
 m=re.search(r'<svg\b.*?</svg>',s,re.S)
 if m:
  (d/'original.svg').write_text(m[0])
  try:
   render(d)
  except subprocess.CalledProcessError:
   from defusedxml.ElementTree import fromstring
   from xml.etree.ElementTree import ParseError
   try: fromstring(m[0])
   except ParseError as error:
    (d/'invalid.txt').write_text(str(error))
    return d
   raise
  if re.search(r'<(?:\w+:)?text\b',m[0],re.I):
   from defusedxml.ElementTree import fromstring
   import xml.etree.ElementTree as ET
   root=fromstring(m[0])
   for node in root.iter():
    for child in list(node):
     if child.tag.split('}')[-1]=='text':node.remove(child)
   (d/'blind.svg').write_bytes(ET.tostring(root))
   subprocess.run([sys.executable,'render.py',str(d/'blind.svg'),str(d/'blind.png')],check=True)
 print(d,a['seconds'],a['usage']['completion_tokens'],bool(m),flush=True)
 return d
def jobs(phase,seeds,keys,effort='none',limit=4096):
 for seed in seeds:
  order=keys.split()
  random.Random(seed).shuffle(order)
  for key in order:yield (phase,seed,effort,key,limit)
def run(job):
 d=generate(job)
 if not (d/'image.png').exists():return
 for i in (0,1):judge((d,i))
if __name__=='__main__':
 pool(run,jobs('wide',[1201,1297],'blank line noise own best self neg pro'))
