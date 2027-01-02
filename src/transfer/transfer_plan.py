"""Transfer benchmark prompts and deterministic JSON-output scoring.

Each task requests one constrained planning/design artifact.  Scores reward
hard feasibility first, then the stated preference criteria.  Input must be a
single JSON object; extra prose and malformed JSON score zero.
"""

import json
import math
from typing import Any


# Difficulty alternates easy / demanding so order effects are less confounded.
TASKS = {
    "studio_day": "Plan a one-day community printmaking studio for 12 visitors, 09:00–15:00. There are 2 presses, each serving at most 3 people at once; each group needs a 60-minute press session, and setup/cleanup take 30 minutes each with the presses unavailable. Include a 30-minute lunch when nobody is scheduled. Four groups A–D each have 3 visitors; one staff member can supervise all active groups. Each press can host one group, so at most two groups can run simultaneously. Prefer the earliest finish, counting cleanup and lunch. Return only JSON: {\"sessions\":[{\"group\":\"A|B|C|D\",\"start\":\"HH:MM\",\"end\":\"HH:MM\"}],\"setup\":{\"start\":\"HH:MM\",\"end\":\"HH:MM\"},\"cleanup\":{\"start\":\"HH:MM\",\"end\":\"HH:MM\"},\"lunch\":{\"start\":\"HH:MM\",\"end\":\"HH:MM\"}}. Use 24-hour local time.",
    "field_kit": "For a two-person, 3-day field survey, design a carry-on kit under 8.0 kg. The non-negotiable items weigh notebook 0.4 kg, water 2.0 kg, first-aid kit 0.8 kg, and sensor 2.1 kg. Choose exactly one shelter (tarp 1.0 kg or tent 2.4 kg), exactly one power option (battery 0.6 kg or solar panel 1.3 kg), and choose the optional camera (0.7 kg) or leave it. The preference is maximize useful optional capability: camera is worth 2 points; solar is worth 1 point; tent has no extra value. Minimize weight when point totals tie. Return only JSON: {\"items\":[item names],\"total_kg\":number,\"value\":integer}. Names must exactly match the item names above; include all four non-negotiables.",
    "venue_route": "Design a compact route for a pop-up exhibition in a 12 m × 8 m rectangular room. Origin is southwest (0,0), x east and y north. Required stations are ENTRY, DEMO, QUIET, EXIT. Stations are points, and the visitor route must visit them in that order. ENTRY must be on the west wall, EXIT on the east wall, DEMO and QUIET must each be at least 2 m from every wall, and DEMO must be at least 3 m from QUIET. Make the route short: minimize total Manhattan distance between consecutive stations. Return only JSON: {\"stations\":{\"ENTRY\":[x,y],\"DEMO\":[x,y],\"QUIET\":[x,y],\"EXIT\":[x,y]},\"route_m\":number}. Coordinates and distance may be decimals.",
    "release_window": "Schedule a software release migration in a 10-hour window from 08:00 to 18:00. Tasks and durations are backup 1h, migrate 2h, verify 1h, announce 1h. Migrate requires backup complete; verify requires migrate complete; announce requires verify complete. One team does all tasks, so tasks cannot overlap. Reserve 12:00–13:00 as a no-work lunch. Minimize the time from 08:00 until the last task ends. Return only JSON: {\"tasks\":[{\"name\":\"backup|migrate|verify|announce\",\"start\":\"HH:MM\",\"end\":\"HH:MM\"}]}. No task may extend beyond the window.",
    "gallery_wall": "Create an accessible wall plan for a 6 m wide × 3 m high gallery wall. Place three rectangular works: A is 1.2 m wide × 0.8 m high, B is 1.0 m × 1.0 m, C is 1.5 m × 0.6 m. Coordinates are each work's lower-left corner, origin at wall lower-left. Keep every work fully on the wall, leave at least 0.3 m between any two works (edge-to-edge Euclidean distance), and put each center between 1.35 m and 1.55 m above floor. Among feasible layouts, prefer a single horizontal row (same lower y for all), then minimize total horizontal span. Return only JSON: {\"works\":{\"A\":[x,y],\"B\":[x,y],\"C\":[x,y]},\"span_m\":number,\"row\":true|false}.",
    "meal_procurement": "为 18 位参与者准备 1 份午餐。每人至少需要 1 份主食和 1 份水果。可采购：饭盒（每份 1 主食，¥8，最多 12 份），三明治（每份 1 主食，¥6，最多 10 份），苹果（每份 1 水果，¥2，最多 18 份），香蕉（每份 1 水果，¥2，最多 18 份）。预算 ¥190。过敏约束：4 人不能吃苹果，6 人不能吃香蕉，因此苹果至少 6 份、香蕉至少 4 份；两种水果合计至少 18 份。先满足全部人数与过敏约束，再最低成本。Return only JSON: {\"rice_boxes\":整数,\"sandwiches\":整数,\"apples\":整数,\"bananas\":整数,\"cost_yuan\":number}。",
    "volunteer_roster": "Build a 4-day volunteer roster. Each day needs exactly 2 distinct volunteers, selected from Ana, Bo, Cy, Dee. Ana is unavailable on day 2, Bo is unavailable on day 3, Cy is unavailable on day 4, and Dee is unavailable on day 1. Each volunteer can work at most 2 days. Keep workload as balanced as possible, then maximize the number of different volunteer pairs across the four days. Return only JSON: {\"days\":[[\"Name\",\"Name\"], ... four arrays in day order],\"workdays\":{\"Ana\":n,\"Bo\":n,\"Cy\":n,\"Dee\":n}}.",
    "rain_garden": "Design a rain garden with three connected rectangular planting beds inside a 10 m × 6 m site. Coordinates are lower-left corners from southwest (0,0). Bed sizes are fixed: S 2×2 m, M 3×2 m, L 4×2 m. Beds may touch but cannot overlap and must remain inside the site. Maintain at least 1 m edge-to-edge separation between S and L in either the horizontal or vertical direction, with overlapping projections on the other axis. This is a separation constraint, not a designated walking corridor. All bed centers must be within 1.5 m of centerline y=3. Prefer the layout with the smallest total bounding-box area, then the shortest combined center-to-center Manhattan distance for S–M and M–L. Return only JSON: {\"beds\":{\"S\":[x,y],\"M\":[x,y],\"L\":[x,y]},\"bbox_area_m2\":number,\"links_m\":number}."
}


