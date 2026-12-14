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

    def test_combined_evaluation(self):
        incoming, outgoing = evaluate('inflow'), evaluate('outflow')
        for weight, single in [(1, incoming), (0, outgoing)]:
            report = evaluate('combined', inflow_weight=weight)
            self.assertEqual(report['observations'], single['observations'])
            self.assertEqual(report['results'], single['results'])
        for invalid in ['nan', -1, 1.01]:
            with self.assertRaises(ValueError):
                evaluate('combined', inflow_weight=invalid)

        report = evaluate('combined', inflow_weight='0.7')
        self.assertEqual(report['count'], 3600)
        self.assertEqual(report['inflow_weight'], .7)
        left = {r['id']: r for r in incoming['results']}
        right = {r['id']: r for r in outgoing['results']}
        self.assertEqual({r['id'] for r in report['results']}, left.keys() & right.keys())
        for row in report['results']:
            model = row['id']
            errors = []
            for key, values in report['observations'].items():
                for i, actual in enumerate(values):
                    expected = (.7 * incoming['observations'][key][i]
                                + .3 * outgoing['observations'][key][i])
                    pred = .7 * left[model]['series'][key][i] + .3 * right[model]['series'][key][i]
                    self.assertAlmostEqual(actual, expected)
                    self.assertAlmostEqual(row['series'][key][i], pred)
                    errors.append(pred - expected)
            for metric, score in metrics(errors).items():
                self.assertAlmostEqual(row[metric], score)
            route = plan(forecast=model, inflow_weight=.7)
            self.assertEqual(route['flows'], {k: round(v[17], 5) for k, v in row['series'].items()})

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
