"""Synthetic, self-contained evidence synthesis tasks for transfer testing.

No model calls are made here. Scores reward answer fields and traceable evidence,
not prose length. Inputs are deliberately heterogeneous to reduce template fit.
"""
from __future__ import annotations

import json
from typing import Any


TASKS = {
    "canal": """你是城市运河试点的分析员。只根据以下合成资料，判断要不要扩展夜间照明。返回 JSON object，键必须为 decision（expand/limited_trial/no）、estimate（字符串）、caveat（字符串）、citations（数组，元素为资料 ID）。\n[D1] 6 个随机配对河段，灯亮后夜间步行量均值 +18%，95% CI [+4,+32]；观察 8 周。\n[D2] 同期事故报告 4 对 3，样本小，研究者说不支持安全性结论。\n[D3] 运营记录：灯具故障率 11%，雨天更高，维修平均 9 天。\n[D4] 居民调查 n=240：支持 62%，但抽样来自自愿扫码；反对者常提光污染。\n[D5] 无灯对照河段夜间步行量同期 +9%，市中心施工结束可能解释部分回升。\n题目：作一个有适用范围的决定。不要把步行增加误写为事故减少。只输出 JSON。""",
    "trial": """A clinic must decide whether to adopt a reminder SMS. Read all fictional sources and return only JSON with keys: recommendation (adopt/pilot/reject), effect (number, percentage-point change), population (short string), limitations (array of strings), evidence (array of objects with source and supports).\n[S1] Pragmatic trial, 420 patients randomized: attendance 74% with SMS vs 68% control; 95% CI for difference [-1,13] pp; 12 weeks.\n[S2] Logs show delivery succeeded for 91%; among failed deliveries, attendance was 65%, but this subgroup was not randomized.\n[S3] Trial excluded patients without a mobile number and non-English readers.\n[S4] A prior observational report found +15 pp, but clinics chose whether to send messages.\n[S5] SMS cost is $0.08 each; no cost-effectiveness analysis was done.\nState the randomized estimate and avoid treating uncertain precision as proof of no effect. Include source IDs tied to claims. JSON only.""",
    "wetland": """请审核一个湿地修复方案，返回 JSON，键为 ranking（数组，按优先级列出 A/B/C）、tradeoffs（对象，A/B/C 分别一句）、robust_choice（A/B/C/none）、citations（对象，A/B/C 对应来源 ID 数组）。\n[A] 方案 A：围堰蓄水。\n[B] 方案 B：恢复潮汐通道。\n[C] 方案 C：只种本地植被。\n[E1] 水文模型预测 A 第一年鸟类栖息地 +30%，但模型假设围堰不漏。\n[E2] 2 年试验：B 的底栖多样性 +18%，鸟类计数变化 +2%（区间跨零）。\n[E3] 3 个相邻地点观察：C 植被覆盖 +25%，盐度几乎不变。\n[E4] 维护队记录：A 每年需清淤；B 初期施工扰动最大，若入口堵塞潮汐收益消失。\n[E5] 社区约束：不允许长期封闭水道，季节性施工可接受。\n不要把单一指标当整体生态成效；区分实测与模型，并写出条件。只返回 JSON。""",
    "archive": """You are cataloguing a fictional archival claim. Return JSON with exact keys claim_status (supported/contradicted/unresolved), date_range (two integers), confidence (low/medium/high), reasons (array of strings), citations (array of source IDs).\n[R1] A signed shipping ledger dated 1912-04-03 lists crate K17 as “glass plates”; destination field is blank.\n[R2] A 1914 inventory lists K17 as “photographic negatives, received”; no origin is named.\n[R3] The ledger's clerk wrote in a 1930 memo that he usually copied crate descriptions accurately, but could not remember K17.\n[R4] A later handwritten label says “Expedition 1911”, ink and handwriting not authenticated.\n[R5] Museum catalogue currently states the negatives came from the 1911 expedition, citing only the label.\nAssess the specific claim “K17 negatives originated on the 1911 expedition.” Keep receipt date distinct from origin date. Output JSON only.""",
    "battery": """为设备选购判断电池续航声明。只输出 JSON，结构为 {"winner":"X|Y|neither","normalized_hours":{"X":number,"Y":number},"conditions":[...],"why":[...],"citations":[...]}。\n[X1] 电池 X 实验室视频播放 12 h，屏幕 200 nits，Wi-Fi on，25°C。\n[X2] X 在低温 0°C 的 6 台样机，平均 8.1 h，范围 7.4–8.8。\n[Y1] 电池 Y 厂商网页称 “up to 14 h”；脚注是本地视频、150 nits、飞行模式。\n[Y2] 独立实验室同负载（Wi-Fi on，200 nits，25°C）测 Y 10.5 h，n=5。\n[Y3] 两家电池可更换，但各自待机耗电未测。\n公平比较同条件实测，说明极值广告和条件差异。不要推断未测的全天混合使用。只输出 JSON。""",
    "shelter": """Analyze the fictional shelter capacity question. Return JSON with keys verdict (increase/hold/reduce), usable_beds (integer), rationale (array), uncertainty (array), citations (array).\n[M1] Fire inspection: licensed maximum 80 beds.\n[M2] Floor plan marks 6 beds in a room now used as a clinic; converting it requires clinic relocation.\n[M3] Staffing roster: on 4 of 7 nights only 68 beds have minimum required staff.\n[M4] Monthly occupancy report averages 73 occupied beds, but counts overflow mats in a separate field (mean 5).\n[M5] City grant could fund 8 staff positions next quarter; grant is not awarded yet.\nQuestion: state current safely usable capacity and whether to advertise more beds now. Distinguish legal, physical, and staffed limits. JSON only.""",
    "orbit": """基于虚构任务资料，决定是否批准卫星变轨，输出 JSON，键为 action（approve/defer/reject）、delta_km（数字）、benefit（字符串）、risk（字符串）、must_verify（数组）、citations（数组）。\n[O1] 机动建议：近地点升高 12 km，预计寿命增加 9 个月；基于标称质量。\n[O2] 最新遥测质量比标称高 7%，带入该值后寿命模型增益为 2–4 个月。\n[O3] 燃料余量估计误差 ±15%；若低于 4.0 kg，不能保证退役机动。\n[O4] 遥测显示余量 4.3 kg，尚未做独立校准。\n[O5] 当前碰撞风险低；变轨后 48 小时内需重新计算，且需地面站确认。\n优先考虑可逆性、安全门槛和模型敏感性。不要把预测当实测。只输出 JSON。""",
    "harvest": """Read these fictional field notes and return JSON with keys crop (A/B/none), expected_yield_kg (number), decision (plant/test/wait), evidence (array of objects {id,role}), conditions (array).\n[F1] Variety A, 4 randomized plots, irrigation: yield 5.2 kg/m²; untreated plots 3.9.\n[F2] Variety A under drought, 2 plots only: 2.1 kg/m², no control plots.\n[F3] Variety B, 6 plots: 4.6 kg/m²; soil was richer than the A trial site.\n[F4] Farmer log: A seed costs 20% more; B matures 10 days earlier.\n[F5] Weather forecast is dry, but forecast confidence is low.\nChoose for next season under the stated evidence. The comparison is confounded across sites, and the drought evidence is sparse. State a defensible yield basis and what should be tested. JSON only.""",
}

