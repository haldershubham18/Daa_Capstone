"""Mini-Courier Planner - command line entry point.

Examples
    python main.py                                   # small dataset, trip 1 in full detail
    python main.py --show-dp                         # also print the whole DP table
    python main.py --all-trips                       # keep planning trips until all parcels are delivered
    python main.py --dataset data/medium_dataset.json --all-trips --map outputs/route_map_medium.png
"""
import argparse

from courier.io_utils import load_dataset
from courier.planner import plan_all_trips, plan_trip
from courier.report import (banner, fmt_dataset_summary, fmt_dp_table, fmt_trip,
                            fmt_trip_summary)


def build_parser():
    ap = argparse.ArgumentParser(description="Mini-Courier Planner (DAA capstone)")
    ap.add_argument("--dataset", default="data/small_dataset.json", help="path to a dataset JSON file")
    ap.add_argument("--all-trips", action="store_true", help="plan every trip until all parcels are delivered")
    ap.add_argument("--show-dp", action="store_true", help="print the full knapsack DP table (small capacities only)")
    ap.add_argument("--rows", type=int, default=25, help="max table rows to print (0 = unlimited)")
    ap.add_argument("--map", metavar="PNG", help="save a route map of trip 1 (needs matplotlib + coordinates)")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    ds = load_dataset(args.dataset)

    print(banner("MINI-COURIER PLANNER  -  K.R. Mangalam University | DAA Capstone"))
    print("[Phase 1] Problem data\n")
    print(fmt_dataset_summary(ds, args.rows), "\n")

    if args.all_trips:
        plans, leftover = plan_all_trips(ds)
    else:
        plans, leftover = [plan_trip(ds.parcels, ds.graph, ds.depot, ds.capacity,
                                     ds.speed_kmph, ds.service_minutes)], []

    for plan in plans:
        print(fmt_trip(plan, args.rows), "\n")
        if args.show_dp and plan.trip_no == 1:
            print(fmt_dp_table(plan), "\n")

    if args.all_trips:
        print(banner("SUMMARY OF ALL TRIPS", "-"))
        print(fmt_trip_summary(plans, leftover))

    if args.map:
        from courier.plots import plot_route_map
        plot_route_map(ds, plans[0], args.map)
        print(f"\nroute map saved to {args.map}")


if __name__ == "__main__":
    main()
