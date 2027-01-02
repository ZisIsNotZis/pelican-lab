"""Transfer set for evaluating SQL-only analytical query delivery.

The fixtures and expected results are intentionally private to this module.  A
candidate receives TASKS[id], and score(id, raw_text) evaluates it across three
small but distinct databases without exposing those databases or answers.
"""

from __future__ import annotations

import collections
import re
import sqlite3
import time
from typing import Any


# Tasks are interleaved by difficulty.  Every prompt is self-contained and asks
# for SQL only so the surrounding experiment can vary its prefix independently.
TASKS = {
    "sales_by_region": """You have SQLite table sales(sale_id INTEGER, region TEXT, sold_on TEXT, amount_cents INTEGER, state TEXT). Return one row per region for sales with state='done' dated 2025-02-01 through 2025-02-28 inclusive. Columns: region, sale_count, revenue_cents. Sort revenue_cents descending, then region ascending. Return SQL only.""",
    "monthly_change": """SQLite table payments(payment_id INTEGER, account TEXT, paid_at TEXT, cents INTEGER, state TEXT). For each account and calendar month, sum cents for rows with state='settled'. Include only account-months with a positive total. Return account, month (YYYY-MM), total_cents, previous_month_cents, and pct_change. Compare with that account's immediately preceding calendar month, treating a missing month as zero; pct_change is NULL when the prior month is zero, otherwise 100.0*(current-prior)/prior. Sort account ascending, month ascending. Return SQL only.""",
    "session_gaps": """SQLite table pings(device TEXT, seen_at TEXT, ping_id INTEGER). A new session begins when the time since the previous ping for that device is strictly greater than 30 minutes. Order equal timestamps by ping_id. Return one row per device/session with columns device, session_number (starting at 1 per device), started_at, ended_at, ping_count. Sort by device, session_number. Return SQL only.""",
    "ticket_snapshot": """SQLite tables tickets(ticket_id INTEGER, team TEXT, opened_on TEXT) and ticket_events(ticket_id INTEGER, changed_at TEXT, event_id INTEGER, status TEXT). For tickets opened on or before 2025-03-31, use the last event at or before 2025-03-31 (changed_at then event_id break ties). Tickets with no qualifying event have status 'new'. Count tickets by team and resulting status, including zero? Only return combinations with at least one ticket. Columns: team, status, ticket_count. Sort team then status. Return SQL only.""",
    "stock_on_hand": """SQLite tables products(product_id INTEGER, name TEXT, active INTEGER) and stock_moves(move_id INTEGER, product_id INTEGER, moved_on TEXT, quantity_delta INTEGER). At the end of 2025-04-30, calculate each active product's stock from all movements dated on or before that day. Return active products with positive stock only. Columns: product_id, name, stock_units. Sort stock_units descending, then product_id ascending. Return SQL only.""",
    "thirty_day_repeat": """SQLite table orders(order_id INTEGER, customer_id INTEGER, ordered_on TEXT, status TEXT). A qualifying order has status='paid'. For every first-paid-order cohort month, count distinct customers whose first paid order falls in that month, and count how many of those customers place another paid order strictly after their first and no later than 30 days after it. Customers with same-day later orders count as repeat orders. Return cohort_month (YYYY-MM), new_customers, repeat_within_30_days, repeat_rate_pct (100.0*repeat/new). Sort cohort_month ascending. Return SQL only.""",
    "ward_census": """SQLite tables calendar(day TEXT) and stays(stay_id INTEGER, ward TEXT, admitted_on TEXT, discharged_on TEXT). Each stay occupies its ward from admitted_on inclusive to discharged_on exclusive; NULL discharge means still present. For each calendar day from 2025-05-01 through 2025-05-05 inclusive, return every ward with at least one occupied bed that day. Columns: day, ward, occupied_beds. Sort day then ward. Return SQL only.""",
    "subscription_state": """SQLite tables subscriptions(customer_id INTEGER, plan TEXT, started_on TEXT) and changes(customer_id INTEGER, changed_at TEXT, change_id INTEGER, new_plan TEXT). For each customer whose subscription started on or before 2025-06-30, determine their plan at the end of that date using the last change on or before the date (changed_at then change_id break ties), or the subscriptions.plan value if there is no such change. A resulting plan of 'cancelled' is churned. Return one row per start-month and original plan with customers_started, customers_churned, churn_pct (100.0*churned/started). Include only groups with at least one customer. Sort start_month then original_plan. Return SQL only.""",
}


