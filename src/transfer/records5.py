# Check each case by parsing the submitted JSON and comparing its top-level
# object and all nested values with the paired answer below; list order is part
# of the answer wherever the prompt specifies ordering.
CASES = {
    "invoice_cleanup": (
        "Clean these invoice records. Trim invoice_id and vendor; normalize invoice_id to uppercase and vendor to title case. Convert date from YYYY/MM/DD to YYYY-MM-DD. Parse amount as dollars and cents into integer amount_cents (exactly two decimal places). Set paid to true only when status, after trimming and lowercasing, is 'paid'; all other statuses are false. Sort by invoice_id. Return exactly one JSON object with key 'invoices', whose value is the list of cleaned records using keys invoice_id, vendor, date, amount_cents, paid. Input: [{\"invoice_id\":\" inv-7 \",\"vendor\":\"north star supplies\",\"date\":\"2025/04/03\",\"amount\":\"$18.40\",\"status\":\" PAID \"},{\"invoice_id\":\"Inv-2\",\"vendor\":\"blue oak\",\"date\":\"2025/04/01\",\"amount\":\"$7.05\",\"status\":\"pending\"}].",
        {"invoices": [
            {"invoice_id": "INV-2", "vendor": "Blue Oak", "date": "2025-04-01", "amount_cents": 705, "paid": False},
            {"invoice_id": "INV-7", "vendor": "North Star Supplies", "date": "2025-04-03", "amount_cents": 1840, "paid": True},
        ]},
    ),
    "stock_receipts": (
        "Convert each stock receipt into an inventory summary. Trim and uppercase sku. total_units = cases * units_per_case + loose_units. needs_reorder is true when total_units is less than or equal to reorder_at. Return exactly one JSON object with key 'items', a list of objects with keys sku, total_units, needs_reorder, sorted by sku ascending. Input: [{\"sku\":\" bx-4 \",\"cases\":3,\"units_per_case\":12,\"loose_units\":2,\"reorder_at\":36},{\"sku\":\"AA-1\",\"cases\":1,\"units_per_case\":10,\"loose_units\":4,\"reorder_at\":14}].",
        {"items": [
            {"sku": "AA-1", "total_units": 14, "needs_reorder": True},
            {"sku": "BX-4", "total_units": 38, "needs_reorder": False},
        ]},
    ),
    "ticket_normalization": (
        "Normalize these support ticket records. Trim ticket_id and uppercase it. Map priority values after trimming and lowercasing: 'urgent' -> 'high', 'normal' -> 'standard'; leave any other value lowercased. Set customer to null if its trimmed value is empty, otherwise use the trimmed value. Sort by ticket_id. Return exactly one JSON object with key 'tickets' containing objects with keys ticket_id, priority, customer. Input: [{\"ticket_id\":\" t-19 \",\"priority\":\" UrGent \",\"customer\":\" Cedar Cafe \"},{\"ticket_id\":\"T-03\",\"priority\":\"NORMAL\",\"customer\":\"   \"},{\"ticket_id\":\"t-11\",\"priority\":\"low\",\"customer\":\"Maple Works\"}].",
        {"tickets": [
            {"ticket_id": "T-03", "priority": "standard", "customer": None},
            {"ticket_id": "T-11", "priority": "low", "customer": "Maple Works"},
            {"ticket_id": "T-19", "priority": "high", "customer": "Cedar Cafe"},
        ]},
    ),
    "shipping_records": (
        "清洗以下配送记录。去掉 tracking_id 两端空格并转为大写；将 status 去掉两端空格并转小写，再按规则映射：'in transit' -> 'moving'，'delivered' -> 'complete'，其他值保持小写。把 postal_code 去掉所有空格并转大写。按 tracking_id 升序排列。只输出一个 JSON 对象，顶层键为 'shipments'，值为记录列表；每条记录只含 tracking_id、status、postal_code。输入：[ {\"tracking_id\":\" pk-8 \",\"status\":\" In Transit \",\"postal_code\":\"ab 12\"}, {\"tracking_id\":\"PK-2\",\"status\":\"DELIVERED\",\"postal_code\":\" xy9 \"} ]。",
        {"shipments": [
            {"tracking_id": "PK-2", "status": "complete", "postal_code": "XY9"},
            {"tracking_id": "PK-8", "status": "moving", "postal_code": "AB12"},
        ]},
    ),
    "work_hours": (
        "把打卡记录转换成每日工时摘要。employee 去掉两端空格；日期原样保留。start 和 end 均为当天的 HH:MM，worked_minutes 为 end 减 start 的分钟数；late_minutes 为 start 晚于 09:00 的分钟数，否则为 0。若 start 或 end 为 null，则 worked_minutes 和 late_minutes 均为 null。按 employee、date 升序排列。只输出一个 JSON 对象，顶层键为 'days'，列表元素只含 employee、date、worked_minutes、late_minutes。输入：[ {\"employee\":\" Lin \",\"date\":\"2025-06-02\",\"start\":\"09:12\",\"end\":\"17:00\"}, {\"employee\":\"Bo\",\"date\":\"2025-06-02\",\"start\":null,\"end\":null}, {\"employee\":\"Lin\",\"date\":\"2025-06-01\",\"start\":\"08:55\",\"end\":\"12:05\"} ]。",
        {"days": [
            {"employee": "Bo", "date": "2025-06-02", "worked_minutes": None, "late_minutes": None},
            {"employee": "Lin", "date": "2025-06-01", "worked_minutes": 190, "late_minutes": 0},
            {"employee": "Lin", "date": "2025-06-02", "worked_minutes": 468, "late_minutes": 12},
        ]},
    ),
    "product_catalog": (
        "整理商品目录记录。去掉 name 两端空格，连续空格折叠成一个；category 去空格并转小写。active 字段可为 true、false、'yes' 或 'no'，转换为 JSON 布尔值。每个 variants 元素保留为 {\"size\":... ,\"stock\":...}，按 size 字符串升序排列。返回且仅返回一个 JSON 对象，顶层键为 'products'，列表按 product_id 升序；每条记录只含 product_id、name、category、active、variants。输入：[ {\"product_id\":\"P-8\",\"name\":\"  Trail   Mug \",\"category\":\" OUTDOOR \",\"active\":\"yes\",\"variants\":[{\"size\":\"L\",\"stock\":2},{\"size\":\"S\",\"stock\":5}]}, {\"product_id\":\"P-3\",\"name\":\"Desk Lamp\",\"category\":\"Home\",\"active\":false,\"variants\":[{\"size\":\"One\",\"stock\":0}]} ]。",
        {"products": [
            {"product_id": "P-3", "name": "Desk Lamp", "category": "home", "active": False, "variants": [{"size": "One", "stock": 0}]},
            {"product_id": "P-8", "name": "Trail Mug", "category": "outdoor", "active": True, "variants": [{"size": "L", "stock": 2}, {"size": "S", "stock": 5}]},
        ]},
    ),
}