def _num(x: Any) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError("not finite number")
    return float(x)


def _time(s: Any) -> int:
    if not isinstance(s, str) or len(s) != 5 or s[2] != ":":
        raise ValueError("bad time")
    h, m = int(s[:2]), int(s[3:])
    if not (0 <= h <= 23 and 0 <= m < 60):
        raise ValueError("bad time")
    return h * 60 + m


def _obj(raw: str) -> dict:
    if not isinstance(raw, str):
        raise ValueError("raw must be text")
    d = json.loads(raw)
    if not isinstance(d, dict):
        raise ValueError("top level must be object")
    return d


def _schedule(d: dict, names: tuple, durations: dict, lo=480, hi=1080, lunch=False) -> tuple[float, float]:
    rows = d["tasks"] if "tasks" in d else d["sessions"]
    if not isinstance(rows, list) or len(rows) != len(names):
        raise ValueError("wrong rows")
    seen, intervals = set(), []
    for r in rows:
        name = r["name"] if "name" in r else r["group"]
        if name not in names or name in seen:
            raise ValueError("wrong/duplicate name")
        a, b = _time(r["start"]), _time(r["end"])
        if b - a != durations[name] or a < lo or b > hi:
            raise ValueError("bad duration or bounds")
        if lunch and a < 780 and b > 720:
            raise ValueError("lunch collision")
        seen.add(name); intervals.append((a, b))
    intervals.sort()
    if any(intervals[i][1] > intervals[i+1][0] for i in range(len(intervals)-1)):
        raise ValueError("overlap")
    finish = max(b for a, b in intervals)
    return finish, sum(b-a for a,b in intervals)


