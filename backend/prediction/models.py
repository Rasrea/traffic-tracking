"""预测策略接口为 (roads) -> {道路编号: 下一时段流量}，支持全图批量预测。"""


def moving_mean(roads):
    return {e['id']: sum(e['history']) / len(e['history']) for e in roads}


def weighted_mean(roads):
    result = {}
    for e in roads:
        values = e['history']
        weights = range(1, len(values)+1)
        result[e['id']] = sum(w*x for w,x in zip(weights, values)) / sum(weights)
    return result


def last_value(sites):
    return {s['id']: s['history'][-1] for s in sites}


def spatial_mean(sites):
    """自身近期水平占 80%，邻居近期水平占 20%。"""
    local = weighted_mean(sites)
    result = {}
    for s in sites:
        key, nearby = s['id'], s['neighbors']
        surrounding = sum(local[n] for n in nearby) / len(nearby) if nearby else local[key]
        result[key] = .8 * local[key] + .2 * surrounding
    return result


def spatial_trend(sites):
    """沿用本地最新观测，叠加本地和邻居的平均变化量。"""
    latest = last_value(sites)
    change = {s['id']: s['history'][-1] - s['history'][-2] for s in sites}
    result = {}
    for s in sites:
        key = s['id']
        group = [key, *s['neighbors']]
        result[key] = max(0, latest[key] + sum(change[n] for n in group) / len(group))
    return result
