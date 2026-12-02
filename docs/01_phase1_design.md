# Phase 1 - Courier Problem Design and Planning

## 1. Problem definition

A courier company has **one depot**, **one delivery van** with a weight limit, and a pile of **parcels**, each going to a customer location on a **road network**.
The planner must decide:

1. **Which parcels go first?** (urgent ones before relaxed ones)
2. **Which parcels fit in the van for this trip** so that the most valuable (urgent, high-priority) ones are delivered?
3. **How should the van drive?** It has to visit every customer of the loaded parcels and come back to the depot, using real roads (junctions included).

The answers use four classic algorithms, each solving the part it is best at.

## 2. Data design

### 2.1 Parcel attributes

| Attribute | Type | Meaning |
|---|---|---|
| `id` | string | unique parcel id (`P01`) |
| `destination` | string | name of a node in the road graph |
| `weight` | integer kg, >= 1 | space it takes in the van; **integer** so it can index the DP table |
| `priority` | integer 1..5 | 5 = most urgent / most important customer |
| `deadline_hrs` | integer >= 1 | hours after dispatch by which it must arrive |
| `value` (derived) | integer | `priority * 10 + max(0, 24 - deadline_hrs)` - the profit the knapsack maximises |

Why this value formula? Priority is the main driver (10 points per level), and a tight deadline adds up to 23 bonus points, so a priority-5 parcel due in 3 h (value 71) is worth far more than a priority-1 parcel due in 24 h (value 10).

### 2.2 Road graph

* **Undirected, weighted** graph, weights are road lengths in km (always >= 0, as Dijkstra requires).
* **Adjacency list**: `adj[u] = [(v, km), ...]`. The graph is sparse (E is about 2V), so an adjacency list uses O(V + E) memory instead of O(V^2) for a matrix and lets Dijkstra scan neighbours quickly.
* Nodes are either the **depot**, **customers** (destinations of parcels) or **junctions** (no parcels, just road intersections). Junctions are why Dijkstra is needed: the shortest way between two customers often passes through a junction.
* Optional `coords` (x, y in km) are used only to draw maps.

### 2.3 Dataset file (JSON)

See the README for the schema. The loader validates: unique parcel ids, destinations exist in the graph, weight >= 1, priority 1..5, deadline >= 1, depot exists, edge weights non-negative, vehicle capacity >= 1 kg, finite positive speed, and finite non-negative service time.

### 2.4 Vehicle and time model

* One van, capacity `W` kg, constant speed (default 30 km/h) and 5 minutes of service at every stop.
* Arrival time at a stop = departure time + driven km / speed + service time of earlier stops.
* A parcel is **on time** if its arrival is <= its deadline.
* If parcels remain after a trip, a new trip is planned starting when the van is back at the depot.

## 3. Algorithm selection

| Step | Algorithm chosen | Why this one | Alternatives and why not |
|---|---|---|---|
| Prioritise parcels | **Merge sort** | O(n log n) in the *worst* case, **stable** (equal keys keep input order), simple to explain | Insertion sort O(n^2) - slow for big n (measured in Phase 4). Quick sort O(n^2) worst case and not stable. Heap sort not stable. |
| Choose the load | **0/1 knapsack, dynamic programming** | Parcels cannot be split (0/1), weights are small integers, and the DP gives the **optimal** value | Greedy by value/weight is fast but can be far from optimal (Phase 4: worst case 72.8% of optimal). Brute force is O(2^n). |
| Shortest paths | **Dijkstra with a binary heap** | Edge weights are non-negative; O((V+E) log V) per source on a sparse graph | Bellman-Ford O(VE) - needed only for negative weights. Floyd-Warshall O(V^3) computes all pairs although we only need paths between the k stops. |
| Order the stops | **Nearest-neighbour TSP heuristic** | Visiting all stops optimally is NP-hard; nearest neighbour runs in O(k^2) and gives a reasonable tour | Brute force O(k!), Held-Karp O(k^2 2^k): exact but only for very small k. 2-opt / Christofides: better quality, more code (listed as future work). |

## 4. How the algorithms work together (route-planning logic)

```
 data/*.json ──► load + validate ──► parcels (n)             road graph (V, E)
                                          │                         │
   [A] Merge sort: earliest deadline first, ties -> higher priority │
                                          │                         │
   [B] Knapsack DP over the sorted list (capacity W kg)             │
        -> selected parcels S, rejected parcels R                   │
                                          │                         │
   stops = {depot} + distinct destinations of S  (k stops)          │
                                          │                         │
   [C] Dijkstra from EVERY stop on the road graph ◄─────────────────┘
        -> k x k matrix of shortest road distances (+ predecessor arrays)
                                          │
   [D] Nearest neighbour on the matrix: depot -> closest stop -> ... -> depot
                                          │
   [E] Expand each leg of the tour into its real road path (through junctions),
        compute route length, arrival times and on-time flags
                                          │
   [F] If parcels remain (R not empty): start the next trip after the van returns
```

Three design decisions worth knowing for the viva:

* **Sorting is not decoration.** The DP processes parcels in sorted order and the back-tracking only takes a parcel when leaving it out would give a *strictly* smaller value. So when two different loads have the same value, the one containing the more urgent (earlier in the list) parcels wins.
* **Dijkstra first, then TSP.** Nearest neighbour needs distances between stops, not between graph nodes. Running Dijkstra from each of the k stops turns the road network into a complete "stop graph" whose edge weights are true shortest distances. Those distances satisfy the triangle inequality, which is what the TSP heuristics assume.
* **One trip = one knapsack.** The assignment asks for the optimal set for one trip. For the whole job we repeat the same steps on the remaining parcels. This is a greedy sequence of optimal trips, not a globally optimal bin-packing - documented as a limitation.

## 5. Complexity of the whole pipeline (one trip)

`T = O(n log n)  +  O(n * W)  +  O(k * (V + E) * log V)  +  O(k^2)`

| Symbol | Meaning |
|---|---|
| n | parcels waiting |
| W | vehicle capacity in kg |
| k | distinct delivery stops on the trip (k <= V) |
| V, E | nodes and roads in the graph |

Space: O(n) for the sort, O(n * W) for the DP table, O(k * V + k^2) for predecessor arrays and the distance matrix.

## 6. Assumptions and limits

* Roads are two-way with equal length in both directions.
* One vehicle, constant speed, no traffic, no time windows other than the deadline.
* Weights are integers (kg). For fractional weights multiply by 10 or 100 and round.
* All stops must be reachable from the depot; otherwise the planner stops with an error naming the disconnected pair.
* A parcel heavier than the van can never be loaded; it is reported as undeliverable.

## 7. Module map

| Design element | File |
|---|---|
| Parcel, value | `courier/models.py` |
| Dataset format, validation, generator | `courier/io_utils.py` |
| [A] Merge sort | `courier/sorting.py` |
| [B] Knapsack DP | `courier/knapsack.py` |
| Graph + [C] Dijkstra | `courier/graph.py`, `courier/router.py` |
| [D] Nearest neighbour | `courier/tsp.py` |
| [E][F] Schedule + multi-trip | `courier/planner.py` |
