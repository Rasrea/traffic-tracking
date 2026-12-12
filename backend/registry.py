from .forecast import moving_mean, weighted_mean
from .search import dijkstra, bellman_ford
from .cost import blended

# 键用于接口，名称用于前端。策略均为可调用对象。
strategies = {
    'search': {'dijkstra': ('Dijkstra', dijkstra),
               'bellman': ('Bellman-Ford', bellman_ford)},
    'forecast': {'weighted': ('加权移动平均', weighted_mean),
                 'mean': ('简单移动平均', moving_mean)},
    'cost': {'blend': ('距离与拥堵加权', blended)}
}
