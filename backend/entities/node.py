from dataclasses import dataclass


@dataclass(frozen=True)
class Node:
    """一个地点。id 用于连接道路，name 用于显示。"""
    id: str
    name: str
    x: int
    y: int
