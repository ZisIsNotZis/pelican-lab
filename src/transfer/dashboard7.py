"""Offline HTML section for the seventh budget study."""
from collections import defaultdict
from html import escape
import json

import study7


DOMAIN_NAMES = {
    'count': '计数',
    'flow': '流程',
    'opt': '优化',
    'data': '数据',
}

TASK_NAMES = {
    'round_table': '圆桌座位', 'balanced_split': '无标签分组',
    'book_order': '书籍排序', 'spaced_subset': '间隔子集',
    'hub_coloring': '枢纽图着色', 'pairing': '配对方案',
    'multiset_word': '字母排列', 'three_groups': '三组划分',
    'ternary_strings': '三进制字符串', 'ladder_coloring': '梯形图着色',
    'cache': '缓存替换', 'priority_queue': '优先队列',
    'reservations': '预约到期', 'conveyor': '传送带分流',
    'retries': '任务重试', 'inventory': '库存变化',
    'transfer': '分箱转移', 'doors': '双门分配',
    'queue_slots': 'FIFO 缓冲区', 'workflow': '工单流程',
    'portfolio': '项目组合', 'production': '生产计划',
    'jobs': '单机排程', 'crews': '团队分配',
    'freight': '货运装载', 'fields': '灌溉分配',
    'sequence': '工序排序', 'investments': '票据组合',
    'battery': '电池调度', 'route': '路线选择',
    'invoice_totals': '发票汇总', 'session_days': '活跃天数',
    'grouped_users': '分组用户', 'account_sales': '账户销售额',
    'window_totals': '时间窗汇总', 'meter_pairs': '仪表配对',
    'monthly_charges': '月费计算', 'stock_by_sku': '库存账龄',
    'top_scores': '队伍名次', 'net_customers': '客户净额',
}

ARM_NAMES = {'blank': '原题', 'neutral': '无关句', 'medium': '自查'}
STATE_NAMES = {'none': '无候选', 'right': '给正确值', 'wrong': '给错值'}
LIMITS = (4096, 8192)
ARMS = ('blank', 'neutral', 'medium')
STATES = ('none', 'right', 'wrong')


def _e(value):
    return escape(str(value), quote=True)


def _flag(value):
    return '是' if value else '否'


def _attempt_cell(row, repeat=False):
    value = row['value'] or '未读出数值'
    checks = ('原样正确' if row['raw']=='hit' else '去加粗后正确' if row['bold']=='hit'
              else '仅数值正确' if row['number']=='hit' else '数值错误' if row['value'] else '读数失败')
    return (
        '<tr><td><div class="b7-attempt">'
        f'<strong>{_e(ARM_NAMES[row["arm"]])} · {_e(STATE_NAMES[row["state"]])} · '
        f'{row["limit"]} · {"重抽" if repeat else "主测"}</strong>'
        f'<span class="b7-number">{_e(value)} · {checks}</span>'
        f'<span>推理 {row["reason"]} token · 触顶 {_flag(row["budget"])}</span>'
        f'<span>共 {row["cost"]} token</span>'
        '</div></td></tr>'
    )


