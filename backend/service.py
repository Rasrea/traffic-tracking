from math import isfinite
from .network import nodes, roads
from .registry import strategies


def config():
    return dict(nodes=nodes, roads=roads, options={
        group: {key: item[0] for key,item in choices.items()}
        for group,choices in strategies.items()})


def plan(start='A', end='G', alpha=0.5, search='dijkstra',
         forecast='weighted', cost='blend'):
    if start not in nodes or end not in nodes:
        raise ValueError('未知地点')
    alpha = float(alpha)
    if not 0 <= alpha <= 1:
        raise ValueError('距离权重应在 0 到 1 之间')
    try:
        solve = strategies['search'][search][1]
        predict = strategies['forecast'][forecast][1]
        score = strategies['cost'][cost][1]
    except KeyError:
        raise ValueError('未知算法') from None

    flows = predict(roads)
    graph = {k: {} for k in nodes}
    lookup, details = {}, {}
    for edge in roads:
        key, u, v = edge['id'], edge['u'], edge['v']
        flow = flows[key]
        weight = score(edge, flow, alpha)
        if not all(isfinite(x) and x >= 0 for x in (weight, flow)):
            raise ValueError('预测值和道路代价必须为有限非负数')
        graph[u][v] = graph[v][u] = weight
        lookup[u,v] = lookup[v,u] = key
        details[key] = dict(flow=round(flow,1), load=round(flow/edge['capacity'],3),
                            weight=round(weight,3), km=edge['km'])

    path = solve(graph, start, end)
    pairs = list(zip(path, path[1:]))
    ids = [lookup[p] for p in pairs]
    return dict(path=path, segments=ids, details=details,
                km=round(sum(details[k]['km'] for k in ids),2),
                total=round(sum(graph[u][v] for u,v in pairs),3))
