# Mini-Courier Planner (DAA Capstone — ETCCDA302)

An end-to-end Python courier dispatch and route-planning prototype built for **Design & Analysis of Algorithms (ETCCDA302)** at K.R. Mangalam University.

The system integrates four core algorithmic paradigms into a modular pipeline:

1. **Sorting (Phase 2a)** — Stable **Merge Sort** orders parcels by `(deadline_hr, -priority, service_tier)`, benchmarked against **3-Way Quick Sort**, **Heap Sort**, **Insertion Sort**, and Python's built-in `sorted()`.
2. **Dynamic Programming (Phase 2b)** — **0/1 Knapsack (2D DP with traceback)** picks the highest-utility parcel subset fitting vehicle capacity, compared against **Top-Down Memoized DP**, **1D Space-Optimized DP**, and two **Greedy** baselines.
3. **Graph Shortest Paths (Phase 3a)** — Binary-heap **Dijkstra's Algorithm** (with target-aware early-exit analysis and **Floyd-Warshall** verification) computes the shortest road distance matrix across active delivery hubs.
4. **TSP Approximation & Local Search (Phase 3b & Phase 4)** — **Nearest-Neighbour TSP** constructs an initial closed delivery tour, refined by **O(1)-delta 2-opt** and **Or-opt single-stop relocation**, and verified on small instances against **Held-Karp exact bitmask DP**.

## Project Structure

```text
daa_courier_capstone/
├── app.py                      # Local Python HTTP server + JSON API for Web UI
├── frontend/
│   ├── index.html              # Interactive dashboard layout & tabs
│   ├── styles.css              # Responsive Command-Center UI styling
│   └── app.js                  # Dynamic SVG map, live parcel editor & API client
├── main.py                     # CLI runner (single-trip & multi-trip dispatch)
├── tests.py                    # 14 automated unit & property tests (unittest)
├── benchmarks.py               # Dataset generator & step-by-step profiler
├── visuals.py                  # Architecture, route map, charts & terminal captures
├── build_docx_report.py        # Word (.docx) capstone report builder
├── build_pdf_report.py         # PDF capstone report builder
├── build_viva_pdf.py           # Plain-English Viva Q&A PDF builder
├── README.md                   # Setup and execution guide
├── REPORT.md                   # Complete 5-phase Capstone Report + Viva Q&A
├── planner/
│   ├── __init__.py
│   ├── models.py               # Parcel, RoadNetwork, TripSummary, CSV I/O
│   ├── sorting.py              # Merge, 3-Way Quick, Heap, Insertion Sort
│   ├── knapsack.py             # 2D DP, Top-Down Memo DP, 1D DP, Greedy baselines
│   ├── routing.py              # Dijkstra, Floyd-Warshall, NN-TSP, 2-opt, Or-opt, Held-Karp
│   └── engine.py               # Single-trip & multi-trip dispatch orchestrator
├── data/
│   ├── network_small.csv       # 12-hub Gurugram courier network (20 roads)
│   ├── parcels_small.csv       # 15 hand-traceable customer parcels
│   ├── network_medium.csv      # 120-hub synthetic connected network
│   ├── parcels_medium.csv      # 250 parcels
│   ├── network_large.csv       # 350-hub synthetic connected network
│   └── parcels_large.csv       # 1,200 parcels
└── outputs/
    ├── benchmark_metrics.json  # Raw measured timings & tour lengths
    ├── sample_plan.json        # Exported JSON dispatch summary
    ├── sample_run.txt          # Full CLI trace on small dataset
    ├── test_run.txt            # Unit test verification log
    ├── benchmark_run.txt       # Benchmark log
    ├── fig_architecture.png    # System design diagram
    ├── fig_route_map.png       # Sample network & Trip #1 optimal route map
    ├── chart_*.png             # Sorting, Knapsack, Dijkstra/TSP & Pipeline charts
    └── screen_*.png            # Terminal execution captures
```

## Quick Start

> Core algorithms in `planner/`, `main.py`, and `tests.py` use **only the Python 3 standard library** (Python 3.10+). `matplotlib` and `Pillow` are only needed to regenerate plots and terminal captures.

```bash
# 1. Launch the interactive HTML/CSS Web UI (runs live Python algorithms)
python3 app.py
# Open http://127.0.0.1:8000 in your browser

# 2. Run the sample Gurugram courier CLI scenario (with multi-trip schedule)
python3 main.py --all-trips

# 3. Run on medium or large datasets, or export JSON
python3 main.py --dataset medium --capacity 140 --export-json outputs/trip_medium.json

# 4. Run the 14 automated verification tests
python3 tests.py

# 5. Run performance benchmarks (regenerates medium/large CSVs and metrics JSON)
python3 benchmarks.py

# 6. Regenerate figures, charts, and terminal screenshots
python3 visuals.py
```
