# Viva revision sheet - Mini-Courier Planner

Read the code once with this next to it. The assignment says: *understand the logic behind every line, do not memorise.*

## The pipeline in one breath
Sort parcels (merge sort) -> pick the best load for the van (knapsack DP) -> Dijkstra from every stop gives true road distances -> nearest neighbour orders the stops -> expand to real roads, compute length and arrival times.

## Per algorithm

### Merge sort (`courier/sorting.py`)
* **Idea:** split in halves, sort each recursively, merge two sorted halves.
* **Time:** O(n log n) best, average and worst (log n levels, each level does O(n) merging). **Space:** O(n). **Stable:** yes, because the merge uses `<=` so the left element wins ties.
* **Key used:** `(deadline_hrs, -priority)`.
* **Why not quick sort?** Worst case O(n^2) and not stable. **Why not insertion sort?** O(n^2); we measured ~57x slower at 3200 parcels.
* **Why not just `sorted()`?** It is faster (Timsort in C) but the assignment is about implementing the algorithms. Sorting is only ~3 % of runtime anyway.

### 0/1 knapsack (`courier/knapsack.py`)
* **State:** `dp[i][c]` = best value with the first `i` parcels and capacity `c`.
* **Recurrence:** `dp[i][c] = dp[i-1][c]` if `w_i > c`, else `max(dp[i-1][c], dp[i-1][c-w_i] + v_i)`.
* **Back-track:** from `dp[n][W]` go up; if `dp[i][c] != dp[i-1][c]` parcel `i` was taken, subtract its weight.
* **Time/space:** O(nW) both. This is **pseudo-polynomial** (depends on the numeric value W, not its bit length).
* **Why not greedy?** Greedy by value/weight is not optimal (our test: optimal in only 219/300 cases, worst 72.8 %).
* **Why 0/1?** A parcel is taken whole or not at all.
* **Trace tip:** be ready to fill 3-4 rows of the table by hand for a tiny example.

### Dijkstra (`courier/graph.py`)
* **Idea:** repeatedly settle the unsettled node with the smallest known distance, relax its edges.
* **Needs:** non-negative weights (the code rejects negative ones).
* **Time:** O((V+E) log V) with a binary heap; **space** O(V). We run it k times (once per stop).
* **Lazy deletion:** instead of decrease-key, push a new entry and skip stale ones (`if d > dist[u]: continue`).
* **Path:** `prev[]` links, walked backwards by `reconstruct_path`.
* **Why Dijkstra and not BFS?** Roads have different lengths. **Why not Floyd-Warshall?** O(V^3) for all pairs; we need only k sources.

### Nearest-neighbour TSP (`courier/tsp.py`)
* **Idea:** from the current stop go to the closest unvisited stop; finally return to the depot.
* **Time:** O(k^2). **Not optimal**; on metric instances its worst case is about log k times the optimal. In our tests (4-8 stops) average +4.3 %, worst +24.4 %.
* **Why a heuristic?** TSP is NP-hard; exact is O(k!) or Held-Karp O(k^2 2^k).
* **Improvements:** 2-opt, MST double-tree (2-approx), Christofides (1.5-approx).

## Likely viva questions and short answers

| Question | Answer |
|---|---|
| Why sort before the knapsack? | Gives a priority list and decides ties: back-tracking prefers earlier (more urgent) parcels when two loads have equal value. |
| What happens if a parcel is heavier than the van? | Knapsack can never select it; `plan_all_trips` reports it as undeliverable. |
| What if capacity is 0 or there are no parcels? | DP table is all zeros, nothing selected, no route. |
| Why is the matrix built with Dijkstra and not read from the edges? | Two customers may not be directly connected, and the direct edge may be longer than a path through a junction. |
| Does the tour use only customer nodes? | The tour order uses stops only; each leg is then expanded to the real road path, so junctions appear in the final route. |
| Which step dominates the runtime? | Small data: all are microseconds. Large data: the Dijkstra matrix (59 %), then the knapsack (36 %). |
| How would you cut the knapsack memory? | Two rolling rows if only the value is needed; Hirschberg or a choice bitset if the item list is needed. |
| Can Dijkstra handle a one-way road? | Yes - add the edge in one direction only (the loader currently adds both; the algorithm itself does not care). |
| Negative edge weight? | Dijkstra fails; use Bellman-Ford. The code raises `ValueError`. |
| Why are some parcels late? | The knapsack maximises total value, not individual deadlines, and later trips leave after earlier ones return. |

## Quick modifications they might ask for (and where)
* **Change the value formula** -> `Parcel.value` in `courier/models.py`.
* **Sort by priority only** -> `parcel_sort_key` in `courier/sorting.py`.
* **Different capacity or speed** -> edit the dataset JSON (`vehicle_capacity_kg`, `speed_kmph`).
* **Add a parcel or a road** -> add an entry to `parcels` / `edges` in the JSON.
* **Swap nearest neighbour for brute force** -> `brute_force_tsp` in `courier/reference.py` (k <= 9).
* **Use a different sorting algorithm** -> change `merge_sort` to `insertion_sort` / `quick_sort` inside `prioritize_parcels`.
