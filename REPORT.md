# K.R. Mangalam University, Gurugram, Haryana
## Capstone Assignment Report — Mini-Courier Planner

| Field | Details |
| :--- | :--- |
| **Course Title & Code** | Design & Analysis of Algorithms (`ETCCDA302`) |
| **Programme & Semester** | B.Tech CSE & Specializations |
| **Faculty Name** | Dr. Shweta Agarwal |
| **Student Name** | Vansh Negi |
| **Roll Number** | 2501730158 |
| **Assessment Type** | Coding-based Capstone (CO1, CO2, CO3, CO4; Bloom's L5) |
| **Maximum Marks** | 100 (scaled down to 10 marks) |
| **Implementation Stack** | Python 3.13 (Standard Library only for algorithms; `matplotlib` & `Pillow` for visuals) |

---

## 1. Executive Summary

The **Mini-Courier Planner** is a modular Python decision-support prototype built to plan single-trip and multi-trip urban parcel dispatches. Given an unsorted manifest of customer parcels and an undirected weighted road network, the system decides:
1. **Priority Order** — Which parcels are most urgent? (Stable **Merge Sort**, compared against **3-Way Quick Sort**, **Heap Sort**, and **Insertion Sort**).
2. **Vehicle Loading Plan** — Which subset of parcels maximizes total dispatch utility within the vehicle's weight limit? (**0/1 Knapsack Dynamic Programming**, verified against **Top-Down Memoized DP**, **1D Space-Optimized DP**, and two **Greedy** heuristics).
3. **Shortest-Path Distance Matrix** — What are the true road distances between the depot and chosen stops? (Binary-heap **Dijkstra's Algorithm**, verified against **Floyd-Warshall**).
4. **Delivery Tour & Schedule** — In what order should the vehicle visit the stops, and will every parcel arrive before its deadline? (**Nearest-Neighbour TSP** refined with **O(1)-delta 2-opt** and **Or-opt single-stop relocation**, checked against **Held-Karp exact bitmask DP**).

Tested across 3 dataset scales (`15`, `250`, and `1,200` parcels on `12`, `120`, and `350` road hubs) and verified by **14 automated unit tests** (`tests.py`, 14/14 passing), the pipeline demonstrates two major algorithmic takeaways:
- **Exact DP beats Greedy on packing**: On the 15-parcel Gurugram manifest (`45 kg` capacity), 0/1 Knapsack DP achieves **550 utility** (`45/45 kg` full load), outperforming Greedy-by-Ratio (`526`, **+24 gain**) and Greedy-by-Deadline (`493`, **+57 gain**).
- **O(1) delta evaluation removes the routing bottleneck**: Replacing naive `O(k^3)` 2-opt tour re-scoring with `O(1)` edge-delta 2-opt + Or-opt cuts large-scale routing refinement from **506.40 ms** to **16.26 ms** (**31.1x speedup** end-to-end), bringing the full 1,200-parcel pipeline down to **126.3 ms**.

---

## 2. Phase 1: Courier Problem Design and Planning (20 Marks)

### 2.1 Problem Formulation
A regional dispatch hub (`HUB`) receives customer parcels throughout the morning, each bound for a delivery hub in a city road network. A single delivery van has a fixed weight capacity `W` (kg). Dispatchers must select a feasible subset of parcels for the current trip, visit every required destination at least once along shortest road paths, return to `HUB`, verify that arrival ETAs satisfy parcel deadlines, and queue leftover parcels for subsequent trips.

### 2.2 Data Design

#### Parcel Schema (`Parcel` dataclass in `planner/models.py`)
| Attribute | Type | Description |
| :--- | :--- | :--- |
| `parcel_id` | `str` | Unique manifest identifier (e.g., `CR101`) |
| `destination` | `str` | Target hub code in the road network (e.g., `CYB`, `SOH`) |
| `weight_kg` | `int` | Parcel mass in kilograms (0/1 Knapsack weight) |
| `priority` | `int (1..5)` | Customer priority tier (`5` = highest) |
| `deadline_hr` | `float` | SLA delivery window in hours from dispatch |
| `service_tier` | `str` | `EXPRESS` (+10 utility bonus) or `STANDARD` (+0) |
| `utility` (derived) | `int` | `priority * 15 + max(0, round((16 - deadline_hr) * 2)) + tier_bonus` |

Using an integer `utility` score keeps the 0/1 Knapsack DP table exact on integer weights while rewarding tighter deadlines, higher customer priorities, and `EXPRESS` service commitments.

#### Road Network Schema (`RoadNetwork` adjacency list)
The city road map is loaded from CSV (`source,target,distance_km`) into an adjacency list `{node: [(neighbor, km), ...]}`. Because urban road graphs are sparse (`|E| ≈ 2–3 |V|`), an adjacency list uses `O(V + E)` memory rather than `O(V^2)` and directly supports efficient min-heap relaxation in Dijkstra's algorithm.

#### Datasets Used
| Dataset | Parcels (`n`) | Road Hubs (`V`) | Roads (`E`) | Capacity (`W`) | Purpose |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `small` | 15 | 12 | 20 | 45 kg | Gurugram-inspired hub network for manual tracing & viva |
| `medium` | 250 | 120 | 300 | 140 kg | Mid-size connected synthetic graph (`seed=2026`) |
| `large` | 1,200 | 350 | 875 | 420 kg | Stress-test network for bottleneck profiling |

### 2.3 Algorithm Selection & Pipeline Flow

![System Architecture](outputs/fig_architecture.png)

| Stage | Chosen Algorithm | Justification & Trade-Off | Time / Space |
| :--- | :--- | :--- | :--- |
| **Prioritization** | **Merge Sort** | Guaranteed `O(n log n)` worst-case and **stable** — equal `(deadline, priority, tier)` ties preserve arrival order. Benchmarked against 3-Way Quick Sort (`O(n^2)` worst-case, unstable), Heap Sort (`O(1)` extra space, unstable), and Insertion Sort (`O(n^2)`). | `O(n log n)` / `O(n)` |
| **Box Filling** | **0/1 Knapsack (2D DP)** | Parcels cannot be split. Greedy rules fail on indivisible items; 2D DP finds the exact global maximum utility and keeps the table for item traceback. | `O(nW)` / `O(nW)` |
| **Shortest Paths** | **Dijkstra (Binary Heap)** | Road distances are non-negative (`distance_km >= 0` enforced). Run from `HUB` and each active stop to build the `(k+1) x (k+1)` matrix. | `O((V+E) log V)` / `O(V)` |
| **Route Ordering** | **Nearest-Neighbour TSP** | Exact TSP is NP-hard (`O(k^2 2^k)` via Held-Karp). Nearest-Neighbour builds an initial tour in `O(k^2)` time. | `O(k^2)` / `O(k)` |
| **Route Refinement** | **2-opt (Delta) + Or-opt** | Eliminates crossing edges (`O(1)` delta check) and relocates misplaced single stops to tighten tours without exponential search. | `O(k^2)` per pass / `O(k)` |

### 2.4 Operational Assumptions & Edge-Case Guards
- Single vehicle per trip starting and ending at `HUB`; multi-trip mode (`--all-trips`) iteratively schedules deferred parcels.
- Average travel speed `40.0 km/h` and `5 minutes` (`0.0833 hr`) unloading time per delivery stop for SLA checks.
- **Defensive Filtering**: Before running Knapsack DP, `engine.py` runs reachability checks from `HUB` and capacity checks (`weight_kg <= capacity_kg`) so disconnected destinations or oversized parcels are isolated cleanly into `unreachable_parcels` / `deferred_parcels` rather than corrupting routing.

---

## 3. Phase 2: Package Prioritization and Box Filling (20 Marks)

### 3.1 Parcel Sorting (Phase 2a)
Parcels are sorted by composite key `(deadline_hr, -priority, tier_rank)`, where `EXPRESS` receives `tier_rank = 0` and `STANDARD` receives `1`.

| Rank | Parcel | Hub | Wt (kg) | Prio | Deadline (h) | Tier | Utility |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `CR101` | `CYB` | 14 | 5 | 3.0 | EXPRESS | 111 |
| 2 | `CR103` | `SOH` | 6 | 5 | 3.5 | EXPRESS | 110 |
| 3 | `CR104` | `GCR` | 9 | 4 | 4.0 | EXPRESS | 94 |
| 4 | `CR106` | `DLF` | 5 | 4 | 4.0 | EXPRESS | 94 |
| 5 | `CR102` | `HUD` | 11 | 4 | 4.0 | STANDARD | 84 |
| 6 | `CR111` | `MGR` | 10 | 5 | 5.0 | EXPRESS | 107 |
| 7 | `CR109` | `UDY` | 7 | 4 | 5.5 | STANDARD | 81 |
| 8 | `CR105` | `PAL` | 13 | 3 | 6.5 | STANDARD | 64 |
| 9 | `CR110` | `S14` | 8 | 3 | 6.5 | STANDARD | 64 |
| 10 | `CR107` | `BDP` | 16 | 3 | 7.5 | STANDARD | 62 |
| 11 | `CR113` | `IMT` | 9 | 4 | 8.0 | STANDARD | 76 |
| 12 | `CR108` | `IMT` | 12 | 2 | 9.0 | STANDARD | 44 |
| 13 | `CR115` | `PAL` | 5 | 2 | 10.0 | STANDARD | 42 |
| 14 | `CR112` | `BDP` | 4 | 2 | 11.0 | STANDARD | 40 |
| 15 | `CR114` | `GCR` | 6 | 1 | 12.5 | STANDARD | 22 |

Notice that `(CR104, CR106)` share the exact key `(4.0, -4, 0)` and `(CR105, CR110)` share `(6.5, -3, 1)`. Merge Sort's `<=` comparison preserves their manifest arrival order (`CR104` before `CR106`, `CR105` before `CR110`), while an assertion in `main.py` confirms all four implemented sorts (`Merge`, `3-Way Quick`, `Heap`, `Insertion`) produce identical priority key sequences.

![Terminal Capture: Manifest & Sorting](outputs/screen_1_manifest_sort.png)

### 3.2 Optimal Box Filling via 0/1 Knapsack DP (Phase 2b)
Let `dp[i][w]` denote the maximum utility achievable using the first `i` sorted parcels with remaining weight capacity `w` (`0 <= w <= 45`):

$$
dp[i][w] = \begin{cases}
dp[i-1][w], & \text{if } wt_i > w \\
\max\bigl(dp[i-1][w],\; dp[i-1][w - wt_i] + val_i\bigr), & \text{otherwise}
\end{cases}
$$

Starting from `dp[n][W] = dp[15][45] = 550`, traceback walks `i = n..1`: whenever `dp[i][w] != dp[i-1][w]`, parcel `i` was packed and `w` is reduced by `wt_i`.

![Terminal Capture: Knapsack DP](outputs/screen_2_knapsack.png)

#### Trip #1 Packing Result (`45 / 45 kg` utilized)
| Parcel | Destination | Weight (kg) | Utility | Why Selected by DP |
| :---: | :---: | :---: | :---: | :--- |
| `CR103` | `SOH` | 6 | 110 | High utility-to-weight (`18.33/kg`), tight 3.5h deadline |
| `CR104` | `GCR` | 9 | 94 | Express tier, 4.0h deadline |
| `CR106` | `DLF` | 5 | 94 | High density (`18.80/kg`), 4.0h deadline |
| `CR111` | `MGR` | 10 | 107 | Priority 5 Express |
| `CR109` | `UDY` | 7 | 81 | Fills mid-weight slot cleanly |
| `CR110` | `S14` | 8 | 64 | Combines to hit exact `45 kg` capacity |
| **Total** | **6 distinct hubs** | **45 / 45 kg** | **550** | **Optimal subset** |

**Why DP beats Greedy here**: Notice that `CR101` (`14 kg`, utility `111`, ratio `7.93/kg`) is actually *skipped* by DP despite having the earliest deadline (`3.0h`). Taking `CR101` leaves `31 kg` that cannot pack both `CR111` (`10 kg`) and the complementary medium parcels without wasting capacity. Consequently:
- **0/1 Knapsack DP**: **550** utility (`45 kg`)
- **Greedy (Utility/Weight)**: **526** utility (**-24 worse** than DP)
- **Greedy (Earliest Deadline)**: **493** utility (**-57 worse** than DP)

---

## 4. Phase 3: Route Maker and Graph Processing (20 Marks)

### 4.1 Graph Representation & Shortest Paths (Dijkstra)
The 12-hub Gurugram network (`HUB`, `S14`, `MGR`, `CYB`, `UDY`, `PAL`, `HUD`, `GCR`, `SOH`, `BDP`, `DLF`, `IMT`) has 20 bidirectional roads. Running binary-heap Dijkstra from `HUB` and each of the 6 chosen stops (`DLF`, `GCR`, `MGR`, `S14`, `SOH`, `UDY`) yields the `7 x 7` shortest-distance matrix (km):

| From \ To | `HUB` | `DLF` | `GCR` | `MGR` | `S14` | `SOH` | `UDY` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`HUB`** | 0.0 | 11.5 | 9.0 | 8.0 | 3.5 | 4.0 | 9.5 |
| **`DLF`** | 11.5 | 0.0 | 4.5 | 3.5 | 8.0 | 13.0 | 6.0 |
| **`GCR`** | 9.0 | 4.5 | 0.0 | 8.0 | 12.5 | 9.5 | 10.5 |
| **`MGR`** | 8.0 | 3.5 | 8.0 | 0.0 | 4.5 | 9.5 | 6.5 |
| **`S14`** | 3.5 | 8.0 | 12.5 | 4.5 | 0.0 | 7.5 | 6.0 |
| **`SOH`** | 4.0 | 13.0 | 9.5 | 9.5 | 7.5 | 0.0 | 13.5 |
| **`UDY`** | 9.5 | 6.0 | 10.5 | 6.5 | 6.0 | 13.5 | 0.0 |

Several pairs rely on intermediate transit hubs discovered by Dijkstra's relaxation:
- `HUB -> GCR` (`9.0 km`) passes through `HUD` (`HUB -> HUD -> GCR`, `5.0 + 4.0`).
- `HUB -> DLF` (`11.5 km`) passes through `S14` and `MGR` (`3.5 + 4.5 + 3.5`).
- `UDY -> MGR` (`6.5 km`) passes through `CYB` (`3.5 + 3.0`).

### 4.2 Delivery Tour Construction (Nearest-Neighbour TSP) & Refinement
Starting at `HUB`, Nearest-Neighbour greedily selects the closest unvisited stop at each step:

1. `HUB -> S14` (`3.5 km`)
2. `S14 -> MGR` (`4.5 km`)
3. `MGR -> DLF` (`3.5 km`)
4. `DLF -> GCR` (`4.5 km`)
5. `GCR -> SOH` (`9.5 km`)
6. `SOH -> UDY` (`13.5 km` — forced long cross-city jump!)
7. `UDY -> HUB` (`9.5 km`)

- **Nearest-Neighbour Tour**: `HUB -> S14 -> MGR -> DLF -> GCR -> SOH -> UDY -> HUB` = **48.5 km**.
- **After 2-opt + Or-opt Refinement**: `HUB -> SOH -> GCR -> DLF -> MGR -> UDY -> S14 -> HUB` = **37.5 km** (**11.0 km saved**, a **22.7% reduction**!).
- **Held-Karp Exact Bitmask DP Verification**: Confirms **37.5 km** is the global optimum (`Refined ratio = 1.000`).

### 4.3 Expanded Road Path & Deadline SLA Verification
Expanding each stop-to-stop leg via Dijkstra's predecessor map yields the full 9-hop physical road route:
`HUB -> SOH -> HUD -> GCR -> DLF -> MGR -> CYB -> UDY -> S14 -> HUB` (`37.5 km`, `1.44 hr` total trip duration).

![Sample Route Map](outputs/fig_route_map.png)

| Parcel | Stop | ETA (hr) | Deadline (hr) | Slack (hr) | Status |
| :---: | :---: | :---: | :---: | :---: | :---: |
| `CR103` | `SOH` | 0.10 | 3.5 | +3.40 | ON TIME |
| `CR104` | `GCR` | 0.42 | 4.0 | +3.58 | ON TIME |
| `CR106` | `DLF` | 0.62 | 4.0 | +3.38 | ON TIME |
| `CR111` | `MGR` | 0.79 | 5.0 | +4.21 | ON TIME |
| `CR109` | `UDY` | 1.03 | 5.5 | +4.47 | ON TIME |
| `CR110` | `S14` | 1.27 | 6.5 | +5.23 | ON TIME |

Running `--all-trips` dispatches all remaining 9 parcels across Trips #2–#4 (`59.5 km`, `53.5 km`, `18.0 km`) with **0 missed deadlines** across all 15 parcels.

![Terminal Capture: Routing & Multi-Trip](outputs/screen_3_routing_sla.png)

---

## 5. Phase 4: Performance Testing and Optimization (20 Marks)

### 5.1 Correctness Verification (`tests.py`)
All **14 unit and property tests** pass (`0.257 s`), cross-checking every algorithm against an independent mathematical oracle:
- `T01–T04`: Merge, 3-Way Quick, Heap, and Insertion Sort match `sorted()`, preserve ties (Merge Sort), and handle `n=0, 1`.
- `T05–T07`: 2D Knapsack DP matches exhaustive `2^n` subset enumeration across 15 random trials, agrees with Top-Down Memoized DP and 1D DP, and handles `capacity=0` and overweight parcels.
- `T08–T10`: Dijkstra and Target-Aware Early-Exit Dijkstra match Floyd-Warshall (`O(V^3)`) across all pairs; negative edge weights raise `ValueError`.
- `T11–T14`: Held-Karp exact TSP bounds `Or-opt <= 2-opt <= NN`, `two_opt_delta` matches `two_opt_naive`, multi-trip dispatch delivers 100% of small-dataset parcels, disconnected islands are isolated cleanly, and `app.py` updates plans dynamically when custom parcels are added.

![Terminal Capture: Unit Tests](outputs/screen_4_tests.png)

### 5.2 Component Runtime Benchmarks

#### Sorting (`n = 100 .. 5,000`, ms)
| Algorithm | `n=100` | `n=500` | `n=1,000` | `n=2,500` | `n=5,000` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Merge Sort** | 0.261 | 1.773 | 3.845 | 10.948 | 24.037 |
| **3-Way Quick Sort** | 0.147 | 0.804 | 1.614 | 3.828 | 7.900 |
| **Heap Sort** | 0.412 | 2.892 | 6.545 | 19.307 | 42.248 |
| **Insertion Sort** | 0.508 | 13.219 | 54.878 | 344.937 | 1417.660 |
| **Python `sorted()`** | 0.020 | 0.118 | 0.269 | 0.779 | 1.692 |

![Sorting Runtime Chart](outputs/chart_sorting.png)

**Observation**: Insertion Sort scales quadratically (`1,417.66 ms` at `n=5,000`, ~59x slower than Merge Sort). Interestingly, **3-Way Quick Sort** (`7.90 ms`) outperforms Merge Sort (`24.04 ms`) and Heap Sort (`42.25 ms`) because parcel deadlines repeat heavily (`[3, 4, 5, 6, 8, 10, 12, 14]`), allowing Dutch-National-Flag partitioning to collapse equal keys immediately. Merge Sort remains our default in the pipeline because it guarantees stability.

#### 0/1 Knapsack DP (`W = 220 kg`, `n = 50 .. 900`, ms)
| Method | `n=50` | `n=150` | `n=300` | `n=600` | `n=900` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **2D DP (Traceback)** | 0.964 | 2.762 | 5.464 | 10.821 | 16.252 |
| **Top-Down Memo DP** | 5.505 | 24.566 | 56.222 | 128.213 | 198.986 |
| **1D DP (`O(W)` Space)** | 0.678 | 1.827 | 3.824 | 7.108 | 11.225 |
| **Greedy (Ratio)** | 0.042 | 0.114 | 0.219 | 0.437 | 0.654 |

![Knapsack Charts](outputs/chart_knapsack.png)

**Observation**: Bottom-up 2D DP scales strictly linearly with `n` (`0.96 ms -> 16.25 ms`, `18x` increase in `n` gives `16.9x` time), matching `O(nW)`. Top-Down Memoized DP is ~12x slower (`198.99 ms` at `n=900`) due to Python recursion frames and dictionary tuple hashing. 1D DP saves ~31% time and cuts memory from `O(nW)` to `O(W)`, though 2D DP is required to trace back the selected manifest.

#### Dijkstra & TSP Heuristics (`V = 100 .. 2,000`, `k = 10 .. 100`)
![Dijkstra & TSP Charts](outputs/chart_dijkstra_tsp.png)

- **Dijkstra (`V = 100..2,000`, `E = 247..5,000`)**: Scales cleanly from `0.095 ms` to `2.710 ms` (`O((V+E) log V)`). Notably, **Target-Aware Early-Exit Dijkstra (`k=20`)** measured `3.031 ms` vs `2.710 ms` for full Dijkstra at `V=2,000` — because 20 uniformly scattered stops force the heap to explore ~95%+ of the graph before the farthest stop settles, making Python's per-pop `set` tracking slightly slower than a plain scan. Early-exit only wins when stops are geographically clustered near the depot.
- **TSP Optimization (`k = 10..100` stops)**:
  - At `k=100`, naive `O(k^3)` 2-opt takes `298.41 ms`, whereas **O(1)-delta 2-opt** takes **`6.39 ms`** (**46.7x speedup**).
  - Adding **Or-opt single-stop relocation** costs only `~2.4 ms` more (`8.80 ms` total at `k=100`) while further trimming routes on `k=50` (`854.7 -> 848.5 km`), `k=75` (`1065.3 -> 1036.9 km`, saving **28.4 km**), and `k=100` (`1307.4 -> 1305.5 km`).

### 5.3 End-to-End Pipeline Breakdown (`small`, `medium`, `large`)
| Dataset | Parcels / Hubs | Pick / Stops | Sort (ms) | Knapsack (ms) | Dijkstra (ms) | NN TSP (ms) | 2-opt Naive (ms) | Fast 2-opt+Or-opt (ms) | NN km -> Opt km |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `small` | 15 / 12 | 6 / 6 | 0.077 | 0.087 | 0.082 | 0.010 | 0.052 | 0.026 | 48.5 -> 37.5 |
| `medium` | 250 / 120 | 47 / 45 | 0.825 | 2.927 | 6.030 | 0.154 | 13.734 | 1.113 | 556.3 -> 468.4 |
| `large` | 1,200 / 350 | 150 / 125 | 4.890 | 44.523 | 51.569 | 1.166 | **506.399** | **16.257** | 1535.7 -> 1405.6 |

![Pipeline Breakdown](outputs/chart_pipeline_breakdown.png)
![Terminal Capture: Benchmarks](outputs/screen_5_benchmarks.png)

### 5.4 Optimizations Implemented & Future Work
- **Implemented**: (1) `O(1)` delta evaluation in 2-opt (**31.1x** faster on large dataset), (2) Or-opt 1-node relocation escaping 2-opt local minima, (3) 3-way Quick Sort for duplicate-heavy deadlines, (4) `O(W)` space-optimized 1D DP option, and (5) multi-trip scheduling with reachability guards.
- **Future Scope**: (1) Time-Window VRP (`VRPTW`) incorporating delivery deadlines directly into route search instead of post-hoc SLA checks; (2) A* search with Euclidean/Haversine coordinates for point-to-point queries on massive road networks; (3) Multi-vehicle fleet dispatch with parallelized Dijkstra workers.

---

## 6. Phase 5: Final Report, Interactive Web UI & Viva Readiness (20 Marks)

### 6.1 Interactive HTML / CSS / JS Web Frontend (`app.py` + `frontend/`)
To make the prototype interactive for live demonstrations and unseen inputs, the project includes a lightweight local web server (`app.py`, built purely on Python's standard `http.server`) paired with a responsive HTML/CSS/JS dashboard (`frontend/index.html`, `frontend/styles.css`, `frontend/app.js`):
- **Live Controls**: Switch between `small`, `medium`, and `large` presets, drag the vehicle capacity slider (`W`), adjust vehicle speed/stop time, toggle `Or-opt` and `Multi-Trip` mode, or overlay the Nearest-Neighbour tour on the map.
- **Dynamic Parcel Editor**: Add or remove parcels on the fly; the browser sends `POST /api/plan` to the Python engine and immediately re-renders the SVG Gurugram road map, DP table heatmap, Dijkstra matrix, SLA table, and multi-trip schedule.

![Interactive Web Frontend](outputs/screen_6_frontend_ui.png)

### 6.2 Execution Steps
```bash
cd daa_courier_capstone
python3 app.py                     # Launch interactive Web UI at http://127.0.0.1:8000
python3 main.py --all-trips        # Sample Gurugram CLI run + multi-trip schedule
python3 tests.py                   # 14/14 automated correctness checks
python3 benchmarks.py              # Re-generate medium/large CSVs & runtime stats
python3 visuals.py                 # Re-generate diagrams, charts & terminal PNGs
```

### 6.2 Complexity Summary Reference
| Algorithm | Best Time | Average Time | Worst Time | Auxiliary Space |
| :--- | :--- | :--- | :--- | :--- |
| Merge Sort | `O(n log n)` | `O(n log n)` | `O(n log n)` | `O(n)` |
| 3-Way Quick Sort | `O(n)` (all equal) | `O(n log n)` | `O(n^2)` | `O(log n)` |
| Heap Sort | `O(n log n)` | `O(n log n)` | `O(n log n)` | `O(1)` |
| Insertion Sort | `O(n)` | `O(n^2)` | `O(n^2)` | `O(1)` |
| 0/1 Knapsack (2D DP) | `O(nW)` | `O(nW)` | `O(nW)` | `O(nW)` |
| 0/1 Knapsack (1D DP) | `O(nW)` | `O(nW)` | `O(nW)` | `O(W)` |
| Dijkstra (Binary Heap) | `O((V+E) log V)` | `O((V+E) log V)` | `O((V+E) log V)` | `O(V)` |
| Nearest-Neighbour TSP | `O(k^2)` | `O(k^2)` | `O(k^2)` | `O(k)` |
| 2-opt (Delta) / Or-opt | `O(k^2)` / pass | `O(k^2)` / pass | `O(k^2)` / pass | `O(k)` |
| Held-Karp Exact TSP | `O(k^2 2^k)` | `O(k^2 2^k)` | `O(k^2 2^k)` | `O(k 2^k)` |

### 6.3 Viva Questions & Answers
1. **Why use Merge Sort instead of Heap Sort or Quick Sort in the main pipeline?**
   Merge Sort is **stable** and guarantees `O(n log n)` in the worst case. Heap Sort uses `O(1)` space but is unstable; Quick Sort can degrade to `O(n^2)` and is unstable.
2. **Why did 0/1 Knapsack skip `CR101` even though it had the earliest deadline (`3.0h`) and highest utility (`111`)?**
   `CR101` weighs `14 kg` (utility/kg = `7.93`). By skipping it, DP combines smaller high-density items (`CR103, CR104, CR106, CR111, CR109, CR110`) to fill all `45/45 kg` for `550` utility instead of leaving unused slack (`526` greedy).
3. **Why did Early-Exit Dijkstra not beat Full Dijkstra in our random `k=20` benchmark?**
   Random targets spread uniformly across a 2,000-node graph require settling nearly all vertices before the 20th target is popped, so the extra set-membership overhead outweighs early termination.
4. **How does `O(1)` delta 2-opt work?**
   Reversing `tour[i..j]` only breaks edges `(tour[i-1], tour[i])` and `(tour[j], tour[j+1])` and adds `(tour[i-1], tour[j])` and `(tour[i], tour[j+1])`. Checking those 4 matrix entries takes `O(1)` instead of `O(k)`.
5. **What happens if a parcel's destination is disconnected or heavier than vehicle capacity?**
   `plan_single_trip` filters unreachable destinations (`dist == INF`) into `unreachable_parcels` and oversized parcels into `deferred_parcels` before running DP/TSP, preventing `INF` matrix corruption.

---
**Originality Declaration**: I declare that this capstone project, its modular Python implementation, test suite, Gurugram sample dataset, benchmarks, and analysis were completed individually, and I can explain and trace every algorithm implemented.
