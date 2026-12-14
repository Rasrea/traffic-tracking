# 🧭 行迹 · 导航与时空预测实验室

项目用 2014 年纽约出租车流量比较预测算法，并在三片纽约街道路网或原始 15 × 5 网格上规划路线。你可以先比较预测误差，再观察各模型选出的路线在同一时段真实流量下得分如何。

**用途限制**　NYCTaxi 不含地理边界。三个场景使用同一组 2014 年区域流量和另一时期的 OSM 道路快照。交通分布是假设，未建模转向限制、临时封路和实时车速，不能作为实际驾车指引。

[快速启动](#quickstart) · [复现实验](#experiment) · [数据与评估](#data) · [阅读源码](#code) · [扩展算法](#extend) · [接口与测试](#api)


## 添加道路地图

1. 按 [道路数据说明](backend/map_data/osm/README.md) 准备同格式的 OSM 路网文件，例如 `backend/map_data/osm/harbor.json.gz`。保留道路数据的来源和授权说明。
2. 在 [regions.json](backend/map_data/osm/regions.json) 中添加 `"harbor": "港区"`。键名对应文件名前缀，`grid` 留给原始网格。列表第一项是默认地图。
3. 重启 Python 服务并刷新页面。首页的「导航实验」和导航页会自动列出新地图。只增添路网时无需重新构建前端。

道路地图决定路线几何形状和距离。当前所有路网都使用 NYCTaxi 的 15 × 5 流量网格做模拟映射。要展示其他城市的实测流量，还需要接入当地的流量数据和预测模型。

<a id="quickstart"></a>

## 🚀 快速启动

准备 Python 3.10+、Node.js 22.12+ 和 npm。纽约区域的 ATFM 预测还需要 NumPy 和 PyTorch。

首次运行或更新前端后，在项目根目录执行以下命令。Windows 可将 `python3` 替换为 `py`。

```bash
cd frontend
npm ci
npm run build
cd ..
python3 run.py
```

打开 [http://127.0.0.1:8000/](http://127.0.0.1:8000/)。Python 提供接口和 `frontend/dist` 中的构建结果。前端没有改动时，只需再次运行 `python3 run.py`。

### 修改前端

保持 Python 服务运行，在另一个终端进入 `frontend` 并执行 `npm run dev`，打开 Vite 输出的地址。编辑 Vue 文件后页面会自动更新，`/api` 请求转发到本地 8000 端口。执行 `npm test` 会重新构建并使用模拟接口测试页面联动。执行 `npm run format` 可统一代码格式。

| 位置 | 用途 |
| --- | --- |
| [src/views](frontend/src/views) | 总览、纽约区域、预测评估、导航四个页面 |
| [src/components](frontend/src/components) | 流量地图、路线地图和预测折线图 |
| [src/layout](frontend/src/layout) 和 [src/router](frontend/src/router) | 侧栏、页面地址及旧链接兼容 |
| [src/api](frontend/src/api) 和 [src/composables](frontend/src/composables) | 接口调用、请求状态及取消过期请求 |
| [src/assets/styles](frontend/src/assets/styles) | 全局样式，页面专用样式在对应 Vue 文件中 |

### 使用 ATFM 评估纽约区域流量

在已安装 NumPy 和 PyTorch 的环境里启动服务。新环境可以先执行 `python3 -m pip install numpy torch`。打开[预测评估](http://127.0.0.1:8000/evaluation)，拖动滑块设置流入和流出权重（默认各 50%），默认日期为 2014-12-04。缺少依赖时，页面会提示原因，仍可比较五种常规模型。

- ATFM 使用最近 4 个半小时、昨天和前天同一时段的流入和流出。目标时刻使用上一时段的气象记录。1 月 3 日开始有足够历史，原版留作测试的日期为 12 月 4 日至 31 日。
- 每天滚动预测 48 次，每次使用当时已有的真实历史。六种模型都按 75 个区域计分。原版测试脚本使用 64 个区域的掩码，因此两处 RMSE 不能直接比较。
- [模型代码](backend/prediction/atfm/)使用原版 TaxiNYC 权重 `backend/model/ATFM`，自动选择 CUDA 或 CPU。随附的 `features.npz` 由原项目的时间、节假日和气象处理代码生成。只有重新导出时才需安装 h5py 并执行 `python3 backend/prediction/atfm/export_features.py ../ATFM`。

> 💡 页面需要通过本地服务读取数据。直接双击 HTML 文件会导致数据加载失败。首次打开纽约数据时，程序会校验并缓存全年记录，请稍等片刻。

### 从哪里开始？

启动后，通过左侧菜单切换模块。手机上菜单位于顶部。

| 页面 | 可以做什么 |
| --- | --- |
| 📊 [系统总览](http://127.0.0.1:8000/) | 选择日期和时刻，查看纽约流量最高的 8 个区域，以及当天加权流量预测排名和所选时段的路线 |
| 🗺️ [区域网络](http://127.0.0.1:8000/traffic) | 点击区域查看流入量、流出量和相邻区域，拖动时间滑块观察变化 |
| 📈 [预测评估](http://127.0.0.1:8000/evaluation) | 比较最多 6 种预测算法，查看单个区域的预测曲线与观测值 |
| 🗺️ [导航实验](http://127.0.0.1:8000/navigation) | 切换地理分布、起终点和距离权重，切换寻路算法，比较不同模型推荐路线的实际代价 |

<a id="experiment"></a>

## 🧪 复现纽约区域选路实验

1. 在「预测评估」将流入权重调到 0%（只看流出），选择2014-12-04、08:30。排名按全天 75 个区域、48 个时段计算。
2. 点击 ATFM 旁的「导航」，保留起点 0、终点 74 和距离权重 50%，依次切换三种地理分布。蓝线为对应路网的推荐路线，图上的橙色代表映射的区域流量。
3. 在路线对比表中切换算法。系统用同一时段的真实流量计算已选路线的实际代价。全天预测误差最低的模型未必每次都能选出实际代价最低的路线。

### 导航默认算法

直接进入导航实验或调用 `/api/route` 时，默认用 A*（`search=astar`）寻路、ATFM（`forecast=atfm`）预测。由评估页进入会沿用点击的预测模型。若默认 ATFM 因缺少历史或依赖无法运行，页面提示原因并临时使用加权移动平均。接口明确指定不可用的 ATFM 时会返回错误。

A* 在道路上用直线公里数，在网格上用横纵步数之和，乘以距离或步数权重估计剩余代价。权重为零时等同于 Dijkstra。仍可切换到 Dijkstra 或 Bellman-Ford。

### 导航交通指标

导航实验、首页路线预览及 `/api/route`、`/api/compare` 默认使用「流入流出加权和」，流入和流出各占 50%。从评估页进入时沿用所选权重。评估页先按相同比例分别合成预测值和观测值，再计算各项误差。加权模式下可调整流入占比，流出占比自动补足 100%。例如流入 120 辆、流出 80 辆，按 70% 和 30% 加权得到 108 辆。系统先对同一模型的两个预测方向加权，再用合成流量选路。实际代价用同样比例的观测值计算。距离权重仍单独控制路线长短与流量的取舍。

`/api/evaluate`、`/api/route` 和 `/api/compare` 支持 `dataset=combined&inflow_weight=0.7`。流入权重取值为 0 到 1，默认 0.5。

### 三套地理分布

| 场景 | 地图范围（西、南、东、北，经纬度） | 链接 |
| --- | --- | --- |
| 曼哈顿中城 | -73.999, 40.738, -73.978, 40.759 | [midtown](http://127.0.0.1:8000/navigation?region=midtown) |
| 布鲁克林 | -73.997, 40.678, -73.972, 40.699 | [brooklyn](http://127.0.0.1:8000/navigation?region=brooklyn) |
| 皇后区 | -73.914, 40.748, -73.883, 40.769 | [queens](http://127.0.0.1:8000/navigation?region=queens) |

每个范围自北向南分 15 行，自西向东分 5 列，沿用 NYCTaxi 的区域编号。每格优先选靠近中心的可达路口，其次选格内道路折线点。空格使用邻近道路点并在页面提示。切换场景会保留所选编号、时间和模型，但同一编号代表不同地点，路线代价适合在同一场景内比较。

前端默认使用曼哈顿中城。接口 `/api/map`、`/api/route`、`/api/compare` 都接受 `region`。为兼容原有调用，省略时使用 `grid`。街道模式的 `path` 是道路点索引，配合该场景 `streets.points` 绘图。起终区域编号为 `start` 和 `end`。里程 `meters` 以米计。

道路 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，[BBBike 纽约提取包](https://download.bbbike.org/osm/bbbike/NewYork/)，三份离线道路数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。详见[提取说明](backend/map_data/osm/README.md)。

<a id="data"></a>

## 📚 数据与评估

服务需要 [NYCTaxi 目录](backend/map_data/NYCTaxi/) 下的 `NYCTaxi.geo` 和 `NYCTaxi.grid`。前者提供区域编号和网格位置，后者按 UTC 每 30 分钟记录流入和流出。75 个区域按上下左右相邻关系构成 130 条无向边。

1 月 1 日可查看原始观测。常规模型使用目标之前连续 6 个时段，从 1 月 2 日开始提供全天评估和选路。ATFM 还需要前两天的记录。导航直接读取评估中选定时段的预测序列，保留三位小数。

### 📏 怎样看懂分数？

| 指标 | 回答的问题 | 读法 |
| --- | --- | --- |
| 平均绝对误差（MAE） | 平均差多少辆？ | 取每次误差的绝对值再求平均，越小越好 |
| 均方误差（MSE） | 大误差对结果影响有多大？ | 先将误差平方再取平均，单位为辆²，越小越好 |
| 均方根误差（RMSE） | 如何把 MSE 换回车流量的单位？ | 对 MSE 开平方，单位为辆，越小越好 |
| 偏差（Bias） | 整体偏高还是偏低？ | 预测值减观测值后求平均，正数偏高，负数偏低 |

排名使用全部位置和时段的未舍入数值。比较算法时，请使用同一组样本。

**街道模式**沿路网折线累计里程。对每个网格内的路段分别计算以下代价并求和。

```text
长度（公里） × [alpha + (1 - alpha) × 对应网格流量 / 100]
```

当距离权重为 100% 时，代价等于路线公里数。其他情况下是实验分数。预测代价使用预测值，实际代价沿同一路线使用映射的区域观测值重算。

**原始网格模式**的路线代价为每一步的代价之和。设步数权重为 `alpha`（0 至 1），每一步的代价为

```text
alpha + (1 - alpha) × 两端区域平均流量 / 100
```

每 100 辆折算成一个流量单位是实验设置。权重为 1 时只比较步数，权重为 0 时只比较累计流量。所有步骤使用同一时段的数据。

<a id="code"></a>

## 🧩 从哪里读源码？

- [区域网络](backend/nyctaxi.py) 读取流量和区域位置。
- [评估模块](backend/evaluation/) 生成历史窗口、预测曲线和误差。
- [区域导航](backend/navigation/planner.py) 计算相邻区域之间的代价，调用[寻路算法](backend/search.py)，再用观测值评分。
- [旧版自定义道路类](backend/entities/) 仅保留为独立教学示例，不参与网页评估和导航。

<a id="extend"></a>

## 🛠️ 扩展算法

项目内置 5 种无需训练的预测方法和预训练 ATFM。

| 算法 | 接口参数 | 预测思路 |
| --- | --- | --- |
| 简单移动平均 | `mean` | 历史记录权重相同 |
| 加权移动平均 | `weighted` | 从最早到最近依次赋予 1、2、3… 的权重 |
| 沿用上一时段 | `last` | 直接使用最近一次观测 |
| 邻域加权平均 | `spatial_mean` | 本地加权平均占 80%，相邻位置的加权平均值占 20% |
| 邻域趋势外推 | `spatial_trend` | 用最新观测加上本地和邻居的平均变化量，最低取零 |
| ATFM | `atfm` | 使用全图历史流量、时间和气象等特征 |

### 加入一个「最近两段平均」模型

**第一步**，在 [models.py](backend/prediction/models.py) 添加函数。每个位置都有编号 `id`、按时间排列的历史记录 `history` 和相邻编号 `neighbors`。函数需要为每个编号返回一个有限的非负流量。

```python
def recent_two(sites):
    return {s['id']: sum(s['history'][-2:]) / 2 for s in sites}
```

**第二步**，在 [预测模块](backend/prediction/__init__.py) 的 `MODELS` 字典中加入一项。

```python
'recent_two': ('最近两段平均', models.recent_two),
```

**第三步**，重启服务并刷新页面。「预测评估」和「导航实验」都会显示新算法。

如果接入需要训练的模型，请核对数据集、输入长度、采样间隔、位置顺序、归一化方式和模型权重，并将评估时段排除在训练数据之外。

可在 [registry.py](backend/registry.py) 中登记寻路函数。函数接收 `graph, start, end`，返回区域编号序列。

<a id="api"></a>

## 🔌 接口与测试

本地服务提供以下 GET 接口，返回 JSON。点击示例前请先启动服务。

| 请求示例 | 返回内容 |
| --- | --- |
| [地图配置](http://127.0.0.1:8000/api/map) · `/api/map` | 地图、可选算法与目标时段 |
| [单次规划](http://127.0.0.1:8000/api/route?start=0&end=74&alpha=0.5&forecast=atfm&search=astar&day=2014-12-04&dataset=inflow&target=08:00) · `/api/route` | 路线、沿途区域、预测代价 `total` 和实际代价 `replay` |
| [路线比较](http://127.0.0.1:8000/api/compare?target=08:00) · `/api/compare` | 固定导航参数，比较各个预测算法选出的路线 |
| [纽约区域](http://127.0.0.1:8000/api/evaluate?dataset=combined&inflow_weight=0.5&day=2014-12-04) · `/api/evaluate` | 按天评估加权流量，兼容 `inflow` 和 `outflow` 单向请求 |
| [区域流量](http://127.0.0.1:8000/api/traffic?time=2014-01-01T00:00:00Z) · `/api/traffic`（兼容 `/api/nyctaxi`） | 指定时段的区域流量与相邻关系 |

### ✅ 运行测试

在项目根目录执行以下命令。Windows 用户可以将 `python3` 换成 `py`。

```bash
python3 -B -m unittest -v
```

测试覆盖路网连接、路线规划、实际代价计算、预测误差和纽约数据读取。

## 🤝 参与改进

欢迎通过 Issue 分享实验结果或报告问题。为了方便复现，请附上运行环境、数据集、目标时段、算法名称和实际结果。提交新算法时，建议同时补充一个能说明算法行为的测试。

## 📄 许可与数据说明

前端使用的 Vue 采用 [MIT 许可证](frontend/VUE-LICENSE.txt)。仓库目前未声明项目自身的开源许可证，也未附带 NYCTaxi 数据的再分发许可说明。
