from .prediction import MODELS
from .search import astar, dijkstra, bellman_ford
from .cost import blended

# 键用于接口，名称用于前端。策略均为可调用对象。
strategies = {
    'search': {'astar': ('A*', astar),
               'dijkstra': ('Dijkstra', dijkstra),
               'bellman': ('Bellman-Ford', bellman_ford)},
    'forecast': MODELS,
    'cost': {'blend': ('距离与拥堵加权', blended)}
}
