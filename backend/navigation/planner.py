from ..entities import RoutePlanner
from ..network import DEMO_NETWORK


# 原有接口和教学示例可以继续调用 plan(...) 和 compare(...)。
default_planner = RoutePlanner(DEMO_NETWORK)
plan = default_planner.plan
compare = default_planner.compare
