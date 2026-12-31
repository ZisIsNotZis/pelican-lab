import json
# Each case is an independent deliverable, with quantities in the order requested.
CASES={
'returns':('门店 A 发货 240 件，20 件退货，每件售价 45 元，进货成本 27 元，单程发货每件 3 元。退货全额退款，回程每件再付 5 元，其中 12 件完整回库，另 8 件报废。忽略税费。分别给净收入、已销及报废货品总成本、物流总费、最终毛利（扣物流）。',[220*45,228*27,240*3+100,220*45-228*27-820]),
'posterior':('A plant assigns 60% of batches to line A and the rest to B. Defect probabilities are 2% on A and 7% on B. An inspection flags 90% of defective batches and 5% of sound batches, independent of line given status. In a run of 100000, give expected total defective, expected total flagged, percent defective among flags, and percent from B among flags. Round percentages to TWO decimals (0 to 100).',[4000,8400,42.86,round((2520+1860)/8400*100,2)]),
'meter':('水表读数上期 99873，本期 00235，五位表过最大值从零重计，期间回绕一次。每期前 120 单位单价 1.75，随后 180 单位单价 2.10，剩余单价 3.05。仅超出前 120 的部分打九折，另收固定 35。给用量、折前不含固定费的金额、折后含固定费总额。',[362,777.1,755.39]),
'overlap':('A mailing list has 960 subscribers. Of these, 407 use A, 363 use B, 308 use C. Pairwise overlaps including all three are AB=142, AC=121, BC=109. Exactly 191 use none. Give the counts for all three, exactly two, exactly one, and C only.',[63,183,523,141]),
'growth':('小组自 1 月起每月初加入 15 个客户，1 月初加入前有 80 个。每月末流失当时人数的 20%，立即向留存者每人收 25 元。人数按期望值不取整。给 1、2、3 月末各留存人数、三个月累计收入。',[76,72.8,70.24,5476]),
'cycle':('A shuttle leaves X every 18 minutes starting at 06:08. The ride to Y takes 25 minutes. It takes at least 7 minutes at Y to change to a train departing every 23 minutes starting 06:03. You cannot leave X before 07:00. Of the first five eligible shuttles choose the one with the shortest wait at Y (arrival to train), breaking ties by earlier departure. Give minutes after 06:00 for shuttle departure, arrival, train departure and the wait.',None),
'yielding':('加工一批 500 件，首检 8% 不合格。其中 3/4 返工，返工后 80% 合格。每件初始成本 12，返工每件另付 4，合格品单价 20，最终不合格品每件回收 2。给最终合格数、返工总成本、总销售及回收收入、利润。',[484,120,9712,3592]),
'blocks':('A warehouse stacks identical cartons 34 by 22 by 18 cm inside a 120 by 100 by 90 cm crate. Keep each carton upright (18 high), no overhang. Each layer may use any mix of full parallel rows running along the 120 side; within a row all cartons have the same orientation. Give the largest count per row with 34 along the 120 side, the count with 22 along it, the best per layer across allowed rows, and best per crate.',[3,5,14,70])}
a,b,c,d=min(((x,x+25,3+23*((x+32-3+22)//23),3+23*((x+32-3+22)//23)-x-25) for x in range(62,135,18)),key=lambda t:t[3])
CASES['cycle']=(CASES['cycle'][0],[a,b,c,d])
TASKS={k:t+' Return only a JSON array of numbers in the requested order.' for k,(t,_) in CASES.items()}
def score(k,s):
 try: a=json.loads(s)
 except (ValueError,TypeError):return 0
 b=CASES[k][1]
 if type(a)!=list or len(a)!=len(b):return 0
 return sum(type(x) in (int,float) and abs(x-y)<1e-6 for x,y in zip(a,b))/len(b)
RETEST={
'truck':('一辆货车载重 1350 千克、容积 9 立方米。每箱 36 千克、0.28 立方米，共 125 箱，可分批。给只按载重与只按体积各能装的最多箱数、最少车次、最后一车箱数（前几车尽量装满）。',[37,32,4,29]),
'teams':('A club has 12 juniors and 8 seniors. Choose a committee of 3 uniformly without replacement. Give the total possible committees, those with exactly two juniors, those with no senior, and those with at least one senior.',[1140,528,220,920]),
'ledger':('某站有 480 个可租杯。周一借出 200 个，周二归还这批的 75%，其中 6 个破损不能再借。周二另借出 80 个。给周二结束时在外数量、可借数量、每个破损赔 13 元的合计赔款。',[130,344,78]),
'lanes':('One printer produces 24 sheets per minute and a second produces 18. They start together. After 7 minutes the faster one pauses for 5 minutes then resumes. For 720 sheets, report sheets produced by the time it pauses, sheets still needed when it resumes, and elapsed minutes to finish. Use continuous rates.',[294,336,20]),
'hotel':('民宿本月 30 天，每天 16 间房，其中 5 天各关闭 4 间。已售 345 间夜，含免费房 15 间夜。付费房每间夜 260 元。给可用间夜、含免费房入住率（0 到 100）、收入和每可用间夜收入（两位小数）。',[460,75,85800,186.52]),
'invoice':('Invoices total 6800 cents, 3400 cents and 5200 cents. Each invoice gets a 10% discount, then an 8% service fee on its discounted amount. Round that fee separately to the nearest cent. Give all three payable amounts and their sum, in cents.',[6610,3305,5054,14969]),
'books':('甲组有 144 本书，先借走四分之一。把剩下的三分之一调给原来无书的乙组，再从乙组调回其中的六分之一。给最初借出数、调回数、甲组现存数、乙组现存数。',[36,6,78,30]),
'parcel':('A parcel travels 60 km at 40 km/h, waits 15 minutes, travels 90 km at 60 km/h and waits another 30 minutes. Give travel time excluding waiting in minutes, total time in minutes and overall speed in km/h including waiting.',[180,225,40]),
'shift':('工厂日班有 44 人，夜班有 32 人，两个班都上过的有 9 人，另有 6 人两个班都没上过。给仅日班人数、仅夜班人数、总人数和恰好上过一个班的人数。',[35,23,73,58]),
'crate':('A store buys 15 crates with 24 jars each for 43200 cents total. Exactly 5% of jars break. It sells 300 sound jars for 180 cents each and the remaining sound jars for half that price. Give broken count, discounted count, sales revenue and profit in cents.',[18,42,57780,14580])}
CASES.update(RETEST)
TASKS.update({k:t+' Return only a JSON array of numbers in the requested order.' for k,(t,_) in RETEST.items()})
