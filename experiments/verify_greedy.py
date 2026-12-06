"""Brute-force DP vs pinned Belady greedy for the shared image-folder problem.

Model (one sample image per family):
  - folder capacity K, initial image set C0
  - request stream: class registrations (family f, active interval [t, end_t))
  - an image of an in-progress class is pinned: it cannot be taken out
  - miss => must bring the family image in (cost 1); if full, evict one unpinned
  - infeasible when a miss happens with every slot pinned
"""
import random
from itertools import combinations


def brute_force(K, C0, requests):
    """requests: list of (family, end_time). Returns min swaps or None."""
    T = len(requests)
    families = sorted({f for f, _ in requests} | set(C0))
    # pinned set at time t (after accepting request t-1): classes with start < t <= end...
    def pinned_at(t):
        # t is 1-based count of served requests; class i (0-based) active for i+1 <= t <= end
        return {requests[i][0] for i in range(t) if t <= requests[i][1]}

    INF = 10**9
    # state: frozenset cache after serving t requests
    dp = {frozenset(C0): 0}
    for t in range(1, T + 1):
        f, _ = requests[t - 1]
        pin = pinned_at(t)
        nxt = {}
        for C, cost in dp.items():
            # cache must already contain previously pinned families; reachable C'
            # must contain current pin set and f, size <= K
            must = pin | {f}
            if len(must) > K:
                continue
            optional = [x for x in families if x not in must]
            have_optional = [x for x in C if x not in must]
            free_slots = K - len(must)
            for r in range(min(free_slots, len(optional)) + 1):
                for opt in combinations(optional, r):
                    Cp = frozenset(must) | set(opt)
                    add = len(Cp - C)
                    nxt[Cp] = min(nxt.get(Cp, INF), cost + add)
        dp = nxt
        if not dp:
            return None
    return min(dp.values())


def greedy(K, C0, requests):
    cache = set(C0)
    cost = 0
    # next-use lookup built lazily per position
    for t, (f, end) in enumerate(requests):
        pin = {requests[i][0] for i in range(t + 1) if t + 1 <= requests[i][1]}
        if f in cache:
            continue
        if len(cache) < K:
            cache.add(f)
            cost += 1
            continue
        candidates = [x for x in cache if x not in pin]
        if not candidates:
            return None  # full and every image is pinned: cannot serve

        def next_use(x):
            for j in range(t + 1, len(requests)):
                if requests[j][0] == x:
                    return j
            return len(requests)  # never used again -> furthest

        victim = max(candidates, key=lambda x: (next_use(x), x))
        cache.discard(victim)
        cache.add(f)
        cost += 1
    return cost


def main():
    rng = random.Random(20261206)
    bad = 0
    for trial in range(4000):
        nfam = rng.randint(1, 5)
        K = rng.randint(1, nfam + 1)
        T = rng.randint(1, 9)
        req = []
        for t in range(T):
            f = rng.randrange(nfam)
            end = rng.randint(t + 1, T)  # active through request index `end` (1-based)
            req.append((f, end))
        C0 = set(rng.sample(range(nfam), rng.randint(0, min(K, nfam))))
        opt = brute_force(K, C0, req)
        got = greedy(K, C0, req)
        if opt != got:
            bad += 1
            print("MISMATCH", K, C0, req, "opt=", opt, "greedy=", got)
            if bad > 5:
                break
    print("done, mismatches:", bad)


if __name__ == "__main__":
    main()
