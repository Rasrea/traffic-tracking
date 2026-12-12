import unittest
from backend.network import nodes
from backend.service import plan
from backend.search import dijkstra, bellman_ford


class Navigation(unittest.TestCase):
    def test_weights(self):
        self.assertEqual(plan(alpha=1)['path'],list('ADG'))
        self.assertEqual(plan(alpha=.5)['path'],list('ABCG'))
        self.assertEqual(plan(forecast='mean')['details']['AD']['flow'],169.2)

    def test_algorithms(self):
        for a in nodes:
            for b in nodes:
                for f in ['mean','weighted']:
                    for w in [0,.5,1]:
                        r = plan(a,b,w,'dijkstra',f)
                        self.assertEqual(r['total'],plan(a,b,w,'bellman',f)['total'])
                        self.assertEqual((r['path'][0],r['path'][-1]), (a,b))

    def test_invalid(self):
        for params in [dict(alpha=-1),dict(alpha='nan'),dict(start='Z'),dict(search='x')]:
            with self.assertRaises(ValueError):
                plan(**params)

    def test_disconnected(self):
        for solve in [dijkstra,bellman_ford]:
            with self.assertRaises(ValueError):
                solve({'A':{},'B':{}},'A','B')
