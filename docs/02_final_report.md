# Mini-Courier Planner - Final Report

| | |
|---|---|
| **University** | K.R. Mangalam University, Gurugram, Haryana |
| **Course** | Design & Analysis of Algorithms (ETCCDA302) |
| **Assessment** | Capstone Assignment - Mini-Courier Planner (100 marks) |
| **Faculty** | Dr. Shweta Agarwal |
| **Submitted by** | Shubham Halder - Roll No. 2501410002 - B.Tech CSE (Cybersecurity) |
| **Language** | Python 3 (standard library; matplotlib only for charts) |

> **About the numbers.** Every figure below comes from the files in `outputs/` produced by `python main.py`, `python run_benchmarks.py` and `python make_evidence.py` (Python 3.12 on Linux). Timings depend on the machine, so re-run the commands on your own computer and expect different milliseconds but the **same growth trends and the same correctness results**. The screenshots are rendered from the real program output; add normal terminal screenshots of your own run for the demo.

---

## 1. Summary

The prototype plans courier deliveries end to end:

| Stage | Algorithm | Result on `small_dataset` (trip 1) |
|---|---|---|
| Prioritise parcels | Merge sort (earliest deadline, then priority) | `P01 P03 P09 P05 P02 P10 P07 P04 P08 P06` |
| Pack the van (25 kg) | 0/1 knapsack, DP | 6 parcels, 23 kg, total value **348** (optimal) |
| Shortest paths | Dijkstra from every stop | 6 x 6 distance matrix, paths through junctions `J1`, `J2` |
| Delivery route | Nearest neighbour | `Depot -> Temple -> Market -> Mall -> Hospital -> College -> Depot`, **33.7 km** |
| Schedule | constant speed 30 km/h, 5 min per stop | all parcels on time, back at the depot after 1.54 h |

Delivering all 10 parcels needs 3 trips and 97.1 km in total. Every algorithm was verified against a slower, obviously-correct reference (section 5.3).

---

## 2. Phase 1 - Design (summary)

Full design: [`01_phase1_design.md`](01_phase1_design.md). In short:

* A **parcel** has an id, destination node, integer weight (kg), priority 1-5 and a deadline in hours. Its knapsack **value** is `priority*10 + max(0, 24 - deadline)`.
* The **road graph** is an undirected, weighted adjacency list (km). Some nodes are junctions with no parcels.
* The four algorithms were chosen for their guarantees: merge sort (O(n log n) worst case, stable), knapsack DP (optimal for indivisible parcels), Dijkstra (non-negative road lengths) and nearest neighbour (fast heuristic for the NP-hard tour).

![Phase 1 input data](../outputs/screenshots/01_phase1_input_data.png)

---

## 3. Phase 2 - Package prioritisation and box filling

### 3.1 Sorting parcels
Merge sort with key `(deadline_hrs, -priority)`: the earliest deadline goes first; if deadlines tie, the higher priority goes first; if both tie, the original input order is kept because the sort is stable.

Examples from the sample data: `P01` (deadline 3 h, priority 5) is first; `P06` (24 h, priority 1) is last; `P10` (9 h) comes after `P02` (8 h) although both have priority 3.

### 3.2 Choosing the load with dynamic programming
`dp[i][c]` = best total value using only the first `i` sorted parcels when `c` kg are free:

```
dp[i][c] = dp[i-1][c]                                  if parcel i does not fit (w_i > c)
dp[i][c] = max( dp[i-1][c],  dp[i-1][c - w_i] + v_i )  otherwise
```

The answer is `dp[10][25] = 348`. Back-tracking from that cell recovers the parcels: row `i` was *used* exactly when `dp[i][c] != dp[i-1][c]`, then `c` shrinks by its weight.

| Selected | Destination | kg | Value | Deadline |
|---|---|---|---|---|
| P01 | Market | 4 | 71 | 3 h |
| P03 | Hospital | 3 | 70 | 4 h |
| P09 | Market | 3 | 59 | 5 h |
| P05 | Mall | 5 | 58 | 6 h |
| P02 | College | 6 | 46 | 8 h |
| P07 | Temple | 2 | 44 | 10 h |
| **Total** | | **23 / 25** | **348** | |

