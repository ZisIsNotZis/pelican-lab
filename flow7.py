"""Independent screening set of short stateful workflow simulations."""

CASES = {}


def add(key, text, solve, error):
    good, bad = solve(True), solve(False)
    CASES[key] = (text, good, bad, error)


def cache(exact):
    from collections import OrderedDict
    c = OrderedDict()
    hits = 0
    for x in "A B C A D B E C A D B E".split():
        if x in c:
            hits += 1
            if exact:
                c.move_to_end(x)
        else:
            if len(c) == 3:
                c.popitem(last=False)
            c[x] = None
    return hits


add('cache', 'An initially empty cache can hold three pages. Process these requests in order: A, B, C, A, D, B, E, C, A, D, B, E. A request is a hit if its page is present. On a miss, load the page; if full, evict the least recently requested page. What is the total number of hits?', cache, '把最久未装入页面当成最久未访问页面')


def priority_queue(exact):
    jobs = [(0, 'L', 4), (0, 'H', 3), (1, 'L', 2), (2, 'H', 4),
            (3, 'L', 3), (4, 'H', 2), (5, 'L', 4), (6, 'H', 3),
            (7, 'L', 2), (8, 'H', 4)]
    waiting, i, t, total = [], 0, 0, 0
    while i < len(jobs) or waiting:
        if not waiting and i < len(jobs) and t < jobs[i][0]:
            t = jobs[i][0]
        while i < len(jobs) and jobs[i][0] <= t:
            waiting.append((i, jobs[i]))
            i += 1
        if exact:
            k = min(range(len(waiting)), key=lambda k: (waiting[k][1][1] != 'H', waiting[k][0]))
        else:
            k = min(range(len(waiting)), key=lambda k: waiting[k][0])
        idx, (arr, _, dur) = waiting.pop(k)
        total += t - arr
        t += dur
    return total


add('priority_queue', 'One worker handles jobs nonpreemptively. Jobs arrive in this order as (arrival time, class, duration): (0,L,4), (0,H,3), (1,L,2), (2,H,4), (3,L,3), (4,H,2), (5,L,4), (6,H,3), (7,L,2), (8,H,4). At each timestamp admit all arrivals before dispatch. Whenever the worker is free, choose an arrived H job before any L job; within a class use arrival order. If none have arrived, wait. What is the sum of each job’s start time minus its arrival time?', priority_queue, '忽略高优先级类别')


def reservations(exact):
    # Capacity two; active reservations expire at the start of their expiry minute.
    events = [(0,'A',3),(1,'B',4),(2,'C',3),(3,'D',5),(4,'E',4),
              (5,'F',3),(6,'G',4),(7,'H',3),(8,'I',5),(9,'J',4)]
    active, accepted = [], 0
    for t, name, life in events:
        active = [(n,e) for n,e in active if e > t or (not exact and e == t)]
        if len(active) < 2:
            active.append((name, t+life))
            accepted += 1
        elif not exact:
            # faulty rule counts a reservation expiring at t as still active
            pass
    return accepted


add('reservations', 'An initially empty kiosk can hold at most two active reservations. Requests arrive as (minute, name, lifetime): (0,A,3), (1,B,4), (2,C,3), (3,D,5), (4,E,4), (5,F,3), (6,G,4), (7,H,3), (8,I,5), (9,J,4). At each request, first expire reservations whose expiry minute is less than or equal to the current minute. Accept the request only if fewer than two remain; an accepted request expires at arrival minute plus lifetime. How many requests are accepted?', reservations, '把到期时刻相等的预订仍视为有效')


def conveyor(exact):
    items = [('a',2),('b',5),('c',3),('d',4),('e',1),('f',6),('g',2),('h',4),('i',3),('j',5)]
    lanes = [[], []]
    for name, size in items:
        # Route to the shorter queue; tie goes to lane 1. Each item occupies size ticks.
        loads = [sum(s for _,s in q) for q in lanes]
        lane = min(range(2), key=lambda i: (loads[i], i)) if exact else (0 if len(lanes[0]) <= len(lanes[1]) else 1)
        lanes[lane].append((name,size))
    return sum((i+1)*sum(s for _,s in q) for i,q in enumerate(lanes))


add('conveyor', 'Items arrive in order with processing times: a:2, b:5, c:3, d:4, e:1, f:6, g:2, h:4, i:3, j:5. Assign each item immediately to the lane with the smaller total assigned processing time so far; ties go to lane 1. There are two lanes numbered 1 and 2. What is lane 1’s final total time plus twice lane 2’s final total time?', conveyor, '按队列件数而不是累计处理时间选道')


def retries(exact):
    delays = [1,2,1,3,2,1,2,1,3,2]
    # First attempts fail instantly at arrival; retry succeeds instantly when due.
    return sum(a + delay <= 8 if exact else a + delay < 8
               for a, delay in enumerate(delays))


add('retries', 'Ten tasks arrive one per minute at minutes 0 through 9. Each first attempt fails instantly, and its retry succeeds instantly at the arrival minute plus its delay. The delays in task order are 1,2,1,3,2,1,2,1,3,2 minutes. By the end of minute 8, how many distinct tasks have succeeded?', retries, '把恰在截止分钟重试成功的任务排除')


