"""Static paired evidence table for all three collections."""
from html import escape
import json
from pathlib import Path
from study6 import diagnostic, classify, CASES, ARMS, STATES
import harder6


def section():
    parts = ['''<section id="drafts"><div class="head"><div class="kicker">第六轮 · 候选与预算</div>
    <h2>改对两次，也改坏两次</h2>
    <p>在六道难题上，4096 上限下自查比原题多修好两份，也多改坏两份。扩大上限后这两次误改消失。两批分时生成，同题重跑也会波动。<a href="SIXTH.md">查看分析与反例</a></p>
    <p>展开题目比较三种候选状态。每格显示首尾读出的数值、推理 token 及交付情况。星号表示服务报告触及推理预算。数值正确不保证格式可用。</p>''']
    titles = dict(binary_strings='二进制串', endpoint_subset='端点子集',
        constrained_permutations='字母排列',bounded_lattice_paths='格路径',replenishment='整箱补货',
        van_loading='载重与体积',invoice_payment='发票日期',quality_rework='返工',
        shifts='循环班表',routes='禁点路径',panels='委员会',dispatch='维修排队',backlog='积压',crates='装箱')
    labels = dict(blank='原题',neutral='无关文字',medium='自查')
    for cases, files in [(harder6.CASES,['harder6.json','wide6.json']),(CASES,['receipts6.json'])]:
        batches = [json.loads(Path(f).read_text()) for f in files]
        for key,(q,gold,foil,err) in cases.items():
            parts.append(f'<details><summary>{titles[key]} · 正确值 {gold}，错误候选 {foil}</summary><p>{escape(q)}</p><p>错因假设为{escape(err)}。</p><div style="overflow:auto"><table><thead><tr><th>上限与前缀</th><th>自主</th><th>给对值</th><th>给错值</th></tr></thead><tbody>')
            for data in batches:
                for arm in ARMS:
                    if f'{key}/none/{arm}' not in data:
                        continue
                    limit = data[f'{key}/none/{arm}']['params']['max_tokens']
                    parts.append(f'<tr><th>{limit} {labels[arm]}</th>')
                    for state in STATES:
                        a=data[f'{key}/{state}/{arm}']
                        c=a['choices'][0]
                        s=c['message']['content']
                        val=diagnostic(s)
                        assert val.isascii() and val.isdigit() and c['finish_reason']=='stop'
                        status='直接正确' if classify(s,'stop',gold,foil)=='hit' else '仅数值对' if int(val)==gold else '数值错'
                        cost=a['usage']['completion_tokens_details']['reasoning_tokens']
                        parts.append(f'<td>{val} · {status}<br>{cost}{"*" if a["wrap"] else ""}</td>')
                    parts.append('</tr>')
            parts.append('</tbody></table></div></details>')
    return ''.join(parts)+'</section>'
