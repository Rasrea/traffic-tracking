"""从原版 ATFM 项目一次性导出 2014 年的外部特征。"""
from pathlib import Path
import sys

import numpy as np


def export(root):
    sys.path.insert(0, str(root))
    from dataset.external import ExtDat

    data = ExtDat(str(root / 'data'), dataset='TaxiNYC')
    times = np.arange(np.datetime64('2014-01-01'), np.datetime64('2015-01-01'), np.timedelta64(30, 'm'))
    history = data.get_bjextarray(times, True, fourty_eight=True)
    # 目标时刻只用上一时段的天气。年初第一个时段无法作为预测目标。
    target = np.zeros_like(history)
    target[1:] = data.get_bjextarray(times[1:], True, fourty_eight=True,
                                    previous_meteorol=True)
    np.savez_compressed(Path(__file__).with_name('features.npz'),
                        history=history.astype('float32'), target=target.astype('float32'))


if __name__ == '__main__':
    export(Path(sys.argv[1]).resolve())
