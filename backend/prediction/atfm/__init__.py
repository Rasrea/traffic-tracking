"""TaxiNYC 专用预测，按天批量处理 48 次单步预测。"""
from datetime import datetime
from threading import Lock

from ...nyctaxi import START, STEP, topology

_lock = Lock()
OFFSETS = (1, 2, 3, 4, 48, 96)


def predict_day(day, field):
    first = (datetime.strptime(day, '%Y-%m-%d') - START) // STEP
    if first < max(OFFSETS):
        raise ValueError('ATFM 需要前两天的历史，请选择 2014-01-03 及之后的日期。')
    # 网络在 forward 中保存注意力权重，避免多个请求同时改写。
    with _lock:
        from .predictor import infer
        values = infer(first)
    channel = {'inflow': 0, 'outflow': 1}[field]
    positions, _ = topology()
    return {str(node): values[:, channel, row, col].tolist()
            for node, (row, col) in positions.items()}
