from functools import lru_cache
from pathlib import Path

import numpy as np
import torch

from . import OFFSETS
from .config import DataConfiguration, FLOW_MAX
from .spn import ModelAttentionWithTimeaware
from ...nyctaxi import START, STEP, snapshot


@lru_cache(maxsize=1)
def load_model():
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    if device.type == 'cpu':
        # 15 × 5 的小卷积使用太多线程会显著拖慢推理。
        torch.set_num_threads(min(4, torch.get_num_threads()))
    model = ModelAttentionWithTimeaware(DataConfiguration())
    path = Path(__file__).resolve().parents[2] / 'model' / 'ATFM'
    model.load_state_dict(torch.load(path, map_location='cpu', weights_only=True))
    return model.to(device).eval(), device


def inputs(first):
    targets = np.arange(first, first + 48)
    indices = targets[:, None] - OFFSETS
    # 只读取各行所需的历史，按最近到最远排列，每帧先流入再流出。
    frames = {}
    for slot in np.unique(indices):
        stamp = START + int(slot) * STEP
        frame = np.empty((2, 15, 5), dtype=np.float64)
        for node in snapshot(stamp.isoformat() + 'Z')['nodes']:
            frame[:, node['row_id'], node['column_id']] = node['inflow'], node['outflow']
        frames[slot] = frame
    x = np.stack([frames[i] for i in indices.flat]).reshape(48, 12, 15, 5)
    with np.load(Path(__file__).with_name('features.npz')) as ext:
        return (x / FLOW_MAX * 2 - 1).astype('float32'), ext['history'][indices], ext['target'][targets]


@lru_cache(maxsize=4)
@torch.inference_mode()
def infer(first):
    model, device = load_model()
    tensors = [torch.from_numpy(a).to(device) for a in inputs(first)]
    result = model(*tensors).cpu().numpy()
    if result.shape != (48, 2, 15, 5) or not np.isfinite(result).all():
        raise ValueError('ATFM 输出的形状或数值无效')
    return (result + 1) * (FLOW_MAX / 2)
