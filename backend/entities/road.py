from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Road:
    """一条双向道路。道路编号和两端地点编号可以独立命名。"""
    id: str
    u: str
    v: str
    km: float
    capacity: float
    history: tuple[float, ...]

    def __post_init__(self):
        if not isfinite(self.km) or self.km <= 0:
            raise ValueError('道路长度必须为有限正数')
        if not isfinite(self.capacity) or self.capacity <= 0:
            raise ValueError('道路容量必须为有限正数')
        # 传入列表时也保存一份不可修改的历史，避免外部改动影响预测。
        object.__setattr__(self, 'history', tuple(self.history))
        if any(not isfinite(n) or n < 0 for n in self.history):
            raise ValueError('历史车流必须为有限非负数')

    def load(self, flow):
        """负荷率为 1 时，车流刚好达到道路容量。"""
        return flow / self.capacity

    def as_dict(self):
        """沿用网页和代价函数约定的字典格式。"""
        return dict(id=self.id, u=self.u, v=self.v, km=self.km,
                    capacity=self.capacity, history=list(self.history))
