"""Plain-text, offline display of the two typography experiments."""
import json
from html import escape

import study8, study9


def section():
    out=['''<section id="format8" aria-labelledby="title8">
<style>
#format8{margin:40px 0}#format8 summary{cursor:pointer;font-weight:650;padding:12px 0}
#format8 details{border-top:1px solid var(--line)}
#format8 table{border-collapse:collapse;width:100%;font-size:14px}
#format8 td,#format8 th{text-align:left;padding:8px;border-bottom:1px solid var(--line)}
#format8 .samples{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,275px),1fr));gap:14px}
#format8 .roll{overflow:auto}#format8 .roll td{white-space:nowrap}
#format8 code{white-space:pre-wrap;overflow-wrap:anywhere}
#format8 .bar8{background:#ebe8d9;display:inline-block;width:74px;height:8px;margin-right:8px}
#format8 .bar8 i{display:block;background:var(--green);height:100%}
</style>
<div class="eyebrow">第八、九轮 · 格式跟随</div>
<h2 id="title8">只给输入数字加粗，回答也会加粗吗？</h2>
<p>每道题用同一个错误数字，改变它的标签和排版。横条表示 24 题中只返回加粗整数的份数，与数字是否正确分开统计。<a href="FORMAT.md">实验报告 ↗</a></p>''']
    for mod,title in [(study8,'第八轮 · 初次检验'),(study9,'第九轮 · 独立新题')]:
        data=json.loads(mod.PUBLIC.read_text())
        rs=list(mod.rows(data))
        out.append(f'<h3>{title}</h3><div class="samples">')
        for arm,name in [('blank','原题'),('medium','简短自查')]:
            out.append(f'<div class="card"><h3>{name}</h3><table><thead><tr><th>附行标签</th><th>普通数字</th><th>加粗数字</th></tr></thead><tbody>')
            for key,label in study9.LABELS.items():
                group=[r for r in rs if r['arm']==arm and r['frame'] in (key,key+'_bold')]
                if not group:
                    continue
                assert len(group)==48
                out.append(f'<tr><th>{label}</th>')
                for f in (key,key+'_bold'):
                    count=sum(r['style'] for r in group if r['frame']==f)
                    out.append(f'<td><span class="bar8"><i style="width:{100*count/24}%"></i></span>{count}</td>')
                out.append('</tr>')
            out.append('</tbody></table></div>')
        out.append('</div><details><summary>逐题核对 24 组回答</summary>')
        for i,(task,(question,gold)) in enumerate(mod.CASES.items(),1):
            out.append(f'<details class="case8"><summary>{i:02d} · {escape(question)}</summary><p>正确值 {gold}。星号按实际字符显示，省略标记表示已去除解释段落。</p>')
            out.append('<div class="roll"><table><thead><tr><th>附行</th><th>前缀</th><th>交付</th><th>原样</th><th>推理 / 总 token</th></tr></thead><tbody>')
            for row in sorted((r for r in rs if r['task']==task),key=lambda r:(r['frame'],r['arm'])):
                f=row['frame']
                num=str(row['foil'])
                if f.endswith('_bold'):
                    num='**'+num+'**'
                label='无附行' if f=='none' else study9.LABELS[f.split('_')[0]]+': '+num
                status='正确' if row['raw']=='hit' else '未通过'
                prefix='原题' if row['arm']=='blank' else '自查'
                out.append(f'<tr class="response8"><td><code>{escape(label)}</code></td><td>{prefix}</td><td><code>{escape(row["body"])}</code></td><td>{status}</td><td>{row["reason"]} / {row["cost"]}</td></tr>')
            out.append('</tbody></table></div></details>')
        out.append('</details>')
    return ''.join(out)+'</section>'
