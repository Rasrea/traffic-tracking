from heapq import heappush, heappop
from math import inf


def reconstruct(parent, start, end):
    path = [end]
    while path[-1] != start:
        if path[-1] not in parent:
            raise ValueError('起终点之间无可用路线')
        path.append(parent[path[-1]])
    return path[::-1]


def dijkstra(graph, start, end):
    return astar(graph, start, end)


def astar(graph, start, end, heuristic=None):
    """按已走代价与剩余代价下界之和排序。无估计时即为 Dijkstra。"""
    dist, parent, queue = {start: 0}, {}, [(0, 0, start)]
    while queue:
        _, cost, u = heappop(queue)
        if cost > dist[u]:
            continue
        if u == end:
            break
        for v, weight in graph[u].items():
            candidate = cost + weight
            if candidate < dist.get(v, inf):
                dist[v], parent[v] = candidate, u
                estimate = heuristic(v) if heuristic else 0
                heappush(queue, (candidate + estimate, candidate, v))
    return reconstruct(parent, start, end)


def bellman_ford(graph, start, end):
    dist, parent = {start: 0}, {}
    for _ in range(len(graph)-1):
        changed = False
        for u, neighbors in graph.items():
            for v, weight in neighbors.items():
                candidate = dist.get(u, inf) + weight
                if candidate < dist.get(v, inf):
                    dist[v], parent[v] = candidate, u
                    changed = True
        if not changed:
            break
    return reconstruct(parent, start, end)
