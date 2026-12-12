"""NYCTaxi 区域网络。边只表示两个格子共用一条边界。"""
import csv
from array import array
from datetime import datetime, timedelta
from functools import lru_cache
from math import isfinite, isnan
from pathlib import Path
from threading import Lock

DATA = Path(__file__).parent / 'map_data' / 'NYCTaxi'
START = datetime(2014, 1, 1)
STEP = timedelta(minutes=30)
SLOTS = (datetime(2015, 1, 1) - START) // STEP
FIRST = '2014-01-01T00:00:00Z'
_load_lock = Lock()


def topology():
    positions = {}
    with (DATA / 'NYCTaxi.geo').open(newline='') as source:
        for row in csv.DictReader(source):
            positions[int(row['geo_id'])] = (int(row['row_id']), int(row['column_id']))
    by_cell = {cell: node for node, cell in positions.items()}
    if set(by_cell) != {(r, c) for r in range(15) for c in range(5)} or len(positions) != 75:
        raise ValueError('NYCTaxi 区域与 15 × 5 网格不符')
    edges = []
    for node, (r, c) in positions.items():
        # 每个格子只向右、向下查找，避免同一条无向边出现两次。
        for cell in ((r, c + 1), (r + 1, c)):
            if cell in by_cell:
                edges.append((node, by_cell[cell]))
    return positions, edges


@lru_cache(maxsize=1)
def _dataset():
    positions, edges = topology()
    times = {(START + i * STEP).isoformat() + 'Z': i for i in range(SLOTS)}
    # 每个区域按时间交替存放流入、流出。空位用 NaN 标记，零流量是有效观测。
    flows = {cell: array('d', [float('nan')]) * (2 * SLOTS) for cell in positions.values()}
    count = 0
    with (DATA / 'NYCTaxi.grid').open(newline='') as source:
        rows = csv.reader(source)
        if next(rows, []) != ['dyna_id', 'type', 'time', 'row_id', 'column_id', 'inflow', 'outflow']:
            raise ValueError('NYCTaxi 流量表头不匹配')
        for _, _, time, r, c, incoming, outgoing in rows:
            series = flows.get((int(r), int(c)))
            if series is None or time not in times:
                raise ValueError(f'未知区域或时间 {r}, {c}, {time}')
            index = 2 * times[time]
            if not isnan(series[index]):
                raise ValueError(f'重复观测 {r}, {c}, {time}')
            a, b = float(incoming), float(outgoing)
            if not (isfinite(a) and isfinite(b) and min(a, b) >= 0):
                raise ValueError(f'无效流量 {r}, {c}, {time}')
            series[index], series[index + 1] = a, b
            count += 1
    if count != len(positions) * SLOTS:
        raise ValueError('NYCTaxi 缺少流量记录')
    return positions, edges, times, flows


def snapshot(time=FIRST):
    """返回一个 UTC 半小时时段的全部区域及无向边。"""
    with _load_lock:
        positions, edges, times, flows = _dataset()
    if time not in times:
        raise ValueError('请选择 2014 年的 UTC 整点或半点，例如 ' + FIRST)
    index = times[time] * 2
    nodes = []
    for node, cell in positions.items():
        incoming, outgoing = flows[cell][index:index + 2]
        nodes.append(dict(id=node, row_id=cell[0], column_id=cell[1],
                          inflow=incoming, outflow=outgoing))
    return dict(time=time, nodes=nodes, edges=edges.copy())
