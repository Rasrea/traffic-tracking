from .navigation.planner import plan
from .prediction.data import ROAD_TARGETS
from .network import nodes, roads
from .registry import strategies


def config():
    return dict(targets=ROAD_TARGETS, nodes=nodes, roads=roads, options={
        group: {key: item[0] for key,item in choices.items()}
        for group,choices in strategies.items()})
