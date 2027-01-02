CASES = {
    "replenishment": (
        "A retailer must have 186 units available for new customer orders by Friday, plus a 17-unit safety buffer. It has 73 units on hand and 41 more arriving before Friday, but 18 of those units are already committed to another customer. The supplier sells replenishment stock only in cartons of 14 units. How many cartons must the retailer order?",
        8,
        7,
        "漏掉已承诺给另一客户的18件库存",
    ),
    "van_loading": (
        "A delivery van can carry at most 180 kg and 1.1 cubic metres. Each parcel weighs 18 kg and occupies 0.12 cubic metres. A route has 47 identical parcels, and whole parcels may be distributed across trips. What is the minimum number of trips if each trip must satisfy both capacity limits?",
        6,
        5,
        "只按载重算每车10件，漏掉体积上限每车9件",
    ),
    "invoice_payment": (
        "A company pays three supplier invoices on May 5. Invoice A is $68.00 and was issued April 30; invoice B is $34.00 and was issued April 29; invoice C is $52.00 and was issued May 1. Invoices issued on or before April 30 receive a 10% discount. After any discount, an 8% service fee is added; round each invoice's fee to the nearest cent before summing. What is the total payment in cents?",
        15531,
        16265,
        "把4月30日当天误判为不符合折扣期限",
    ),
    "quality_rework": (
        "A factory inspects a batch of 500 units. Exactly 20% fail the first inspection. Of the failed units, 60% are sent for rework, and exactly 75% of the reworked units pass a second inspection. Units that pass either inspection are saleable; all others are scrapped. How many saleable units come from the batch?",
        445,
        460,
        "把返工件全部当成复检合格，漏掉复检仍有25%不合格",
    ),
}


def verify():
    from math import ceil
    def payment(amounts):
        return sum(x+(8*x+50)//100 for x in amounts)
    answers = {
        'replenishment': tuple(ceil((186+17-73-41+c)/14) for c in (18,0)),
        'van_loading': (ceil(47/min(180//18,1100//120)),ceil(47/(180//18))),
        'invoice_payment': tuple(payment([a,3060,5200]) for a in (6120,6800)),
        'quality_rework': tuple(400+100*60//100*p//100 for p in (75,100)),
    }
    assert answers == {k:v[1:3] for k,v in CASES.items()}
