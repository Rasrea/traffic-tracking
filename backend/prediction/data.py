"""观察位置可以是一条路，也可以是一个区域。target 指向待预测时段。"""
from ..network import roads

ROAD_TIMES = ['07:00', '07:15', '07:30', '07:45', '08:00', '08:15', '08:30']
ROAD_WINDOW = 3
ROAD_TARGETS = ROAD_TIMES[ROAD_WINDOW:]


def road_sites(target):
    if target not in ROAD_TARGETS:
        raise ValueError('未知路网预测时段')
    stop = ROAD_TIMES.index(target)
    # 未来预测沿用原项目的全部历史。回放固定窗口，与评估一致。
    start = 0 if target == ROAD_TIMES[-1] else stop - ROAD_WINDOW
    return [
        dict(e, history=tuple(e['history'][start:stop]),
             neighbors=tuple(other['id'] for other in roads if other != e and
                             {e['u'], e['v']} & {other['u'], other['v']}))
        for e in roads
    ]


def road_truth(target):
    if target == ROAD_TIMES[-1]:
        return None
    index = ROAD_TIMES.index(target)
    return {e['id']: e['history'][index] for e in roads}
