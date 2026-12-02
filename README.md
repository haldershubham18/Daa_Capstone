# Mini-Courier Planner

**Design & Analysis of Algorithms (ETCCDA302) - Capstone Assignment**
K.R. Mangalam University | Faculty: Dr. Shweta Agarwal

A Python prototype that takes a list of parcels and a road network and produces

1. a **priority order** for the parcels (merge sort),
2. an **optimal packing plan** for one delivery trip (0/1 knapsack, dynamic programming),
3. the **shortest road paths** between all stops (Dijkstra), and
4. an **ordered delivery route** that starts and ends at the depot (nearest-neighbour TSP approximation),

and then measures how each algorithm behaves as the input grows.

```
parcels.json ──► Merge sort ──► Knapsack DP ──► chosen parcels ──► Dijkstra from every stop
 (n parcels)    (priority)      (best load)      (k stops)          (k x k distance matrix)
                                                                         │
        delivery schedule + ETAs  ◄──  expand legs to road paths  ◄──  Nearest-neighbour tour
```

Plain Python 3.8+, standard library only. `matplotlib` is needed **only** for charts, route maps and screenshots.

<img width="1425" height="1125" alt="image" src="https://github.com/user-attachments/assets/bc52eff3-3ccc-4bc7-b7d9-fa168b113c9c" />


<img width="1024" height="768" alt="runtime_chart" src="https://github.com/user-attachments/assets/967f6f8f-1199-4017-a205-5c74330b70ee" />

---

## 1. Quick start

```bash
# 1) (optional) charts / maps need matplotlib
pip install -r requirements.txt

# 2) run the planner on the small sample dataset (trip 1 in full detail)
python main.py

# 3) the same, plus the complete knapsack DP table
python main.py --show-dp

# 4) keep planning trips until every parcel is delivered
python main.py --all-trips

# 5) medium dataset, all trips, and save a route map of trip 1
python main.py --dataset data/medium_dataset.json --all-trips --map outputs/my_map.png

# 6) Phase 4: runtime experiments + charts + correctness checks  (~30-60 s)
python run_benchmarks.py            # add --quick for a 5 second version

# 7) unit tests (19 tests)
python -m unittest discover -s tests -v

# 8) regenerate all traces / route maps / screenshots in outputs/
python make_evidence.py
```

On Windows use `python` (or `py`) exactly the same way.

### Command line options for `main.py`

| Option | Meaning |
|---|---|
| `--dataset PATH` | dataset JSON file (default `data/small_dataset.json`) |
| `--all-trips` | repeat sort -> knapsack -> route until all parcels are delivered |
| `--show-dp` | print the whole DP table of trip 1 (use with the small dataset) |
| `--rows N` | maximum table rows printed (default 25, `0` = all) |
| `--map PNG` | save a route map of trip 1 (dataset needs coordinates) |

---

## 2. Project structure

```
mini_courier_planner/
├── main.py                  CLI: runs the whole pipeline and prints every phase
├── run_benchmarks.py        Phase 4: timing experiments, charts, correctness report
├── make_evidence.py         Phase 5: run traces, route maps, terminal screenshots
├── make_datasets.py         regenerates the medium / large sample datasets (seeded)
├── requirements.txt
├── courier/
│   ├── models.py            Parcel (id, destination, weight, priority, deadline, value)
│   ├── io_utils.py          load / validate / generate datasets
│   ├── sorting.py           merge sort (used) + insertion sort + quick sort (comparison)
│   ├── knapsack.py          0/1 knapsack DP with back-tracking
│   ├── graph.py             adjacency-list graph + Dijkstra (heapq)
│   ├── tsp.py               nearest-neighbour tour
│   ├── router.py            distance matrix + route expansion (Phase 3)
│   ├── planner.py           integration: one trip / all trips / ETAs
│   ├── report.py            console formatting (ASCII only)
│   ├── benchmarks.py        timing + correctness experiments
│   ├── reference.py         brute-force / Floyd-Warshall references (verification only)
│   └── plots.py             charts, route map, terminal-screenshot renderer
├── data/                    small_dataset.json, medium_dataset.json, large_dataset.json
├── docs/
│   ├── 01_phase1_design.md  Phase 1 - problem design and planning
│   ├── 02_final_report.md   Phases 2-5 - results, analysis, optimisation, demo
│   └── viva_notes.md        quick revision sheet for the viva
├── outputs/                 run traces, runtime charts, route maps, screenshots, CSV/JSON
└── tests/test_courier.py    19 unit tests
```

