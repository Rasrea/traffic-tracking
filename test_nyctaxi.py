import unittest

from backend.nyctaxi import snapshot, topology


class TaxiTests(unittest.TestCase):
    def test_neighbors(self):
        positions, edges = topology()
        self.assertEqual(len(positions), 75)
        self.assertEqual(len(edges), 130)
        self.assertEqual(len(set(map(frozenset, edges))), 130)
        for node, (r, c) in positions.items():
            neighbors = {v for edge in edges if node in edge for v in edge if v != node}
            expected = {i for i, (y, x) in positions.items() if abs(r-y) + abs(c-x) == 1}
            self.assertEqual(neighbors, expected)

    def test_observations(self):
        for time, node, expected in [
            ('2014-01-01T00:00:00Z', 0, (42, 32)),
            ('2014-01-01T00:00:00Z', 5, (74, 111)),
            ('2014-01-01T00:30:00Z', 0, (65, 49)),
            ('2014-12-31T23:30:00Z', 74, (11, 22)),
        ]:
            graph = snapshot(time)
            n = next(n for n in graph['nodes'] if n['id'] == node)
            self.assertEqual((n['inflow'], n['outflow']), expected)

    def test_invalid_time(self):
        for time in ('2014-01-01T00:15:00Z', '2015-01-01T00:00:00Z'):
            with self.assertRaises(ValueError):
                snapshot(time)
