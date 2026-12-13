from types import MappingProxyType


class RoadNetwork:
    """管理地点、道路和连接关系。每对地点之间最多有一条双向道路。"""

    def __init__(self, nodes, roads):
        by_id = {}
        incident = {}
        for node in nodes:
            if node.id in by_id:
                raise ValueError('地点编号重复')
            by_id[node.id] = node
            incident[node.id] = set()
        self.nodes = MappingProxyType(by_id)
        self.roads = tuple(roads)
        self._between = {}
        order = {}
        for index, road in enumerate(self.roads):
            u, v = road.u, road.v
            if u not in by_id or v not in by_id:
                raise ValueError('道路连接了未知地点')
            if road.id in order or u == v or (u, v) in self._between:
                raise ValueError('道路编号重复、起终点相同或存在平行道路')
            order[road.id] = index
            self._between[u, v] = self._between[v, u] = road
            incident[u].add(road.id)
            incident[v].add(road.id)

        # 与当前道路共用任意一个端点的道路，都是它的邻居。
        self._neighbors = {}
        for road in self.roads:
            nearby = incident[road.u] | incident[road.v]
            nearby.remove(road.id)
            self._neighbors[road.id] = tuple(sorted(nearby, key=order.get))

    def between(self, u, v):
        return self._between[u, v]

    def neighbors(self, road_id):
        return self._neighbors[road_id]

    def as_dict(self):
        return dict(nodes={k: dict(name=n.name, x=n.x, y=n.y)
                           for k, n in self.nodes.items()},
                    roads=[r.as_dict() for r in self.roads])
