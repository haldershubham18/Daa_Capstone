"""Unit tests.  Run from the project root:   python -m unittest discover -s tests -v"""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from courier.graph import Graph, dijkstra, reconstruct_path
from courier.io_utils import dataset_from_dict, generate_raw, load_dataset, random_parcels
from courier.knapsack import knapsack_dp
from courier.models import Parcel
from courier.planner import plan_all_trips, plan_trip
from courier.reference import brute_force_knapsack, brute_force_tsp, floyd_warshall
from courier.router import build_distance_matrix, plan_route
from courier.sorting import insertion_sort, merge_sort, parcel_sort_key, prioritize_parcels, quick_sort
from courier.tsp import nearest_neighbor_tour, tour_length

HERE = os.path.dirname(os.path.abspath(__file__))
SMALL = os.path.join(HERE, "..", "data", "small_dataset.json")


class TestSorting(unittest.TestCase):
    def test_empty_and_single(self):
        for f in (merge_sort, insertion_sort, quick_sort):
            self.assertEqual(f([]), [])
            self.assertEqual(f([5]), [5])

    def test_matches_builtin_on_random_lists(self):
        rng = random.Random(1)
        for _ in range(100):
            data = [rng.randint(-50, 50) for _ in range(rng.randint(0, 80))]
            for f in (merge_sort, insertion_sort, quick_sort):
                self.assertEqual(f(data), sorted(data))

    def test_merge_sort_is_stable(self):
        data = [("a", 2), ("b", 1), ("c", 2), ("d", 1), ("e", 2)]
        self.assertEqual(merge_sort(data, key=lambda t: t[1]),
                         [("b", 1), ("d", 1), ("a", 2), ("c", 2), ("e", 2)])

    def test_parcel_order_deadline_then_priority(self):
        a = Parcel("A", "x", 1, 1, 5)
        b = Parcel("B", "x", 1, 5, 5)     # same deadline, higher priority -> before A
        c = Parcel("C", "x", 1, 3, 2)     # earliest deadline -> first
        self.assertEqual([p.parcel_id for p in prioritize_parcels([a, b, c])], ["C", "B", "A"])


class TestKnapsack(unittest.TestCase):
    def test_textbook_example(self):
        # values are 50, 40, 30 (priority*10, deadline 24 gives no bonus)
        parcels = [Parcel("A", "x", 5, 5, 24), Parcel("B", "x", 4, 4, 24), Parcel("C", "x", 3, 3, 24)]
        res = knapsack_dp(parcels, 7)        # values 50, 40, 30 -> best is B+C (70, 7 kg)
        self.assertEqual(res.best_value, 70)
        self.assertEqual({p.parcel_id for p in res.selected}, {"B", "C"})

    def test_matches_brute_force(self):
        rng = random.Random(7)
        for _ in range(150):
            parcels = random_parcels(rng.randint(1, 12), seed=rng.randint(0, 10**6))
            cap = rng.randint(1, 40)
            res = knapsack_dp(parcels, cap)
            self.assertEqual(res.best_value, brute_force_knapsack(parcels, cap))
            self.assertLessEqual(res.total_weight, cap)
            self.assertEqual(sum(p.value for p in res.selected), res.best_value)

    def test_edge_cases(self):
        self.assertEqual(knapsack_dp([], 10).best_value, 0)
        heavy = [Parcel("H", "x", 50, 5, 1)]
        res = knapsack_dp(heavy, 10)
        self.assertEqual((res.best_value, res.selected), (0, []))
        self.assertEqual(knapsack_dp(heavy, 0).best_value, 0)

    def test_tie_prefers_earlier_parcel(self):
        a, b = Parcel("A", "x", 5, 3, 10), Parcel("B", "x", 5, 3, 10)   # identical value and weight
        self.assertEqual([p.parcel_id for p in knapsack_dp([a, b], 5).selected], ["A"])


class TestGraph(unittest.TestCase):
    def setUp(self):
        g = Graph()
        for u, v, w in [("S", "A", 7), ("S", "B", 2), ("B", "A", 3), ("A", "T", 1), ("B", "T", 8)]:
            g.add_edge(u, v, w)
        g.add_node("Island")
        self.g = g

    def test_known_distances_and_path(self):
        dist, prev = dijkstra(self.g, "S")
        self.assertEqual(dist["A"], 5)
        self.assertEqual(dist["T"], 6)
        self.assertEqual(reconstruct_path(prev, "S", "T"), ["S", "B", "A", "T"])

    def test_unreachable(self):
        dist, prev = dijkstra(self.g, "S")
        self.assertTrue(math.isinf(dist["Island"]))
        self.assertEqual(reconstruct_path(prev, "S", "Island"), [])

    def test_negative_weight_rejected(self):
        with self.assertRaises(ValueError):
            Graph().add_edge("a", "b", -1)

    def test_matches_floyd_warshall(self):
        rng = random.Random(3)
        for _ in range(25):
            ds = dataset_from_dict(generate_raw("t", rng.randint(5, 25), 0, seed=rng.randint(0, 10**6)))
            fw = floyd_warshall(ds.graph)
            for s in ds.graph.adj:
                dist, _ = dijkstra(ds.graph, s)
                for v in ds.graph.adj:
                    self.assertAlmostEqual(dist[v], fw[s][v], places=9)


