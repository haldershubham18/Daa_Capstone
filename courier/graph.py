"""Weighted undirected road graph (adjacency list) + Dijkstra's algorithm."""
from __future__ import annotations

import heapq
import math


class Graph:
    """Adjacency-list graph.  adj[u] = list of (v, km)."""

    def __init__(self):
        self.adj: dict[str, list[tuple[str, float]]] = {}
        self.coords: dict[str, tuple[float, float]] = {}   # optional, only for plotting

    def add_node(self, node: str, xy=None) -> None:
        self.adj.setdefault(node, [])
        if xy is not None:
            self.coords[node] = (float(xy[0]), float(xy[1]))

    def add_edge(self, u: str, v: str, weight: float) -> None:
        if weight < 0:
            raise ValueError("Dijkstra needs non-negative edge weights")
        self.add_node(u)
        self.add_node(v)
        self.adj[u].append((v, float(weight)))
        self.adj[v].append((u, float(weight)))

    @property
    def num_nodes(self) -> int:
        return len(self.adj)

    @property
    def num_edges(self) -> int:
        return sum(len(nb) for nb in self.adj.values()) // 2


def dijkstra(graph: Graph, source: str):
    """Single-source shortest paths with a binary heap (heapq).

    Uses "lazy deletion": instead of decrease-key we push a new (dist, node)
    entry and skip stale ones when popped.
    Time  : O((V + E) log V)
    Space : O(V)
    Returns (dist, prev): dist[v] = shortest km from source, prev[v] = predecessor.
    """
    dist = {n: math.inf for n in graph.adj}
    prev = {n: None for n in graph.adj}
    dist[source] = 0.0
    heap = [(0.0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:          # stale entry -> a shorter path was already found
            continue
        for v, w in graph.adj[u]:
            nd = d + w
            if nd < dist[v]:     # relax edge (u, v)
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, prev


def reconstruct_path(prev: dict, source: str, target: str) -> list[str]:
    """Walk predecessor links back from target to source.  [] if unreachable."""
    path = []
    cur = target
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    path.reverse()
    return path if path and path[0] == source else []
