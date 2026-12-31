CASES = {
    'archive_access': (
        'Use the first applicable archive code: sealed => S, public => P, valid permit => R, else D. A declassification order removes the seal only. The permit covers maps only. K: sealed public photos. L: sealed private maps with declassification order. M: private photos. N: public maps. Return only a JSON object mapping item IDs to codes.',
        {'K': 'S', 'L': 'R', 'M': 'D', 'N': 'P'}),
    'parcel_routing': (
        'Depot log in time order: P express, Q chilled, R express, P chilled, Q hold, P hold, Q release, R cancel. Flags accumulate. Release clears hold only. Exclude cancelled parcels. Route held parcels to H, otherwise chilled to C, otherwise express to E. Return only a JSON object with keys H,C,E and sorted arrays of parcel IDs, including empty arrays.',
        {'H': ['P'], 'C': ['Q'], 'E': []}),
    'clinic_queue': (
        'At fictional Cedar Clinic, assign the queue label using this order: (1) emergency symptoms mean "urgent"; (2) otherwise, an appointment today means "scheduled"; (3) otherwise "walk_in". Exception: a record marked "training" is excluded and receives "excluded" regardless of symptoms or appointment. Set eligible to the JSON boolean for not excluded. Record R is not training, has emergency symptoms, and has an appointment today. Return only one JSON object with keys "label" and "eligible".',
        {'label': 'urgent', 'eligible': True}),
    'shelf_assignment': (
        '图书室按顺序处理下列书。待修书直接进维修区。其余易碎书放玻璃柜，柜满就进库房。剩下的已预约放预约架，未预约进库房。玻璃柜只剩一个空位。甲易碎待修，乙易碎已预约，丙已预约，丁易碎已预约，戊未预约。未提及的标记均为否。只输出一个 JSON 对象，键为维修区、玻璃柜、预约架、库房，值为按处理顺序排列的书名数组。',
        {'维修区': ['甲'], '玻璃柜': ['乙'], '预约架': ['丙'], '库房': ['丁', '戊']}),
    'storm_notice': (
        '雨量站丢弃无效记录，同一小时保留最后一条有效读数。按到达顺序为 08时18有效，09时42有效，08时25有效，10时45无效，09时10无效，11时40有效。读数至少40为红，否则至少20为黄，其余为白。只输出 JSON 对象，键为08、09、10、11四个两位字符串，值为颜色的单个汉字，缺测用 null。',
        {'08': '黄', '09': '红', '10': None, '11': '红'}),
    'studio_booking': (
        '虚构的纸鸢工作室按规则确定房间：①需要隔音的预约优先使用静音室；②否则，团队预约使用大间；③其余使用小间。例外：预约人未通过安全培训时取消预约，房间设为 null。结果用确认或取消，团队用布尔值。预约乙已通过安全培训，需要隔音且为团队预约。只输出一个 JSON 对象，键为"结果"、"房间"和"团队"。',
        {'结果': '确认', '房间': '静音室', '团队': True}),
}
