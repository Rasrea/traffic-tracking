import unittest
from unittest.mock import patch

from backend.evaluation.benchmark import evaluate, metrics
from backend.evaluation.windows import taxi_windows
from backend.navigation.planner import plan
from backend.prediction import MODELS, predict


class EvaluationTests(unittest.TestCase):
    def test_metrics(self):
        scores = metrics([-3, 4])
        self.assertEqual(scores['mae'], 3.5)
        self.assertEqual(scores['mse'], 12.5)
        self.assertAlmostEqual(scores['rmse'], (25 / 2) ** .5)
        self.assertEqual(scores['bias'], .5)

    def test_shared_predictions(self):
        data = evaluate()
        self.assertEqual(data['dataset'], 'inflow')
        self.assertEqual(data['count'], 3600)
        self.assertTrue(set(MODELS) <= {r['id'] for r in data['results']})
        for row in data['results']:
            route = plan(target='08:30', forecast=row['id'], dataset=data['dataset'])
            self.assertEqual(route['flows'], {k: v[17] for k, v in row['series'].items()})
        with self.assertRaises(ValueError):
            evaluate('roads')

    def test_taxi(self):
        _, sites, truth = next(taxi_windows('2014-01-02', 'inflow'))
        zero = next(s for s in sites if s['id'] == '0')
        self.assertEqual(len(zero['history']), 6)
        self.assertEqual(set(zero['neighbors']), {'1', '5'})
        for field in ('inflow', 'outflow'):
            data = evaluate(field, '2014-01-02')
            self.assertEqual(data['count'], 3600)
            self.assertEqual(data['times'][-1], '23:30')
            for row in data['results']:
                self.assertAlmostEqual(row['mse'], row['rmse'] ** 2)
            if field == 'inflow':
                self.assertEqual(data['observations']['0'][0], truth['0'])
        for params in [('bad',), ('inflow', '2014-01-01'), ('outflow', '2015-01-01')]:
            with self.assertRaises(ValueError):
                evaluate(*params)

    def test_invalid_outputs(self):
        for output in [{}, {'x': float('nan')}, {'x': -1}]:
            with patch.dict(MODELS, {'bad': ('bad', lambda _: output)}):
                with self.assertRaises(ValueError):
                    predict('bad', [{'id': 'x'}])
