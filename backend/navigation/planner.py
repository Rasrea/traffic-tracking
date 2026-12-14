"""纽约网格和离线街道的单时段选路。"""
from functools import lru_cache, partial
from math import dist

from ..evaluation.benchmark import evaluate
from ..nyctaxi import topology
from ..registry import strategies
from .streets import streets

TARGETS = tuple(f'{i // 2:02d}:{i % 2 * 30:02d}' for i in range(48))


@lru_cache(maxsize=4)
def _report(dataset, day, ratio):
    # 同一天更换起终点、权重或时段时复用逐时段预测。
    return evaluate(dataset, day, ratio)


def _weight(values, u, v, alpha):
    # 100 辆为一个流量单位，和跨一格的步数做加权平均。
    return alpha + (1 - alpha) * (values[u] + values[v]) / 200


def _estimate(network, positions, end, alpha):
    # 流量代价非负，只估算距离部分，保证不高估剩余代价。
    if network:
        destination = network.points[network.anchors[end]]
        return lambda node: alpha * dist(network.points[node], destination) / 1000
    row, col = positions[int(end)]

    def grid_distance(node):
        r, c = positions[int(node)]
        return alpha * (abs(row - r) + abs(col - c))

    return grid_distance


def compare(start='0', end='74', alpha=.5, search='astar', target='08:30',
            dataset='combined', day='2014-12-04', region='grid', inflow_weight=.5):
    alpha = float(alpha)
    if not 0 <= alpha <= 1:
        raise ValueError('权重必须在 0 到 1 之间')
    if search not in strategies['search'] or target not in TARGETS:
        raise ValueError('请选择有效的路径算法和半小时时段')
    positions, edges = topology()
    nodes = set(map(str, positions))
    start, end = str(start), str(end)
    if start not in nodes or end not in nodes:
        raise ValueError('请选择有效的网格区域编号')
    solve = strategies['search'][search][1]
    network = None if region == 'grid' else streets(region)
    if search == 'astar':
        solve = partial(solve, heuristic=_estimate(network, positions, end, alpha))
    if dataset not in ('inflow', 'outflow', 'combined'):
        raise ValueError('未知交通指标')
    ratio = float(inflow_weight) if dataset == 'combined' else float(dataset == 'inflow')
    report = _report(dataset, day, ratio)
    slot = TARGETS.index(target)
    actual = {key: values[slot] for key, values in report['observations'].items()}
    notice = report['notice']
    rows = []
    for model in report['results']:
        flows = {key: values[slot] for key, values in model['series'].items()}
        if network:
            route = network.route(start, end, flows, actual, alpha, solve)
        else:
            route = _grid_route(start, end, flows, actual, alpha, solve, positions, edges)
        rows.append(dict(id=model['id'], name=model['name'], day=day, target=target,
                         dataset=dataset, region=region, search=search, inflow_weight=ratio,
                         flows={k: round(v, 5) for k, v in flows.items()}, notice=notice, **route))
    return sorted(rows, key=lambda r: r['replay'])


def plan(start='0', end='74', alpha=.5, search='astar', forecast=None,
         target='08:30', dataset='combined', day='2014-12-04', region='grid', inflow_weight=.5):
    rows = compare(start, end, alpha, search, target, dataset, day, region, inflow_weight)
    if forecast is None:
        forecast = 'atfm' if any(row['id'] == 'atfm' for row in rows) else 'weighted'
    for row in rows:
        if row['id'] == forecast:
            return row
    raise ValueError(rows[0]['notice'] if forecast == 'atfm' else '未知预测算法')


def _grid_route(start, end, flows, actual, alpha, solve, positions, edges):
    graph = {str(k): {} for k in positions}
    for a, b in edges:
        u, v = str(a), str(b)
        graph[u][v] = graph[v][u] = _weight(flows, u, v, alpha)
    path = solve(graph, start, end)
    segments = [dict(u=u, v=v, weight=round(graph[u][v], 3),
                     observed=round(_weight(actual, u, v, alpha), 3))
                for u, v in zip(path, path[1:])]
    return dict(path=path, segments=segments, start=start, end=end,
                total=round(sum(graph[s['u']][s['v']] for s in segments), 3),
                replay=round(sum(_weight(actual, s['u'], s['v'], alpha)
                                 for s in segments), 3))