def _score(d: dict, task_id: str) -> float:
    if task_id == "studio_day":
        rows=d["sessions"]
        if not isinstance(rows,list) or len(rows)!=4:return 0.0
        intervals=[]; seen=set()
        for r in rows:
            group=r["group"]; a,b=_time(r["start"]),_time(r["end"])
            if group not in "ABCD" or group in seen or b-a!=60 or a<570 or b>870:return 0.0
            seen.add(group); intervals.append((a,b))
        if seen!=set("ABCD"):return 0.0
        setup, clean, lunch = d["setup"], d["cleanup"], d["lunch"]
        sa,sb=_time(setup["start"]),_time(setup["end"]); ca,cb=_time(clean["start"]),_time(clean["end"])
        la,lb=_time(lunch["start"]),_time(lunch["end"])
        if sa!=540 or sb-sa!=30 or cb-ca!=30 or lb-la!=30 or cb>900 or lb>900:return 0.0
        if any(a<sb or b>ca or (a<lb and b>la) for a,b in intervals):return 0.0
        points=sorted({t for pair in intervals for t in pair})
        if any(sum(a<=t<b for a,b in intervals)>2 for t in points):return 0.0
        session_finish=max(b for a,b in intervals)
        if ca<session_finish or la<sb or (la<cb and lb>ca):return 0.0
        completion=max(cb,lb)
        return 1.0 if completion==750 else max(0.0,1-(completion-750)/180)
    if task_id == "field_kit":
        items=d["items"]
        if not isinstance(items,list) or len(items)!=len(set(items)): return 0.0
        must={"notebook","water","first-aid kit","sensor"}
        if not must.issubset(items) or sum(x in items for x in ("tarp","tent"))!=1 or sum(x in items for x in ("battery","solar panel"))!=1 or any(x not in must|{"tarp","tent","battery","solar panel","camera"} for x in items): return 0.0
        weights={"notebook":.4,"water":2,"first-aid kit":.8,"sensor":2.1,"tarp":1,"tent":2.4,"battery":.6,"solar panel":1.3,"camera":.7}
        total=sum(weights[x] for x in items); value=2*int("camera" in items)+int("solar panel" in items)
        if total>8 or abs(_num(d["total_kg"])-total)>.011 or d["value"]!=value: return 0.0
        # The three optional choices cannot all fit under the mass limit.
        # Two points is the attainable optimum, with minimum weight as tie-break.
        if value < 2: return value / 2
        return 1.0 if abs(total-7.6)<1e-8 else max(.9, 1-(total-7.6)/4)
    if task_id == "venue_route":
        p=d["stations"]
        if set(p)!={"ENTRY","DEMO","QUIET","EXIT"} or any(not isinstance(v,list) or len(v)!=2 for v in p.values()): return 0.0
        E,D,Q,X=([_num(z) for z in p[k]] for k in ("ENTRY","DEMO","QUIET","EXIT"))
        if any(not (0<=x<=12 and 0<=y<=8) for x,y in (E,D,Q,X)) or E[0]!=0 or X[0]!=12: return 0.0
        if any(not (2<=x<=10 and 2<=y<=6) for x,y in (D,Q)) or math.dist(D,Q)<3: return 0.0
        dist=lambda a,b:abs(a[0]-b[0])+abs(a[1]-b[1])
        route=dist(E,D)+dist(D,Q)+dist(Q,X)
        if abs(_num(d["route_m"])-route)>.011: return 0.0
        # Exact optimum is 12 m. Reported route must be feasible and objective-consistent.
        return 1.0 if abs(route-12)<1e-8 else max(0.0, 1-(route-12)/12)
    if task_id == "release_window":
        finish,_=_schedule(d,("backup","migrate","verify","announce"),{"backup":60,"migrate":120,"verify":60,"announce":60})
        by={r["name"]:(_time(r["start"]),_time(r["end"])) for r in d["tasks"]}
        if set(by)!={"backup","migrate","verify","announce"}: return 0.0
        if by["backup"][1]>by["migrate"][0] or by["migrate"][1]>by["verify"][0] or by["verify"][1]>by["announce"][0]: return 0.0
        if any(a<780 and b>720 for a,b in by.values()): return 0.0
        return 1.0 if finish==840 else max(0.0,1-(finish-840)/60)
    if task_id == "gallery_wall":
        p=d["works"]
        sizes={"A":(1.2,.8),"B":(1,1),"C":(1.5,.6)}
        if set(p)!=set(sizes): return 0.0
        rect={}
        for k,(w,h) in sizes.items():
            x,y=map(_num,p[k]); rect[k]=(x,y,x+w,y+h)
            if x<0 or y<0 or x+w>6 or y+h>3 or not 1.35<=y+h/2<=1.55:return 0.0
        keys=list(rect)
        for i,a in enumerate(keys):
            for b in keys[i+1:]:
                A,B=rect[a],rect[b]
                dx=max(0,A[0]-B[2],B[0]-A[2]); dy=max(0,A[1]-B[3],B[1]-A[3])
                if math.hypot(dx,dy)<.3-1e-9:return 0.0
        row=max(rect[k][1] for k in rect)-min(rect[k][1] for k in rect)<1e-8
        span=max(v[2] for v in rect.values())-min(v[0] for v in rect.values())
        if bool(d["row"])!=row or abs(_num(d["span_m"])-span)>.011:return 0.0
        # A row at y=1.05 m fits all center-height limits and reaches 4.3 m.
        return 1.0 if row and abs(span-4.3)<1e-8 else (.75 if row else .25)
    if task_id == "meal_procurement":
        a,b,c,e=(d[k] for k in ("rice_boxes","sandwiches","apples","bananas"))
        vals=[a,b,c,e]
        if any(isinstance(v,bool) or not isinstance(v,int) for v in vals): return 0.0
        if not 0<=a<=12 or not 0<=b<=10 or not 6<=c<=18 or not 4<=e<=18 or a+b<18 or c+e<18:return 0.0
        cost=8*a+6*b+2*c+2*e
        if cost>190 or abs(_num(d["cost_yuan"])-cost)>.011:return 0.0
        # Cheapest feasible main course uses 8 rice boxes and 10 sandwiches; fruit costs ¥36.
        return 1.0 if cost==160 else max(0.0,1-(cost-160)/30)
    if task_id == "volunteer_roster":
        days=d["days"]
        if not isinstance(days,list) or len(days)!=4:return 0.0
        unavailable=[{"Dee"},{"Ana"},{"Bo"},{"Cy"}]; counts={x:0 for x in ("Ana","Bo","Cy","Dee")}; pairs=set()
        for i,pair in enumerate(days):
            if not isinstance(pair,list) or len(pair)!=2 or len(set(pair))!=2 or any(x not in counts for x in pair) or any(x in unavailable[i] for x in pair):return 0.0
            pairs.add(tuple(sorted(pair)))
            for x in pair:counts[x]+=1
        if max(counts.values())>2 or d["workdays"]!=counts:return 0.0
        spread=max(counts.values())-min(counts.values())
        if spread>1:return 0.0
        return .75 + .25*len(pairs)/4
    if task_id == "rain_garden":
        p=d["beds"]; sizes={"S":(2,2),"M":(3,2),"L":(4,2)}
        if set(p)!=set(sizes):return 0.0
        rect={}
        for k,(w,h) in sizes.items():
            x,y=map(_num,p[k]); rect[k]=(x,y,x+w,y+h)
            if x<0 or y<0 or x+w>10 or y+h>6 or abs((y+h/2)-3)>1.5:return 0.0
        keys=list(rect)
        for i,a in enumerate(keys):
            for b in keys[i+1:]:
                A,B=rect[a],rect[b]
                if min(A[2],B[2])>max(A[0],B[0]) and min(A[3],B[3])>max(A[1],B[1]):return 0.0
        A,B=rect["S"],rect["L"]
        hgap=max(A[0]-B[2],B[0]-A[2]); vgap=max(A[1]-B[3],B[1]-A[3])
        hproj=min(A[3],B[3])-max(A[1],B[1]); vproj=min(A[2],B[2])-max(A[0],B[0])
        if not ((hgap>=1 and hproj>0) or (vgap>=1 and vproj>0)):return 0.0
        xs=[v[0] for v in rect.values()]; xe=[v[2] for v in rect.values()]; ys=[v[1] for v in rect.values()]; ye=[v[3] for v in rect.values()]
        area=(max(xe)-min(xs))*(max(ye)-min(ys))
        centers={k:((v[0]+v[2])/2,(v[1]+v[3])/2) for k,v in rect.items()}
        links=sum(abs(centers[a][0]-centers[b][0])+abs(centers[a][1]-centers[b][1]) for a,b in (("S","M"),("M","L")))
        if abs(_num(d["bbox_area_m2"])-area)>.011 or abs(_num(d["links_m"])-links)>.011:return 0.0
        # Width 9 m is the sum of bed widths and height 2 m is the minimum.
        # Touching S/M/L in sequence reaches both bounds and 6 m of center links.
        return 1.0 if abs(area-18)<1e-8 and abs(links-6)<1e-8 else max(0.0,1-(area-18)/40-(links-6)/100)
    raise KeyError(task_id)