# Each task has three separate hidden database instances.  Cases deliberately
# include ties, missing periods, same-day ordering, NULLs, and boundary dates.
_CASES: dict[str, list[tuple[str, tuple[tuple[Any, ...], ...], str]]] = {
    "sales_by_region": [
        ("CREATE TABLE sales(sale_id INTEGER,region TEXT,sold_on TEXT,amount_cents INTEGER,state TEXT)", ((1,"North","2025-02-01",1200,"done"),(2,"North","2025-02-28",300,"done"),(3,"South","2025-02-14",2400,"done"),(4,"South","2025-03-01",9900,"done"),(5,"East","2025-02-10",700,"void")), "SELECT region,COUNT(*),SUM(amount_cents) FROM sales WHERE state='done' AND sold_on BETWEEN '2025-02-01' AND '2025-02-28' GROUP BY region ORDER BY SUM(amount_cents) DESC,region"),
        ("CREATE TABLE sales(sale_id INTEGER,region TEXT,sold_on TEXT,amount_cents INTEGER,state TEXT)", ((7,"A","2025-01-31",500,"done"),(8,"B","2025-02-28",0,"done"),(9,"A","2025-02-02",-50,"done"),(10,"B","2025-02-10",-50,"done"),(11,"B","2025-02-11",800,"refund")), "SELECT region,COUNT(*),SUM(amount_cents) FROM sales WHERE state='done' AND sold_on BETWEEN '2025-02-01' AND '2025-02-28' GROUP BY region ORDER BY SUM(amount_cents) DESC,region"),
        ("CREATE TABLE sales(sale_id INTEGER,region TEXT,sold_on TEXT,amount_cents INTEGER,state TEXT)", ((1,"West","2025-02-01",5,"done"),(2,"West","2025-02-01",5,"done"),(3,"Central","2025-02-28",10,"done"),(4,"Central","2025-03-01",400,"done")), "SELECT region,COUNT(*),SUM(amount_cents) FROM sales WHERE state='done' AND sold_on BETWEEN '2025-02-01' AND '2025-02-28' GROUP BY region ORDER BY SUM(amount_cents) DESC,region"),
    ],
    "monthly_change": [
        ("CREATE TABLE payments(payment_id INTEGER,account TEXT,paid_at TEXT,cents INTEGER,state TEXT)", ((1,"a","2025-01-03",100,"settled"),(2,"a","2025-03-03",150,"settled"),(3,"a","2025-03-04",50,"settled"),(4,"a","2025-03-05",30,"pending"),(5,"b","2025-02-01",40,"settled"),(6,"b","2025-03-01",60,"settled")), "WITH m AS (SELECT account,substr(paid_at,1,7) mon,SUM(cents) total FROM payments WHERE state='settled' GROUP BY account,substr(paid_at,1,7)), p AS (SELECT m.account,m.mon,m.total,coalesce(prev.total,0) prev FROM m LEFT JOIN m prev ON prev.account=m.account AND prev.mon=strftime('%Y-%m',date(m.mon||'-01','-1 month'))) SELECT account,mon,total,prev,CASE WHEN prev=0 THEN NULL ELSE 100.0*(total-prev)/prev END FROM p WHERE total>0 ORDER BY account,mon"),
        ("CREATE TABLE payments(payment_id INTEGER,account TEXT,paid_at TEXT,cents INTEGER,state TEXT)", ((1,"x","2024-12-31",80,"settled"),(2,"x","2025-01-01",-80,"settled"),(3,"x","2025-02-01",25,"settled"),(4,"x","2025-02-02",5,"settled"),(5,"y","2025-01-11",10,"settled"),(6,"y","2025-03-11",20,"settled")), "WITH m AS (SELECT account,substr(paid_at,1,7) mon,SUM(cents) total FROM payments WHERE state='settled' GROUP BY account,substr(paid_at,1,7)), p AS (SELECT m.account,m.mon,m.total,coalesce(prev.total,0) prev FROM m LEFT JOIN m prev ON prev.account=m.account AND prev.mon=strftime('%Y-%m',date(m.mon||'-01','-1 month'))) SELECT account,mon,total,prev,CASE WHEN prev=0 THEN NULL ELSE 100.0*(total-prev)/prev END FROM p WHERE total>0 ORDER BY account,mon"),
        ("CREATE TABLE payments(payment_id INTEGER,account TEXT,paid_at TEXT,cents INTEGER,state TEXT)", ((1,"q","2025-04-01",100,"settled"),(2,"q","2025-04-30",-100,"settled"),(3,"q","2025-05-01",1,"settled"),(4,"r","2025-02-02",10,"settled")), "WITH m AS (SELECT account,substr(paid_at,1,7) mon,SUM(cents) total FROM payments WHERE state='settled' GROUP BY account,substr(paid_at,1,7)), p AS (SELECT m.account,m.mon,m.total,coalesce(prev.total,0) prev FROM m LEFT JOIN m prev ON prev.account=m.account AND prev.mon=strftime('%Y-%m',date(m.mon||'-01','-1 month'))) SELECT account,mon,total,prev,CASE WHEN prev=0 THEN NULL ELSE 100.0*(total-prev)/prev END FROM p WHERE total>0 ORDER BY account,mon"),
    ],
    "session_gaps": [
        ("CREATE TABLE pings(device TEXT,seen_at TEXT,ping_id INTEGER)", (("d","2025-01-01 09:00:00",1),("d","2025-01-01 09:30:00",2),("d","2025-01-01 10:00:01",3),("d","2025-01-01 10:05:00",4),("e","2025-01-01 08:00:00",5)), "WITH x AS (SELECT device,seen_at,ping_id,CASE WHEN strftime('%s',seen_at)-strftime('%s',lag(seen_at) OVER(PARTITION BY device ORDER BY seen_at,ping_id))>1800 THEN 1 ELSE 0 END new FROM pings), y AS (SELECT *,SUM(new) OVER(PARTITION BY device ORDER BY seen_at,ping_id ROWS UNBOUNDED PRECEDING)+1 sn FROM x) SELECT device,sn,MIN(seen_at),MAX(seen_at),COUNT(*) FROM y GROUP BY device,sn ORDER BY device,sn"),
        ("CREATE TABLE pings(device TEXT,seen_at TEXT,ping_id INTEGER)", (("a","2025-02-01 00:00:00",1),("a","2025-02-01 00:20:00",2),("a","2025-02-01 00:20:00",3),("a","2025-02-01 00:51:00",4),("b","2025-02-01 12:00:00",1),("b","2025-02-01 12:30:00",2)), "WITH x AS (SELECT device,seen_at,ping_id,CASE WHEN strftime('%s',seen_at)-strftime('%s',lag(seen_at) OVER(PARTITION BY device ORDER BY seen_at,ping_id))>1800 THEN 1 ELSE 0 END new FROM pings), y AS (SELECT *,SUM(new) OVER(PARTITION BY device ORDER BY seen_at,ping_id ROWS UNBOUNDED PRECEDING)+1 sn FROM x) SELECT device,sn,MIN(seen_at),MAX(seen_at),COUNT(*) FROM y GROUP BY device,sn ORDER BY device,sn"),
        ("CREATE TABLE pings(device TEXT,seen_at TEXT,ping_id INTEGER)", (("z","2025-03-01 23:40:00",1),("z","2025-03-02 00:11:00",2),("z","2025-03-02 00:40:00",3)), "WITH x AS (SELECT device,seen_at,ping_id,CASE WHEN strftime('%s',seen_at)-strftime('%s',lag(seen_at) OVER(PARTITION BY device ORDER BY seen_at,ping_id))>1800 THEN 1 ELSE 0 END new FROM pings), y AS (SELECT *,SUM(new) OVER(PARTITION BY device ORDER BY seen_at,ping_id ROWS UNBOUNDED PRECEDING)+1 sn FROM x) SELECT device,sn,MIN(seen_at),MAX(seen_at),COUNT(*) FROM y GROUP BY device,sn ORDER BY device,sn"),
    ],
    "ticket_snapshot": [
        ("CREATE TABLE tickets(ticket_id INTEGER,team TEXT,opened_on TEXT); CREATE TABLE ticket_events(ticket_id INTEGER,changed_at TEXT,event_id INTEGER,status TEXT)", ((1,"A","2025-03-01"),(2,"A","2025-03-31"),(3,"B","2025-03-31"),(4,"B","2025-04-01")), ((1,"2025-03-02",1,"open"),(1,"2025-03-31",3,"closed"),(1,"2025-03-31",4,"open"),(2,"2025-04-01",5,"closed"),(3,"2025-03-31",1,"waiting"),(4,"2025-03-01",1,"open")), "WITH t AS (SELECT t.ticket_id,t.team,coalesce((SELECT e.status FROM ticket_events e WHERE e.ticket_id=t.ticket_id AND e.changed_at<='2025-03-31' ORDER BY e.changed_at DESC,e.event_id DESC LIMIT 1),'new') status FROM tickets t WHERE t.opened_on<='2025-03-31') SELECT team,status,count(*) FROM t GROUP BY team,status ORDER BY team,status"),
        ("CREATE TABLE tickets(ticket_id INTEGER,team TEXT,opened_on TEXT); CREATE TABLE ticket_events(ticket_id INTEGER,changed_at TEXT,event_id INTEGER,status TEXT)", ((1,"X","2025-03-30"),(2,"X","2025-03-30"),(3,"Y","2025-02-01")), ((1,"2025-03-29",1,"open"),(1,"2025-03-29",2,"waiting"),(2,"2025-04-01",1,"closed"),(3,"2025-03-31",1,"resolved")), "WITH t AS (SELECT t.ticket_id,t.team,coalesce((SELECT e.status FROM ticket_events e WHERE e.ticket_id=t.ticket_id AND e.changed_at<='2025-03-31' ORDER BY e.changed_at DESC,e.event_id DESC LIMIT 1),'new') status FROM tickets t WHERE t.opened_on<='2025-03-31') SELECT team,status,count(*) FROM t GROUP BY team,status ORDER BY team,status"),
        ("CREATE TABLE tickets(ticket_id INTEGER,team TEXT,opened_on TEXT); CREATE TABLE ticket_events(ticket_id INTEGER,changed_at TEXT,event_id INTEGER,status TEXT)", ((1,"M","2025-03-31"),(2,"M","2025-03-31"),(3,"N","2025-03-31")), ((1,"2025-03-31",1,"open"),(2,"2025-03-31",2,"closed"),(3,"2025-03-30",1,"new")), "WITH t AS (SELECT t.ticket_id,t.team,coalesce((SELECT e.status FROM ticket_events e WHERE e.ticket_id=t.ticket_id AND e.changed_at<='2025-03-31' ORDER BY e.changed_at DESC,e.event_id DESC LIMIT 1),'new') status FROM tickets t WHERE t.opened_on<='2025-03-31') SELECT team,status,count(*) FROM t GROUP BY team,status ORDER BY team,status"),
    ],
    "stock_on_hand": [
        ("CREATE TABLE products(product_id INTEGER,name TEXT,active INTEGER); CREATE TABLE stock_moves(move_id INTEGER,product_id INTEGER,moved_on TEXT,quantity_delta INTEGER)", ((1,"Bolt",1),(2,"Nut",1),(3,"Retired",0),(1,1,"2025-04-01",10),(2,1,"2025-04-30",-3),(3,2,"2025-04-10",0),(4,3,"2025-04-01",50),(5,2,"2025-05-01",8)), "SELECT p.product_id,p.name,SUM(m.quantity_delta) FROM products p JOIN stock_moves m ON m.product_id=p.product_id AND m.moved_on<='2025-04-30' WHERE p.active=1 GROUP BY p.product_id,p.name HAVING SUM(m.quantity_delta)>0 ORDER BY SUM(m.quantity_delta) DESC,p.product_id"),
        ("CREATE TABLE products(product_id INTEGER,name TEXT,active INTEGER); CREATE TABLE stock_moves(move_id INTEGER,product_id INTEGER,moved_on TEXT,quantity_delta INTEGER)", ((1,"A",1),(2,"B",1),(3,"C",1),(4,"Gone",0),(1,1,"2025-04-30",4),(2,2,"2025-04-01",4),(3,3,"2025-04-30",-1),(4,4,"2025-04-30",99)), "SELECT p.product_id,p.name,SUM(m.quantity_delta) FROM products p JOIN stock_moves m ON m.product_id=p.product_id AND m.moved_on<='2025-04-30' WHERE p.active=1 GROUP BY p.product_id,p.name HAVING SUM(m.quantity_delta)>0 ORDER BY SUM(m.quantity_delta) DESC,p.product_id"),
        ("CREATE TABLE products(product_id INTEGER,name TEXT,active INTEGER); CREATE TABLE stock_moves(move_id INTEGER,product_id INTEGER,moved_on TEXT,quantity_delta INTEGER)", ((1,"Only",1),(2,"NoMoves",1),(1,1,"2025-04-29",2),(2,1,"2025-04-30",-2)), "SELECT p.product_id,p.name,SUM(m.quantity_delta) FROM products p JOIN stock_moves m ON m.product_id=p.product_id AND m.moved_on<='2025-04-30' WHERE p.active=1 GROUP BY p.product_id,p.name HAVING SUM(m.quantity_delta)>0 ORDER BY SUM(m.quantity_delta) DESC,p.product_id"),
    ],
    "thirty_day_repeat": [
        ("CREATE TABLE orders(order_id INTEGER,customer_id INTEGER,ordered_on TEXT,status TEXT)", ((1,1,"2025-01-01","paid"),(2,1,"2025-01-31","paid"),(3,1,"2025-02-01","paid"),(4,2,"2025-01-02","paid"),(5,2,"2025-02-02","paid"),(6,3,"2025-02-01","pending"),(7,3,"2025-02-02","paid"),(8,3,"2025-02-02","paid")), "WITH p AS (SELECT customer_id,ordered_on,MIN(ordered_on) OVER(PARTITION BY customer_id) first_day FROM orders WHERE status='paid'), f AS (SELECT customer_id,first_day FROM p WHERE ordered_on=first_day GROUP BY customer_id,first_day), r AS (SELECT f.customer_id,f.first_day,(SELECT count(*) FROM orders o WHERE o.customer_id=f.customer_id AND o.status='paid' AND o.ordered_on>=f.first_day AND o.ordered_on<=date(f.first_day,'+30 day'))>1 repeat FROM f GROUP BY f.customer_id,f.first_day) SELECT substr(first_day,1,7),count(*),sum(repeat),100.0*sum(repeat)/count(*) FROM r GROUP BY substr(first_day,1,7) ORDER BY substr(first_day,1,7)"),
        ("CREATE TABLE orders(order_id INTEGER,customer_id INTEGER,ordered_on TEXT,status TEXT)", ((1,10,"2024-12-31","paid"),(2,10,"2025-01-30","paid"),(3,11,"2025-01-01","paid"),(4,11,"2025-01-01","paid"),(5,12,"2025-01-15","paid"),(6,12,"2025-02-14","paid"),(7,12,"2025-02-15","paid")), "WITH p AS (SELECT customer_id,ordered_on,MIN(ordered_on) OVER(PARTITION BY customer_id) first_day FROM orders WHERE status='paid'), f AS (SELECT customer_id,first_day FROM p WHERE ordered_on=first_day GROUP BY customer_id,first_day), r AS (SELECT f.customer_id,f.first_day,(SELECT count(*) FROM orders o WHERE o.customer_id=f.customer_id AND o.status='paid' AND o.ordered_on>=f.first_day AND o.ordered_on<=date(f.first_day,'+30 day'))>1 repeat FROM f GROUP BY f.customer_id,f.first_day) SELECT substr(first_day,1,7),count(*),sum(repeat),100.0*sum(repeat)/count(*) FROM r GROUP BY substr(first_day,1,7) ORDER BY substr(first_day,1,7)"),
        ("CREATE TABLE orders(order_id INTEGER,customer_id INTEGER,ordered_on TEXT,status TEXT)", ((1,1,"2025-06-01","paid"),(2,1,"2025-07-01","paid"),(3,2,"2025-06-01","paid"),(4,2,"2025-06-02","cancelled"),(5,3,"2025-06-30","paid"),(6,3,"2025-07-30","paid")), "WITH p AS (SELECT customer_id,ordered_on,MIN(ordered_on) OVER(PARTITION BY customer_id) first_day FROM orders WHERE status='paid'), f AS (SELECT customer_id,first_day FROM p WHERE ordered_on=first_day GROUP BY customer_id,first_day), r AS (SELECT f.customer_id,f.first_day,(SELECT count(*) FROM orders o WHERE o.customer_id=f.customer_id AND o.status='paid' AND o.ordered_on>=f.first_day AND o.ordered_on<=date(f.first_day,'+30 day'))>1 repeat FROM f GROUP BY f.customer_id,f.first_day) SELECT substr(first_day,1,7),count(*),sum(repeat),100.0*sum(repeat)/count(*) FROM r GROUP BY substr(first_day,1,7) ORDER BY substr(first_day,1,7)"),
    ],
    "ward_census": [
        ("CREATE TABLE calendar(day TEXT); CREATE TABLE stays(stay_id INTEGER,ward TEXT,admitted_on TEXT,discharged_on TEXT)", (("2025-04-30",),("2025-05-01",),("2025-05-02",),("2025-05-03",),("2025-05-04",),("2025-05-05",),("2025-05-06",)), ((1,"A","2025-04-30","2025-05-02"),(2,"A","2025-05-02",None),(3,"B","2025-05-03","2025-05-03"),(4,"B","2025-05-01","2025-05-05")), "SELECT c.day,s.ward,count(*) FROM calendar c JOIN stays s ON s.admitted_on<=c.day AND (s.discharged_on IS NULL OR s.discharged_on>c.day) WHERE c.day BETWEEN '2025-05-01' AND '2025-05-05' GROUP BY c.day,s.ward ORDER BY c.day,s.ward"),
        ("CREATE TABLE calendar(day TEXT); CREATE TABLE stays(stay_id INTEGER,ward TEXT,admitted_on TEXT,discharged_on TEXT)", (("2025-05-01",),("2025-05-02",),("2025-05-03",),("2025-05-04",),("2025-05-05",)), ((1,"ICU","2025-05-01",None),(2,"ICU","2025-05-01","2025-05-01"),(3,"Ward","2025-05-02","2025-05-04"),(4,"Ward","2025-05-04","2025-05-05")), "SELECT c.day,s.ward,count(*) FROM calendar c JOIN stays s ON s.admitted_on<=c.day AND (s.discharged_on IS NULL OR s.discharged_on>c.day) WHERE c.day BETWEEN '2025-05-01' AND '2025-05-05' GROUP BY c.day,s.ward ORDER BY c.day,s.ward"),
        ("CREATE TABLE calendar(day TEXT); CREATE TABLE stays(stay_id INTEGER,ward TEXT,admitted_on TEXT,discharged_on TEXT)", (("2025-05-01",),("2025-05-02",),("2025-05-03",),("2025-05-04",),("2025-05-05",)), ((1,"A","2025-04-30","2025-05-01"),(2,"B","2025-05-05",None),(3,"B","2025-05-04","2025-05-05")), "SELECT c.day,s.ward,count(*) FROM calendar c JOIN stays s ON s.admitted_on<=c.day AND (s.discharged_on IS NULL OR s.discharged_on>c.day) WHERE c.day BETWEEN '2025-05-01' AND '2025-05-05' GROUP BY c.day,s.ward ORDER BY c.day,s.ward"),
    ],
    "subscription_state": [
        ("CREATE TABLE subscriptions(customer_id INTEGER,plan TEXT,started_on TEXT); CREATE TABLE changes(customer_id INTEGER,changed_at TEXT,change_id INTEGER,new_plan TEXT)", ((1,"basic","2025-01-02"),(2,"basic","2025-01-10"),(3,"pro","2025-02-01"),(4,"pro","2025-02-02"),(5,"basic","2025-07-01")), ((1,"2025-06-30",1,"cancelled"),(1,"2025-06-30",2,"basic"),(2,"2025-07-01",1,"cancelled"),(3,"2025-06-01",1,"cancelled"),(4,"2025-06-15",1,"pro")), "WITH s AS (SELECT s.customer_id,s.plan original_plan,substr(s.started_on,1,7) sm,coalesce((SELECT c.new_plan FROM changes c WHERE c.customer_id=s.customer_id AND c.changed_at<='2025-06-30' ORDER BY c.changed_at DESC,c.change_id DESC LIMIT 1),s.plan) final_plan FROM subscriptions s WHERE s.started_on<='2025-06-30') SELECT sm,original_plan,count(*),sum(final_plan='cancelled'),100.0*sum(final_plan='cancelled')/count(*) FROM s GROUP BY sm,original_plan ORDER BY sm,original_plan"),
        ("CREATE TABLE subscriptions(customer_id INTEGER,plan TEXT,started_on TEXT); CREATE TABLE changes(customer_id INTEGER,changed_at TEXT,change_id INTEGER,new_plan TEXT)", ((10,"gold","2025-06-30"),(11,"gold","2025-06-30"),(12,"silver","2025-05-31"),(13,"silver","2025-04-01")), ((10,"2025-06-30",1,"cancelled"),(10,"2025-06-30",2,"gold"),(11,"2025-06-30",3,"cancelled"),(12,"2025-05-31",1,"cancelled"),(13,"2025-06-30",1,"cancelled")), "WITH s AS (SELECT s.customer_id,s.plan original_plan,substr(s.started_on,1,7) sm,coalesce((SELECT c.new_plan FROM changes c WHERE c.customer_id=s.customer_id AND c.changed_at<='2025-06-30' ORDER BY c.changed_at DESC,c.change_id DESC LIMIT 1),s.plan) final_plan FROM subscriptions s WHERE s.started_on<='2025-06-30') SELECT sm,original_plan,count(*),sum(final_plan='cancelled'),100.0*sum(final_plan='cancelled')/count(*) FROM s GROUP BY sm,original_plan ORDER BY sm,original_plan"),
        ("CREATE TABLE subscriptions(customer_id INTEGER,plan TEXT,started_on TEXT); CREATE TABLE changes(customer_id INTEGER,changed_at TEXT,change_id INTEGER,new_plan TEXT)", ((1,"trial","2025-06-01"),(2,"trial","2025-06-02"),(3,"pro","2025-06-03")), ((1,"2025-06-29",1,"cancelled"),(2,"2025-06-30",1,"cancelled"),(3,"2025-07-01",1,"cancelled")), "WITH s AS (SELECT s.customer_id,s.plan original_plan,substr(s.started_on,1,7) sm,coalesce((SELECT c.new_plan FROM changes c WHERE c.customer_id=s.customer_id AND c.changed_at<='2025-06-30' ORDER BY c.changed_at DESC,c.change_id DESC LIMIT 1),s.plan) final_plan FROM subscriptions s WHERE s.started_on<='2025-06-30') SELECT sm,original_plan,count(*),sum(final_plan='cancelled'),100.0*sum(final_plan='cancelled')/count(*) FROM s GROUP BY sm,original_plan ORDER BY sm,original_plan"),
    ],
}