Left for later trips: `P10, P04, P08, P06`. The 2 kg left over cannot be used because the lightest remaining parcel (`P10`) weighs 5 kg. The final-answer cell and the whole table:

![Sorting and knapsack output](../outputs/screenshots/02_phase2_sorting_and_knapsack.png)
![DP table](../outputs/screenshots/03_phase2_dp_table.png)

---

## 4. Phase 3 - Route maker and graph processing

### 4.1 Graph
`small_dataset` has 11 nodes (depot, 8 customers, junctions `J1` and `J2`) and 18 two-way roads, stored as an adjacency list.

### 4.2 Dijkstra
Dijkstra runs once from each of the 6 stops (depot + 5 customers on this trip) using Python's `heapq` min-heap. Instead of a decrease-key operation it pushes a new `(distance, node)` entry and ignores stale entries when they are popped ("lazy deletion"). Result: the matrix of true shortest distances, for example `Depot -> College = 7.6 km` through `J1` (3.0 + 4.6), which is shorter than any other way.

### 4.3 Nearest-neighbour tour
Starting at the depot, always go to the closest unvisited stop, finally return:

| Leg | From -> To | km | Real road path |
|---|---|---|---|
| 1 | Depot -> Temple | 4.5 | Depot > Temple |
| 2 | Temple -> Market | 5.4 | Temple > Market |
| 3 | Market -> Mall | 5.9 | Market > J2 > Mall |
| 4 | Mall -> Hospital | 6.3 | Mall > J2 > Hospital |
| 5 | Hospital -> College | 4.0 | Hospital > College |
| 6 | College -> Depot | 7.6 | College > J1 > Depot |
| | **Total** | **33.7 km** | |

Delivery schedule (30 km/h, 5 min per stop): Temple 0.15 h, Market 0.41 h, Mall 0.69 h, Hospital 0.99 h, College 1.20 h, back at the depot at 1.54 h. All six parcels are on time.

![Dijkstra matrix and route](../outputs/screenshots/04_phase3_dijkstra_and_route.png)
![Route map](../outputs/route_map_small.png)
![Schedule and step timings](../outputs/screenshots/05_phase3_schedule_and_timings.png)

---

## 5. Phase 4 - Performance testing and optimisation

### 5.1 Test cases

| ID | Test | Input sizes | Purpose |
|---|---|---|---|
| T1 | `small_dataset` | 10 parcels, 11 nodes | hand-checkable correctness |
| T2 | `medium_dataset` | 40 parcels, 25 nodes, 30 km city | realistic demo, several trips |
| T3 | `large_dataset` | 1000 parcels, 300 nodes | runtime stress test |
| T4 | sorting scaling | n = 200 ... 3200 | merge vs insertion vs quick sort |
| T5 | knapsack scaling | n = 100 ... 1600 (W = 100); W = 50 ... 800 (n = 200) | check O(n*W) |
| T6 | graph scaling | V = 20 ... 640; k = 10 ... 160 stops | Dijkstra and nearest neighbour growth |
| T7 | correctness vs references | hundreds of random instances | proof the algorithms are right |
| T8 | unit tests | 19 tests | regression safety (`python -m unittest discover -s tests -v`) |

### 5.2 Runtime results (best of 3 runs, milliseconds)

**Sorting** - same random parcels for every algorithm ([chart](../outputs/runtime_sorting.png)):

| n | Insertion O(n^2) | Merge O(n log n) | Quick (avg O(n log n)) | Python `sorted()` |
|---|---|---|---|---|
| 200 | 0.72 | 0.17 | 0.27 | 0.025 |
| 400 | 3.05 | 0.37 | 0.53 | 0.058 |
| 800 | 12.94 | 0.83 | 1.10 | 0.134 |
| 1600 | 68.13 | 2.70 | 3.84 | 0.426 |
| 3200 | 240.65 | 4.19 | 4.63 | 0.735 |

Doubling n makes insertion sort roughly **4x** slower (quadratic) but merge sort only about 2x (n log n). At 3200 parcels insertion sort is about 57x slower than merge sort. Python's built-in `sorted()` (Timsort, written in C) is faster still; merge sort was implemented by hand because the assignment is about the algorithms.

![Sorting runtime](../outputs/runtime_sorting.png)

**Knapsack DP** ([chart](../outputs/runtime_knapsack.png)):