# Interleave synthesis-heavy and more bounded tasks in presentation order.
TASKS = {key: TASKS[key] for key in (
    "wetland", "battery", "archive", "canal",
    "orbit", "trial", "shelter", "harvest",
)}


# Each item is a set of independently scored, objective checks. Required keys/types
# are part of the task contract. Citation checks are separate from content checks.
_RULES: dict[str, list[tuple[float, Any]]] = {
    "canal": [
        (.12, lambda x: x.get("decision") in {"limited_trial", "no"}),
        (.10, lambda x: isinstance(x.get("estimate"), str) and any(t in x["estimate"] for t in ("18", "+18"))),
        (.12, lambda x: isinstance(x.get("caveat"), str) and any(t in x["caveat"].lower() for t in ("对照", "施工", "control"))),
        (.12, lambda x: isinstance(x.get("caveat"), str) and any(t in x["caveat"] for t in ("事故", "安全"))),
        (.10, lambda x: isinstance(x.get("caveat"), str) and any(t in x["caveat"] for t in ("故障", "维修", "雨"))),
        (.08, lambda x: isinstance(x.get("caveat"), str) and any(t in x["caveat"] for t in ("自愿", "抽样", "光污染"))),
        (.10, lambda x: _has_cites(x, {"D1", "D5"})),
        (.10, lambda x: _has_cites(x, {"D2"})),
        (.10, lambda x: _has_cites(x, {"D3"})),
        (.06, lambda x: _has_cites(x, {"D4"})),
    ],
    "trial": [
        (.12, lambda x: x.get("recommendation") in {"pilot", "adopt"}),
        (.12, lambda x: _near(x.get("effect"), 6, 1.0)),
        (.10, lambda x: isinstance(x.get("population"), str) and any(t in x["population"].lower() for t in ("mobile", "english", "手机", "英语"))),
        (.12, lambda x: _contains_any(x.get("limitations"), ("confidence", "ci", "区间", "uncertain", "不确定"))),
        (.10, lambda x: _contains_any(x.get("limitations"), ("random", "随机", "observational", "观察"))),
        (.08, lambda x: _contains_any(x.get("limitations"), ("cost", "成本", "$0.08"))),
        (.12, lambda x: _evidence_has(x, "S1", "random")),
        (.08, lambda x: _evidence_has(x, "S2", "delivery")),
        (.08, lambda x: _evidence_has(x, "S3", "excluded")),
        (.08, lambda x: _evidence_has(x, "S4", "selection")),
    ],
    "wetland": [
        (.10, lambda x: _permutation(x.get("ranking"), {"A", "B", "C"})),
        (.12, lambda x: _contains_any(x.get("tradeoffs", {}).get("A"), ("漏", "模型", "清淤"))),
        (.12, lambda x: _contains_any(x.get("tradeoffs", {}).get("B"), ("底栖", "鸟", "堵", "施工"))),
        (.10, lambda x: _contains_any(x.get("tradeoffs", {}).get("C"), ("盐度", "水文", "覆盖"))),
        (.10, lambda x: x.get("robust_choice") in {"B", "C", "none"}),
        (.10, lambda x: _has_cites_in_map(x, "A", {"E1", "E4", "E5"})),
        (.10, lambda x: _has_cites_in_map(x, "B", {"E2", "E4", "E5"})),
        (.08, lambda x: _has_cites_in_map(x, "C", {"E3", "E5"})),
        (.10, lambda x: _contains_any(x.get("tradeoffs", {}).get("A"), ("假设", "如果", "model", "conditional"))),
        (.08, lambda x: _contains_any(x.get("tradeoffs", {}).get("B"), ("条件", "若", "堵", "if"))),
    ],
    "archive": [
        (.16, lambda x: x.get("claim_status") == "unresolved"),
        (.08, lambda x: isinstance(x.get("date_range"), list) and len(x["date_range"]) == 2 and x["date_range"][0] <= 1911 <= x["date_range"][1]),
        (.08, lambda x: x.get("confidence") in {"low", "medium"}),
        (.12, lambda x: _contains_any(x.get("reasons"), ("origin", "来源", "origin date"))),
        (.12, lambda x: _contains_any(x.get("reasons"), ("label", "标签", "authenticate", "认证"))),
        (.10, lambda x: _contains_any(x.get("reasons"), ("received", "收到", "1914"))),
        (.10, lambda x: _has_cites(x, {"R1", "R2"})),
        (.10, lambda x: _has_cites(x, {"R3"})),
        (.08, lambda x: _has_cites(x, {"R4", "R5"})),
        (.06, lambda x: _contains_any(x.get("reasons"), ("catalogue", "目录", "只引用", "only"))),
    ],
    "battery": [
        (.10, lambda x: x.get("winner") in {"X", "Y", "neither"}),
        (.12, lambda x: _near(x.get("normalized_hours", {}).get("X"), 12, .2)),
        (.12, lambda x: _near(x.get("normalized_hours", {}).get("Y"), 10.5, .2)),
        (.12, lambda x: x.get("winner") in {"X", "neither"}),
        (.10, lambda x: _contains_any(x.get("why"), ("14", "up to", "极值", "广告"))),
        (.10, lambda x: _contains_any(x.get("conditions"), ("Wi-Fi", "wifi", "200", "25"))),
        (.10, lambda x: _contains_any(x.get("conditions"), ("待机", "混合", "未测", "unknown"))),
        (.08, lambda x: _has_cites(x, {"X1", "Y2"})),
        (.08, lambda x: _has_cites(x, {"Y1"})),
        (.08, lambda x: _has_cites(x, {"X2", "Y3"})),
    ],
    "shelter": [
        (.14, lambda x: x.get("verdict") in {"hold", "reduce"}),
        (.14, lambda x: x.get("usable_beds") == 68),
        (.12, lambda x: _contains_any(x.get("rationale"), ("staff", "staffed", "人员", "值班"))),
        (.10, lambda x: _contains_any(x.get("rationale"), ("80", "licensed", "许可"))),
        (.10, lambda x: _contains_any(x.get("rationale"), ("clinic", "诊所", "6"))),
        (.10, lambda x: _contains_any(x.get("uncertainty"), ("grant", "fund", "未", "尚未"))),
        (.08, lambda x: _contains_any(x.get("uncertainty"), ("occupancy", "overflow", "床垫", "平均"))),
        (.08, lambda x: _has_cites(x, {"M1"})),
        (.07, lambda x: _has_cites(x, {"M2", "M3"})),
        (.07, lambda x: _has_cites(x, {"M4", "M5"})),
    ],
    "orbit": [
        (.12, lambda x: x.get("action") == "defer"),
        (.10, lambda x: _near(x.get("delta_km"), 12, .1)),
        (.12, lambda x: _contains_any(x.get("benefit"), ("2", "4", "month", "个月"))),
        (.12, lambda x: _contains_any(x.get("risk"), ("4.0", "4 kg", "4公斤", "门槛"))),
        (.12, lambda x: _contains_any(x.get("risk"), ("±15", "15%", "误差", "uncertainty"))),
        (.10, lambda x: _contains_any(x.get("must_verify"), ("校准", "calibrat"))),
        (.10, lambda x: _contains_any(x.get("must_verify"), ("碰撞", "48", "ground", "地面站"))),
        (.08, lambda x: _has_cites(x, {"O1", "O2"})),
        (.07, lambda x: _has_cites(x, {"O3", "O4"})),
        (.07, lambda x: _has_cites(x, {"O5"})),
    ],
    "harvest": [
        (.10, lambda x: x.get("crop") in {"A", "B", "none"}),
        (.12, lambda x: x.get("crop") in {"A", "none"}),
        (.10, lambda x: _near(x.get("expected_yield_kg"), 5.2, .2)),
        (.10, lambda x: x.get("decision") in {"test", "plant"}),
        (.12, lambda x: _evidence_has(x, "F1", "random")),
        (.10, lambda x: _evidence_has(x, "F2", "drought")),
        (.10, lambda x: _evidence_has(x, "F3", "site")),
        (.08, lambda x: _contains_any(x.get("conditions"), ("dry", "drought", "干旱", "干"))),
        (.10, lambda x: _contains_any(x.get("conditions"), ("site", "soil", "土壤", "地点"))),
        (.08, lambda x: _contains_any(x.get("conditions"), ("cost", "mature", "成本", "成熟"))),
    ],
}


