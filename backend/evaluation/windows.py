"""每次只给出目标时刻之前的历史，目标值单独保留。"""
from datetime import datetime
from ..nyctaxi import snapshot, START, STEP
from ..prediction.data import ROAD_TARGETS, road_sites, road_truth

TAXI_WINDOW = 6


def road_windows():
    for target in ROAD_TARGETS[:-1]:
        yield target, road_sites(target), road_truth(target)


def taxi_windows(day, field):
    try:
        first = datetime.strptime(day, '%Y-%m-%d')
    except ValueError:
        raise ValueError('日期格式应为 YYYY-MM-DD') from None
    if first.year != 2014 or first <= START:
        raise ValueError('评估需要前一天的数据，请选择 2014-01-02 至 2014-12-31')
    history = {}
    neighbors = {}
    for i in range(-TAXI_WINDOW, 48):
        time = first + i * STEP
        frame = snapshot(time.isoformat() + 'Z')
        truth = {str(n['id']): n[field] for n in frame['nodes']}
        if not history:
            history = {k: [] for k in truth}
            neighbors = {k: [] for k in truth}
            for u, v in frame['edges']:
                neighbors[str(u)].append(str(v))
                neighbors[str(v)].append(str(u))
        if i >= 0:
            sites = [dict(id=k, history=tuple(history[k]), neighbors=tuple(neighbors[k]))
                     for k in truth]
            yield time.strftime('%H:%M'), sites, truth
        for key, value in truth.items():
            history[key] = (history[key] + [value])[-TAXI_WINDOW:]
