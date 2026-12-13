"""导航与回测共用的单步预测入口。"""
from math import isfinite
from . import models

MODELS = {
    'weighted': ('加权移动平均', models.weighted_mean),
    'mean': ('简单移动平均', models.moving_mean),
    'last': ('沿用上一时段', models.last_value),
    'spatial_mean': ('邻域加权平均', models.spatial_mean),
    'spatial_trend': ('邻域趋势外推', models.spatial_trend),
}


def predict(model, sites):
    if model not in MODELS:
        raise ValueError('未知预测算法')
    values = MODELS[model][1](sites)
    if not isinstance(values, dict) or set(values) != {s['id'] for s in sites}:
        raise ValueError('预测结果必须与输入位置一一对应')
    if any(not isinstance(x, (int, float)) or not isfinite(x) or x < 0
           for x in values.values()):
        raise ValueError('预测流量必须为有限非负数')
    return values