## 3. Where each phase lives

| Phase | Marks | What | Code | Evidence |
|---|---|---|---|---|
| 1 | 20 | Problem design, data format, algorithm choice, how the pieces fit | `courier/models.py`, `io_utils.py` | `docs/01_phase1_design.md`, `data/*.json` |
| 2 | 20 | Merge-sort the parcels, DP knapsack for the best load | `sorting.py`, `knapsack.py` | `outputs/screenshots/02_*`, `03_*`, `outputs/run_small_trip1.txt` |
| 3 | 20 | Graph, Dijkstra, nearest-neighbour tour, route length | `graph.py`, `tsp.py`, `router.py` | `outputs/screenshots/04_*`, `05_*`, `outputs/route_map_*.png` |
| 4 | 20 | Small/medium/large tests, runtime of every step, optimisation ideas | `benchmarks.py`, `run_benchmarks.py` | `outputs/runtime_*.png`, `benchmark_tables.txt`, `correctness_report.txt`, `screenshots/08_*`-`10_*` |
| 5 | 20 | Final report, demo, documentation | `main.py`, `planner.py` | `docs/02_final_report.md`, `outputs/screenshots/06_*`, `07_*` |

## 4. Dataset format

```json
{
  "name": "small_dataset",
  "depot": "Depot",
  "vehicle_capacity_kg": 25,
  "speed_kmph": 30,
  "service_minutes": 5,
  "coords": { "Depot": [0, 0], "J1": [3, 0], "Market": [4, 3] },
  "edges":  [ ["Depot", "J1", 3.0], ["J1", "Market", 3.2] ],
  "parcels": [
    {"id": "P01", "destination": "Market", "weight": 4, "priority": 5, "deadline_hrs": 3}
  ]
}
```

* `edges` are undirected roads `[node, node, km]`. Nodes without parcels are road junctions.
* `coords` is optional (only needed to draw a route map).
* `weight` is an integer number of kg, `priority` is 1 (low) to 5 (urgent), `deadline_hrs` is hours after dispatch.
* A parcel's **value** for the knapsack is `priority * 10 + max(0, 24 - deadline_hrs)`.

| File | Nodes | Parcels | Capacity | Purpose |
|---|---|---|---|---|
| `small_dataset.json` | 11 (8 customers + 2 junctions + depot) | 10 | 25 kg | hand-made, easy to trace by hand |
| `medium_dataset.json` | 25 | 40 | 60 kg | seeded random 30 km x 30 km city, realistic demo |
| `large_dataset.json` | 300 | 1000 | 300 kg | seeded random stress test for runtime (not a realistic schedule) |

You can use your own data: copy `small_dataset.json` and edit it, or call `courier.io_utils.generate_raw(...)`.

## 5. Headline results (small dataset, trip 1)

* Merge sort order: `P01, P03, P09, P05, P02, P10, P07, P04, P08, P06`
* Knapsack (capacity 25 kg): load `P01, P03, P09, P05, P02, P07` = **23 kg, value 348** (verified equal to brute force)
* Route: `Depot -> Temple -> Market -> Mall -> Hospital -> College -> Depot` = **33.7 km** (equal to the optimal tour for this instance)
* Whole job needs 3 trips (97.1 km); every parcel arrives before its deadline.

Full analysis: [`docs/02_final_report.md`](docs/02_final_report.md).

## 6. Complexity cheat sheet

| Step | Algorithm | Time | Space |
|---|---|---|---|
| Prioritise n parcels | Merge sort | O(n log n) | O(n) |
| Choose load, capacity W | 0/1 knapsack DP | O(n W) | O(n W) |
| Shortest paths from k stops | Dijkstra (binary heap) x k | O(k (V + E) log V) | O(k V + k^2) |
| Order the k stops | Nearest neighbour | O(k^2) | O(k) |