| n (W = 100) | 100 | 200 | 400 | 800 | 1600 |
|---|---|---|---|---|---|
| time ms | 0.69 | 1.28 | 2.69 | 5.29 | 11.10 |

| W (n = 200) | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|
| time ms | 0.48 | 0.90 | 1.72 | 4.03 | 9.67 |

Time roughly doubles when n doubles and roughly doubles when W doubles, matching O(n*W).

![Knapsack runtime](../outputs/runtime_knapsack.png)

**Graph processing** ([chart](../outputs/runtime_graph.png)):

| nodes V (one Dijkstra run) | 20 | 40 | 80 | 160 | 320 | 640 |
|---|---|---|---|---|---|---|
| time ms | 0.009 | 0.019 | 0.048 | 0.086 | 0.176 | 0.372 |

| stops k (V = 400) | 10 | 20 | 40 | 80 | 160 |
|---|---|---|---|---|---|
| Dijkstra matrix ms | 2.50 | 4.51 | 9.28 | 18.78 | 43.72 |
| nearest-neighbour ms | 0.008 | 0.026 | 0.086 | 0.526 | 1.359 |

One Dijkstra run grows almost linearly with the graph (O((V+E) log V) on a sparse graph). The distance matrix grows linearly in k because it is k Dijkstra runs. Nearest neighbour grows faster than linear in k (quadratic, O(k^2)) but stays tiny.

![Graph runtime](../outputs/runtime_graph.png)

**Comparison of the major steps** (one full trip, [csv](../outputs/pipeline_timings.csv)):

| Step | small (10 parcels) | medium (40) | large (1000) | share on large |
|---|---|---|---|---|
| Merge sort | 0.009 ms | 0.031 ms | 1.175 ms | 2.7 % |
| Knapsack DP | 0.018 ms | 0.118 ms | 15.587 ms | 35.9 % |
| Dijkstra matrix | 0.034 ms | 0.150 ms | 25.605 ms | 59.0 % |
| Nearest neighbour | 0.004 ms | 0.011 ms | 1.009 ms | 2.3 % |
| **Total** | 0.064 ms | 0.310 ms | 43.377 ms | |

On big inputs the **Dijkstra distance matrix is the bottleneck** (129 stops on the large set), followed by the knapsack table. Sorting and the tour construction are negligible.

![Pipeline step comparison](../outputs/runtime_pipeline.png)
![Benchmark tables](../outputs/screenshots/08_phase4_benchmark_tables.png)

### 5.3 Correctness evidence ([`outputs/correctness_report.txt`](../outputs/correctness_report.txt))

| Component | Check | Result |
|---|---|---|
| Sorting | merge / insertion / quick sort equal Python `sorted()`; merge sort keeps equal keys in input order | 300 / 300 random lists |
| Knapsack DP | optimal value equals brute force over all 2^n subsets; load never exceeds capacity | 300 / 300 random instances |
| Dijkstra | distances equal Floyd-Warshall | 60 / 60 random graphs (5-30 nodes) |
| Nearest neighbour | never shorter than the brute-force optimal tour (sanity); found the exact optimum in 52 / 150 cases; **average 4.3 % and worst 24.4 % longer** than optimal | 150 instances with 4-8 stops |
| `small_dataset` | knapsack 348 = brute force 348; route 33.7 km = optimal 33.7 km | exact |

Extra evidence: the greedy "best value per kg" rule was optimal in only 219 / 300 instances (worst case 72.8 % of the optimal value), which is why dynamic programming is used.

![Correctness evidence](../outputs/screenshots/09_phase4_correctness_evidence.png)
![Unit tests](../outputs/screenshots/10_unit_tests.png)

### 5.4 Findings and optimisation suggestions

