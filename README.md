# 行迹 · 导航与时空预测实验室

同一个预测函数可以参加误差评估，也可以给导航提供下一时段的车流。可以分别观察两个问题。预测值与观测差多少？用预测值选出的路线，按当时的观测重新评分，代价是多少？

## 启动与第一次实验

使用 Python 3.10 或更高版本，在项目目录运行 `python3 run.py`，Windows 运行 `py run.py`。内置 Vue，无需安装依赖。浏览器打开 [系统总览](http://127.0.0.1:8000/)。从左侧菜单进入纽约区域网络、[预测评估](http://127.0.0.1:8000/evaluation.html) 或 [导航实验](http://127.0.0.1:8000/navigation.html)。手机上菜单在顶部。总览可以选择纽约历史时段，点击图表下方的链接查看同时段的区域网络。Ctrl+C 停止本地服务。

1. 在预测评估页保留“模拟路网”，查看全网排名。选择 AD 路段，观察哪条线更接近观测。勾选框只控制曲线显示。
2. 选择 08:00，点击“邻域趋势外推”旁的“回放”。保持西站到东站、距离权重 50%。加权移动平均选 A → D → G，回放代价 6.706。邻域趋势外推选 A → B → C → G，回放代价 5.665。后者多走 1.2 公里，但在这组模拟车流下避开了较拥堵的市中心。
3. 把距离权重调到 100%。此时车流不影响代价，各算法都选 4 公里的路线。也可切换 Dijkstra 和 Bellman-Ford，检查相同条件下的最小代价。
4. 在评估页切换纽约出租车区域流入或流出。选一天，查看 75 个区域的误差。点击“试用”将带着算法名称进入导航，用模拟路段数据重新预测。原始观测可在[纽约区域数据](http://127.0.0.1:8000/nyctaxi.html)查看。

## 项目结构

| 位置 | 职责 |
| --- | --- |
| backend/entities/ | node.py 定义地点，road.py 定义道路，road_network.py 管理连接关系，route_planner.py 负责选路和回放 |
| backend/network.py、nyctaxi.py | 提供模拟路网、纽约网格和观测 |
| backend/prediction/data.py | 截取路段历史，找出共用路口的邻居 |
| backend/prediction/models.py、prediction/__init__.py | 实现算法、登记名称并统一检查预测输出 |
| backend/evaluation/windows.py | 按时间依次取历史输入和下一段的观测答案 |
| backend/evaluation/benchmark.py | 在同一批样本上运行每个模型，计算指标，整理曲线 |
| backend/navigation/planner.py | 为模拟路网创建默认规划器，提供 plan 和 compare |
| backend/cost.py、search.py、registry.py | 道路代价、寻路算法和策略选项 |
| backend/service.py、forecast.py | 保留原来的配置、规划和移动平均导入入口 |
| run.py | 提供静态网页与 JSON 接口 |
| frontend/index.html、overview.js、menu.js | 系统总览和公共菜单 |
| frontend/navigation.html、app.js、map.js | 导航设置、路线比较和地图 |
| frontend/evaluation.html、evaluation.js | 评估设置、排名、曲线及逐时段数值 |
| frontend/nyctaxi.html、nyctaxi.js | 原始区域流量浏览 |

## 用三个地点学习面向对象编程

类是创建同类事物的模板。比如 `Road` 规定一条道路有哪些数据、能做什么。`bridge` 是用它创建的一条具体道路，叫作对象。对象保存的数据叫属性，例如 `bridge.capacity`。对象能执行的操作叫方法，例如 `bridge.load(80)`。

在项目根目录启动 Python，依次运行下面的代码。

```python
from backend.entities import Node, Road, RoadNetwork, RoutePlanner

# 1. 地点的参数依次是编号、名称和画图用的横纵坐标。
places = [Node('X', '家', 0, 0), Node('Y', '桥头', 1, 0), Node('Z', '学校', 2, 0)]

# 2. 每条道路有编号、两端地点、公里数、容量和六个时段的车流。
bridge = Road('桥', 'X', 'Y', 1, 100, (80, 80, 80, 80, 80, 80))
lane = Road('小路', 'Y', 'Z', 1, 100, (20, 20, 20, 20, 20, 20))
direct = Road('直达路', 'X', 'Z', 2.4, 100, (10, 10, 10, 10, 10, 10))
print(bridge.load(80))  # 0.8，表示用了 80% 的容量

# 3. 路网负责记录谁和谁相连，规划器负责选路。
network = RoadNetwork(places, [bridge, lane, direct])
planner = RoutePlanner(network)
print(planner.plan('X', 'Z', alpha=1)['segments'])  # ['桥', '小路']
print(planner.plan('X', 'Z', alpha=0)['segments'])  # ['直达路']
```

只看距离时，过桥走小路合计 2 公里。考虑拥堵后，这条路线的代价是 2.68，直达路的代价是 2.424，所以第二次选择直达路。试着把桥的容量从 100 改为 200，重新运行整个例子，看看结果怎么变。

这张练习路网独立于网页。要修改网页使用的模拟路网，请编辑 `backend/network.py` 的 `DEMO_NETWORK`，保留默认起终点 A 和 G，重启服务。每条路的六次观测从 07:00 到 08:15，每隔 15 分钟一次。纽约网格的连线只表示区域相邻，仍由 `nyctaxi.py` 单独管理。

## 如何保证比较公平

每次只看过去，预测下一个时段。预测结束后才用该时段的观测评分。时间向前移动一格，刚才的观测就可以进入下一轮历史。这叫滚动回测。

- 模拟路网有 10 条双向路，每条有 6 次观测，每次覆盖 15 分钟。回测取前 3 段预测下一段，目标为 07:45、08:00、08:15，共 30 个样本。默认导航预测 08:30，沿用全部 6 次历史，没有对应观测，无法回放。模拟结果仅用于教学。
- NYCTaxi 按 UTC 每半小时记录流入和流出。网格有 15 行、5 列，按上下左右连接，共 130 条无向边。评估取前 6 段预测下一段，每天 48 × 75 = 3600 个样本。零点需要前一晚历史，可评估日期为 2014-01-02 至 2014-12-31。首次查询会校验并缓存全年数据。区域流量不能直接当作路段车流。
- 误差等于预测减观测。MAE 是误差绝对值的平均数，RMSE 是先平方、取平均再开方，偏差是误差的平均数。排名根据全部位置和时段的未舍入数值计算。不同数据集的流量规模不同，请在同一组样本内比较。
- 导航按每条路的里程乘以 `1 + (1 - 距离权重) × (流量 / 容量)²` 计算代价，再沿路线相加。回放时固定选好的路线，只用观测替换预测流量。全程采用同一时段的流量。代价是教学模型折算的等效公里，不能解读为实测耗时。

## 如何增加算法

在 backend/prediction/models.py 写一个函数。输入是全部位置组成的列表，每个位置有字符串编号 id、按时间排列的 history 和相邻编号 neighbors。输出是每个编号对应的有限非负流量。下面的例子用最近两段的平均值做预测。

```python
def recent_two(sites):
    return {s['id']: sum(s['history'][-2:]) / 2 for s in sites}
```

在 backend/prediction/__init__.py 的 MODELS 字典里加一项 `'recent_two': ('最近两段平均', models.recent_two),`，重启并刷新。评估和导航会自动列出新算法。

现有三个时间基线分别用简单平均、从 1 递增的加权平均、最后一次观测。邻域加权平均将本地加权平均与邻居加权平均按 8 比 2 混合。邻域趋势外推用本地最新值加上本地和邻居最近一次变化量的均值，最低取零。这些都是无需训练的示例。接入训练模型时，需要匹配数据集、输入长度、时间粒度、位置顺序、归一化和权重，训练阶段也要排除评估时段。

在 backend/registry.py 可以登记新的寻路函数或代价函数。寻路函数接收 graph、start、end，返回节点序列。代价函数接收 edge、flow、alpha，返回有限非负数。节点像素坐标只用于画图。

## 接口与测试

| GET 接口 | 内容 |
| --- | --- |
| /api/map | 地图、可选算法与目标时段 |
| /api/route?start=A&end=G&alpha=0.5&forecast=weighted&search=dijkstra&cost=blend&target=08:00 | 路线、路段详情、预测代价 total 和回放代价 replay |
| /api/compare?target=08:00 | 固定导航参数，比较各预测算法选出的路线。可传 start、end、alpha、search、cost |
| /api/evaluate?dataset=roads | 模拟路网的观测、各模型预测和误差 |
| /api/evaluate?dataset=inflow&day=2014-01-02 | 区域流入评估，outflow 表示流出 |
| /api/nyctaxi?time=2014-01-01T00:00:00Z | 单个时段的纽约网格观测 |

运行 `python3 -B -m unittest -v`，Windows 使用 `py -B -m unittest -v`。
