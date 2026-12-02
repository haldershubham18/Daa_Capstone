"""Phase 4 - performance testing and correctness evidence."""
from __future__ import annotations

import math
import random
import time

from .graph import dijkstra
from .io_utils import dataset_from_dict, generate_raw, load_dataset, random_parcels
from .knapsack import knapsack_dp
from .planner import plan_trip
from .reference import (brute_force_knapsack, brute_force_tsp, floyd_warshall,
                        greedy_knapsack)
from .router import build_distance_matrix
from .sorting import (insertion_sort, merge_sort, parcel_sort_key, quick_sort)
from .tsp import nearest_neighbor_tour


def best_of(fn, repeats=3) -> float:
    """Smallest wall-clock time (ms) over `repeats` runs - reduces noise from the OS."""
    best = math.inf
    for _ in range(repeats):
        t = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t)
    return best * 1000


# ------------------------------------------------------------------ timing experiments
def bench_sorting(sizes=(200, 400, 800, 1600, 3200), repeats=3):
    res = {"sizes": list(sizes), "insertion": [], "merge": [], "quick": [], "timsort": []}
    for n in sizes:
        parcels = random_parcels(n, seed=n)
        key = parcel_sort_key
        res["insertion"].append(best_of(lambda: insertion_sort(parcels, key), repeats))
        res["merge"].append(best_of(lambda: merge_sort(parcels, key), repeats))
        res["quick"].append(best_of(lambda: quick_sort(parcels, key), repeats))
        res["timsort"].append(best_of(lambda: sorted(parcels, key=key), repeats))
    return res


def bench_knapsack(n_sizes=(100, 200, 400, 800, 1600), W_sizes=(50, 100, 200, 400, 800),
                   fixed_W=100, fixed_n=200, repeats=3):
    vs_n = [best_of(lambda: knapsack_dp(random_parcels(n, seed=n), fixed_W), repeats) for n in n_sizes]
    base = random_parcels(fixed_n, seed=99)
    vs_W = [best_of(lambda: knapsack_dp(base, W), repeats) for W in W_sizes]
    return {"n_sizes": list(n_sizes), "vs_n": vs_n, "fixed_W": fixed_W,
            "W_sizes": list(W_sizes), "vs_W": vs_W, "fixed_n": fixed_n}


def bench_graph(V_sizes=(20, 40, 80, 160, 320, 640), k_sizes=(10, 20, 40, 80, 160), fixed_V=400, repeats=3):
    single = []
    for V in V_sizes:
        ds = dataset_from_dict(generate_raw("b", V, 0, seed=V))
        single.append(best_of(lambda: dijkstra(ds.graph, ds.depot), repeats))
    ds = dataset_from_dict(generate_raw("b", fixed_V, 0, seed=5))
    customers = [n for n in ds.graph.adj if n != ds.depot]
    matrix_t, nn_t = [], []
    for k in k_sizes:
        stops = [ds.depot] + random.Random(k).sample(customers, k)
        matrix_t.append(best_of(lambda: build_distance_matrix(ds.graph, stops), repeats))
        matrix, _ = build_distance_matrix(ds.graph, stops)
        nn_t.append(best_of(lambda: nearest_neighbor_tour(matrix, ds.depot), repeats))
    return {"V_sizes": list(V_sizes), "single_dijkstra": single, "k_sizes": list(k_sizes),
            "matrix": matrix_t, "nn": nn_t, "fixed_V": fixed_V}


def bench_pipeline(files, repeats=3):
    """Full trip (sort + knapsack + Dijkstra matrix + NN tour) on each dataset file."""
    rows = []
    for f in files:
        ds = load_dataset(f)
        runs = [plan_trip(ds.parcels, ds.graph, ds.depot, ds.capacity, ds.speed_kmph, ds.service_minutes)
                for _ in range(repeats)]
        row = {"name": ds.name.replace("_dataset", ""), "parcels": len(ds.parcels), "nodes": ds.graph.num_nodes,
               "capacity": ds.capacity, "loaded": len(runs[0].knapsack.selected),
               "stops": len(runs[0].route.stops) - 1, "route_km": round(runs[0].route.total_distance, 1)}
        for k in ("sort_ms", "knapsack_ms", "matrix_ms", "tsp_ms"):
            row[k] = min(r.timings[k] for r in runs)
        row["total_ms"] = row["sort_ms"] + row["knapsack_ms"] + row["matrix_ms"] + row["tsp_ms"]
        rows.append(row)
    return rows