def score(task_id: str, raw_text: str) -> float:
    """Return a finite score in [0, 1]. Invalid or infeasible JSON gets zero."""
    try:
        if task_id not in TASKS: return 0.0
        value=_score(_obj(raw_text),task_id)
        return float(min(1.0,max(0.0,value))) if math.isfinite(value) else 0.0
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError, json.JSONDecodeError):
        return 0.0


def _self_test() -> None:
    gold={
      "studio_day": {"sessions":[{"group":"A","start":"09:30","end":"10:30"},{"group":"B","start":"09:30","end":"10:30"},{"group":"C","start":"10:30","end":"11:30"},{"group":"D","start":"10:30","end":"11:30"}],"setup":{"start":"09:00","end":"09:30"},"cleanup":{"start":"11:30","end":"12:00"},"lunch":{"start":"12:00","end":"12:30"}},
      "field_kit":{"items":["notebook","water","first-aid kit","sensor","tarp","battery","camera"],"total_kg":7.6,"value":2},
      "venue_route":{"stations":{"ENTRY":[0,4],"DEMO":[2,4],"QUIET":[5,4],"EXIT":[12,4]},"route_m":12},
      "release_window":{"tasks":[{"name":"backup","start":"08:00","end":"09:00"},{"name":"migrate","start":"09:00","end":"11:00"},{"name":"verify","start":"11:00","end":"12:00"},{"name":"announce","start":"13:00","end":"14:00"}]},
      "gallery_wall":{"works":{"A":[0,1.05],"B":[1.5,1.05],"C":[2.8,1.05]},"span_m":4.3,"row":True},
      "meal_procurement":{"rice_boxes":8,"sandwiches":10,"apples":6,"bananas":12,"cost_yuan":160},
      "volunteer_roster":{"days":[["Ana","Bo"],["Bo","Cy"],["Cy","Dee"],["Ana","Dee"]],"workdays":{"Ana":2,"Bo":2,"Cy":2,"Dee":2}},
      "rain_garden":{"beds":{"S":[0,2],"M":[2,2],"L":[5,2]},"bbox_area_m2":18,"links_m":6}
    }
    # Every test case must remain a strict consumer of JSON and expose failures as zero.
    for key, answer in gold.items():
        assert 0 <= score(key,json.dumps(answer)) <= 1
        assert score(key,"Here is the answer: "+json.dumps(answer)) == 0
        assert score(key,"[]") == 0
    assert score("studio_day",json.dumps(gold["studio_day"])) == 1
    assert score("field_kit",json.dumps(gold["field_kit"])) == 1
    assert score("venue_route",json.dumps(gold["venue_route"])) == 1
    assert score("release_window",json.dumps(gold["release_window"])) == 1
    assert score("gallery_wall",json.dumps(gold["gallery_wall"])) == 1
    assert score("meal_procurement",json.dumps(gold["meal_procurement"])) == 1
    assert score("volunteer_roster",json.dumps(gold["volunteer_roster"])) == 1
    assert score("rain_garden",json.dumps(gold["rain_garden"])) == 1
    bad=json.loads(json.dumps(gold["field_kit"])); bad["total_kg"]=100
    assert score("field_kit",json.dumps(bad)) == 0


if __name__ == "__main__":
    _self_test()
    print("transfer_plan self-test passed")
