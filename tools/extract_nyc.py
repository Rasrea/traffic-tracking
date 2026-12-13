"""从 BBBike NewYork.osm.pbf 提取三片可离线使用的有向街道网络。"""
import gzip
import json
from pathlib import Path
import sys

import networkx as nx
import osmium

# 西、南、东、北。使用不同的地理范围，保留各自的路网走向。
BOUNDS = {
    'midtown': (-73.999, 40.738, -73.978, 40.759),
    'brooklyn': (-73.997, 40.678, -73.972, 40.699),
    'queens': (-73.914, 40.748, -73.883, 40.769),
}
CLASSES = {'primary', 'secondary', 'tertiary', 'unclassified', 'residential',
           'living_street', 'primary_link', 'secondary_link', 'tertiary_link'}
DEST = Path(__file__).resolve().parents[1] / 'backend/map_data/osm'


def extract(source):
    graphs = {key: nx.DiGraph() for key in BOUNDS}
    reader = osmium.FileProcessor(source).with_locations('sparse_mem_array')
    reader = reader.with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
    reader = reader.with_filter(osmium.filter.TagFilter(*[('highway', k) for k in CLASSES]))
    last_id = 0
    missing = 0
    for way in reader:
        # BBBike 按 OSM 编号排序。重叠批次优先采用与节点表同期的第一份记录。
        if way.id <= last_id:
            continue
        last_id = way.id
        tags = way.tags
        access = next((tags[k] for k in ('motorcar','motor_vehicle','vehicle','access') if k in tags), 'yes')
        if access not in ('yes', 'permissive', 'designated') or tags.get('area') == 'yes':
            continue
        direction = tags.get('oneway', 'yes' if tags.get('junction') == 'roundabout' else 'no')
        if any(not n.location.valid() for n in way.nodes):
            missing += 1
            continue
        geometry = [(n.ref, n.lon, n.lat) for n in way.nodes]
        for key, (west, south, east, north) in BOUNDS.items():
            prev = None
            graph = graphs[key]
            for ref, lon, lat in geometry:
                if not (west <= lon <= east and south <= lat <= north):
                    prev = None
                    continue
                graph.add_node(ref, xy=[lon, lat])
                if prev is not None and prev != ref:
                    name = tags.get('name', '未命名道路')
                    if direction != '-1':
                        graph.add_edge(prev, ref, name=name)
                    if direction not in ('yes', 'true', '1'):
                        graph.add_edge(ref, prev, name=name)
                prev = ref
    print('Skipped incomplete ways across the city:', missing)
    for key, graph in graphs.items():
        # 最大强连通分量内的任意两个点均可双向到达。
        graph = graph.subgraph(max(nx.strongly_connected_components(graph), key=len))
        ids = {node: i for i, node in enumerate(graph)}
        data = dict(bounds=BOUNDS[key], date=reader.header.get('osmosis_replication_timestamp'),
                    points=[graph.nodes[n]['xy'] for n in ids],
                    edges=[[ids[u], ids[v], d['name']] for u,v,d in graph.edges(data=True)])
        print(key, len(ids), len(data['edges']))
        with gzip.GzipFile(DEST / (key + '.json.gz'), 'wb', mtime=0) as f:
            f.write(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode())


if __name__ == '__main__':
    extract(sys.argv[1])
