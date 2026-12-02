"""Phase 4 driver: runs every experiment, saves charts + tables into outputs/.

    python run_benchmarks.py            # full run (about 30-60 s)
    python run_benchmarks.py --quick    # smaller sizes, a few seconds
"""
import argparse
import csv
import json
import os

from courier import benchmarks as B
from courier import plots as P
from courier.report import fmt_table

OUT = "outputs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="use smaller input sizes")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    rep = 1 if args.quick else 3

    print("sorting ...")
    sort_res = B.bench_sorting((100, 200, 400, 800) if args.quick else (200, 400, 800, 1600, 3200), rep)
    print("knapsack ...")
    ks_res = B.bench_knapsack(repeats=rep)
    print("graph ...")
    g_res = B.bench_graph(repeats=rep)
    print("full pipeline ...")
    pipe = B.bench_pipeline(["data/small_dataset.json", "data/medium_dataset.json", "data/large_dataset.json"], rep)
    print("correctness ...")
    correctness = B.correctness_report()

    P.plot_sorting(sort_res, f"{OUT}/runtime_sorting.png")
    P.plot_knapsack(ks_res, f"{OUT}/runtime_knapsack.png")
    P.plot_graph(g_res, f"{OUT}/runtime_graph.png")
    P.plot_pipeline(pipe, f"{OUT}/runtime_pipeline.png")

    with open(f"{OUT}/benchmark_results.json", "w") as f:
        json.dump({"sorting": sort_res, "knapsack": ks_res, "graph": g_res, "pipeline": pipe}, f, indent=1)
    with open(f"{OUT}/pipeline_timings.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pipe[0].keys()))
        w.writeheader(); w.writerows(pipe)
    with open(f"{OUT}/correctness_report.txt", "w") as f:
        f.write(correctness + "\n")

    # human readable tables
    t1 = fmt_table(["n"] + ["insertion ms", "merge ms", "quick ms", "sorted() ms"],
                   [[n, f"{a:.2f}", f"{b:.2f}", f"{c:.2f}", f"{d:.3f}"] for n, a, b, c, d in
                    zip(sort_res["sizes"], sort_res["insertion"], sort_res["merge"], sort_res["quick"], sort_res["timsort"])])
    t2 = fmt_table(["step", "small", "medium", "large"],
                   [[lbl] + [f"{r[k]:.3f}" for r in pipe] for lbl, k in
                    [("sort ms", "sort_ms"), ("knapsack ms", "knapsack_ms"), ("dijkstra matrix ms", "matrix_ms"),
                     ("nearest neighbour ms", "tsp_ms"), ("TOTAL ms", "total_ms")]])
    meta = fmt_table(["dataset", "parcels", "nodes", "capacity kg", "loaded", "stops", "route km"],
                     [[r["name"], r["parcels"], r["nodes"], r["capacity"], r["loaded"], r["stops"], r["route_km"]] for r in pipe])
    with open(f"{OUT}/benchmark_tables.txt", "w") as f:
        f.write("SORTING RUNTIME\n" + t1 + "\n\nFULL TRIP, ONE RUN PER DATASET\n" + meta + "\n\n" + t2 + "\n")
    print("\n" + t1 + "\n\n" + meta + "\n\n" + t2 + "\n\n" + correctness)


if __name__ == "__main__":
    main()
