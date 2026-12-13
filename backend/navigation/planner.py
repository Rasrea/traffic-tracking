from math import isfinite
from ..network import nodes, roads
from ..prediction import predict
from ..prediction.data import road_sites, road_truth, ROAD_TARGETS
from ..registry import strategies


def plan(start='A', end='G', alpha=0.5, search='dijkstra',
         forecast='weighted', cost='blend', target='08:30'):
    if start not in nodes or end not in nodes:
        raise ValueError('未知地点')
    alpha = float(alpha)
    if not 0 <= alpha <= 1:
        raise ValueError('距离权重应在 0 到 1 之间')
    try:
        solve = strategies['search'][search][1]
        score = strategies['cost'][cost][1]
    except KeyError:
        raise ValueError('未知算法') from None

    flows = predict(forecast, road_sites(target))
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
    # 选路结束后才读取留出的观测，按同一把尺子给不同模型选出的路线打分。
    truth = road_truth(target)
    replay = None
    if truth is not None:
        replay = round(sum(score(edge, truth[edge['id']], alpha)
                           for edge in roads if edge['id'] in ids), 3)
    return dict(target=target, replay=replay, path=path, segments=ids, details=details,
                km=round(sum(details[k]['km'] for k in ids),2),
                total=round(sum(graph[u][v] for u,v in pairs),3))


def compare(start='A', end='G', alpha=0.5, search='dijkstra',
            cost='blend', target='08:00'):
    if target not in ROAD_TARGETS[:-1]:
        raise ValueError('只能对已有观测的时段进行回放')
    rows = []
    for model, (name, _) in strategies['forecast'].items():
        route = plan(start, end, alpha, search, model, cost, target)
        rows.append(dict(id=model, name=name, path=route['path'], km=route['km'],
                         replay=route['replay']))
    return rows
