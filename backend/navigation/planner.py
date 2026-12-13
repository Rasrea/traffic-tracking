"""纽约区域相邻图上的单时段选路。每条边代表跨越一次网格边界。"""
from functools import lru_cache

from ..evaluation.benchmark import evaluate
from ..nyctaxi import topology
from ..registry import strategies

TARGETS = tuple(f'{i // 2:02d}:{i % 2 * 30:02d}' for i in range(48))


@lru_cache(maxsize=4)
def _report(dataset, day):
    # 同一天更换起终点、权重或时段时复用逐时段预测。
    return evaluate(dataset, day)


def _weight(values, u, v, alpha):
    # 100 辆为一个流量单位，和跨一格的步数做加权平均。
    return alpha + (1 - alpha) * (values[u] + values[v]) / 200


def compare(start='0', end='74', alpha=.5, search='dijkstra', target='08:30',
            dataset='inflow', day='2014-12-04'):
    alpha = float(alpha)
    if not 0 <= alpha <= 1:
        raise ValueError('步数权重必须在 0 到 1 之间')
    if search not in strategies['search'] or target not in TARGETS:
        raise ValueError('请选择有效的路径算法和半小时时段')
    positions, edges = topology()
    nodes = set(map(str, positions))
    start, end = str(start), str(end)
    if start not in nodes or end not in nodes:
        raise ValueError('起终点必须是纽约网格区域编号')
    solve = strategies['search'][search][1]
    report = _report(dataset, day)
    slot = TARGETS.index(target)
    rows = []
    for model in report['results']:
        flows = {k: seq[slot] for k, seq in model['series'].items()}
        graph = {str(k): {} for k in positions}
        for a, b in edges:
            u, v = str(a), str(b)
            graph[u][v] = graph[v][u] = _weight(flows, u, v, alpha)
        path = solve(graph, start, end)
        # 确定路径后才用目标时段真实观测打分。
        actual = {k: seq[slot] for k, seq in report['observations'].items()}
        segments = [dict(u=u, v=v, weight=round(graph[u][v], 3),
                         observed=round(_weight(actual, u, v, alpha), 3))
                    for u, v in zip(path, path[1:])]
        rows.append(dict(id=model['id'], name=model['name'], day=day, target=target,
                         dataset=dataset, path=path, segments=segments, flows=flows,
                         notice=report['notice'],
                         total=round(sum(graph[s['u']][s['v']] for s in segments), 3),
                         replay=round(sum(_weight(actual, s['u'], s['v'], alpha)
                                          for s in segments), 3)))
    return sorted(rows, key=lambda r: r['replay'])


def plan(start='0', end='74', alpha=.5, search='dijkstra', forecast='weighted',
         target='08:30', dataset='inflow', day='2014-12-04'):
    rows = compare(start, end, alpha, search, target, dataset, day)
    for row in rows:
        if row['id'] == forecast:
            return row
    raise ValueError(rows[0]['notice'] if forecast == 'atfm' else '未知预测算法')
