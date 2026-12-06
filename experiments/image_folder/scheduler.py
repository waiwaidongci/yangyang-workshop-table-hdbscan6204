"""共享图夹换图调度。

业务规则（原题直译）
--------------------
- 几间教室共用一个图夹，夹内同时存放的样图受 ``capacity`` 限制；
- 从夹中现有样图起，每次只取出或放入一张，超出容量一律拒绝放入；
- 已开课的摆位全程得有图：开课登记时夹里没有同家族样图就拒绝登记，
  且已开课期间该家族样图被锁定，换图时不能取出；
- 开课与取图（换图）并发时按登记先后统一进入事件流，从实际留下的图接着排；
- 目标：回读能换到的最少张数（放入次数）和完整换图顺序。

算法
----
带锁定约束的 Belady（最远将来使用）贪心：缺图且夹满时，在未锁定的样图中
淘汰下一次使用时刻最晚者；已开课家族锁定时拒绝淘汰。经典 Belady 对分页
缓存最优；锁定项在其锁定区间内本就不可淘汰，把它们从候选中剔除不改变
交换论证（任何把更晚才用的未锁定图留下、提前淘汰更急用图的方案，都可在
不增加放入次数、不触碰锁定图的前提下交换两者而不更差），因此仍得最少放入数。
"""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Registration:
    """一次教室开课登记。

    family     该摆位所属获批家族（None 表示无任何家族样图在原半径内，必拒）；
    duration   开课时长（登记后的事件步数），期间该家族样图被锁定；
    room       来源教室，仅用于回读。
    """

    seq: int
    room: str
    family: str | None
    duration: int = 1

    def __post_init__(self):
        if self.seq < 0:
            raise ValueError("registration seq must be non-negative")
        if self.duration < 1:
            raise ValueError("registration duration must be at least 1")


@dataclass(frozen=True)
class Swap:
    """一次换图：取出 ``out``（空串表示夹未满，直接放入），放入 ``in_family``。"""

    seq: int
    out: str
    in_family: str
    reason: str


@dataclass(frozen=True)
class Rejected:
    seq: int
    room: str
    family: str | None
    reason: str


@dataclass
class Schedule:
    capacity: int
    initial: frozenset[str]
    final_images: frozenset[str]
    swaps: list[Swap] = field(default_factory=list)
    accepted: list[int] = field(default_factory=list)
    rejected: list[Rejected] = field(default_factory=list)

    @property
    def swap_count(self) -> int:
        """最少换图张数 = 放入次数（取出不单独计张）。"""
        return len(self.swaps)


def plan_swaps(capacity: int, initial_images, events):
    """按登记先后处理事件流，返回最少放入次数的换图顺序。

    events 中每个元素是 :class:`Registration`；``seq`` 必须从 0 起严格递增。
    家族为 None（无家族样图可照）、夹满且全锁定、容量非法均记为拒绝且不改动图夹。
    """
    if capacity < 0:
        raise ValueError("capacity must be non-negative")
    initial = frozenset(initial_images)
    if len(initial) > capacity:
        raise ValueError("initial images exceed folder capacity")
    events = sorted(events, key=lambda r: r.seq)
    if [r.seq for r in events] != list(range(len(events))):
        raise ValueError("registration seq must start at 0 and be contiguous")

    # 每个家族将来各次使用的事件下标，供二分查找“下一次使用”。
    future_uses: dict[str, list[int]] = {}
    for reg in events:
        if reg.family is not None:
            future_uses.setdefault(reg.family, []).append(reg.seq)

    cache: set[str] = set(initial)
    # 家族 -> 锁定到期事件下标（含）；同一家族多间教室开课时取最远的到期点。
    locked_until: dict[str, int] = {}
    swaps: list[Swap] = []
    accepted: list[int] = []
    rejected: list[Rejected] = []

    for pos, reg in enumerate(events):
        # 释放已结束开课的锁定。
        for fam in [f for f, until in locked_until.items() if until < pos]:
            del locked_until[fam]

        if reg.family is None:
            rejected.append(Rejected(reg.seq, reg.room, reg.family, "no_family_sample_in_radius"))
            continue

        if reg.family in cache:
            locked_until[reg.family] = max(locked_until.get(reg.family, -1), pos + reg.duration - 1)
            accepted.append(reg.seq)
            continue

        # 缺图：必须放入。夹满则先取一张未锁定的样图。
        if len(cache) >= capacity:
            candidates = [f for f in cache if f not in locked_until]
            if not candidates:
                rejected.append(Rejected(reg.seq, reg.room, reg.family, "folder_full_all_pinned"))
                continue
            victim = _pick_victim(candidates, pos, future_uses)
            cache.remove(victim)
            reason = "evict_furthest_next_use"
        else:
            victim = ""
            reason = "free_slot"

        cache.add(reg.family)
        locked_until[reg.family] = pos + reg.duration - 1
        swaps.append(Swap(reg.seq, victim, reg.family, reason))
        accepted.append(reg.seq)

    return Schedule(
        capacity=capacity,
        initial=initial,
        final_images=frozenset(cache),
        swaps=swaps,
        accepted=accepted,
        rejected=rejected,
    )


def _next_use(family: str, pos: int, future_uses) -> int:
    uses = future_uses.get(family, ())
    idx = bisect_right(uses, pos)
    return uses[idx] if idx < len(uses) else float("inf")


def _pick_victim(candidates, pos, future_uses):
    # 主序：下一次使用最晚（永不复用视为无穷远）；次序：家族名确定化，保证可回读。
    return max(candidates, key=lambda f: (_next_use(f, pos, future_uses), f))
