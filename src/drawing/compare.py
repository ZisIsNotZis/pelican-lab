from wave import *
from anchors import sample
pairs=[(0,1),(3,5),(6,8),(9,10),(14,12),(22,19),(20,15),(13,18),(4,4),(17,17)]
def raster(d):
 return (d/'blind.png') if (d/'blind.png').exists() else (d/'image.png')
def parse_pair(a):
 s=a['choices'][0]['message']['content']
 j=json.loads(s[s.index('{'):s.rindex('}')+1])
 assert all(len(j[k])==8 and all(type(x)==int and 0<=x<=4 for x in j[k]) for k in ['A','B'])
 return j
def pair_download(job):
 path,A,B,rev=job
 f=path/('reverse.json' if rev else 'forward.json')
 if rev:A,B=B,A
 path.mkdir(parents=True,exist_ok=True)
 prompt=Path('rubric.txt').read_text().split('Return only JSON')[0]+Path('compare.txt').read_text()
 content=[dict(type='text',text=prompt)]
 for d in (A,B):
  content.append(dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(raster(d).read_bytes()).decode())))
 a=ask(f,[dict(role='user',content=content)],(70711,80621)[rev],'none',768)
 j=parse_pair(a)
 print(f,sum(j['A'])-sum(j['B']),flush=True)
def calibration():
 ds=sample()
 tests=[(Path('calibration')/f'{a}-{b}',ds[a],ds[b],rev) for a,b in pairs for rev in (0,1)]
 random.Random(3321).shuffle(tests)
 pool(pair_download,tests)
if __name__=='__main__':calibration()
