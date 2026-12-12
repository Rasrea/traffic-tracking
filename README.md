# 行迹 · 智能导航实验室

## 快速启动

解压后在 navigator 目录打开终端，使用 Python 3.10 或更高版本。Windows 运行 `py run.py`，WSL、Linux 或 macOS 运行 `python3 run.py`。浏览器访问 http://127.0.0.1:8000 。不要双击 HTML。Ctrl+C 停止。端口被占用时修改 run.py 末尾的端口与打印地址。项目内置 Vue 3.5.13，无需 npm、pip 或外网。仅供本地学习使用。

## 第一次实验

保持西站到东站和加权移动平均。拖到 100%，直行 AD、DG 合计 4 km。拖回 50%，经 AB、BC、CG 共 5.2 km。蓝线为推荐路线，路上数字为公里数，圆点按负荷率分色，低于 70% 为绿，70% 到不足 100% 为黄，其余为红。换成简单移动平均，观察市中心道路预测流量如何下降。切换寻路算法时，若代价相同，出现相同路线很正常。

## 阅读代码的顺序

1. frontend/app.js 管理选择和请求版本，api.js 负责通信，map.js 只画 SVG。index.html 组织页面，style.css 管理布局。
2. run.py 同源托管静态文件和 JSON 接口。GET /api/map 返回节点、道路和策略选项。GET /api/route?start=A&end=G&alpha=0.5&forecast=weighted&search=dijkstra&cost=blend 返回 path 节点序列、segments 路段编号、km 总里程、total 总代价、details 全部路段详情。反向行驶仍使用原道路编号。非法参数返回 HTTP 400。
3. backend/network.py 保存无向简单图，不支持平行边。节点坐标仅用于示意。每条道路有 07:00 到 08:30 的 6 个连续 15 分钟观测。容量和车流使用相同时间单位。
4. backend/service.py 串联策略。forecast.py 一次预测全图，简单平均等权，加权平均按 1 到 6 递增，除以 21。cost.py 设 r 为预测流量除以容量，d 为里程。代价 = αd + (1−α)d(1+r²)。这是教学假设，α 为 0 也保留基础距离。全程使用同一时段预测。search.py 在非负加权图上求和最小，按前驱回溯。内部保留精度，页面四舍五入。
5. backend/registry.py 将策略名称映射到函数。Python 函数可以像参数一样传递，因而无需为每个简单算法额外创建类。

## 扩展实验

在 forecast.py 写入以下函数。

~~~python
def last_value(roads):
    return {edge['id']: edge['history'][-1] for edge in roads}
~~~

在 registry.py 末尾追加以下代码并重启服务、刷新浏览器。

~~~python
from .forecast import last_value
strategies['forecast']['last'] = ('沿用上一时段', last_value)
~~~

新寻路函数接收 graph, start, end，返回节点列表。graph[u][v] 是综合代价。可参考现有策略注册。若引入 A*，不要直接用示意图像素距离作为公里下界。新代价函数接收 edge, flow, alpha，返回非负有限数。

接入 PDFormer 时先准备与道路编号对应的时序训练集、拓扑、时间粒度和归一化参数。在预测策略中按训练顺序组织全图输入，加载匹配的权重并执行推理，反归一化后按道路编号返回流量。不要把区域出租车流入流出直接当作路段通行量。真实应用还需按方向建边，用实测速度或通行时间标定代价，并按预计到达时间选择预测时段。

## 测试

运行 `python3 -m unittest -v`，Windows 使用 `py -m unittest -v`。测试覆盖所有起终点组合、两种预测方法、三个权重、两种求解器，以及参数错误和不连通图。测试只验证程序行为，不能证明真实预测精度。

## 纽约出租车区域网络

启动后打开 [纽约出租车网络](http://127.0.0.1:8000/nyctaxi.html)。选择 2014 年的日期，拖动时间滑块，点击圆点查看该区域每半小时的流入和流出。时间沿用数据中的 UTC。颜色按当前时段的最大值缩放，跨时段比较请看数值。

`backend/nyctaxi.py` 按行号、列号关联 NYCTaxi.geo 与 NYCTaxi.grid。首次查询会校验并缓存全年数据。15 行 × 5 列共有 75 个区域，只连接上下左右相邻的区域，得到 130 条无向边。原始坐标为空，图中位置仅表示网格排列。区域流量无法直接换算为两点之间的车流量，因此模拟导航仍单独运行。

在项目根目录可以用 Python 读取网络。

```python
from backend.nyctaxi import snapshot

graph = snapshot('2014-01-01T00:00:00Z')
print(graph['nodes'][0])  # 区域 0，流入 42，流出 32
print(graph['edges'][:2])  # [(0, 1), (0, 5)]
```

网页接口 `GET /api/nyctaxi?time=2014-01-01T00:00:00Z` 返回同样的数据。省略时间时默认取全年第一个时段。