# ------------------------------------------------------------------ correctness evidence
def correctness_report(seed=2026) -> str:
    rng = random.Random(seed)
    out = ["CORRECTNESS EVIDENCE  (every check compares the project's algorithm against a trusted reference)", ""]

    # 1) sorting
    ok = stable = 0
    trials = 300
    for t in range(trials):
        parcels = random_parcels(rng.randint(0, 60), seed=rng.randint(0, 10**6), n_destinations=5)
        expected = sorted(parcels, key=parcel_sort_key)        # Python's sorted() is stable
        keys = [parcel_sort_key(p) for p in expected]
        ok += (merge_sort(parcels, parcel_sort_key) == expected
               and insertion_sort(parcels, parcel_sort_key) == expected
               and [parcel_sort_key(p) for p in quick_sort(parcels, parcel_sort_key)] == keys)
        stable += merge_sort(parcels, parcel_sort_key) == expected   # equality incl. tie order => stable
    out += [f"1. Sorting        : merge / insertion / quick sort all match sorted()      {ok}/{trials} random lists",
            f"                   merge sort kept equal-key parcels in input order        {stable}/{trials}"]

    # 2) knapsack DP vs brute force, and vs greedy
    trials, dp_ok, greedy_opt, ratios = 300, 0, 0, []
    for t in range(trials):
        parcels = random_parcels(rng.randint(1, 14), seed=rng.randint(0, 10**6), n_destinations=5)
        cap = rng.randint(5, 40)
        dp = knapsack_dp(parcels, cap)
        best = brute_force_knapsack(parcels, cap)
        valid = dp.total_weight <= cap and sum(p.value for p in dp.selected) == dp.best_value
        dp_ok += (dp.best_value == best and valid)
        g = greedy_knapsack(parcels, cap)
        greedy_opt += (g == best)
        ratios.append(g / best if best else 1.0)
    out += ["", f"2. Knapsack DP    : optimal value == brute force over all 2^n subsets     {dp_ok}/{trials} random instances",
            f"   Greedy (value/weight ratio) was optimal in {greedy_opt}/{trials} instances; "
            f"avg {sum(ratios)/len(ratios)*100:.1f}% of optimal, worst {min(ratios)*100:.1f}%  -> DP is needed"]

    # 3) Dijkstra vs Floyd-Warshall
    trials, ok = 60, 0
    for t in range(trials):
        V = rng.randint(5, 30)
        ds = dataset_from_dict(generate_raw("c", V, 0, seed=rng.randint(0, 10**6)))
        fw = floyd_warshall(ds.graph)
        good = True
        for s in rng.sample(list(ds.graph.adj), min(4, V)):
            dist, _ = dijkstra(ds.graph, s)
            good &= all(abs(dist[v] - fw[s][v]) < 1e-9 for v in ds.graph.adj)
        ok += good
    out += ["", f"3. Dijkstra       : distances == Floyd-Warshall on random road graphs      {ok}/{trials} graphs (V = 5..30)"]

    # 4) nearest neighbour vs optimal tour
    trials, ratios, optimal = 150, [], 0
    for t in range(trials):
        ds = dataset_from_dict(generate_raw("d", rng.randint(12, 40), 0, seed=rng.randint(0, 10**6)))
        customers = [n for n in ds.graph.adj if n != ds.depot]
        stops = [ds.depot] + rng.sample(customers, rng.randint(4, 8))
        matrix, _ = build_distance_matrix(ds.graph, stops)
        _, nn = nearest_neighbor_tour(matrix, ds.depot)
        opt = brute_force_tsp(matrix, ds.depot)
        assert nn >= opt - 1e-9
        ratios.append(nn / opt if opt else 1.0)
        optimal += abs(nn - opt) < 1e-9
    out += ["", f"4. Nearest neighbour (4-8 stops, compared with brute-force optimal tour, {trials} instances):",
            f"   never shorter than optimal (sanity)  : yes",
            f"   found the exact optimum              : {optimal}/{trials}",
            f"   average length / optimal             : {sum(ratios)/len(ratios):.3f}",
            f"   worst length / optimal               : {max(ratios):.3f}"]

    # 5) the small sample dataset, exact numbers
    ds = load_dataset("data/small_dataset.json")
    plan = plan_trip(ds.parcels, ds.graph, ds.depot, ds.capacity)
    stops = plan.route.stops
    opt = brute_force_tsp(plan.route.matrix, ds.depot)
    out += ["", "5. small_dataset, trip 1:",
            f"   knapsack value {plan.knapsack.best_value} == brute force {brute_force_knapsack(ds.parcels, ds.capacity)}",
            f"   nearest-neighbour route {plan.route.total_distance:.1f} km vs optimal {opt:.1f} km "
            f"({plan.route.total_distance / opt * 100 - 100:+.1f}% longer)"]
    return "\n".join(out)
