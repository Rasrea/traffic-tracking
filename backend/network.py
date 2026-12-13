"""模拟路网。坐标只用于画图，车流和容量的单位都是辆 / 15 分钟。"""
from .entities import Node, Road, RoadNetwork


DEMO_NETWORK = RoadNetwork(
    nodes=[
        Node('A', '西站', 62, 200), Node('B', '湖畔', 195, 77),
        Node('C', '北园', 390, 77), Node('D', '市中心', 295, 200),
        Node('E', '大学城', 180, 325), Node('F', '南门', 410, 325),
        Node('G', '东站', 540, 200),
    ],
    roads=[
        Road('AD', 'A', 'D', 2, 200, (80, 95, 135, 190, 240, 275)),
        Road('DG', 'D', 'G', 2, 200, (95, 105, 140, 180, 225, 260)),
        Road('AB', 'A', 'B', 1.6, 200, (80, 75, 82, 90, 87, 96)),
        Road('BC', 'B', 'C', 2, 200, (110, 106, 100, 95, 89, 83)),
        Road('CG', 'C', 'G', 1.6, 200, (68, 75, 72, 78, 76, 80)),
        Road('AE', 'A', 'E', 1.5, 180, (96, 108, 114, 120, 130, 142)),
        Road('EF', 'E', 'F', 1.8, 180, (100, 110, 117, 128, 140, 155)),
        Road('FG', 'F', 'G', 1.5, 180, (90, 103, 114, 120, 135, 142)),
        Road('BD', 'B', 'D', 1.4, 150, (85, 96, 100, 110, 128, 135)),
        Road('DF', 'D', 'F', 1.5, 160, (78, 80, 89, 95, 126, 150)),
    ],
)


def road(pair, km, capacity, history):
    """兼容旧版用两个字母表示道路的写法。"""
    return Road(pair, pair[0], pair[1], km, capacity, history).as_dict()


# 兼容早期示例中的 from backend.network import nodes, roads。
nodes = DEMO_NETWORK.as_dict()['nodes']
roads = [r.as_dict() for r in DEMO_NETWORK.roads]
