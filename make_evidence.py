"""Phase 5 helper: regenerates every trace, route map and screenshot in outputs/.

    python make_evidence.py            (run python run_benchmarks.py first for the Phase 4 images)

The screenshots are rendered from the REAL program output (not typed by hand).  For the
live demo / submission you can also take normal terminal screenshots - this just makes
sure the repository always contains up-to-date evidence.
"""
import os
import subprocess
import sys

from courier.io_utils import load_dataset
from courier.plots import plot_route_map, render_terminal_image
from courier.planner import plan_all_trips, plan_trip
from courier.report import (fmt_dataset_summary, fmt_deliveries, fmt_dp_table, fmt_knapsack,
                            fmt_route, fmt_sorting, fmt_timings, fmt_trip_summary)

OUT = "outputs"
SHOTS = f"{OUT}/screenshots"


def run_cli(args, outfile):
    """Run main.py exactly as a user would and keep its output as a text trace."""
    res = subprocess.run([sys.executable, "main.py"] + args, capture_output=True, text=True, check=True)
    with open(f"{OUT}/{outfile}", "w", encoding="utf-8") as f:
        f.write(res.stdout)
    return res.stdout


def shot(text, name, title):
    render_terminal_image(text, f"{SHOTS}/{name}", title=title)
    print("  wrote", f"{SHOTS}/{name}")


def main():
    os.makedirs(SHOTS, exist_ok=True)
    print("text traces ...")
    run_cli(["--show-dp"], "run_small_trip1.txt")
    run_cli(["--all-trips"], "run_small_all_trips.txt")
    run_cli(["--dataset", "data/medium_dataset.json", "--all-trips", "--rows", "12"], "run_medium_all_trips.txt")
    run_cli(["--dataset", "data/large_dataset.json", "--rows", "10"], "run_large_trip1.txt")

    print("route maps ...")
    small = load_dataset("data/small_dataset.json")
    medium = load_dataset("data/medium_dataset.json")
    ps = plan_trip(small.parcels, small.graph, small.depot, small.capacity, small.speed_kmph, small.service_minutes)
    pm = plan_trip(medium.parcels, medium.graph, medium.depot, medium.capacity, medium.speed_kmph, medium.service_minutes)
    plot_route_map(small, ps, f"{OUT}/route_map_small.png")
    plot_route_map(medium, pm, f"{OUT}/route_map_medium.png")

    print("screenshots ...")
    T = "mini-courier-planner  |  python main.py"
    shot(fmt_dataset_summary(small), "01_phase1_input_data.png", T)
    shot(fmt_sorting(ps) + "\n\n" + fmt_knapsack(ps), "02_phase2_sorting_and_knapsack.png", T + " --show-dp")
    shot(fmt_dp_table(ps), "03_phase2_dp_table.png", T + " --show-dp")
    shot(fmt_route(ps), "04_phase3_dijkstra_and_route.png", T)
    shot(fmt_deliveries(ps) + "\n\n" + fmt_timings(ps), "05_phase3_schedule_and_timings.png", T)
    plans, left = plan_all_trips(small)
    shot(fmt_trip_summary(plans, left), "06_phase5_all_trips_summary_small.png", T + " --all-trips")
    plans_m, left_m = plan_all_trips(medium)
    shot(fmt_trip_summary(plans_m, left_m), "07_phase5_all_trips_summary_medium.png",
         T + " --dataset data/medium_dataset.json --all-trips")

    if os.path.exists(f"{OUT}/benchmark_tables.txt"):
        shot(open(f"{OUT}/benchmark_tables.txt").read(), "08_phase4_benchmark_tables.png", "python run_benchmarks.py")
        shot(open(f"{OUT}/correctness_report.txt").read(), "09_phase4_correctness_evidence.png", "python run_benchmarks.py")
    tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                           capture_output=True, text=True)
    shot((tests.stdout + tests.stderr).replace("(test_courier.", "(").strip(), "10_unit_tests.png",
         "python -m unittest discover -s tests -v")
    print("done")


if __name__ == "__main__":
    main()
