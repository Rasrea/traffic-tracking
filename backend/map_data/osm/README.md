# 纽约街道实验数据

本目录的三份压缩 JSON 数据库来自 [BBBike New York](https://download.bbbike.org/osm/bbbike/NewYork/) 提供的 OpenStreetMap 数据，© [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)。这三份衍生数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。使用时请保留署名和许可。NYCTaxi 原始流量和模型权重未包含在这些文件中。

| 文件 | 范围 | 道路点（含折线点） | 有向边 |
| --- | --- | ---: | ---: |
| midtown.json.gz | 曼哈顿中城局部 | 1876 | 2289 |
| brooklyn.json.gz | 布鲁克林局部 | 2333 | 3197 |
| queens.json.gz | 皇后区局部 | 2751 | 4162 |

## 数据范围与限制

下载期间上游版本发生变化。随附数据使用 2026-12-05 节点坐标及 2026 年 12 月两批可解析的道路记录（包含至 12 月 11 日的编辑）。按 OSM 道路 ID 去除重叠记录，跳过缺少任一位置的整条道路，纽约提取范围内共跳过 103 条这类记录。JSON 中 date 字段是节点表日期。不能将这些道路视为单日完整快照或 2014 年的道路实况。

仅保留指定类别的可驾车街道和范围内的线段。根据 oneway 和环岛方向建立有向边，选取最大的强连通分量。没有解析转向限制、施工时段、全部通行条件或实时封路。仅供离线实验。

bounds 为西、南、东、北边界，points 为经纬度数组，edges 为起点索引、终点索引、道路名称。API 中的 points 则为以西北角为原点的局部米制坐标，用所在范围中心纬度缩放经度。街道长度按相邻坐标点的折线长度累加。

## 更新方式

日常运行无需安装额外的地理库。若需使用新版本，在项目根目录执行以下命令，使用一份完整的按 ID 排序的纽约 PBF 文件重新生成。上游会更新，重新提取后节点及边数可能不同。

```bash
python -m pip install osmium networkx
python tools/extract_nyc.py /path/to/NewYork.osm.pbf
python -B -m unittest test_streets
```

更新后请重启 Python 服务以刷新内存中的地图缓存。