| # | Observation | Improvement for future work |
|---|---|---|
| 1 | Dijkstra matrix dominates on the large set (59 % of the trip). | Cache distances between trips (the road network does not change), stop a run as soon as all stops are settled, or run the k independent Dijkstras in parallel (`multiprocessing`). |
| 2 | The DP table needs O(n*W) memory. | Keep only two rows when just the value is needed; use a bitset/choice matrix or Hirschberg-style recovery for the item list; vectorise rows with NumPy. Drop parcels heavier than W before the DP. |
| 3 | Nearest neighbour can leave a long return leg (visible on `route_map_medium.png`). | Improve the tour with **2-opt** local search, use the MST "double tree" (2-approximation) or Christofides (1.5), or solve exactly with Held-Karp DP when k <= about 15. |
| 4 | The knapsack ignores travel time. On the 1000-parcel stress set trip 1 takes 39 h and 126 of the 178 loaded parcels would be late. | Add a deadline-feasibility check or a time-window heuristic (route first, then drop parcels that miss their deadline), or split into several vans. |
| 5 | Sorting is only ~3 % of the run time. | Not worth optimising; in production use the built-in `sorted()` (roughly 5-7x faster than the hand-written merge sort here). |
| 6 | Trips are planned greedily one after another. | Solve a multi-vehicle / bin-packing version (vehicle routing problem) for a globally better split. |

---

## 6. Phase 5 - Result explanation, demonstration and documentation

### 6.1 Whole job on the sample data

`python main.py --all-trips`:

| Trip | Parcels | kg | Value | Stops | Route km | Depart h | Return h | Late |
|---|---|---|---|---|---|---|---|---|
| 1 | 6 | 23 | 348 | 5 | 33.7 | 0.00 | 1.54 | 0 |
| 2 | 3 | 22 | 101 | 3 | 33.4 | 1.54 | 2.90 | 0 |
| 3 | 1 | 7 | 10 | 1 | 30.0 | 2.90 | 3.99 | 0 |
| **All** | **10** | **52** | **459** | | **97.1** | | | **0** |

The urgent, high-value parcels travel first; the low-value `P06` (priority 1, deadline 24 h) travels last, still well before its deadline.

![All trips, small dataset](../outputs/screenshots/06_phase5_all_trips_summary_small.png)

`python main.py --dataset data/medium_dataset.json --all-trips` (40 parcels, 25 nodes):

| Trip | Parcels | kg | Value | Stops | Route km | Late |
|---|---|---|---|---|---|---|
| 1 | 16 | 60 | 775 | 11 | 83.8 | 0 |
| 2 | 9 | 60 | 358 | 8 | 79.5 | 1 |
| 3 | 7 | 60 | 255 | 7 | 118.0 | 0 |
| 4 | 6 | 59 | 168 | 5 | 96.2 | 4 |
| 5 | 2 | 19 | 35 | 2 | 69.9 | 0 |
| **All** | **40** | **258** | **1591** | | **447.4** | **5** |

Trip 1 is completely on time. All 5 late parcels (four of priority 1, one of priority 3 with a 2 h deadline) were left behind by earlier trips because the van was full, and their deadlines had already passed before their own trip left the depot. This is exactly what the deadline check is meant to reveal, and it shows that maximising total value does not guarantee that every single deadline is met.

![All trips, medium dataset](../outputs/screenshots/07_phase5_all_trips_summary_medium.png)
![Route map, medium dataset](../outputs/route_map_medium.png)

### 6.2 Five-minute demonstration plan

1. `python main.py --show-dp` - show the sorted list, the DP table, the chosen parcels, the distance matrix, the route and the schedule.
2. Open `outputs/route_map_small.png` and walk through the numbered stops.
3. `python main.py --dataset data/medium_dataset.json --all-trips` - show several trips and the late-parcel count.
4. Show `outputs/runtime_sorting.png` and `runtime_pipeline.png` - explain the growth and the bottleneck.
5. `python -m unittest discover -s tests -v` - 19 tests pass.
6. Be ready to change the capacity in `data/small_dataset.json`, add a parcel, or run an unseen dataset: the program validates the file and runs unchanged.

### 6.3 Limitations
Single vehicle, constant speed, symmetric roads, integer weights, greedy sequence of trips, nearest-neighbour tours are not optimal, and the knapsack does not model driving time (see 5.4).

### 6.4 Conclusion
Combining a stable O(n log n) sort, an exact DP for packing, Dijkstra for road distances and a fast tour heuristic produces a working courier planner whose parts are individually verified and whose runtime behaviour matches the theory: quadratic vs n log n for sorting, linear in n and W for the DP, near-linear Dijkstra on sparse graphs and quadratic nearest neighbour. The biggest possible gains are in route quality (2-opt) and in modelling driving time inside the packing step.
