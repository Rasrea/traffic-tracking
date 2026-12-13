from .navigation.planner import plan
from .prediction.data import ROAD_TARGETS
from .network import DEMO_NETWORK
from .registry import strategies


def config():
    return dict(targets=ROAD_TARGETS, **DEMO_NETWORK.as_dict(), options={
        group: {key: item[0] for key,item in choices.items()}
        for group,choices in strategies.items()})
