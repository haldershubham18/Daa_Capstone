"""Nearest-neighbour approximation for the delivery tour (TSP)."""
from __future__ import annotations


def nearest_neighbor_tour(dist: dict, start: str):
    """Greedy tour: from the current stop always drive to the closest unvisited one.

    dist[a][b] must hold the shortest road distance between every pair of stops
    (we build it with Dijkstra), so the instance is metric.
    Time : O(k^2) for k stops      Space: O(k)
    Quality: no constant-factor guarantee (on metric instances the worst case grows like
             log k times the optimal tour).  In our Phase 4 tests with 4-8 stops it was on
             average ~4% longer than the optimal tour and at worst ~24% longer.
    Returns (tour, total_km); the tour starts AND ends at `start`.
    """
    unvisited = set(dist) - {start}
    tour = [start]
    total = 0.0
    cur = start
    while unvisited:
        nxt = min(unvisited, key=lambda n: (dist[cur][n], n))   # name breaks ties -> deterministic
        total += dist[cur][nxt]
        tour.append(nxt)
        unvisited.remove(nxt)
        cur = nxt
    total += dist[cur][start]
    tour.append(start)
    return tour, total


def tour_length(tour, dist) -> float:
    return sum(dist[a][b] for a, b in zip(tour, tour[1:]))
