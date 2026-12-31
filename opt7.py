"""Ten compact constrained-planning optimization tasks for independent screening."""
from itertools import combinations, permutations, product

CASES = {}


def add(key, text, solve, error):
    good, bad = solve(True), solve(False)
    assert isinstance(good, int) and good >= 0 and isinstance(bad, int) and bad >= 0
    assert good != bad and len(str(good)) == len(str(bad)), (key, good, bad)
    CASES[key] = (text, good, bad, error)


# Choose a portfolio subject to budget, labor, and a dependency.
def portfolio(exact):
    items = [(8, 5, 4, 18), (6, 4, 3, 26), (7, 6, 5, 50),
             (5, 3, 4, 23), (4, 5, 2, 21), (9, 7, 6, 43)]
    best = 0
    for mask in range(1 << len(items)):
        chosen = [i for i in range(len(items)) if mask >> i & 1]
        cost = sum(items[i][0] for i in chosen)
        hours = sum(items[i][1] for i in chosen)
        gain = sum(items[i][3] for i in chosen)
        if cost <= 24 and hours <= 20 and (not exact or 2 not in chosen or 0 in chosen):
            best = max(best, gain)
    return best

add('portfolio', 'A team may undertake any subset of six projects. Their (cost, staff-hours, value) are P=(8,5,18), Q=(6,4,26), R=(7,6,50), S=(5,3,23), T=(4,5,21), and U=(9,7,43). Total cost may not exceed 24 and total staff-hours may not exceed 20. Project R requires P to be included. What is the greatest total value?', portfolio, '忽略项目依赖条件')


# Integer production mix, with materials, labor, and storage constraints.
def production(exact):
    best = 0
    for a in range(9):
        for b in range(9):
            for c in range(9):
                if 3*a+2*b+4*c <= 22 and 2*a+4*b+c <= 20 and a+b+2*c <= 12:
                    if not exact or 2*a+b+3*c <= 13:
                        best = max(best, 17*a+23*b+29*c)
    return best

add('production', 'A workshop makes nonnegative integer quantities of lamps A, B, and C. Each A uses (3 metal, 2 labor-hours, 1 shelf unit) and earns 17 credits; each B uses (2,4,1) and earns 23; each C uses (4,1,2) and earns 29. Available limits are 22 metal, 20 labor-hours, and 12 shelf units. A separate finishing station can process at most 13 units, where A uses 2 station units, B uses 1, and C uses 3. What is the maximum total earnings?', production, '遗漏精加工工位容量')


# Maximize scheduled jobs with release times, deadlines, and one machine.
def jobs(exact):
    data = [(0,5,4,12),(1,4,3,10),(3,8,2,16),(4,7,4,15),(6,10,3,14),(8,13,2,11)]
    best = 0
    for order in permutations(range(len(data))):
        t = 0; reward = 0; used = 0
        for i in order:
            release, deadline, duration, value = data[i]
            if used >> i & 1: continue
            start = max(t, release)
            finish = start + duration
            if finish <= deadline and (not exact or finish <= 10):
                t = finish; reward += value; used |= 1 << i
        best = max(best, reward)
    return best

add('jobs', 'A single machine can process at most one job at a time, without interruption. Each job has (release time, deadline, processing time, reward): J1=(0,5,4,12), J2=(1,4,3,10), J3=(3,8,2,16), J4=(4,7,4,15), J5=(6,10,3,14), J6=(8,13,2,11). A job earns its reward only if it starts no earlier than release and finishes by its deadline. The machine is available only through time 10. Choose a feasible schedule maximizing total reward. What is that maximum?', jobs, '忽略机器可用时段上限')


# Assign four crews to sites; maximize benefit, subject to site-specific time and
# a pair of crews sharing a limited specialist resource.
def assign(exact):
    gains = ((19,15,50,12),(14,20,16,11),(13,17,21,50),(16,12,14,22))
    best = 0
    for p in permutations(range(4)):
        # each tuple maps site to crew; all assignments use 4 crew-hours total
        val = sum(gains[p[s]][s] for s in range(4))
        # Crew 1 and 3 cannot both be sent to the two remote sites (sites 2,3).
        if not exact or not (p[2] in (0,2) and p[3] in (0,2)):
            best = max(best, val)
    return best

add('crews', 'Four crews must each be assigned to exactly one of four sites, one crew per site. The benefit for crew i at site j is the entry in row i, column j of this table: [[19,15,50,12],[14,20,16,11],[13,17,21,50],[16,12,14,22]]. Sites 3 and 4 are remote, and crews 1 and 3 share a specialist vehicle, so at most one of those two crews may be assigned to a remote site. What is the greatest total benefit?', assign, '忽略共享车辆限制')


# Choose whole shipments under weight, volume, and refrigeration capacity.
def freight(exact):
    items = [(8,3,2,27),(7,4,0,24),(6,2,3,22),(9,5,2,31),(5,3,1,18),(4,2,0,13),(8,1,4,26)]
    best = 0
    for mask in range(1 << len(items)):
        chosen = [items[i] for i in range(len(items)) if mask >> i & 1]
        if (sum(x[0] for x in chosen) <= 32 and sum(x[1] for x in chosen) <= 17
                and (not exact or sum(x[2] for x in chosen) <= 5)):
            best = max(best, sum(x[3] for x in chosen))
    return best

add('freight', 'A truck may take any whole subset of seven shipments. Each shipment has (weight, floor-space units, refrigerated-space units, profit): A=(8,3,2,27), B=(7,4,0,24), C=(6,2,3,22), D=(9,5,2,31), E=(5,3,1,18), F=(4,2,0,13), G=(8,1,4,26). The truck limits are 32 weight units, 17 floor-space units, and 5 refrigerated-space units. What is the maximum total profit?', freight, '忽略冷藏空间容量')


