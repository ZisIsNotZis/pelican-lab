import json
from pathlib import Path
from html import escape
def compare():
 rows=[];files=[]
 for seed in [8009,8101,8209,8311,8419,8521]:
  row={'seed':seed}
  for key in ('blank','craft','long'):
   d=Path('mechanism/second')/f'rep-{seed}-none-{key}'
   f=d/'output.json'
   if key=='long':files.append(f)
   row[key]=dict(image=str(d/'image.png') if (d/'image.png').exists() else None,tokens=json.loads(f.read_text())['usage']['completion_tokens'])
  for opponent in ('blank','craft'):
   reviews=[]
   if row[opponent]['image']:
    for order in ('forward','reverse'):
     f=Path('mechanism/duels')/f'rep-{seed}-none-long-{opponent}'/(order+'.json')
     files.append(f)
     s=json.loads(f.read_text())['choices'][0]['message']['content']
     j=json.loads(s[s.index('{'):s.rindex('}')+1])
     if order=='reverse':j['A'],j['B']=j['B'],j['A']
     reviews.append(dict(long=j['A'],other=j['B'],diff=(sum(j['A'])-sum(j['B']))*100/32,reason=j['reason'],confidence=j.get('confidence')))
   row['against_'+opponent]=reviews
  rows.append(row)
 return rows,files
def show():
 rows,_=compare()
 s='<h2>回到鹈鹕，长提示能胜过两个词吗？</h2><p>六组里，长提示赢了四组，平均分却比短句低 3.91。看 8009，单次大幅失分会改变平均值。点击图片查看原尺寸。</p>'
 for row in rows:
  s+='<details '+('open' if row['seed']==8009 else '')+'><summary>'+str(row['seed'])+' 组 · 原图与换位盲评</summary><div style="display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr))">'
  for key,title in [('blank','原题'),('craft','Be meticulous.'),('long','长通用提示')]:
   p=row[key]['image']
   img=f'<a href="{p}"><img src="{p}" alt="{title}" style="width:100%;height:auto"></a>' if p else 'XML 属性重复，未交图'
   s+=f'<figure style="margin:0">{img}<figcaption>{title} · {row[key]["tokens"]} token</figcaption></figure>'
  s+='</div>'
  for key,title in [('blank','原题'),('craft','短句')]:
   for i,j in enumerate(row['against_'+key]):
    pos='A' if not i else 'B'
    s+=f'<details><summary>长提示在 {pos} 位，相比{title} {j["diff"]:+.2f} 分</summary><p>长提示 {j["long"]}，{title} {j["other"]}。置信度 {escape(str(j["confidence"]))}</p><p>{escape(j["reason"])}</p></details>'
  s+='</details>'
 return s
if __name__=='__main__':
 rows,files=compare()
 print(len(files),*[sum(json.loads(f.read_text())['usage'][k] for f in files) for k in ('prompt_tokens','completion_tokens')])
 for k in ('blank','craft','long'):print(k,sum(r[k]['tokens'] for r in rows))
