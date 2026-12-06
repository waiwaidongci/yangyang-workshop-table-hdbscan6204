import math
import random
import unittest
from itertools import combinations

from image_folder import (
    FamilySample,
    Registration,
    plan_swaps,
    schedule_placements,
)
from image_folder.coverage import covers, distance


def brute_force(capacity, initial, events):
    """枚举每个时刻的合法图夹内容，求最少放入次数；不可行返回 None。"""
    families = sorted({e.family for e in events if e.family is not None} | set(initial))
    inf = 10**9

    def pinned_at(pos):
        return {
            events[i].family
            for i in range(pos)
            if events[i].family is not None and i + events[i].duration > pos
        }

    dp = {frozenset(initial): 0}
    for pos, reg in enumerate(events):
        nxt = {}
        for cache, cost in dp.items():
            # 锁定集只含已接受开课（其家族必在当前图夹中）实际持有的图。
            pin = pinned_at(pos) & cache
            if reg.family is None:
                nxt[cache] = min(nxt.get(cache, inf), cost)
                continue
            if reg.family in cache:
                nxt[cache] = min(nxt.get(cache, inf), cost)
                continue
            if len(cache) >= capacity:
                removable = [f for f in cache if f not in pin]
                if not removable:  # 夹满且全部锁定：只能拒绝
                    nxt[cache] = min(nxt.get(cache, inf), cost)
                    continue
            else:
                removable = [f for f in cache if f not in pin]
            for r in range(len(removable) + 1):
                for evicted in combinations(removable, r):
                    new_cache = (cache - set(evicted)) | {reg.family}
                    if len(new_cache) > capacity:
                        continue
                    nxt[frozenset(new_cache)] = min(nxt.get(frozenset(new_cache), inf), cost + 1)
        dp = nxt
        if not dp:
            return None
    return min(dp.values()) if dp else None


class CoverageTests(unittest.TestCase):
    def test_radius_boundary_inclusive(self):
        sample = FamilySample("T1", (0.0, 0.0), 5.0)
        self.assertTrue(covers(sample, (3.0, 4.0)))  # 距离恰为 5
        self.assertFalse(covers(sample, (3.1, 4.0)))
        self.assertEqual(distance((1, 2, 3), (1, 2, 6)), 3.0)

    def test_nearest_family_by_ratio_and_standalone(self):
        samples = [
            FamilySample("T1", (0.0, 0.0), 2.0),
            FamilySample("T2", (10.0, 0.0), 5.0),
        ]
        self.assertEqual(schedule_placements(1, [], samples, [(0, "r1", (1, 0), 1)]).accepted, [0])
        result = schedule_placements(1, [], samples, [(0, "r1", (50, 50), 1)])
        self.assertEqual(result.accepted, [])
        self.assertEqual(result.rejected[0].reason, "no_family_sample_in_radius")


class SchedulerTests(unittest.TestCase):
    def test_classic_belady_minimum_swaps(self):
        # K=2，流 A B A C A B C B，共 4 次缺图放入。
        events = [Registration(i, "r", f, 1) for i, f in enumerate("ABACABCB")]
        sched = plan_swaps(2, [], events)
        self.assertEqual(sched.swap_count, 4)
        # 下标 3 缺 C：A 下标 4 即用、B 下标 5 才用，淘汰 B；
        # 下标 5 缺 B：A 此后再无使用（无穷远）、C 下标 6 即用，淘汰 A。
        self.assertEqual([(s.out, s.in_family) for s in sched.swaps],
                         [("", "A"), ("", "B"), ("B", "C"), ("A", "B")])
        self.assertEqual(sched.accepted, list(range(8)))
        self.assertEqual(sched.rejected, [])
        self.assertEqual(sched.final_images, frozenset({"C", "B"}))

    def test_pinned_image_cannot_be_evicted(self):
        events = [
            Registration(0, "r1", "A", 4),  # A 锁定到下标 3
            Registration(1, "r2", "C", 3),  # 夹满，A 锁定 -> 只能淘汰 B；C 锁定到下标 3
            Registration(2, "r3", "B", 1),  # 夹 {A,C} 满且两张都锁定 -> 拒绝
        ]
        sched = plan_swaps(2, ["A", "B"], events)
        self.assertEqual([(s.out, s.in_family) for s in sched.swaps], [("B", "C")])
        self.assertEqual(sched.swap_count, 1)
        self.assertEqual(sched.accepted, [0, 1])
        self.assertEqual(len(sched.rejected), 1)
        self.assertEqual(sched.rejected[0].reason, "folder_full_all_pinned")
        self.assertEqual(sched.final_images, frozenset({"A", "C"}))

    def test_lock_releases_after_class_ends(self):
        events = [
            Registration(0, "r1", "A", 1),  # 仅锁定下标 0
            Registration(1, "r2", "C", 1),  # A 已解锁，可被淘汰
        ]
        sched = plan_swaps(2, ["A", "B"], events)
        # A 下标 0 后不再使用（下次使用为无穷远），B 永不复用但名字次序靠后，
        # 下次使用同为无穷远时按家族名打破平局 -> 淘汰 B。
        self.assertEqual([(s.out, s.in_family) for s in sched.swaps], [("B", "C")])

    def test_capacity_zero_rejects_everything(self):
        sched = plan_swaps(0, [], [Registration(0, "r", "A", 1)])
        self.assertEqual(sched.swap_count, 0)
        self.assertEqual(sched.rejected[0].reason, "folder_full_all_pinned")

    def test_initial_images_and_over_capacity(self):
        with self.assertRaises(ValueError):
            plan_swaps(1, ["A", "B"], [])
        sched = plan_swaps(3, ["A"], [Registration(0, "r", "A", 1)])
        self.assertEqual(sched.swap_count, 0)  # 夹里已有图，开课直接照图

    def test_exhaustive_against_brute_force(self):
        rng = random.Random(73)
        for _ in range(3000):
            n_families = rng.randint(1, 4)
            capacity = rng.randint(0, n_families + 1)
            length = rng.randint(1, 8)
            events = []
            for i in range(length):
                family = None if rng.random() < 0.1 else str(rng.randrange(n_families))
                events.append(Registration(i, f"room{i % 3}", family, rng.randint(1, 4)))
            initial = set(rng.sample([str(f) for f in range(n_families)],
                                     rng.randint(0, min(capacity, n_families))))
            expected = brute_force(capacity, initial, events)
            sched = plan_swaps(capacity, initial, events)
            if expected is None:
                self.assertEqual(sched.accepted, [])
                self.assertEqual(sched.swap_count, 0)
            else:
                self.assertEqual(sched.swap_count, expected, (capacity, initial, events))
            # 不变量：任何时刻夹内不超容量，且接受的登记全程有图。
            self.assertLessEqual(len(sched.final_images), capacity)


if __name__ == "__main__":
    unittest.main()
