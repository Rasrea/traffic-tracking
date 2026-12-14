"""离线 OSM 道路和 NYCTaxi 的假设性空间映射。"""
from functools import lru_cache
import gzip
import json
from math import cos, hypot, radians
from pathlib import Path

from ..nyctaxi import topology

DATA = Path(__file__).resolve().parents[1] / 'map_data' / 'osm'
REGIONS = json.loads((DATA / 'regions.json').read_text(encoding='utf-8'))
RADIUS = 6371008.8


def split_cells(a, b, cells):
    """将线段按网格边界切开，返回沿线经过的区域和长度占比。"""
    cuts = {0., 1.}
    for start, end, size in zip(a, b, (5, 15)):
        if start != end:
            for boundary in range(1, size):
                fraction = (boundary - start) / (end - start)
                if 0 < fraction < 1:
                    cuts.add(fraction)
    cuts = sorted(cuts)
    for lo, hi in zip(cuts, cuts[1:]):
        t = (lo + hi) / 2
        x, y = [start + t * (end - start) for start, end in zip(a, b)]
        yield cells[min(14, int(y)), min(4, int(x))], hi - lo


def pick_anchors(points, grid, neighbors, cells, width, height):
    """每格优先选最近路口，其次选格内折线点，最后才跨格找未用的点。"""
    groups = {key: [] for key in cells.values()}
    for i, (x, y) in enumerate(grid):
        groups[cells[min(14, int(y)), min(4, int(x))]].append(i)
    centers = {key: ((c + .5) * width / 5, (r + .5) * height / 15)
               for (r, c), key in cells.items()}

    def nearest(key, indices):
        cx, cy = centers[key]
        return min(indices, key=lambda i: hypot(points[i][0] - cx, points[i][1] - cy))

    anchors = {}
    for key, local in groups.items():
        if local:
            junctions = [i for i in local if len(neighbors[i]) >= 3]
            anchors[key] = nearest(key, junctions or local)
    remaining = set(range(len(points))) - set(anchors.values())
    outside = [key for key in groups if key not in anchors]
    for key in outside:
        anchors[key] = nearest(key, remaining)
        remaining.remove(anchors[key])
    return anchors, outside


class Streets:
    def __init__(self, region, data):
        self.region = region
        west, south, east, north = data['bounds']
        # 局部等距圆柱投影，坐标、宽高及路段长度均以米为单位。
        scale = radians(1) * RADIUS
        horizontal = scale * cos(radians((south + north) / 2))
        width, height = (east - west) * horizontal, (north - south) * scale
        points = [((lon - west) * horizontal, (north - lat) * scale)
                  for lon, lat in data['points']]
        self.points = points  # A* 与路段长度使用同一套未舍入的米制坐标。
        positions, _ = topology()
        cells = {rc: str(k) for k, rc in positions.items()}
        grid = [(5 * x / width, 15 * y / height) for x, y in points]
        roads = {}
        neighbors = [set() for _ in points]
        for u, v, name in data['edges']:
            x, y = points[u]
            length = hypot(points[v][0] - x, points[v][1] - y)
            roads[u, v] = name, length, tuple(split_cells(grid[u], grid[v], cells))
            neighbors[u].add(v)
            neighbors[v].add(u)
        self.roads = roads
        self.anchors, outside = pick_anchors(points, grid, neighbors, cells, width, height)
        self.map = dict(region=region, bounds=data['bounds'], date=data['date'],
                        width=round(width, 2), height=round(height, 2), anchors=self.anchors, outside=outside,
                        points=[[round(x, 2), round(y, 2)] for x, y in points],
                        links=[[u, v] for u, v in roads if u < v or (v, u) not in roads])

    def route(self, start, end, flows, actual, alpha, solve):
        def cost(edge, values):
            _, meters, shares = edge
            traffic = sum(values[k] * ratio for k, ratio in shares)
            return meters / 1000 * (alpha + (1 - alpha) * traffic / 100)

        graph = {i: {} for i in range(len(self.map['points']))}
        for (u, v), edge in self.roads.items():
            graph[u][v] = cost(edge, flows)
        path = solve(graph, self.anchors[start], self.anchors[end])
        # 合并同名连续道路，保留原始折线供绘图。观测值只参与路线确定后的计分。
        segments = []
        for index, (u, v) in enumerate(zip(path, path[1:])):
            edge = self.roads[u, v]
            name, meters, _ = edge
            if not segments or segments[-1]['name'] != name:
                segments.append(dict(name=name, meters=0., weight=0., observed=0.,
                                     path_start=index))
            segment = segments[-1]
            # 首尾均为 path 内的位置，相邻街道共用转弯处的一个点。
            segment['path_end'] = index + 1
            segment['meters'] += meters
            segment['weight'] += graph[u][v]
            segment['observed'] += cost(edge, actual)
        return dict(path=path, start=start, end=end, segments=segments,
                    meters=round(sum(s['meters'] for s in segments), 1),
                    total=round(sum(s['weight'] for s in segments), 3),
                    replay=round(sum(s['observed'] for s in segments), 3))


@lru_cache(maxsize=3)
def streets(region):
    if region not in REGIONS:
        raise ValueError('未知路网')
    try:
        with gzip.open(DATA / (region + '.json.gz'), 'rt') as source:
            return Streets(region, json.load(source))
    except (OSError, EOFError) as exc:
        raise ValueError(f'无法读取地图文件 {region}.json.gz') from exc