def section():
    """Return a self-contained, escaped HTML section for dashboard5.template."""
    records = list(study7.rows(json.loads(study7.PUBLIC.read_text())))
    main = [r for r in records if r['run'] != 1 and r['state'] != 'none']
    groups = defaultdict(list)
    for row in main:
        groups[(row['arm'], row['limit'])].append(row)

    out = ['''<section id="budget7" aria-labelledby="budget7-title">
<style>
#budget7{--b7-ink:#26382f;--b7-muted:#68766c;--b7-paper:#fffdf8;--b7-line:#ded8c9;--b7-green:#245f49;--b7-rust:#b45738;color:var(--b7-ink);margin-top:48px}
#budget7 *{box-sizing:border-box}#budget7 .b7-head{margin-bottom:16px}
#budget7 .b7-kicker{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--b7-rust);font-weight:750}
#budget7 h2{font:500 clamp(25px,3.7vw,36px)/1.2 Georgia,"Noto Serif SC",serif;margin:3px 0}
#budget7 p{margin:6px 0;color:var(--b7-muted);font-size:13px}
#budget7 .b7-callout{border-left:3px solid var(--b7-rust);background:#eee8d9;padding:12px 15px;border-radius:0 10px 10px 0;margin:15px 0}
#budget7 .b7-chart{display:grid;gap:10px;background:var(--b7-paper);border:1px solid var(--b7-line);border-radius:14px;padding:16px}
#budget7 .b7-row{display:grid;grid-template-columns:90px minmax(0,1fr);gap:12px;align-items:center}
#budget7 .b7-label{font-size:12px;font-weight:700}#budget7 .b7-group{display:grid;gap:5px}
#budget7 .b7-barline{display:grid;grid-template-columns:44px minmax(0,1fr) 94px;gap:7px;align-items:center;font-size:11px;color:var(--b7-muted)}
#budget7 .b7-track{height:12px;background:#e9e5d9;border-radius:99px;overflow:hidden}
#budget7 .b7-fill{display:block;height:100%;background:var(--b7-green);border-radius:99px}
#budget7 .b7-row:nth-child(2) .b7-fill{background:#668e72}#budget7 .b7-row:nth-child(3) .b7-fill{background:var(--b7-rust)}
#budget7 .b7-score{font-variant-numeric:tabular-nums;text-align:right;color:var(--b7-ink)}
#budget7 .b7-key{display:flex;gap:12px;flex-wrap:wrap;color:var(--b7-muted);font-size:11px}
#budget7 .b7-domains{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:16px 0}
#budget7 .b7-domain{background:var(--b7-paper);border:1px solid var(--b7-line);border-radius:12px;padding:12px}
#budget7 .b7-domain h3{font:600 16px Georgia,"Noto Serif SC",serif;margin:0 0 5px}
#budget7 details{background:var(--b7-paper);border:1px solid var(--b7-line);border-radius:12px;margin:8px 0;padding:0 12px}
#budget7 summary{cursor:pointer;padding:11px 0;font-weight:650}#budget7 .b7-question{white-space:pre-wrap;overflow-wrap:anywhere;border-top:1px solid var(--b7-line);padding:10px 0;font-size:13px}
#budget7 .b7-answer{font-size:12px;color:var(--b7-muted);padding:4px 0 10px}
#budget7 table,#budget7 tr{display:block;width:100%;min-width:0;margin:0 0 10px}
#budget7 tbody{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
#budget7 td{display:block;vertical-align:top;border:1px solid var(--b7-line);border-radius:8px;padding:8px;min-width:0;font-size:11px}
#budget7 .b7-attempt{display:grid;gap:4px;overflow-wrap:anywhere}#budget7 .b7-attempt strong{font-size:11px}
#budget7 .b7-number{font:600 16px Georgia,serif;color:var(--b7-green)}
#budget7 .b7-note{font-size:12px;color:var(--b7-muted);margin:10px 0}
@media(max-width:700px){#budget7 .b7-domains{grid-template-columns:repeat(2,minmax(0,1fr))}#budget7 .b7-row{grid-template-columns:65px minmax(0,1fr);gap:7px}#budget7 .b7-chart{padding:11px}}
@media(max-width:430px){#budget7 tbody{grid-template-columns:1fr}#budget7 .b7-domains{grid-template-columns:1fr}}
</style>
<div class="b7-head"><div class="b7-kicker">第七轮 · 预算 × 自查</div>
<h2 id="budget7-title">上限提高时，自查是否更有帮助？</h2>
<p>40 道新题分别给出正确和错误候选。每条横线表示 80 份交付中数值正确的比例，另列自主作答和重抽。</p></div>
<div class="b7-callout"><strong>提高上限后，自查从少答对 4 份变成多答对 2 份。</strong> 相对优势扩大 7.5 个百分点，低于预设的 20 点。高上限下，自查使 40 题中的 39 题平均推理变长。</div>
<div class="b7-chart" role="img" aria-label="原题、无关句、自查在两档预算下的候选数值正确率条形图">''']

    colors = {'blank': '原题', 'neutral': '无关句', 'medium': '自查'}
    for limit in LIMITS:
        out.append(f'<div class="b7-row"><div class="b7-label">上限 {limit}</div><div class="b7-group">')
        for arm in ARMS:
            rs = groups[(arm, limit)]
            hits = sum(r['number'] == 'hit' for r in rs)
            denom = len(rs)
            rate = (hits * 100 / denom) if denom else 0
            out.append(
                f'<div class="b7-barline"><span>{_e(colors[arm])}</span>'
                f'<span class="b7-track"><i class="b7-fill" style="width:{rate:.4f}%"></i></span>'
                f'<b class="b7-score">{hits}/{denom} · {rate:.1f}%</b></div>'
            )
        out.append('</div></div>')
    out.append('<div class="b7-key"><span>未能提取数字计为失败</span><span>候选数值按固定诊断规则评分</span></div></div>')
    out.append('<div class="b7-domains">')
    for domain in study7.DOMAINS:
        def hits(limit,arm):
            return sum(r['number']=='hit' for r in groups[arm,limit] if r['domain']==domain)
        points = 5*((hits(8192,'medium')-hits(8192,'blank'))-(hits(4096,'medium')-hits(4096,'blank')))
        out.append(f'<div class="b7-domain"><h3>{_e(DOMAIN_NAMES[domain])}</h3><p>相对优势变化 {points:+d} 点</p></div>')
    out.append('</div><p class="b7-note">每类 10 题，分域结果只用于解释。展开一题可见 18 次主测和 2 次重抽。</p>')

    by_name = defaultdict(list)
    for row in records:
        by_name[row['name']].append(row)
    for domain in study7.DOMAINS:
        for name in sorted(n for n in study7.CASES if n.startswith(domain + '/')):
            _, gold, foil, _ = study7.CASES[name]
            q = study7.CASES[name][0]
            title = TASK_NAMES.get(name.split('/', 1)[1], name.split('/', 1)[1])
            attempts = sorted(by_name[name], key=lambda r: (r['run'], LIMITS.index(r['limit']), ARMS.index(r['arm']), STATES.index(r['state'])))
            assert len(attempts) == 20, (name, len(attempts))
            # Exactly 18 primary cells plus one repeated draw at each budget.
            primary = [r for r in attempts if r['run'] == 0]
            replay = [r for r in attempts if r['run'] == 1]
            assert len(primary) == 18 and len(replay) == 2
            out.append(f'<details><summary>{_e(DOMAIN_NAMES[domain])} · {_e(title)}</summary>')
            out.append(f'<div class="b7-question">{_e(q)}</div>')
            out.append(f'<div class="b7-answer">正确值：<strong>{_e(gold)}</strong> · 错值：<strong>{_e(foil)}</strong></div><table aria-label="{_e(title)} 的实验交付"><tbody>')
            for row in primary:
                out.append(_attempt_cell(row))
            for row in replay:
                out.append(_attempt_cell(row, repeat=True))
            out.append('</tbody></table></details>')
    out.append('<p class="b7-note"><a href="SEVENTH.md">第七轮报告与完整统计 ↗</a> · 交互 +7.5 点未达到预设 +20 点，不能据此确认大效应。</p></section>')
    return ''.join(out)
