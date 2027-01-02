from lab import *
def render(d):
 src=d/'original.svg'
 png=d/'image.png'
 if not png.exists() and src.exists():subprocess.run([sys.executable,'render.py',str(src),str(png)],check=True)
def judge(job):
 d,i=job
 png=d/'blind.png' if (d/'blind.png').exists() else d/'image.png'
 if not png.exists():return
 content=[dict(type='text',text=Path('rubric.txt').read_text()),dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(png.read_bytes()).decode()))]
 a=ask(d/f'judge{i}.json',[dict(role='user',content=content)],(7133,8521)[i],'none',512)
 j=parse(a)
 print(d,i,sum(j['scores']),j['confidence'],flush=True)
def parse(a):
 s=a['choices'][0]['message']['content']
 j=json.loads(s[s.index('{'):s.rindex('}')+1])
 assert len(j['scores'])==8 and all(type(v)==int and 0<=v<=4 for v in j['scores'])
 return j
if __name__=='__main__':
 ds=list(Path('runs').glob(sys.argv[1] if len(sys.argv)>1 else '*'))
 pool(render,ds)
 jobs=[(d,i) for d in ds for i in range(2)]
 random.Random(912).shuffle(jobs)
 pool(judge,jobs)
