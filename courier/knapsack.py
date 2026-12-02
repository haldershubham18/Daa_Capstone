"""0/1 knapsack by dynamic programming - chooses the best parcels for ONE trip."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class KnapsackResult:
    capacity: int
    best_value: int
    selected: list = field(default_factory=list)      # list[Parcel]
    rejected: list = field(default_factory=list)      # list[Parcel]
    table: list = field(default_factory=list)         # dp[i][c], (n+1) x (capacity+1)
    items: list = field(default_factory=list)         # the parcels in table order

    @property
    def total_weight(self) -> int:
        return sum(p.weight for p in self.selected)


def knapsack_dp(parcels, capacity: int) -> KnapsackResult:
    """Classic bottom-up 0/1 knapsack.

    dp[i][c] = best total value using only the first i parcels with c kg of room.
        dp[i][c] = dp[i-1][c]                                   (skip parcel i)
        dp[i][c] = max(dp[i-1][c], dp[i-1][c-w_i] + v_i)        (take it, if w_i <= c)

    Time : O(n * W)      Space: O(n * W) (full table kept for back-tracking)

    The parcels arrive already sorted most-urgent-first.  Back-tracking only
    takes parcel i when leaving it out gives a STRICTLY smaller value, so on
    equal-value ties the earlier (more urgent) parcel wins.
    """
    items = list(parcels)
    n = len(items)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w, v = items[i - 1].weight, items[i - 1].value
        prev_row, row = dp[i - 1], dp[i]
        for c in range(capacity + 1):
            best = prev_row[c]
            if w <= c:
                take = prev_row[c - w] + v
                if take > best:
                    best = take
            row[c] = best

    # back-track to recover WHICH parcels were chosen
    chosen_idx = []
    c = capacity
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:
            chosen_idx.append(i - 1)
            c -= items[i - 1].weight
    chosen_idx.reverse()
    chosen_set = set(chosen_idx)
    selected = [items[i] for i in chosen_idx]
    rejected = [items[i] for i in range(n) if i not in chosen_set]
    return KnapsackResult(capacity, dp[n][capacity], selected, rejected, dp, items)
