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
