"""端到端：摆位点先按半径判定家族，再进入图夹换图调度。"""
from __future__ import annotations

from .coverage import FamilySample, assign_family
from .scheduler import Registration, plan_swaps


def schedule_placements(capacity, initial_images, samples, raw_events):
    """raw_events: (seq, room, point, duration) 序列，point 为摆位坐标。"""
    catalog = [
        s if isinstance(s, FamilySample) else FamilySample(s["family"], tuple(s["center"]), s["radius"])
        for s in samples
    ]
    registrations = [
        Registration(
            seq=seq,
            room=room,
            family=assign_family(catalog, tuple(point)),
            duration=duration,
        )
        for seq, room, point, duration in raw_events
    ]
    return plan_swaps(capacity, initial_images, registrations)
