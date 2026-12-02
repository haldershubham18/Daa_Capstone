"""Slow-but-obviously-correct reference algorithms used ONLY for verification
(tests + Phase 4 correctness evidence).  They are not part of the planner."""
from __future__ import annotations

import itertools
import math


def brute_force_knapsack(parcels, capacity: int) -> int:
    """Try every subset - O(2^n).  Returns the optimal total value."""
    best = 0
    items = list(parcels)
    for r in range(len(items) + 1):
        for combo in itertools.combinations(items, r):
            if sum(p.weight for p in combo) <= capacity:
                best = max(best, sum(p.value for p in combo))
    return best


def greedy_knapsack(parcels, capacity: int) -> int:
    """Pick by value/weight ratio until full.  Fast but NOT always optimal."""
    total_w = total_v = 0
    for p in sorted(parcels, key=lambda p: p.value / p.weight, reverse=True):
        if total_w + p.weight <= capacity:
            total_w += p.weight
            total_v += p.value
    return total_v


def floyd_warshall(graph):
    """All-pairs shortest paths, O(V^3).  Reference for Dijkstra."""
    nodes = list(graph.adj)
    d = {u: {v: math.inf for v in nodes} for u in nodes}
    for u in nodes:
        d[u][u] = 0.0
        for v, w in graph.adj[u]:
            d[u][v] = min(d[u][v], w)
    for k in nodes:
        for i in nodes:
            for j in nodes:
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d


def brute_force_tsp(dist: dict, start: str) -> float:
    """Optimal tour length by trying every order - O(k!), only for k <= 9."""
    others = [n for n in dist if n != start]
    best = math.inf
    for perm in itertools.permutations(others):
        tour = (start,) + perm + (start,)
        length = sum(dist[a][b] for a, b in zip(tour, tour[1:]))
        best = min(best, length)
    return best
