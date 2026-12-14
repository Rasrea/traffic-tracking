import unittest

from backend.navigation.planner import compare, plan
from backend.navigation.streets import REGIONS, split_cells, streets
from backend.service import config
from backend.search import dijkstra, bellman_ford


class StreetNavigation(unittest.TestCase):
    def test_split_across_cells(self):
        cells = {(0, i): str(i) for i in range(3)}
        self.assertEqual(list(split_cells((.5, .2), (2.5, .2), cells)),
                         [('0', .25), ('1', .5), ('2', .25)])
        # 刚好沿东南边界的段归到最后一格。
        self.assertEqual(list(split_cells((5, 14), (5, 15), {(14, 4): '74'})), [('74', 1)])

    def test_independent_networks(self):
        bounds = set()
        for region in REGIONS:
            network = streets(region)
            view = config(region)['streets']
            bounds.add(tuple(view['bounds']))
            self.assertEqual(len(set(view['anchors'].values())), 75)
            self.assertTrue(any((v, u) not in network.roads for u, v in network.roads))
            for name, length, shares in network.roads.values():
                self.assertGreaterEqual(length, 0)
                self.assertAlmostEqual(sum(portion for _, portion in shares), 1)
            # 每个代表点都能从 0 到达，也能返回 0。
            for reverse in (False, True):
                graph = {}
                for a, b in network.roads:
                    u, v = (b, a) if reverse else (a, b)
                    graph.setdefault(u, []).append(v)
                seen = set()
                queue = [network.anchors['0']]
                while queue:
                    u = queue.pop()
                    if u not in seen:
                        seen.add(u)
                        queue.extend(graph[u])
                self.assertTrue(set(network.anchors.values()) <= seen)
        self.assertEqual(len(bounds), len(REGIONS))

    def test_routes(self):
        for region in REGIONS:
            network = streets(region)
            rows = compare(region=region, alpha=1)
            self.assertEqual(len({r['meters'] for r in rows}), 1)
            for r in rows:
                self.assertEqual(r['path'][0], network.anchors['0'])
                self.assertEqual(r['path'][-1], network.anchors['74'])
                cursor = 0
                for segment in r['segments']:
                    self.assertEqual(segment['path_start'], cursor)
                    cursor = segment['path_end']
                    points = r['path'][segment['path_start']:cursor + 1]
                    edges = [network.roads[a, b] for a, b in zip(points, points[1:])]
                    self.assertEqual({edge[0] for edge in edges}, {segment['name']})
                    self.assertAlmostEqual(sum(edge[1] for edge in edges), segment['meters'])
                self.assertEqual(cursor, len(r['path']) - 1)
                meters = sum(network.roads[u, v][1] for u, v in zip(r['path'], r['path'][1:]))
                self.assertAlmostEqual(meters, r['meters'], delta=.051)
                self.assertAlmostEqual(r['total'], meters/1000, delta=.00051)
                self.assertEqual(r['total'], r['replay'])
            self.assertEqual(plan('4', '4', region=region)['meters'], 0)
            # 用相同权重、不同搜索方法选路。
            flows = rows[0]['flows']

            results = [network.route('74', '0', flows, flows, .5, solve)
                       for solve in (dijkstra, bellman_ford)]
            self.assertEqual(results[0]['total'], results[1]['total'])

    def test_bad_region(self):
        for fn in [config, plan, compare]:
            with self.assertRaises(ValueError):
                fn(region='unknown')
