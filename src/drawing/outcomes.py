from compare import *
from statistics import mean,correlation,median,stdev
def read(f):return json.loads(f.read_text())
def calibration_result():
 ds=sample()
 for a,b in pairs:
  path=Path('calibration')/f'{a}-{b}'
  diff=[]
  for rev in (0,1):
   f=path/('reverse.json' if rev else 'forward.json')
   if f.exists():
    j=parse_pair(read(f));diff.append((sum(j['A'])-sum(j['B']))*(1-2*rev)*100/32)
  def oldscore(d):return mean(sum(parse(read(f))['scores'])*100/32 for f in sorted(d.glob('judge?.json')))
  print(a,b,diff,'original',oldscore(ds[a])-oldscore(ds[b]))
def records():
 for d in sorted(Path('second').iterdir()):
  if not (d/'output.json').exists():continue
  a=read(d/'output.json')
  scores=[parse(read(f)) for f in sorted(d.glob('judge?.json'))]
  points=[sum(j['scores'])*100/32 for j in scores]
  score=mean(points) if len(points)==2 else (0 if not (d/'original.svg').exists() or (d/'invalid.txt').exists() else None)
  yield d,a,scores,score
if __name__=='__main__':
 calibration_result()
 for d,a,scores,score in records():
  u=a['usage']
  print(d.name,u['prompt_tokens'],u['completion_tokens'],u['completion_tokens_details']['reasoning_tokens'],[sum(j['scores']) for j in scores],score)
