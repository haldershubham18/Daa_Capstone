"""Dataset loading / saving and random dataset generation (for the larger test sets)."""
from __future__ import annotations

import heapq
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path

from .graph import Graph
from .models import Parcel


@dataclass
class Dataset:
    name: str
    depot: str
    capacity: int            # vehicle capacity in kg
    speed_kmph: float
    service_minutes: float   # time spent at each stop
    graph: Graph
    parcels: list


def dataset_from_dict(raw: dict) -> Dataset:
    """Build + validate a Dataset from the JSON structure documented in docs/01_phase1_design.md."""
    capacity = int(raw["vehicle_capacity_kg"])
    speed_kmph = float(raw.get("speed_kmph", 30))
    service_minutes = float(raw.get("service_minutes", 5))
    if capacity < 1:
        raise ValueError("vehicle_capacity_kg must be >= 1 kg")
    if not math.isfinite(speed_kmph) or speed_kmph <= 0:
        raise ValueError("speed_kmph must be a finite number > 0")
    if not math.isfinite(service_minutes) or service_minutes < 0:
        raise ValueError("service_minutes must be a finite number >= 0")

    g = Graph()
    for node, xy in raw.get("coords", {}).items():
        g.add_node(node, xy)
    for u, v, w in raw["edges"]:
        g.add_edge(u, v, float(w))
    depot = raw["depot"]
    if depot not in g.adj:
        raise ValueError(f"depot '{depot}' is not a node of the graph")

    parcels, seen = [], set()
    for p in raw["parcels"]:
        parcel = Parcel(p["id"], p["destination"], int(p["weight"]),
                        int(p["priority"]), int(p["deadline_hrs"]))
        if parcel.parcel_id in seen:
            raise ValueError(f"duplicate parcel id {parcel.parcel_id}")
        if parcel.destination not in g.adj:
            raise ValueError(f"{parcel.parcel_id}: destination '{parcel.destination}' not in graph")
        if parcel.weight < 1:
            raise ValueError(f"{parcel.parcel_id}: weight must be >= 1 kg")
        if not 1 <= parcel.priority <= 5:
            raise ValueError(f"{parcel.parcel_id}: priority must be 1..5")
        if parcel.deadline_hrs < 1:
            raise ValueError(f"{parcel.parcel_id}: deadline must be >= 1 hour")
        seen.add(parcel.parcel_id)
        parcels.append(parcel)

    return Dataset(
        name=raw.get("name", "dataset"),
        depot=depot,
        capacity=capacity,
        speed_kmph=speed_kmph,
        service_minutes=service_minutes,
        graph=g,
        parcels=parcels,
    )


def load_dataset(path) -> Dataset:
    with open(path, encoding="utf-8") as f:
        return dataset_from_dict(json.load(f))


def save_raw(raw: dict, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(raw, f, indent=1)


def random_parcels(n: int, seed: int = 1, n_destinations: int = 20) -> list:
    """Random parcels (no graph needed) - used by the sorting / knapsack benchmarks."""
    rng = random.Random(seed)
    return [Parcel(f"P{i:05d}", f"C{rng.randint(1, n_destinations):03d}",
                   rng.randint(1, 12), rng.randint(1, 5), rng.randint(2, 24))
            for i in range(1, n + 1)]


def generate_raw(name: str, n_nodes: int, n_parcels: int, seed: int = 42,
                 capacity: int = 100, speed_kmph: float = 30,
                 service_minutes: float = 5, area: float = 100.0) -> dict:
    """Random connected road network + random parcels (deterministic for a given seed).

    Node 0 is the depot in the middle of the map.  Every new node is linked to its two
    nearest already-placed nodes, which guarantees the graph is connected and sparse.
    """
    if n_nodes < 2:
        raise ValueError("need at least a depot and one customer node")
    rng = random.Random(seed)
    depot = "Depot"
    names = [depot] + [f"C{i:03d}" for i in range(1, n_nodes)]
    coords = {depot: (area / 2, area / 2)}
    for n in names[1:]:
        coords[n] = (round(rng.uniform(0, area), 1), round(rng.uniform(0, area), 1))

    edges, placed = {}, [depot]
    for n in names[1:]:
        for p in heapq.nsmallest(2, placed, key=lambda q: math.dist(coords[n], coords[q])):
            edges[tuple(sorted((n, p)))] = max(0.1, round(math.dist(coords[n], coords[p]), 1))
        placed.append(n)

    parcels = [{"id": f"P{i:04d}", "destination": rng.choice(names[1:]),
                "weight": rng.randint(1, 12), "priority": rng.randint(1, 5),
                "deadline_hrs": rng.randint(2, 24)} for i in range(1, n_parcels + 1)]
    return {
        "name": name, "depot": depot, "vehicle_capacity_kg": capacity,
        "speed_kmph": speed_kmph, "service_minutes": service_minutes,
        "coords": {k: list(v) for k, v in coords.items()},
        "edges": [[a, b, w] for (a, b), w in sorted(edges.items())],
        "parcels": parcels,
    }
