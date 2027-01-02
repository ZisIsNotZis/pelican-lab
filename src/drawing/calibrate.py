"""Controlled vector fixtures for the relation reader. No image or key is sent to a drawing model."""
from pathlib import Path
import base64,json,random,subprocess,sys,zipfile
from concurrent.futures import ThreadPoolExecutor
from relations import HERE,ROOT,JUDGE
STORE=ROOT/'private/art16'
READ="""Inspect the visible bird and bicycle. Ignore any text. Locate the center of the bird's torso (exclude neck, head and feet) and the line joining the two wheel hubs. Relative to that line, is the torso center above, below, or level (within about a quarter of one wheel radius)? Separately, do any visible parts of the bird and bicycle touch or overlap? Ignore ground lines and shadows. If either subject cannot be located use unclear. Return only JSON with evidence (brief visual description), height (above/below/level/unclear), contact (yes/no/unclear), confidence (0 to 1)."""
# Bird torso center and wheel hubs are both local coordinate (0,0).
def fixture(style,kind):
    bike,wing,bg=[('#b72b44','#ede6cb','#e0f5fa'),('#166b72','#ccdee4','#fff7e4'),('#5d4099','#e8c9a8','#edf6e9')][style]
    bird=f'''<g fill="#fffdf6"><path d="M-73 2L-119 -17L-103 9L-116 21Z"/>
    <ellipse rx="95" ry="48"/><path d="M43 -18 Q72 -30 66 -76 L88 -79 Q100 -14 60 16"/>
    <circle cx="77" cy="-89" r="26"/><circle cx="85" cy="-95" r="4" fill="#192c33"/>
    <path fill="#f3a635" d="M96 -90L188 -82Q127 -27 96 -75Z"/><path d="M96 -81L183 -82"/>
    <path fill="{wing}" d="M-88 -7 Q-39 -43 22 -8 Q-1 38 -88 -7Z"/></g>'''
    wheels=''
    for x in (-78,78):
        wheels+=f'<g transform="translate({x} 0)"><circle r="50" fill="none" stroke-width="6"/>'
        wheels+=''.join(f'<path d="M-49 0H49" stroke-width="1" transform="rotate({a})"/>' for a in range(0,180,30))+'</g>'
    cycle=f'''<g fill="none">{wheels}<path stroke="{bike}" stroke-width="7" d="M-78 0L-32 -58L-8 0H-78M-32 -58H49L-8 0M78 0L43 -72H65"/>
    <path stroke-width="8" d="M-48 -60H-16"/><circle cx="-8" r="12"/><path d="M-17 -12L1 12H11"/></g>'''
    # Cycle top y=-76. Bird bottom y=50. Bird top y=-117. Wheel bottom y=53.
    x,y,u,v={'upper':(0,-41,0,58),'lower':(0,77,0,-84),
             'air':(0,-135,0,128),'sky':(0,143,0,-136),'side':(-181,0,161,0)}[kind]
    scale=[1,-0.93,1.04][style]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="640">
    <rect width="640" height="640" fill="{bg}"/><g transform="translate(320 320) scale({scale} {abs(scale)})" stroke="#203348" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">
    <g transform="translate({u} {v})">{cycle}</g><g transform="translate({x} {y})">{bird}</g></g></svg>'''

def pictures():
    STORE.mkdir(exist_ok=True,parents=True)
    out={}
    for style in range(3):
        for kind in ('upper','lower','air','sky','side'):
            key=f'{kind}{style}'
            svg=STORE/(key+'.svg')
            out[key]=svg.with_suffix('.png')
            if not svg.exists() or svg.read_text()!=fixture(style,kind):
                assert not list(STORE.glob('*.json'))
                svg.write_text(fixture(style,kind))
                out[key].unlink(missing_ok=True)
            assert svg.read_text()==fixture(style,kind)
            if not out[key].exists():
                subprocess.run([sys.executable,HERE/'render.py',svg,out[key]],check=True)
    with zipfile.ZipFile(ROOT/'galleries/relations.zip') as z:
        for i,r in enumerate(json.loads(z.read('records.json'))):
            if r['task'] not in ('pb','bp') or not r['image']:continue
            k=f'real{i}'
            out[k]=STORE/(k+'.png')
            out[k].write_bytes(z.read(r.get('blind_path') or r['image_path']))
    return out

def jobs(names):
    todo=[(k,method,i) for k in names for method in ('position','action')
          if method=='position' or not k.startswith('real') for i in range(2)]
    random.Random(16171).shuffle(todo)
    return todo

def collect(pics):
    sys.path.insert(0,str(HERE.parent))
    from lab import HOST,requests,ask
    props=requests.get(HOST+'/props',timeout=20).json()
    assert props['build_info']=='basalt 0.12.0' and 'Swift-Qwen4-35B-A3B-NVFP4' in props['model_path']
    def call(job):
        key,mode,i=job
        text=READ if mode=='position' else JUDGE
        content=[dict(type='text',text=text),dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(pics[key].read_bytes()).decode()))]
        ask(STORE/f'{key}-{mode}-{i}.json',[dict(role='user',content=content)],(91103,92311)[i],'none',1024)
    slots=requests.get(HOST+'/slots',timeout=20).json()
    with ThreadPoolExecutor(max(1,sum(not s['is_processing'] for s in slots))) as ex:
        list(ex.map(call,jobs(pics)))

if __name__=='__main__':
    pics=pictures()
    assert len(pics)==32 and len(jobs(pics))==94
    if sys.argv[1:]==['run']:collect(pics)