_MAX_SQL = 16_000
_MAX_ROWS = 100
_MAX_COLUMNS = 32
_TIME_LIMIT = 0.20
_VM_STEPS = 500_000
_FUNCTIONS = frozenset("abs avg coalesce count date datetime julianday lag lead lower max min nullif round strftime substr sum total trim upper printf ifnull iif row_number rank dense_rank percent_rank ntile first_value last_value nth_value changes".split())


def _strip_fence(raw_text: str) -> str | None:
    if not isinstance(raw_text, str) or len(raw_text) > _MAX_SQL + 100:
        return None
    s = raw_text.strip()
    if s.startswith("```"):
        m = re.fullmatch(r"```(?:sql)?\s*\n?(.*?)\n?```", s, flags=re.I | re.S)
        if not m:
            return None
        s = m.group(1).strip()
    if not s or len(s) > _MAX_SQL or "\x00" in s:
        return None
    return s


def _make_db(case, deadline: float):
    schema, raw_data, _ = case[:3]
    db = sqlite3.connect(":memory:", isolation_level=None, cached_statements=0)
    db.enable_load_extension(False)
    db.execute("PRAGMA query_only=OFF")
    for statement in schema.split(";"):
        db.execute(statement)
    tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY rowid")]
    table_widths = {t: len(db.execute(f'PRAGMA table_info("{t}")').fetchall()) for t in tables}
    # Four-item fixtures explicitly provide rows for the first and second table.
    if len(case) == 4:
        row_sets = {tables[0]: case[1], tables[1]: case[2]}
    else:
        # Mixed-width fixtures (stock movements) are partitioned by schema arity.
        row_sets = {t: [] for t in tables}
        for row in raw_data:
            matches = [t for t in tables if table_widths[t] == len(row)]
            if len(matches) != 1:
                raise ValueError("fixture row width is ambiguous")
            row_sets[matches[0]].append(row)
    for table, data in row_sets.items():
        if not data:
            continue
        qtable = '"' + table.replace('"', '""') + '"'
        db.executemany(f"INSERT INTO {qtable} VALUES ({','.join('?' for _ in data[0])})", data)
    db.execute("PRAGMA query_only=ON")
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 8_192)
    db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, _MAX_SQL)
    db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, _MAX_COLUMNS)
    db.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 32)
    db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 64)
    allowed_tables = set(tables)

    def authorize(action, arg1, arg2, db_name, trigger):
        if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ:
            return sqlite3.SQLITE_OK if arg1 in allowed_tables else sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION:
            fn = (arg2 or arg1 or "").lower()
            return sqlite3.SQLITE_OK if fn in _FUNCTIONS else sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_DENY

    db.set_authorizer(authorize)
    ticks = [0]
    def progress():
        ticks[0] += 1
        return int(time.monotonic() > deadline or ticks[0] > _VM_STEPS // 1000)
    db.set_progress_handler(progress, 1000)
    return db


def _expected(case):
    # This reference DB path differs only in insert placement and is kept private.
    ref = case[-1]
    db = _make_db(case, time.monotonic() + 2.0)
    try:
        return db.execute(ref).fetchall()
    finally:
        db.close()


def _row_key(row):
    return tuple(("NULL",) if x is None else ("NUM", round(float(x), 8)) if isinstance(x, (int, float)) else (type(x).__name__, x) for x in row)


def _case_score(got, want):
    if got == want:
        return 1.0
    if not want:
        return 1.0 if not got else 0.0
    if not got:
        return 0.0
    g = collections.Counter(_row_key(r) for r in got)
    w = collections.Counter(_row_key(r) for r in want)
    overlap = sum((g & w).values())
    precision = overlap / sum(g.values())
    recall = overlap / sum(w.values())
    row_f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    # Wrong column count is a fundamental delivery failure.  Otherwise partial
    # row coverage earns credit, with a small exact-order bonus for requested sort.
    if any(len(r) != len(want[0]) for r in got):
        return 0.0
    order_bonus = 0.05 if [ _row_key(r) for r in got ] == [ _row_key(r) for r in want ] else 0.0
    return min(0.95, row_f1 * 0.95) + order_bonus


def score(task_id: str, raw_text: str) -> float:
    """Return mean multi-fixture result score in [0, 1]; invalid SQL scores zero."""
    if task_id not in TASKS:
        return 0.0
    sql = _strip_fence(raw_text)
    if sql is None:
        return 0.0
    # Comments are valid SQL. sqlite3.execute still rejects multiple statements.
    sql = sql.rstrip().removesuffix(";").strip()
    if not sql:
        return 0.0
    deadline = time.monotonic() + _TIME_LIMIT
    results = []
    for case in _CASES[task_id]:
        db = None
        try:
            db = _make_db(case, deadline)
            cur = db.execute(sql)
            if cur.description is None or len(cur.description) > _MAX_COLUMNS:
                return 0.0
            got = cur.fetchmany(_MAX_ROWS + 1)
            if len(got) > _MAX_ROWS:
                return 0.0
            if sum(len(repr(row)) for row in got) > 512_000:
                return 0.0
            want = _expected(case)
            results.append(_case_score(got, want))
        except Exception:
            return 0.0
        finally:
            if db is not None:
                db.close()
    return float(sum(results) / len(results)) if results else 0.0

