from functools import lru_cache
from math import sqrt
from ..prediction import MODELS, predict
from ..prediction.atfm import predict_day
from .windows import taxi_windows, TAXI_WINDOW


def metrics(errors):
    count = len(errors)
    mse = sum(e * e for e in errors) / count
    return dict(mae=sum(abs(e) for e in errors) / count,
                mse=mse, rmse=sqrt(mse),
                bias=sum(errors) / count)


def evaluate(dataset='inflow', day='2014-12-04', inflow_weight=.5):
    if dataset == 'combined':
        ratio = float(inflow_weight)
        if not 0 <= ratio <= 1:
            raise ValueError('流入权重必须在 0 到 1 之间')
        return _combined(day, ratio)
    return _direction(dataset, day)


# 拖动滑块时只重算加权序列和误差，复用当天两个方向的预测。
@lru_cache(maxsize=4)
def _cached_direction(dataset, day):
    return _direction(dataset, day)


def _combined(day, ratio):
    if ratio in (0, 1):
        report = _cached_direction('inflow' if ratio else 'outflow', day)
        return dict(report, dataset='combined', inflow_weight=ratio)

    incoming = _cached_direction('inflow', day)
    outgoing = _cached_direction('outflow', day)

    def blend(left, right):
        return {key: [ratio * a + (1 - ratio) * b
                      for a, b in zip(values, right[key], strict=True)]
                for key, values in left.items()}

    observations = blend(incoming['observations'], outgoing['observations'])
    by_id = {row['id']: row for row in outgoing['results']}
    results = []
    for row in incoming['results']:
        other = by_id.get(row['id'])
        if other is None:
            continue
        series = blend(row['series'], other['series'])
        errors = [pred - actual for key, values in observations.items()
                  for pred, actual in zip(series[key], values, strict=True)]
        results.append(dict(id=row['id'], name=row['name'], series=series, **metrics(errors)))
    notice = ' '.join(dict.fromkeys(r['notice'] for r in (incoming, outgoing) if r['notice']))
    return dict(incoming, dataset='combined', inflow_weight=ratio, observations=observations,
                results=results, notice=notice)


def _direction(dataset, day):
    if dataset not in ('inflow', 'outflow'):
        raise ValueError('请选择纽约区域流入或流出')
    frames, window = taxi_windows(day, dataset), TAXI_WINDOW

    times, observations = [], {}
    errors = {key: [] for key in MODELS}
    predictions = {key: {} for key in MODELS}
    for time, sites, truth in frames:
        times.append(time)
        for key, value in truth.items():
            observations.setdefault(key, []).append(value)
        for model in MODELS:
            flows = predict(model, [s.copy() for s in sites])
            for key, value in truth.items():
                errors[model].append(flows[key] - value)
                predictions[model].setdefault(key, []).append(round(flows[key], 3))

    results = [dict(id=m, name=MODELS[m][0], series=predictions[m], **metrics(errors[m]))
               for m in MODELS]
    notice = ''
    try:
        series = predict_day(day, dataset)
    except ImportError as exc:
        notice = f'ATFM 未运行，请检查 NumPy 和 PyTorch 环境（{exc.name}）。'
    except (OSError, RuntimeError, ValueError) as exc:
        notice = f'ATFM 未运行，{exc}'
    else:
        residuals = [pred - actual for key, values in observations.items()
                     for pred, actual in zip(series[key], values, strict=True)]
        rounded = {key: [round(x, 3) for x in values] for key, values in series.items()}
        results.append(dict(id='atfm', name='ATFM', series=rounded, **metrics(residuals)))
        if day < '2014-12-04':
            notice = '当天属于 ATFM 训练期，仅供演示。请选 12 月 4 日至 31 日进行测试集对比。'
    return dict(notice=notice, dataset=dataset, times=times, window=window, observations=observations,
                count=len(times) * len(observations), results=results)
