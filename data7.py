"""Fresh multi-record data analysis screening tasks."""
from collections import defaultdict


CASES = {}


def add(key, text, solve, error):
    good, bad = solve(True), solve(False)
    CASES[key] = text, good, bad, error


def invoices(exact):
    rows = [('N', 101, 40), ('S', 102, 55), ('N', 103, 30),
            ('N', 101, 40), ('S', 104, 25), ('N', 105, 70),
            ('S', 106, 45), ('N', 107, 20), ('S', 102, 55)]
    chosen = {}
    for region, ident, amount in rows:
        if ident not in chosen:
            chosen[ident] = (region, amount)
    if exact:
        return sum(amount for region, amount in chosen.values()
                   if region == 'N' and amount >= 30)
    return sum(amount for region, ident, amount in rows
               if region == 'N' and amount >= 30)


add('invoice_totals', 'The records (region, invoice ID, amount) are (N,101,40), (S,102,55), (N,103,30), (N,101,40), (S,104,25), (N,105,70), (S,106,45), (N,107,20), (S,102,55). Treat repeated invoice IDs as one invoice, then sum amounts for distinct invoices in region N with amount at least 30. What is the sum?', invoices, '将重复发票按出现次数重复计入')


def sessions(exact):
    rows = [('A', 1, 2), ('A', 3, 5), ('A', 8, 10), ('B', 2, 4),
            ('B', 6, 9), ('C', 4, 7), ('C', 8, 11), ('D', 1, 1)]
    total = 0
    for _, start, end in rows:
        overlap = max(0, min(end, 8) - max(start, 3) + 1)
        intersects = start <= 8 and end >= 3
        total += overlap + (int(intersects) if not exact else 0)
    return total


add('session_days', 'Each row gives a user and an inclusive range of active day numbers: (A,1,2), (A,3,5), (A,8,10), (B,2,4), (B,6,9), (C,4,7), (C,8,11), (D,1,1). For each row separately, count its active days in the interval from day 3 through day 8, then add those counts. What is the total?', sessions, '把闭区间交集长度多算一天')


def qualified_groups(exact):
    rows = [('red', 'u1', 8), ('red', 'u2', 5), ('red', 'u1', 8),
            ('blue', 'u3', 7), ('blue', 'u4', 4), ('blue', 'u5', 9),
            ('green', 'u6', 6), ('green', 'u7', 6), ('green', 'u8', 3)]
    groups = defaultdict(set)
    for group, user, score in rows:
        if score >= 6 if exact else score > 6:
            groups[group].add(user)
    return sum(len(users) for users in groups.values() if len(users) >= 2)


add('grouped_users', 'Rows are (team,user,score): (red,u1,8), (red,u2,5), (red,u1,8), (blue,u3,7), (blue,u4,4), (blue,u5,9), (green,u6,6), (green,u7,6), (green,u8,3). In each team, count distinct users whose score is at least 6. Add those team counts only for teams with at least two such distinct users. What is the total?', qualified_groups, '把至少6误作大于6')


def weighted(exact):
    rows = [('p', 2, 10), ('q', 3, 8), ('p', 4, 7), ('r', 1, 12),
            ('q', 2, 6), ('p', 3, 9), ('r', 5, 4), ('q', 4, 11)]
    totals = defaultdict(int)
    for account, units, price in rows:
        if price >= 8:
            totals[account] += units * price
    return sum(v for v in totals.values() if v >= (30 if exact else 10))


add('account_sales', 'Rows give (account, units, unit price): (p,2,10), (q,3,8), (p,4,7), (r,1,12), (q,2,6), (p,3,9), (r,5,4), (q,4,11). Include only rows with unit price at least 8, compute each included row total as units times price, then sum account totals that are at least 30. What is the sum?', weighted, '把账户汇总门槛30误作10')


