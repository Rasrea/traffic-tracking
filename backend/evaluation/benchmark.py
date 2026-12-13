from math import sqrt
from ..prediction import MODELS, predict
from ..prediction.atfm import predict_day
from ..prediction.data import ROAD_WINDOW
from .windows import road_windows, taxi_windows, TAXI_WINDOW


def metrics(errors):
    count = len(errors)
    mse = sum(e * e for e in errors) / count
    return dict(mae=sum(abs(e) for e in errors) / count,
                mse=mse, rmse=sqrt(mse),
                bias=sum(errors) / count)


def evaluate(dataset='roads', day='2014-01-02'):
    if dataset == 'roads':
        frames, window = road_windows(), ROAD_WINDOW
    elif dataset in ('inflow', 'outflow'):
        frames, window = taxi_windows(day, dataset), TAXI_WINDOW
    else:
        raise ValueError('未知评估数据集')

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
    if dataset != 'roads':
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
