from evaluate4 import *
from html import escape
import zipfile
names={k:v for d,values in [
 ('math','退货毛利 产线误报 水表回绕 订户重叠 留存收入 班车换乘 返工收益 货箱排布 货车班次 委员选择 租杯台账 双机打印 民宿入住 发票计费 书籍调拨 包裹运输 两班人数 果酱损耗'),
 ('evidence','湿地修复 电池续航 档案可信度 运河照明 轨道机动 短信试验 收容容量 作物选择'),
 ('writing','苗盘配送 楼道公告 资助进展 诊所回复 图书馆延时 相册道歉 研究邀请 展览改期'),
 ('plan','版画工作室 调研装备 展厅动线 迁移排程 画廊布置 午餐采购 志愿排班 雨水花园'),
 ('sql','销售汇总 月度变化 会话拆分 工单快照 库存数量 三十日复购 在院统计 订阅状态')
] for k,v in zip(task(d).TASKS,values.split(),strict=True)}
def dashboard():
 from dashboard6 import section
 from dashboard7 import section as budget
 from dashboard8 import section as style
 from study5 import score, PREFIX, PUBLIC, smoke
 smoke()
 rows=score(json.loads(PUBLIC.read_text()))
 data=json.dumps(dict(prefix=PREFIX,rows=rows),ensure_ascii=False).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
 verdict=Path('FIFTH.md').read_text().split('\n\n')[1]
 return Path('dashboard5.template').read_text().replace('__STYLE8__',style()).replace('__BUDGET__',budget()).replace('__DRAFTS__',section()).replace('__VERDICT__',escape(verdict)).replace('__DATA__',data)

def assemble():
 assert len(names)==50
 rs=list(rows());assert len(rs) in (310,),len(rs)
 ids=json.loads(Path('writing_ids.json').read_text());notes=json.loads(Path('writing_notes.json').read_text())
 for r in rs:
  f,k,e,key,seed=[r[v] for v in ['domain','id','effort','key','seed']]
  p=root/f/k/e/key/seed/'output.json'
  assert json.loads((p.parent/'messages.json').read_text())==[{'role':'user','content':prefixes[key]+task(f).TASKS[k]}]
  if f=='writing':r['note']=notes[ids[str(p)]]
  elif f=='math':r['note']='核对值 '+json.dumps(task(f).CASES[k][1])
  elif f=='sql':r['note']='三组隐藏数据库均按结果行和顺序核对。'
  elif f=='evidence':r['note']='按预设字段、数值、词项和证据引用核对，同义表达可能漏判。'
  else:r['note']='优先检验硬约束，完整通过还需达到题目所设偏好。'
  if r['score']!=r['strict']:r['note']+=' 去掉外层代码块后得分有变化。'
 db=dict(prefix=prefixes,tasks={r['id']:task(r['domain']).TASKS[r['id']] for r in rs},names=names,first='overlap',rows=rs)
 text=json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
 report=Path('FOURTH.md').read_text()
 page=Path('transfer.template').read_text()
 from picture4 import show
 pics=show()
 page=page.replace('__LEDE__',escape(report.split('\n\n')[1])).replace('__REPORT__',escape(report)).replace('__PICTURES__',pics).replace('__DATA__',text)
 Path('transfer.html').write_text(page)
 with zipfile.ZipFile('third.zip') as src, zipfile.ZipFile('transfer.tmp','w',compression=zipfile.ZIP_DEFLATED) as dst:
  for n in src.namelist():dst.writestr(n,src.read(n))
  for n in ['transfer.html','FOURTH.md','TRANSFER.md']+[f'mechanism/second/rep-{seed}-none-long/image.png' for seed in (8009,8101,8209,8311,8419,8521)]:dst.write(n)
  dst.writestr('dashboard.html',dashboard())
  for f in ('FIFTH.md','DESIGN5.md','receipts5.json','SIXTH.md','DESIGN6.md','receipts6.json','harder6.json','wide6.json','budget6.json','DESIGN7.md','SEVENTH.md','receipts7.json','DESIGN8.md','DESIGN9.md','FORMAT.md','receipts8.json','receipts9.json','THEORY.md','MECHANISM.md'):dst.write(f)
  dst.writestr('transfer-data.json',json.dumps(db,ensure_ascii=False,indent=1))
 with zipfile.ZipFile('transfer.tmp') as z:
  assert z.testzip() is None
  assert all(not n.startswith('/') and '..' not in n and Path(n).suffix in ('.md','.html','.txt','.js','.json','.png') for n in z.namelist())
 Path('transfer.tmp').replace('transfer.zip')
 print(hashlib.sha256(Path('transfer.zip').read_bytes()).hexdigest())
if __name__=='__main__':assemble()
