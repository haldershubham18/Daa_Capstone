"""Integration layer: sort -> knapsack -> Dijkstra matrix -> nearest-neighbour tour -> ETAs."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .knapsack import knapsack_dp
from .router import plan_route
from .sorting import prioritize_parcels


@dataclass
class Delivery:
    parcel: object
    arrival_hrs: float
    on_time: bool


@dataclass
class TripPlan:
    trip_no: int
    start_hrs: float
    sorted_parcels: list
    knapsack: object
    route: object                    # RouteResult (None if nothing was loaded)
    deliveries: list = field(default_factory=list)
    finish_hrs: float = 0.0
    timings: dict = field(default_factory=dict)   # step -> milliseconds


def compute_deliveries(route, selected, speed_kmph, service_minutes, start_hrs):
    """Drive the tour at a constant speed, spending `service_minutes` at every stop.
    Returns (deliveries, finish_hrs).  A parcel is on time if arrival <= its deadline."""
    arrival, clock = {route.depot: start_hrs}, start_hrs
    for leg in route.legs:
        clock += leg.distance / speed_kmph
        if leg.to != route.depot:
            arrival[leg.to] = clock
            clock += service_minutes / 60.0
    deliveries = [Delivery(p, arrival[p.destination], arrival[p.destination] <= p.deadline_hrs)
                  for p in selected]
    deliveries.sort(key=lambda d: (d.arrival_hrs, d.parcel.parcel_id))
    return deliveries, clock


def plan_trip(parcels, graph, depot, capacity, speed_kmph=30.0, service_minutes=5.0,
              trip_no=1, start_hrs=0.0) -> TripPlan:
    timings = {}

    t = time.perf_counter()
    ordered = prioritize_parcels(parcels)                       # Phase 2a: merge sort
    timings["sort_ms"] = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    ks = knapsack_dp(ordered, capacity)                         # Phase 2b: DP knapsack
    timings["knapsack_ms"] = (time.perf_counter() - t) * 1000

    if not ks.selected:
        timings.update(matrix_ms=0.0, tsp_ms=0.0)
        timings["total_ms"] = sum(timings.values())
        return TripPlan(trip_no, start_hrs, ordered, ks, None, [], start_hrs, timings)

    route = plan_route(graph, depot, {p.destination for p in ks.selected})   # Phase 3
    timings["matrix_ms"] = route.matrix_ms
    timings["tsp_ms"] = route.tsp_ms
    timings["total_ms"] = sum(timings.values())

    deliveries, finish = compute_deliveries(route, ks.selected, speed_kmph, service_minutes, start_hrs)
    return TripPlan(trip_no, start_hrs, ordered, ks, route, deliveries, finish, timings)


def plan_all_trips(ds, max_trips: int = 50):
    """Repeat 'sort -> knapsack -> route' until every parcel is delivered.

    Each trip starts when the previous one returns to the depot.  Parcels heavier than
    the vehicle can never be loaded and are returned in `leftover`.
    """
    remaining, plans, start = list(ds.parcels), [], 0.0
    while remaining and len(plans) < max_trips:
        plan = plan_trip(remaining, ds.graph, ds.depot, ds.capacity, ds.speed_kmph,
                         ds.service_minutes, trip_no=len(plans) + 1, start_hrs=start)
        if not plan.knapsack.selected:
            break
        plans.append(plan)
        loaded = {p.parcel_id for p in plan.knapsack.selected}
        remaining = [p for p in remaining if p.parcel_id not in loaded]
        start = plan.finish_hrs
    return plans, remaining
