import unittest
from backend.navigation.planner import compare
from backend.nyctaxi import snapshot, topology
from backend.service import plan
from backend.search import dijkstra, bellman_ford


class Navigation(unittest.TestCase):
    def test_weights(self):
        shortest = plan(alpha=1)
        self.assertEqual(shortest['total'], 18)
        self.assertEqual(shortest['replay'], 18)
        self.assertEqual(plan('3', '3')['segments'], [])
        actual = {str(n['id']): n['outflow'] for n in snapshot('2014-12-05T13:30:00Z')['nodes']}
        edges = {frozenset(map(str, pair)) for pair in topology()[1]}
        rows = compare(day='2014-12-05', target='13:30', dataset='outflow')
        self.assertEqual(rows, sorted(rows, key=lambda row: row['replay']))
        for row in rows:
            replay = 0
            for u, v in zip(row['path'], row['path'][1:]):
                self.assertIn(frozenset((u, v)), edges)
                replay += .5 + (actual[u] + actual[v]) / 400
            self.assertAlmostEqual(row['replay'], replay, delta=.00051)

    def test_algorithms(self):
        for a, b in [('0', '74'), ('33', '6'), ('56', '56')]:
            for w in [0, .5, 1]:
                r = plan(a, b, w, 'dijkstra', 'mean')
                self.assertEqual(r['total'], plan(a, b, w, 'bellman', 'mean')['total'])
                self.assertEqual((r['path'][0], r['path'][-1]), (a, b))

    def test_invalid(self):
        for params in [dict(alpha=-1),dict(alpha='nan'),dict(start='Z'),dict(search='x'),
                       dict(dataset='roads'), dict(target='08:15'), dict(day='2014-01-01'),
                       dict(day='2014-01-02', forecast='atfm')]:
            with self.assertRaises(ValueError):
                plan(**params)

    def test_disconnected(self):
        for solve in [dijkstra,bellman_ford]:
            with self.assertRaises(ValueError):
                solve({'A':{},'B':{}},'A','B')
