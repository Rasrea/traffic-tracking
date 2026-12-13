import unittest
from importlib.util import find_spec
from unittest.mock import patch

from backend.evaluation.benchmark import evaluate
from backend.prediction.atfm import predict_day


class AtfmTests(unittest.TestCase):
    def test_insufficient_history(self):
        with self.assertRaisesRegex(ValueError, '前两天'):
            predict_day('2014-01-02', 'inflow')

    @patch('backend.evaluation.benchmark.predict_day', side_effect=ImportError(name='torch'))
    def test_optional_model(self, _):
        report = evaluate('outflow', '2014-12-04')
        self.assertIn('torch', report['notice'])
        self.assertNotIn('atfm', [row['id'] for row in report['results']])

    @unittest.skipUnless(find_spec('torch') and find_spec('numpy'), '需要 PyTorch 和 NumPy')
    def test_testset_day(self):
        for field in ('inflow', 'outflow'):
            report = evaluate(field, '2014-12-04')
            self.assertFalse(report['notice'])
            row = next(r for r in report['results'] if r['id'] == 'atfm')
            self.assertEqual(set(row['series']), set(report['observations']))
            self.assertEqual(report['count'], 3600)
            self.assertTrue(all(len(v) == 48 and min(v) >= 0 for v in row['series'].values()))
            self.assertAlmostEqual(row['rmse'] ** 2, row['mse'])
            if field == 'inflow':
                self.assertAlmostEqual(row['series']['0'][0], 13.586, delta=.01)
