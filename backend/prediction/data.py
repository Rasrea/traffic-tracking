"""观察位置可以是一条路，也可以是一个区域。target 指向待预测时段。"""
from ..network import DEMO_NETWORK

ROAD_TIMES = ['07:00', '07:15', '07:30', '07:45', '08:00', '08:15', '08:30']
ROAD_WINDOW = 3
ROAD_TARGETS = ROAD_TIMES[ROAD_WINDOW:]


def road_sites(target, network=DEMO_NETWORK):
    if target not in ROAD_TARGETS:
        raise ValueError('未知路网预测时段')
    stop = ROAD_TIMES.index(target)
    # 未来预测沿用原项目的全部历史。回放固定窗口，与评估一致。
    start = 0 if target == ROAD_TIMES[-1] else stop - ROAD_WINDOW
    sites = []
    for road in network.roads:
        if len(road.history) != len(ROAD_TIMES) - 1:
            raise ValueError(f'道路 {road.id} 需要 6 个时段的历史车流')
        sites.append(dict(id=road.id, u=road.u, v=road.v, km=road.km,
                          capacity=road.capacity, history=road.history[start:stop],
                          neighbors=network.neighbors(road.id)))
    return sites


def road_truth(target, network=DEMO_NETWORK):
    if target == ROAD_TIMES[-1]:
        return None
    index = ROAD_TIMES.index(target)
    return {road.id: road.history[index] for road in network.roads}
