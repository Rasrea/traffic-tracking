from math import isfinite
from .road_network import RoadNetwork
from ..prediction import predict
from ..registry import strategies


class RoutePlanner:
    """一台规划器使用一张路网。每次查询的流量和路线只在本次计算中保存。"""

    def __init__(self, network: RoadNetwork):
        self.network = network

    def _weighted_graph(self, flows, score, alpha):
        """把每条道路的预测车流换算成寻路算法使用的代价。"""
        graph = {key: {} for key in self.network.nodes}
        details = {}
        for road in self.network.roads:
            flow = flows[road.id]
            weight = score(road.as_dict(), flow, alpha)
            if not isfinite(weight) or weight < 0:
                raise ValueError('道路代价必须为有限非负数')
            graph[road.u][road.v] = graph[road.v][road.u] = weight
            details[road.id] = dict(flow=round(flow, 1), load=round(road.load(flow), 3),
                                    weight=round(weight, 3), km=road.km)
        return graph, details

    def plan(self, start='A', end='G', alpha=0.5, search='dijkstra',
             forecast='weighted', cost='blend', target='08:30'):
        from ..prediction.data import road_sites, road_truth

        if start not in self.network.nodes or end not in self.network.nodes:
            raise ValueError('未知地点')
        alpha = float(alpha)
        if not 0 <= alpha <= 1:
            raise ValueError('距离权重应在 0 到 1 之间')
        try:
            solve = strategies['search'][search][1]
            score = strategies['cost'][cost][1]
        except KeyError:
            raise ValueError('未知算法') from None

        flows = predict(forecast, road_sites(target, self.network))
        graph, details = self._weighted_graph(flows, score, alpha)
        path = solve(graph, start, end)
        route = [self.network.between(u, v) for u, v in zip(path, path[1:])]

        # 先选路，再读取留出的观测，避免把答案提前交给预测算法。
        truth = road_truth(target, self.network)
        replay = None
        if truth is not None:
            replay = round(sum(score(r.as_dict(), truth[r.id], alpha) for r in route), 3)
        return dict(target=target, replay=replay, path=path, details=details,
                    segments=[r.id for r in route], km=round(sum(r.km for r in route), 2),
                    total=round(sum(graph[r.u][r.v] for r in route), 3))

    def compare(self, start='A', end='G', alpha=0.5, search='dijkstra',
                cost='blend', target='08:00'):
        from ..prediction.data import ROAD_TARGETS

        if target not in ROAD_TARGETS[:-1]:
            raise ValueError('只能对已有观测的时段进行回放')
        rows = []
        for model, (name, _) in strategies['forecast'].items():
            route = self.plan(start, end, alpha, search, model, cost, target)
            rows.append(dict(id=model, name=name, path=route['path'], km=route['km'],
                             replay=route['replay']))
        return rows