class TestRouting(unittest.TestCase):
    def test_tour_is_valid_and_not_better_than_optimal(self):
        rng = random.Random(11)
        for _ in range(30):
            ds = dataset_from_dict(generate_raw("t", rng.randint(10, 30), 0, seed=rng.randint(0, 10**6)))
            customers = [n for n in ds.graph.adj if n != ds.depot]
            stops = [ds.depot] + rng.sample(customers, rng.randint(3, 7))
            matrix, _ = build_distance_matrix(ds.graph, stops)
            tour, total = nearest_neighbor_tour(matrix, ds.depot)
            self.assertEqual(tour[0], ds.depot)
            self.assertEqual(tour[-1], ds.depot)
            self.assertEqual(sorted(tour[:-1]), sorted(stops))             # each stop exactly once
            self.assertAlmostEqual(total, tour_length(tour, matrix))
            self.assertGreaterEqual(total, brute_force_tsp(matrix, ds.depot) - 1e-9)

    def test_route_legs_add_up(self):
        ds = load_dataset(SMALL)
        route = plan_route(ds.graph, ds.depot, {"Market", "Park", "Library"})
        self.assertAlmostEqual(route.total_distance, sum(l.distance for l in route.legs))
        for leg in route.legs:      # every leg's road path must follow real edges and add up to leg.distance
            length = 0.0
            for a, b in zip(leg.path, leg.path[1:]):
                length += min(w for v, w in ds.graph.adj[a] if v == b)
            self.assertAlmostEqual(length, leg.distance)

    def test_disconnected_graph_raises(self):
        g = Graph()
        g.add_edge("Depot", "A", 1)
        g.add_node("B")
        with self.assertRaises(ValueError):
            plan_route(g, "Depot", {"A", "B"})


class TestPlanner(unittest.TestCase):
    def test_small_dataset_trip_one(self):
        ds = load_dataset(SMALL)
        plan = plan_trip(ds.parcels, ds.graph, ds.depot, ds.capacity)
        self.assertEqual(plan.knapsack.best_value, 348)
        self.assertEqual([p.parcel_id for p in plan.knapsack.selected], ["P01", "P03", "P09", "P05", "P02", "P07"])
        self.assertLessEqual(plan.knapsack.total_weight, ds.capacity)
        self.assertAlmostEqual(plan.route.total_distance, 33.7, places=6)
        self.assertTrue(all(d.on_time for d in plan.deliveries))

    def test_all_trips_deliver_everything_once(self):
        ds = load_dataset(SMALL)
        plans, leftover = plan_all_trips(ds)
        ids = [p.parcel_id for pl in plans for p in pl.knapsack.selected]
        self.assertEqual(sorted(ids), sorted(p.parcel_id for p in ds.parcels))
        self.assertEqual(leftover, [])
        for pl in plans:
            self.assertLessEqual(pl.knapsack.total_weight, ds.capacity)

    def test_overweight_parcel_is_reported_not_looped_forever(self):
        raw = generate_raw("t", 6, 3, seed=1, capacity=5)
        raw["parcels"].append({"id": "HEAVY", "destination": "C001", "weight": 99, "priority": 5, "deadline_hrs": 2})
        ds = dataset_from_dict(raw)
        plans, leftover = plan_all_trips(ds)
        self.assertIn("HEAVY", [p.parcel_id for p in leftover])

    def test_bad_dataset_is_rejected(self):
        raw = generate_raw("t", 5, 2, seed=1)
        raw["parcels"][0]["destination"] = "Nowhere"
        with self.assertRaises(ValueError):
            dataset_from_dict(raw)

    def test_bad_vehicle_settings_are_rejected(self):
        cases = [
            ({"vehicle_capacity_kg": 0}, "vehicle_capacity_kg"),
            ({"vehicle_capacity_kg": -1}, "vehicle_capacity_kg"),
            ({"speed_kmph": 0}, "speed_kmph"),
            ({"speed_kmph": float("inf")}, "speed_kmph"),
            ({"service_minutes": -1}, "service_minutes"),
            ({"service_minutes": float("nan")}, "service_minutes"),
        ]
        for settings, message in cases:
            with self.subTest(settings=settings):
                raw = generate_raw("t", 5, 2, seed=1)
                raw.update(settings)
                with self.assertRaisesRegex(ValueError, message):
                    dataset_from_dict(raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