def inventory(exact):
    stock, pending, served = 13, 0, 0
    for need in [5,4,6,3,7,2,5,4,6,3]:
        stock += pending
        take = min(need, stock)
        served += take
        stock -= take
        pending = 6 if stock < (4 if exact else 5) else 0
    return served


add('inventory', 'A supply shelf starts with 13 units. For ten consecutive shifts, demand is 5,4,6,3,7,2,5,4,6,3 units. At each shift, satisfy as much demand as possible from on-shelf stock; unmet demand is lost. After serving demand, if stock is below 4, place one order for 6 units, but only when no order is already pending. Every order arrives at the start of the next shift. How many units are served in total?', inventory, '把低于4误作不超过4')


def transfer(exact):
    # Each transfer moves one packet from source to destination; reject if source empty.
    bins = {'A':2,'B':0,'C':0}
    moves = [('A','B'),('A','B'),('A','B'),('B','C'),('B','C'),('C','A'),('C','A'),('A','B'),('A','C'),('C','B'),('B','C'),('B','A')]
    successful = 0
    for src,dst in moves:
        if bins[src] > 0:
            bins[src] -= 1
            bins[dst] += 1
            successful += 1
        elif not exact:
            bins[dst] += 1  # flawed transfer creates a packet on an empty source
            successful += 1
    return successful


add('transfer', 'Three bins A, B, and C begin with 2, 0, and 0 packets. Process these one-packet transfers in order: A→B, A→B, A→B, B→C, B→C, C→A, C→A, A→B, A→C, C→B, B→C, B→A. A transfer succeeds only if its source has a packet immediately before the move; otherwise it is skipped. How many transfers succeed?', transfer, '空源转移时仍记为成功')


def doors(exact):
    # Two doors alternate service by earliest queued arrival; door 2 is offline at t=5..7.
    arrivals = [0,1,1,2,3,4,5,6,7,8]
    busy = [0,0]
    total = 0
    for a in arrivals:
        t = min(busy)
        choices = [i for i, value in enumerate(busy) if value == t]
        d = choices[0] if exact else choices[-1]
        start = max(a,t)
        if d == 1 and start < 7 and start+1 > 5:
            start = 7
        total += start-a
        busy[d] = start+1
    return total


add('doors', 'People arrive at minutes 0,1,1,2,3,4,5,6,7,8. Both doors start free at minute 0. Two identical doors each take one minute per person. Assign each person, in arrival order, to the door with the earlier next-free time; ties go to door 1. Door 2 is unavailable during [5,7): anyone assigned there whose service would overlap that interval waits until minute 7, without reassignment. What is the sum of waiting time from arrival until service starts?', doors, '平手时派往 2 号门')


def queue_slots(exact):
    slots = [None] * 4
    next_id = 11
    events = [('in',1),('in',2),('in',3),('out',0),('in',4),('in',5),('out',0),('in',6),('out',0),('in',7),('in',8),('out',0)]
    for op,_ in events:
        if op == 'in':
            try:
                i = slots.index(None)
                slots[i] = next_id
                next_id += 1
            except ValueError:
                pass
        else:
            # dequeue oldest occupant, then compact the queue
            occupied = [x for x in slots if x is not None]
            if exact:
                occupied = occupied[1:]
            elif occupied:
                occupied = occupied[:-1]
            slots = occupied + [None] * (4-len(occupied))
    return sum(x for x in slots if x is not None)


add('queue_slots', 'A FIFO buffer has capacity four and starts empty. Apply twelve operations in order: add, add, add, remove, add, add, remove, add, remove, add, add, remove. Each accepted add appends the next integer label starting at 11; an add to a full buffer is ignored and does not consume a label. A remove from an empty buffer is ignored. At the end, sum the labels still in the buffer.', queue_slots, '误把出队改为移除最新一项')


def workflow(exact):
    # A ticket must pass review before deployment; deployment before review is ignored.
    states = {i: 'new' for i in range(1, 6)}
    events = [('review',1),('deploy',1),('deploy',2),('review',2),('review',3),
              ('deploy',3),('review',4),('review',5),('deploy',5),('deploy',4)]
    deployed = 0
    for action, ticket in events:
        if action == 'review' and states[ticket] == 'new':
            states[ticket] = 'approved'
        elif action == 'deploy' and (states[ticket] == 'approved' or not exact):
            if states[ticket] != 'deployed':
                states[ticket] = 'deployed'
                deployed += 1
    return deployed


add('workflow', 'Five tickets start in the new state. Process these events in order: review 1, deploy 1, deploy 2, review 2, review 3, deploy 3, review 4, review 5, deploy 5, deploy 4. Reviewing a new ticket changes it to approved; reviewing any other state has no effect. Deploying an approved ticket changes it to deployed. Deploying a ticket that is not approved has no effect. How many tickets end in the deployed state?', workflow, '允许未审核工单直接部署')


def verify():
    assert len(CASES) == 10
    for key, (text, good, bad, reason) in CASES.items():
        assert text and reason and isinstance(good, int) and isinstance(bad, int)
        assert good >= 0 and bad >= 0 and good != bad, key
        assert len(str(good)) == len(str(bad)), key
    return True


if __name__ == '__main__':
    verify()
    for key, (_, good, bad, _) in CASES.items():
        print(key, good, bad)
