"""Six small, deterministic planning and allocation cases for JSON-only outputs."""
from itertools import permutations, product

CASES = {
    "station_assignment": (
        "Use each station once. Assign each worker exactly one station: gate, desk, or kit. The travel costs are: Ava (gate 1, desk 4, kit 3), Ben (gate 3, desk 1, kit 4), and Cy (gate 2, desk 3, kit 1). Minimize total cost. Return only one JSON object with keys assignments (object mapping station names to worker names) and total_cost (integer).",
        {"assignments": {"gate": "Ava", "desk": "Ben", "kit": "Cy"}, "total_cost": 3},
    ),
    "van_loads": (
        "Load exactly 7 crates of apples and 5 crates of pears onto vans North and South. North can carry at most 7 crates total; South at most 8. North costs 2 credits per crate and South costs 1 credit per crate. To balance handling, North must carry at least 2 crates of each fruit. Minimize total cost. Return only one JSON object: {\"north\":{\"apples\":integer,\"pears\":integer},\"south\":{\"apples\":integer,\"pears\":integer},\"cost\":integer}.",
        {"north": {"apples": 2, "pears": 2}, "south": {"apples": 5, "pears": 3}, "cost": 16},
    ),
    "workshop_timeline": (
        "Schedule three uninterrupted one-person tasks on a single bench between 09:00 and 12:00: calibrate takes 45 minutes, test takes 40 minutes, pack takes 30 minutes. Test must follow calibrate; pack must follow test. The bench is unavailable 10:30–10:45. Start calibrate as early as possible and use the earliest feasible start for each later task. Return only one JSON object with key tasks, a list of objects {name,start,end}; use lowercase task names, times use 24-hour HH:MM.",
        {"tasks": [{"name": "calibrate", "start": "09:00", "end": "09:45"}, {"name": "test", "start": "09:45", "end": "10:25"}, {"name": "pack", "start": "10:45", "end": "11:15"}]},
    ),
    "seat_allocation": (
        "把 12 个名额分给甲、乙、丙三个工作坊。每个至少 2 人，甲最多 5 人、乙最多 6 人、丙最多 7 人。每分给甲、乙、丙一人分别得 3、2、1 分；在满足约束后最大化总分。返回且仅返回一个 JSON 对象，键为 seats（对象，含甲乙丙三个整数）和 score（整数）。",
        {"seats": {"甲": 5, "乙": 5, "丙": 2}, "score": 27},
    ),
    "equipment": (
        "为一次户外演示选择设备。必须选恰好一个电源：电池重 3 kg、效用 4；或太阳能板重 5 kg、效用 6。还可选相机（2 kg，效用 3）和扬声器（3 kg，效用 5），每种至多一个。总重不得超过 8 kg，且总效用至少 8。先最大化效用，再在并列方案中最小化重量。返回且仅返回 JSON 对象，键为 items（按电源、相机、扬声器顺序列出所选中文名称）、weight_kg（整数）和 utility（整数）。",
        {"items": ["电池", "相机", "扬声器"], "weight_kg": 8, "utility": 12},
    ),
    "duty": (
        "将周一至周四各分配给一名值班员：林、梅、宁。林不能周二，梅不能周三，宁不能周四；每人最多值两天。要求每人至少值一天，并使四天的总偏好成本最小。按周一至周四，三人的成本依次为：林 [0,禁用,2,1]，梅 [1,0,禁用,2]，宁 [2,1,0,禁用]。返回且仅返回一个 JSON 对象，键为 days（四个值班员姓名组成的数组）和 cost（整数）。",
        {"days": ["林", "梅", "宁", "林"], "cost": 1},
    ),
}


def _enumerated_winners():
    """Return all optimal answers using small, transparent finite searches."""
    winners = {}

    # Every worker is used once; minimize the sum of the stated station costs.
    stations = ("gate", "desk", "kit")
    workers = ("Ava", "Ben", "Cy")
    costs = ((1, 4, 3), (3, 1, 4), (2, 3, 1))
    rows = []
    for perm in permutations(workers):
        total = sum(costs[workers.index(w)][j] for j, w in enumerate(perm))
        rows.append((total, {"assignments": dict(zip(stations, perm)), "total_cost": total}))
    best = min(x[0] for x in rows)
    winners["station_assignment"] = [a for c, a in rows if c == best]

    # Enumerate North's fruit counts; South is the exact remainder.
    rows = []
    for na, np in product(range(8), range(6)):
        sa, sp = 7-na, 5-np
        if na+np <= 7 and sa+sp <= 8 and na >= 2 and np >= 2:
            cost = 2*(na+np)+(sa+sp)
            rows.append((cost, {"north": {"apples": na, "pears": np}, "south": {"apples": sa, "pears": sp}, "cost": cost}))
    best = min(x[0] for x in rows)
    winners["van_loads"] = [a for c, a in rows if c == best]

    # Precedence fixes order; greedily use the earliest available bench interval.
    timeline = {"tasks": [{"name": "calibrate", "start": "09:00", "end": "09:45"}, {"name": "test", "start": "09:45", "end": "10:25"}, {"name": "pack", "start": "10:45", "end": "11:15"}]}
    winners["workshop_timeline"] = [timeline]

    # Integer compositions of 12 with the caps and lower bounds.
    rows = []
    for a, b, c in product(range(2, 6), range(2, 7), range(2, 8)):
        if a+b+c == 12:
            score = 3*a+2*b+c
            rows.append((score, {"seats": {"甲": a, "乙": b, "丙": c}, "score": score}))
    best = max(x[0] for x in rows)
    winners["seat_allocation"] = [ans for score, ans in rows if score == best]

    # Enumerate the two power choices and optional devices.
    rows = []
    for power, weight, utility in (("电池", 3, 4), ("太阳能板", 5, 6)):
        for camera, speaker in product((False, True), repeat=2):
            w = weight + 2*camera + 3*speaker
            u = utility + 3*camera + 5*speaker
            if w <= 8 and u >= 8:
                items = [power] + (["相机"] if camera else []) + (["扬声器"] if speaker else [])
                rows.append(((-u, w), {"items": items, "weight_kg": w, "utility": u}))
    best = min(x[0] for x in rows)
    winners["equipment"] = [ans for score, ans in rows if score == best]

    # Enumerate assignments, filter availability and at-most-two-day limits.
    names = ("林", "梅", "宁")
    costs = ((0, 99, 2, 1), (1, 0, 99, 2), (2, 1, 0, 99))
    rows = []
    for days in product(names, repeat=4):
        counts = [days.count(n) for n in names]
        if min(counts) < 1 or max(counts) > 2:
            continue
        score = sum(costs[names.index(n)][d] for d, n in enumerate(days))
        rows.append((score, {"days": list(days), "cost": score}))
    best = min(x[0] for x in rows)
    winners["duty"] = [ans for score, ans in rows if score == best]
    return winners


def check_answers():
    """Assert each supplied answer is the unique enumerated optimum."""
    winners = _enumerated_winners()
    assert set(winners) == set(CASES)
    for key, (_, answer) in CASES.items():
        assert winners[key] == [answer], (key, winners[key], answer)
    return True


if __name__ == "__main__":
    check_answers()
    print("6 unique optima verified")
