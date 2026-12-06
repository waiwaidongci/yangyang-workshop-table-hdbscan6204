"""样图覆盖判定：摆位只有落在同家族样图的原半径内才算有图可照。

家族归属与半径由上游拟合流程给出（见 backend/src/domain/algorithm.py），
本模块只负责按欧氏距离判定一个摆位能否照某张样图复摆。
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class FamilySample:
    """一张已获批家族的拟合样图。"""

    family: str
    center: tuple[float, ...]
    radius: float

    def __post_init__(self):
        if self.radius < 0:
            raise ValueError(f"family {self.family!r} radius must be non-negative")


def distance(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    if len(a) != len(b):
        raise ValueError("placement and sample center must have the same dimensions")
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def covers(sample: FamilySample, point: tuple[float, ...]) -> bool:
    """摆位点到样图中心的距离在原半径（含边界）内。"""
    return distance(sample.center, point) <= sample.radius


def assign_family(samples, point):
    """返回距离与半径之比最小且 <= 1 的家族；都不在半径内则返回 None（standalone）。"""
    best = None
    best_ratio = math.inf
    for sample in samples:
        ratio = distance(sample.center, point) / sample.radius if sample.radius else math.inf
        if ratio <= 1.0 and ratio < best_ratio:
            best = sample.family
            best_ratio = ratio
    return best
