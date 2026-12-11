"""Exact 0/1 knapsack, cheapest exact method per case.

Every case meets at least one of four bounds (n = usable items, weight <= W):
  (1) n * W <= 2e6            (2) n * total value <= 2e6
  (3) n <= 30                 (4) total weight <= W (everything fits)

Method choice, from timing the shapes those bounds produce:
  - everything fits: answer is the total value;
  - many items: prune per distinct weight first (at most W // w items of
    weight w can ever be taken, keep the most valuable ones) -- this
    collapses 20,000 items at W = 60 to a few hundred;
  - small total value (the bound-(2) shape): DP over values, rows updated
    with list comprehensions;
  - otherwise a Pareto frontier of nondominated (weight, value) subset
    sums, merged item by item. On the bound-(1) and bound-(3) shapes the
    frontier stays in the hundreds, far below the DP's n * W cells. If it
    ever grows past FRONTIER_CAP pairs the case is restarted as a DP over
    capacities, so the worst case stays the textbook bound.
"""

import os

INF = 1 << 62
FRONTIER_CAP = 3000


def prune_by_weight(items, W):
    by_weight = {}
    for w, v in items:
        by_weight.setdefault(w, []).append(v)
    pruned = []
    for w, vs in by_weight.items():
        keep = W // w
        if len(vs) > keep:
            vs.sort(reverse=True)
            vs = vs[:keep]
        pruned.extend((w, v) for v in vs)
    return pruned


def dp_capacity(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        # new[c] = max(old[c], old[c-w] + v) for c >= w; below w unchanged.
        head = dp[:w]
        dp = head + [a if a >= b + v else b + v for a, b in zip(dp[w:], dp)]
    return dp[W]


def dp_value(items, W, total_value):
    """dp[x] = least weight achieving value x; answer is the largest x with dp[x] <= W."""
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        head = dp[:v]
        dp = head + [a if a <= b + w else b + w for a, b in zip(dp[v:], dp)]
    for x in range(total_value, -1, -1):
        if dp[x] <= W:
            return x
    return 0


def frontier(items, W):
    """Pareto frontier merge; returns None if it grows past FRONTIER_CAP."""
    fw = [0]
    fv = [0]
    cap = FRONTIER_CAP
    for w, v in items:
        cw = []
        cv = []
        cw_append = cw.append
        cv_append = cv.append
        for x, y in zip(fw, fv):
            nx = x + w
            if nx > W:
                break
            cw_append(nx)
            cv_append(y + v)
        mw = []
        mv = []
        mw_append = mw.append
        mv_append = mv.append
        i = j = 0
        best_v = -1
        nf, nc = len(fw), len(cw)
        while i < nf or j < nc:
            if j >= nc or (i < nf and fw[i] <= cw[j]):
                x, y = fw[i], fv[i]
                i += 1
            else:
                x, y = cw[j], cv[j]
                j += 1
            if y > best_v:
                if mw and mw[-1] == x:
                    mv[-1] = y
                else:
                    mw_append(x)
                    mv_append(y)
                best_v = y
        if len(mw) > cap:
            return None
        fw, fv = mw, mv
    return fv[-1]


def solve_case(items, W):
    usable = [(w, v) for w, v in items if w <= W and v > 0]
    if not usable:
        return 0
    total_w = 0
    total_v = 0
    for w, v in usable:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    if len(usable) > 1000:
        usable = prune_by_weight(usable, W)
    n = len(usable)
    # Bound-(2) shape: small values, huge weights. The value DP's rows are
    # short and list-comp fast; the frontier would grow to ~total_v pairs.
    if total_v <= 4000 and n > 34 and n * total_v <= 2_000_000:
        return dp_value(usable, W, total_v)
    answer = frontier(usable, W)
    if answer is not None:
        return answer
    return dp_capacity(usable, W)


def solve(data):
    nums = iter(map(int, data.split()))
    t = next(nums, 0)
    out = []
    for _ in range(t):
        n = next(nums)
        W = next(nums)
        items = [(next(nums), next(nums)) for _ in range(n)]
        out.append(str(solve_case(items, W)))
    return "\n".join(out) + ("\n" if out else "")


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
            f.write(solve(data))


if __name__ == "__main__":
    main()
