from math import sqrt
from ..prediction import MODELS, predict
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
    return dict(dataset=dataset, times=times, window=window, observations=observations,
                count=len(times) * len(observations), results=results)
