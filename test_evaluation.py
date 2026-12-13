import unittest
from unittest.mock import patch

from backend.evaluation.benchmark import evaluate, metrics
from backend.evaluation.windows import road_windows, taxi_windows
from backend.navigation.planner import compare, plan
from backend.prediction import MODELS, predict


class EvaluationTests(unittest.TestCase):
    def test_metrics(self):
        scores = metrics([-3, 4])
        self.assertEqual(scores['mae'], 3.5)
        self.assertEqual(scores['mse'], 12.5)
        self.assertAlmostEqual(scores['rmse'], (25 / 2) ** .5)
        self.assertEqual(scores['bias'], .5)

    def test_rolling_history(self):
        frames = list(road_windows())
        self.assertEqual(len(frames), 3)
        time, sites, truth = frames[1]
        self.assertEqual(time, '08:00')
        ad = next(s for s in sites if s['id'] == 'AD')
        self.assertEqual(ad['history'], (95, 135, 190))
        self.assertEqual(truth['AD'], 240)
        self.assertEqual(set(ad['neighbors']), {'AB', 'AE', 'DG', 'BD', 'DF'})

    def test_shared_predictions(self):
        data = evaluate()
        self.assertEqual(data['count'], 30)
        self.assertEqual({r['id'] for r in data['results']}, set(MODELS))
        for row in data['results']:
            self.assertAlmostEqual(row['mse'], row['rmse'] ** 2)
            for i, time in enumerate(data['times']):
                route = plan(target=time, forecast=row['id'])
                for key, flows in row['series'].items():
                    self.assertAlmostEqual(flows[i], route['details'][key]['flow'], delta=.051)

    def test_replay(self):
        rows = {r['id']: r for r in compare(target='08:00')}
        self.assertEqual(rows['weighted']['path'], list('ADG'))
        self.assertEqual(rows['weighted']['replay'], 6.706)
        self.assertEqual(rows['spatial_trend']['path'], list('ABCG'))
        self.assertEqual(rows['spatial_trend']['replay'], 5.665)
        self.assertIsNone(plan()['replay'])
        with self.assertRaises(ValueError):
            compare(target='08:30')

    def test_taxi(self):
        _, sites, truth = next(taxi_windows('2014-01-02', 'inflow'))
        zero = next(s for s in sites if s['id'] == '0')
        self.assertEqual(len(zero['history']), 6)
        self.assertEqual(set(zero['neighbors']), {'1', '5'})
        for field in ('inflow', 'outflow'):
            data = evaluate(field)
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