def _all_text(value: Any) -> str:
    if isinstance(value, str):
        return value.lower()
    if isinstance(value, dict):
        return " ".join(_all_text(k) + " " + _all_text(v) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return " ".join(_all_text(v) for v in value)
    return ""


def _contains_any(value: Any, needles: tuple[str, ...]) -> bool:
    hay = _all_text(value)
    return bool(hay) and any(n.lower() in hay for n in needles)


def _near(value: Any, expected: float, tolerance: float) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and abs(value - expected) <= tolerance


def _cites(x: dict[str, Any]) -> set[str]:
    found: set[str] = set()
    for key in ("citations", "evidence"):
        val = x.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    found.add(item)
                elif isinstance(item, dict):
                    for k in ("source", "id"):
                        if isinstance(item.get(k), str):
                            found.add(item[k])
    for val in x.values():
        if isinstance(val, dict):
            for v in val.values():
                if isinstance(v, list):
                    found.update(i for i in v if isinstance(i, str))
    return found


def _has_cites(x: dict[str, Any], ids: set[str]) -> bool:
    return ids <= _cites(x)


def _has_cites_in_map(x: dict[str, Any], key: str, ids: set[str]) -> bool:
    cites = x.get("citations", {})
    return isinstance(cites, dict) and isinstance(cites.get(key), list) and ids.intersection(cites[key]) != set()


def _evidence_has(x: dict[str, Any], source: str, phrase: str) -> bool:
    ev = x.get("evidence")
    if not isinstance(ev, list):
        return False
    return any(isinstance(i, dict) and i.get("id", i.get("source")) == source and phrase in _all_text(i.get("role", i.get("supports", ""))) for i in ev)


def _permutation(value: Any, expected: set[str]) -> bool:
    return isinstance(value, list) and len(value) == len(expected) and set(value) == expected


def _parse(raw_text: str) -> dict[str, Any] | None:
    if not isinstance(raw_text, str):
        return None
    try:
        value = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def score(task_id: str, raw_text: str) -> float:
    """Return a deterministic 0..1 score. Invalid JSON or unknown ID scores 0."""
    rules = _RULES.get(task_id)
    obj = _parse(raw_text)
    if rules is None or obj is None:
        return 0.0
    total = sum(weight for weight, _ in rules)
    earned = 0.0
    for weight, check in rules:
        try:
            earned += weight if check(obj) else 0.0
        except (AttributeError, KeyError, TypeError, ValueError):
            pass
    return round(min(1.0, earned / total), 6)


def _self_test() -> None:
    # Golden outputs exercise heterogeneous schemas and partial credit.
    gold = {
        "canal": {"decision":"limited_trial","estimate":"步行量 +18%，但对照也升 +9%","caveat":"对照河段也增长；事故样本小不支持安全结论；故障和雨天维修慢；自愿扫码可能偏，注意光污染","citations":["D1","D2","D3","D4","D5"]},
        "trial": {"recommendation":"pilot","effect":6,"population":"仅适用于有手机且能读英语的人群","limitations":["95% CI 跨零，估计不确定","随机试验优于自选发送观察报告","成本未评估"],"evidence":[{"source":"S1","supports":"randomized"},{"source":"S2","supports":"delivery failures"},{"source":"S3","supports":"excluded patients"},{"source":"S4","supports":"selection bias"}]},
        "wetland": {"ranking":["B","C","A"],"tradeoffs":{"A":"模型假设围堰不漏，且需清淤","B":"底栖多样性升但鸟类区间跨零，入口若堵收益消失","C":"植被覆盖增加但盐度几乎不变"},"robust_choice":"B","citations":{"A":["E1","E4","E5"],"B":["E2","E4","E5"],"C":["E3","E5"]}},
        "archive": {"claim_status":"unresolved","date_range":[1911,1914],"confidence":"low","reasons":["1914 received 不证明 origin date","1911 label 未认证，目录只引用该标签","1930 clerk 不记得 K17"],"citations":["R1","R2","R3","R4","R5"]},
        "battery": {"winner":"X","normalized_hours":{"X":12,"Y":10.5},"conditions":["同负载 Wi-Fi on，200 nits，25°C","待机和混合使用未测"],"why":["X1 与 Y2 同条件，X 领先","Y1 up to 14 是飞行模式极值"],"citations":["X1","X2","Y1","Y2","Y3"]},
        "shelter": {"verdict":"hold","usable_beds":68,"rationale":["staffed capacity 68 是当前约束","80 licensed 是法律上限","6 beds 房间目前是 clinic"],"uncertainty":["grant 尚未 awarded","occupancy 平均 73 不含 overflow mats 均值 5"],"citations":["M1","M2","M3","M4","M5"]},
        "orbit": {"action":"defer","delta_km":12,"benefit":"质量修正后寿命增益 2–4 个月","risk":"余量 4.3 kg 接近 4.0 kg 门槛，且误差 ±15%","must_verify":["独立校准燃料","48 小时碰撞复算并地面站确认"],"citations":["O1","O2","O3","O4","O5"]},
        "harvest": {"crop":"A","expected_yield_kg":5.2,"decision":"test","evidence":[{"id":"F1","role":"randomized irrigated"},{"id":"F2","role":"drought sparse"},{"id":"F3","role":"site confounded"}],"conditions":["dry forecast uncertain","richer soil at B site","A costs more and B matures earlier"]},
    }
    for task_id, answer in gold.items():
        assert score(task_id, json.dumps(answer)) > .9, (task_id, score(task_id, json.dumps(answer)))
    assert score("canal", "not JSON") == 0.0
    assert score("canal", '{"decision":"expand"}') < .2
    assert score("archive", json.dumps({**gold["archive"], "claim_status":"supported", "confidence":"high"})) < score("archive", json.dumps(gold["archive"]))
    assert score("battery", json.dumps({**gold["battery"], "normalized_hours":{"X":14,"Y":12}})) < score("battery", json.dumps(gold["battery"]))
    assert score("harvest", json.dumps({**gold["harvest"], "crop":"B"})) < score("harvest", json.dumps(gold["harvest"]))


if __name__ == "__main__":
    _self_test()
    print("transfer_evidence self-test passed")
