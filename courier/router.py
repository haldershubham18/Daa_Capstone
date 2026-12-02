"""Phase 3 - route maker: Dijkstra for pairwise shortest paths + nearest-neighbour tour."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

from .graph import dijkstra, reconstruct_path
from .tsp import nearest_neighbor_tour


@dataclass
class Leg:
    frm: str
    to: str
    distance: float
    path: list          # full road path incl. junctions, e.g. ["Depot", "J1", "Market"]


@dataclass
class RouteResult:
    depot: str
    stops: list                      # [depot] + sorted unique destinations
    matrix: dict                     # matrix[a][b] = shortest km between stops
    tour: list                       # nearest-neighbour order, starts+ends at depot
    legs: list                       # list[Leg]
    total_distance: float
    full_path: list                  # tour expanded to every road node visited
    matrix_ms: float = 0.0           # time spent in the k Dijkstra runs
    tsp_ms: float = 0.0              # time spent in nearest neighbour


def build_distance_matrix(graph, stops):
    """Run Dijkstra from every stop -> k x k matrix of shortest road distances.
    Time O(k (V+E) log V)."""
    matrix, prevs = {}, {}
    for s in stops:
        dist, prev = dijkstra(graph, s)
        matrix[s] = {t: dist[t] for t in stops}
        prevs[s] = prev
    return matrix, prevs


def plan_route(graph, depot: str, destinations) -> RouteResult:
    stops = [depot] + sorted(set(destinations) - {depot})

    t0 = time.perf_counter()
    matrix, prevs = build_distance_matrix(graph, stops)
    matrix_ms = (time.perf_counter() - t0) * 1000

    for a in stops:
        for b in stops:
            if math.isinf(matrix[a][b]):
                raise ValueError(f"no road connection between {a} and {b}")

    t1 = time.perf_counter()
    tour, total = nearest_neighbor_tour(matrix, depot)
    tsp_ms = (time.perf_counter() - t1) * 1000

    legs, full_path = [], [depot]
    for a, b in zip(tour, tour[1:]):
        path = reconstruct_path(prevs[a], a, b)
        legs.append(Leg(a, b, matrix[a][b], path))
        full_path.extend(path[1:])
    return RouteResult(depot, stops, matrix, tour, legs, total, full_path, matrix_ms, tsp_ms)