def time_bins(exact):
    # Minute offsets after midnight; bins are [0,60), [60,120), [120,180).
    rows = [(8, 'y', 4), (19, 'y', 7), (63, 'x', 5), (74, 'z', 2),
            (119, 'y', 6), (121, 'x', 3), (150, 'z', 8), (179, 'x', 9),
            (180, 'y', 10)]
    agg = defaultdict(int)
    for minute, category, value in rows:
        if minute < 180 or (not exact and minute == 180):
            agg[(minute // 60, category)] += value
    return sum(v for (hour, _), v in agg.items() if v >= 10)


add('window_totals', 'Records give (minute after midnight, category, value): (8,y,4), (19,y,7), (63,x,5), (74,z,2), (119,y,6), (121,x,3), (150,z,8), (179,x,9), (180,y,10). For each category within each one-hour interval [0,60), [60,120), and [120,180), sum values; then add only category-interval totals at least 10. What is the result?', time_bins, '把右端180分钟错误纳入区间')


def distinct_pairs(exact):
    rows = [('oak', 'm1', 4), ('oak', 'm2', 8), ('oak', 'm1', 4),
            ('pine', 'm3', 7), ('pine', 'm4', 3), ('birch', 'm5', 9),
            ('birch', 'm6', 6), ('birch', 'm5', 9), ('oak', 'm7', 5)]
    seen = set()
    for site, meter, reading in rows:
        if reading >= (5 if exact else 6):
            seen.add((site, meter))
    return len(seen)


add('meter_pairs', 'Rows give (site,meter,reading): (oak,m1,4), (oak,m2,8), (oak,m1,4), (pine,m3,7), (pine,m4,3), (birch,m5,9), (birch,m6,6), (birch,m5,9), (oak,m7,5). Count distinct site-meter pairs that have at least one row with reading at least 5. What is the count?', distinct_pairs, '将至少5误作大于5')


def monthly(exact):
    rows = [('A', 1, 3, 12), ('A', 3, 5, 9), ('B', 2, 4, 20),
            ('B', 5, 6, 15), ('C', 1, 2, 8), ('C', 2, 4, 11),
            ('D', 4, 6, 7), ('D', 1, 1, 30)]
    total = 0
    for _, start, end, amount in rows:
        overlap = max(0, min(end, 4) - max(start, 1) + (1 if exact else 0))
        total += overlap * amount
    return total


add('monthly_charges', 'Rows give (contract,start month,end month,charge per month), with both month endpoints included: (A,1,3,12), (A,3,5,9), (B,2,4,20), (B,5,6,15), (C,1,2,8), (C,2,4,11), (D,4,6,7), (D,1,1,30). Add charges for every covered month from month 1 through month 4, counting each row independently even when a contract appears twice. What is the total?', monthly, '把月份端点误按排除端点计算')


def inventory(exact):
    rows = [('a', 12, 4), ('b', 8, 6), ('a', 5, 7), ('c', 9, 3),
            ('b', 11, 5), ('a', 7, 6), ('c', 4, 9), ('b', 3, 8)]
    totals = defaultdict(int)
    for sku, units, age in rows:
        if age <= 6 if exact else age < 6:
            totals[sku] += units
    return sum(v for v in totals.values() if v >= 10)


add('stock_by_sku', 'Rows give (SKU,units,age in days): (a,12,4), (b,8,6), (a,5,7), (c,9,3), (b,11,5), (a,7,6), (c,4,9), (b,3,8). Retain rows aged at most 6 days, sum units by SKU, and add the SKU totals that are at least 10. What is the result?', inventory, '把不超过6天误作少于6天')


def ranking(exact):
    rows = [('A', 1, 14), ('A', 2, 11), ('A', 3, 11), ('A', 4, 8),
            ('B', 5, 13), ('B', 6, 12), ('B', 7, 10), ('C', 8, 9),
            ('C', 9, 9), ('C', 10, 7)]
    total = 0
    for team in 'ABC':
        scores = sorted((score for t, _, score in rows if t == team), reverse=True)
        total += sum(scores[:(2 if exact else 3)])
    return total


add('top_scores', 'Rows give (team,participant,score): (A,1,14), (A,2,11), (A,3,11), (A,4,8), (B,5,13), (B,6,12), (B,7,10), (C,8,9), (C,9,9), (C,10,7). For each team, add the scores of its two highest-scoring participants, counting tied scores as separate participants. What is the sum across teams?', ranking, '每队误取前三名')


def refunds(exact):
    rows = [('x', 40, 'sale'), ('y', 25, 'sale'), ('x', 12, 'refund'),
            ('z', 31, 'sale'), ('y', 8, 'refund'), ('x', 20, 'sale'),
            ('z', 10, 'refund'), ('y', 16, 'sale'), ('x', 5, 'refund')]
    net = defaultdict(int)
    for customer, amount, kind in rows:
        net[customer] += amount if kind == 'sale' else -amount
    return sum(v for v in net.values() if v >= (30 if exact else 35))


add('net_customers', 'Rows give (customer,amount,type): (x,40,sale), (y,25,sale), (x,12,refund), (z,31,sale), (y,8,refund), (x,20,sale), (z,10,refund), (y,16,sale), (x,5,refund). For each customer, compute sales minus refunds, then add the net amounts at least 30. What is the sum?', refunds, '把净额门槛30误作35')


def verify():
    assert len(CASES) == 10
    for key, (text, good, bad, reason) in CASES.items():
        assert text and reason and isinstance(good, int) and isinstance(bad, int)
        assert good >= 0 and bad >= 0 and good != bad, key
        assert len(str(good)) == len(str(bad)), key
    return True
