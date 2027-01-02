"""Second screening set. The false draft changes exactly one rule."""
from itertools import combinations, product


CASES = {}

def add(key, text, solve, error):
    good, bad = solve(True), solve(False)
    CASES[key] = text, good, bad, error


def shifts(exact):
    return sum(set(t)==set('ABC') and all(a!=b for a,b in zip(t,t[1:]))
               and t.count('A')==3 and t[2]!='B' and (not exact or t[0]!=t[-1])
               for t in product('ABC',repeat=7))


add('shifts', 'A repeating seven-day roster has one of A, B, C on duty each day. All three must appear, A exactly three times. B cannot work day 3. No one can work consecutive days, including day 7 followed by day 1. How many rosters are there, counting different assignments to numbered days separately?', shifts, '遗漏跨周相邻限制')


def routes(exact):
    count=0
    for east in combinations(range(12),7):
        t=[int(i in east) for i in range(12)]
        points=[(sum(t[:i]),i-sum(t[:i])) for i in range(13)]
        count+=((3,2) in points and (5,4) not in points
                and (not exact or (1,2) not in points))
    return count


add('routes', 'On a square grid, take unit steps east or north from (0,0) to (7,5). Visit (3,2) and avoid both (1,2) and (5,4). How many different paths are allowed?', routes, '遗漏第一个禁点')


def panels(exact):
    return sum(len(set(t)&{1,2,3,4,5})>=2 and not {2,7}<=set(t)
               and (not exact or (4 in t)==(8 in t))
               for t in combinations(range(1,13),5))


add('panels', 'Choose a five-person panel from people 1 through 12. At least two must be from 1 through 5. People 2 and 7 cannot both serve. People 4 and 8 either both serve or both stay off. How many different panels are possible?', panels, '忽略同进同退')


def dispatch(exact):
    end=[0,0]
    wait=0
    for time,length in [(0,7),(1,5),(3,8),(4,3),(5,9),(9,4),(12,6),(13,8),(20,3)]:
        i=end.index(min(end))
        start=max(time,end[i])
        if exact and i==0 and start<15 and start+length>10:
            start=15
        wait+=start-time
        end[i]=start+length
    return wait


add('dispatch', 'Two desks A and B start free at time 0. Process jobs in listed order (arrival,duration): (0,7),(1,5),(3,8),(4,3),(5,9),(9,4),(12,6),(13,8),(20,3). Assign each to the desk with the smaller current last finish time, breaking ties toward A, before considering maintenance. Start at the later of arrival and desk finish. If this would make a job on A overlap maintenance [10,15), delay its start to 15 without reassigning. Endpoints touching are fine. What is the sum of start time minus arrival over all jobs?',dispatch,'遗漏维修延迟')


def stock(exact):
    onhand,backlog=23,0
    orders=[0]*10
    total=0
    for i,demand in enumerate([9,11,8,16,7,15,18,5]):
        onhand+=orders[i]-demand-backlog
        backlog=max(0,-onhand)
        onhand=max(0,onhand)
        total+=backlog
        if onhand+(orders[i+1] if exact else 0)-backlog<12:
            orders[i+2]=20
    return total


add('backlog','Start day 1 with 23 units, no orders in transit and no backlog. Daily demand for eight days is 9,11,8,16,7,15,18,5. Each morning receive due orders, then serve old backlog and new demand from stock. Carry unmet units forward as backlog. Each evening if stock plus units in transit minus backlog is strictly below 12, order one lot of 20 arriving on the morning of day d+2, where d is today. Sum the eight evening backlog counts, counting a unit again each day it remains unfilled.',stock,'补货时忽略在途订单')


def crates(exact):
    weights=[5,13,7,17,9,14,8,11,6,10,4]
    bins=[]
    for w in weights:
        eligible=[i for i,b in enumerate(bins) if b+w<=30]
        if not eligible:
            bins.append(w)
        else:
            i=max(eligible,key=lambda i:bins[i]) if exact else eligible[0]
            bins[i]+=w
    return sum((i+1)*b for i,b in enumerate(bins))


add('crates','Pack weights 5,13,7,17,9,14,8,11,6,10,4 in this order into bins of capacity 30. Use the fullest existing bin that can accept the item, ties to the oldest. Open a new bin only if necessary. Bins are numbered from 1 in creation order. What is the sum over bins of bin number times final load?',crates,'误用首个可用箱')