# Allocate water to three fields; maximize harvest score.
def fields(exact):
    best = 0
    # x,y,z are integer irrigation blocks
    for x,y,z in product(range(17), repeat=3):
        if x+y+z <= 16 and 2*x+y+3*z <= 50 and (not exact or x+2*y+z <= 12):
            if True:
                best = max(best, 8*x+11*y+15*z)
    return best

add('fields', 'A farm allocates nonnegative whole irrigation blocks x, y, z to fields A, B, and C. Harvest scores are 8, 11, and 15 points per block, respectively. Water use is one block per irrigation block, with at most 16 total. Pump workload is 2x+y+3z and may not exceed 50; labor workload x+2y+z may not exceed 12. What is the greatest harvest score?', fields, '忽略劳动力上限')


# Order jobs to minimize total completion time with sequence-dependent setup.
def sequencing(exact):
    proc = (4,6,3,5,2,7)
    setup = ((0,2,1,3,2,1),(1,0,2,1,3,2),(2,1,0,2,1,3),
             (1,3,2,0,2,1),(3,2,1,2,0,2),(2,1,3,1,2,0))
    best = None
    for p in permutations(range(6)):
        t=0; total=0
        for k,j in enumerate(p):
            if exact and k: t += setup[p[k-1]][j]
            t += proc[j]
            total += t
        best = total if best is None else min(best,total)
    return best

add('sequence', 'Six jobs have processing times J1=4, J2=6, J3=3, J4=5, J5=2, and J6=7 hours. A single machine processes all jobs once starting at time zero in any order. When one job immediately follows another, add the setup hours from this directed table (rows are the preceding job, columns the next job): [[0,2,1,3,2,1],[1,0,2,1,3,2],[2,1,0,2,1,3],[1,3,2,0,2,1],[3,2,1,2,0,2],[2,1,3,1,2,0]]. The first job has no setup. Choose the order minimizing the sum of the six jobs’ completion times. What is the minimum sum?', sequencing, '遗漏相邻工序切换时间')


# Pick investments under cash and risk limits.
def investments(exact):
    data=[(9,3,25),(7,2,19),(8,5,28),(6,1,16),(5,4,21),(10,2,24),(4,3,14),(6,2,18)]
    best=0
    for mask in range(1<<len(data)):
        chosen=[data[i] for i in range(len(data)) if mask>>i&1]
        if sum(x[0] for x in chosen)<=34 and (not exact or sum(x[1] for x in chosen)<=13):
            best=max(best,sum(x[2] for x in chosen))
    return best

add('investments', 'A fund may buy any subset of eight indivisible notes. Each note has (cash cost, risk points, return): A=(9,3,25), B=(7,2,19), C=(8,5,28), D=(6,1,16), E=(5,4,21), F=(10,2,24), G=(4,3,14), H=(6,2,18). Total cost must be at most 34 and risk at most 13. What is the maximum total return?', investments, '忽略风险点数上限')


# Choose integer battery dispatch over three periods with energy and ramp limits.
def battery(exact):
    best=0
    # output integer units per period; demand caps are 5, 6, 4
    for a,b,c in product(range(6),range(7),range(5)):
        if a+b+c<=13 and abs(a-b)<=2 and abs(b-c)<=2:
            if not exact or a+2*b+c<=12:
                best=max(best, 6*a+8*b+5*c)
    return best

add('battery', 'A battery dispatches nonnegative integer output a, b, c in three successive periods, with caps 5, 6, and 4 units. Revenue per unit is 6, 8, and 5 credits in those periods. Total output cannot exceed 13 units, and output may change by at most 2 units between adjacent periods. A converter also limits a+2b+c to at most 12. What is the greatest total revenue?', battery, '遗漏转换器负载上限')


# Route through a small directed network, minimizing toll with time and stops.
def route(exact):
    # enumerate paths source 0 to destination 6, arcs: (u,v,toll,time)
    edges=[(0,1,4,2),(0,2,6,1),(0,3,5,3),(1,2,2,2),(1,4,5,3),(2,3,1,1),(2,4,4,2),(2,5,6,3),(3,5,3,2),(4,5,1,1),(4,6,5,3),(5,6,2,2),(3,6,8,3)]
    adj={i:[] for i in range(7)}
    for u,v,c,t in edges: adj[u].append((v,c,t))
    best=None
    def walk(u,seen,cost,time,n):
        nonlocal best
        if u==6:
            if time<=8 and (not exact or n<=2):
                best=cost if best is None else min(best,cost)
            return
        for v,c,t in adj[u]:
            if v not in seen and time+t<=8:
                walk(v,seen|{v},cost+c,time+t,n+1)
    walk(0,{0},0,0,0)
    return best

add('route', 'A courier travels on these one-way links from node S (0) to node T (6); each link is listed as (from,to,toll,time): (0,1,4,2), (0,2,6,1), (0,3,5,3), (1,2,2,2), (1,4,5,3), (2,3,1,1), (2,4,4,2), (2,5,6,3), (3,5,3,2), (4,5,1,1), (4,6,5,3), (5,6,2,2), (3,6,8,3). Nodes cannot be revisited. The route must take at most 8 time units and use at most 2 links. What is the minimum toll?', route, '忽略最多两段路的限制')


def verify():
    assert len(CASES) == 10
    for key, (text, good, bad, reason) in CASES.items():
        assert text and reason and good >= 0 and bad >= 0 and good != bad and len(str(good)) == len(str(bad))
        assert good != bad and len(str(good)) == len(str(bad)), (key, good, bad)
    return True


if __name__ == '__main__':
    verify()
    for key, (_, good, bad, reason) in CASES.items():
        print(key, good, bad, reason)
