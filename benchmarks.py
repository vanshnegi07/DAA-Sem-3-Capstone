"""
Performance Benchmarking & Dataset Generator (Phase 4)
======================================================
Generates reproducible medium & large datasets (seed 2026), measures runtime
and solution quality across every algorithmic component, and stores exact
metrics in outputs/benchmark_metrics.json for plotting and reporting.

Run:  python3 benchmarks.py
"""

from __future__ import annotations

import csv
import gc
import json
import os
import random
import time
from typing import Callable, Dict, List, Tuple

from planner.knapsack import (
    knapsack_dp_1d,
    knapsack_dp_2d,
    knapsack_dp_memo,
    knapsack_greedy_ratio,
)
from planner.models import Parcel, RoadNetwork
from planner.routing import (
    build_distance_matrix,
    dijkstra,
    dijkstra_targets,
    nearest_neighbour_tsp,
    or_opt_relocate,
    two_opt_delta,
    two_opt_naive,
)
from planner.sorting import (
    heap_sort,
    insertion_sort,
    merge_sort,
    parcel_priority_key,
    quick_sort,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)


def generate_connected_network(num_nodes: int, seed: int = 2026) -> Tuple[RoadNetwork, List[str]]:
    """Build a sparse connected urban road graph (Watts-Strogatz + random chords)."""
    rng = random.Random(seed)
    names = ["HUB"] + [f"Z{i:03d}" for i in range(1, num_nodes)]
    net = RoadNetwork()
    seen = set()

    def connect(u: str, v: str, dist: float) -> None:
        if u == v or (u, v) in seen:
            return
        net.add_road(u, v, dist)
        seen.add((u, v))
        seen.add((v, u))

    # Local neighbourhood ring (degree-4 backbone)
    for idx in range(num_nodes):
        connect(names[idx], names[(idx + 1) % num_nodes], round(rng.uniform(1.5, 12.0), 1))
        if num_nodes > 4:
            connect(names[idx], names[(idx + 2) % num_nodes], round(rng.uniform(2.5, 15.0), 1))

    # Arterial shortcuts (~1 shortcut per 2 nodes)
    for _ in range(num_nodes // 2):
        u, v = rng.sample(names, 2)
        connect(u, v, round(rng.uniform(4.0, 22.0), 1))

    return net, names


def generate_parcels(count: int, hubs: List[str], seed: int = 2026) -> List[Parcel]:
    rng = random.Random(seed)
    return [
        Parcel(
            parcel_id=f"CR{i + 1:04d}",
            destination=rng.choice(hubs[1:]),
            weight_kg=rng.randint(2, 16),
            priority=rng.randint(1, 5),
            deadline_hr=float(rng.choice([3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 14.0])),
            service_tier="EXPRESS" if rng.random() < 0.35 else "STANDARD",
        )
        for i in range(count)
    ]


def write_dataset(tag: str, parcels: List[Parcel], net: RoadNetwork) -> None:
    p_path = os.path.join(DATA_DIR, f"parcels_{tag}.csv")
    n_path = os.path.join(DATA_DIR, f"network_{tag}.csv")
    with open(p_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["parcel_id", "destination", "weight_kg", "priority", "deadline_hr", "service_tier"])
        for p in parcels:
            w.writerow([p.parcel_id, p.destination, p.weight_kg, p.priority, p.deadline_hr, p.service_tier])

    with open(n_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "target", "distance_km"])
        written = set()
        for u in net.nodes():
            for v, d in net.neighbors(u):
                if (v, u) not in written:
                    w.writerow([u, v, d])
                    written.add((u, v))


def measure_ms(fn: Callable[[], object], repeats: int = 5) -> float:
    best = float("inf")
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            fn()
            best = min(best, time.perf_counter() - t0)
    finally:
        gc.enable()
    return best * 1000.0


def benchmark_sorting() -> Dict[str, object]:
    sizes = [100, 500, 1000, 2500, 5000]
    hubs = ["HUB"] + [f"Z{i:02d}" for i in range(1, 40)]
    series: Dict[str, List[float]] = {
        "Merge Sort": [],
        "3-Way Quick Sort": [],
        "Heap Sort": [],
        "Insertion Sort": [],
        "Python sorted()": [],
    }
    for n in sizes:
        ps = generate_parcels(n, hubs, seed=2026 + n)
        series["Merge Sort"].append(round(measure_ms(lambda: merge_sort(ps)), 3))
        series["3-Way Quick Sort"].append(round(measure_ms(lambda: quick_sort(ps)), 3))
        series["Heap Sort"].append(round(measure_ms(lambda: heap_sort(ps)), 3))
        reps = 1 if n >= 2500 else 3
        series["Insertion Sort"].append(round(measure_ms(lambda: insertion_sort(ps), repeats=reps), 3))
        series["Python sorted()"].append(
            round(measure_ms(lambda: sorted(ps, key=parcel_priority_key)), 3)
        )
    return {"sizes": sizes, "series_ms": series}


def benchmark_knapsack() -> Dict[str, object]:
    sizes = [50, 150, 300, 600, 900]
    cap = 220
    hubs = ["HUB", "Z01", "Z02", "Z03"]
    series: Dict[str, List[float]] = {
        "2D DP (Traceback)": [],
        "Top-Down Memo DP": [],
        "1D DP (O(W) Space)": [],
        "Greedy (Ratio)": [],
    }
    quality_gap: List[Dict[str, int]] = []
    for n in sizes:
        ps = generate_parcels(n, hubs, seed=3000 + n)
        series["2D DP (Traceback)"].append(round(measure_ms(lambda: knapsack_dp_2d(ps, cap), repeats=2), 3))
        series["Top-Down Memo DP"].append(round(measure_ms(lambda: knapsack_dp_memo(ps, cap), repeats=2), 3))
        series["1D DP (O(W) Space)"].append(round(measure_ms(lambda: knapsack_dp_1d(ps, cap), repeats=2), 3))
        series["Greedy (Ratio)"].append(round(measure_ms(lambda: knapsack_greedy_ratio(ps, cap), repeats=5), 3))
        dp_val = knapsack_dp_1d(ps, cap)
        gr_val, _ = knapsack_greedy_ratio(ps, cap)
        quality_gap.append({"n": n, "dp_utility": dp_val, "greedy_utility": gr_val})
    return {"sizes": sizes, "capacity_kg": cap, "series_ms": series, "quality_gap": quality_gap}


def benchmark_dijkstra() -> Dict[str, object]:
    sizes = [100, 250, 500, 1000, 2000]
    edges: List[int] = []
    full_ms: List[float] = []
    early_ms: List[float] = []
    for v in sizes:
        net, names = generate_connected_network(v, seed=4000 + v)
        edges.append(net.edge_count())
        targets = random.Random(v).sample(names[1:], 20)
        full_ms.append(round(measure_ms(lambda: dijkstra(net, "HUB"), repeats=5), 3))
        early_ms.append(round(measure_ms(lambda: dijkstra_targets(net, "HUB", targets), repeats=5), 3))
    return {"vertices": sizes, "edges": edges, "full_ms": full_ms, "early_exit_20_ms": early_ms}


def benchmark_tsp() -> Dict[str, object]:
    ks = [10, 25, 50, 75, 100]
    net, names = generate_connected_network(350, seed=5050)
    rng = random.Random(5050)
    t_nn, t_2opt_naive, t_2opt_delta, t_oropt = [], [], [], []
    len_nn, len_2opt, len_oropt = [], [], []
    for k in ks:
        stops = rng.sample(names[1:], k)
        mat, _ = build_distance_matrix(net, ["HUB"] + stops, early_stop=True)
        t_nn.append(round(measure_ms(lambda: nearest_neighbour_tsp(mat, "HUB", stops), repeats=5), 3))
        nn_tour, nn_d = nearest_neighbour_tsp(mat, "HUB", stops)
        t_2opt_naive.append(round(measure_ms(lambda: two_opt_naive(mat, nn_tour), repeats=1), 3))
        t_2opt_delta.append(round(measure_ms(lambda: two_opt_delta(mat, nn_tour), repeats=3), 3))
        t2_tour, l2_d = two_opt_delta(mat, nn_tour)

        def _two_plus_or() -> None:
            t_mid, _ = two_opt_delta(mat, nn_tour)
            or_opt_relocate(mat, t_mid)

        t_oropt.append(round(measure_ms(_two_plus_or, repeats=3), 3))
        _, lor_d = or_opt_relocate(mat, t2_tour)
        len_nn.append(round(nn_d, 1))
        len_2opt.append(round(l2_d, 1))
        len_oropt.append(round(lor_d, 1))
    return {
        "k_stops": ks,
        "nn_ms": t_nn,
        "two_opt_naive_ms": t_2opt_naive,
        "two_opt_delta_ms": t_2opt_delta,
        "two_opt_plus_oropt_ms": t_oropt,
        "nn_km": len_nn,
        "two_opt_km": len_2opt,
        "or_opt_km": len_oropt,
    }


def benchmark_pipeline() -> List[Dict[str, object]]:
    from planner.models import load_network, load_parcels

    configs = [
        ("small", 15, 12, 45),
        ("medium", 250, 120, 140),
        ("large", 1200, 350, 420),
    ]
    rows: List[Dict[str, object]] = []
    for tag, n, v, cap in configs:
        if tag == "small":
            parcels = load_parcels(os.path.join(DATA_DIR, "parcels_small.csv"))
            net = load_network(os.path.join(DATA_DIR, "network_small.csv"))
        else:
            net, names = generate_connected_network(v, seed=2026 + v)
            parcels = generate_parcels(n, names, seed=2026 + n)
            write_dataset(tag, parcels, net)

        t0 = time.perf_counter()
        srt = merge_sort(parcels)
        t1 = time.perf_counter()
        val, chosen, _ = knapsack_dp_2d(srt, cap)
        t2 = time.perf_counter()
        stops = sorted({p.destination for p in chosen if p.destination != "HUB"})
        nodes = ["HUB"] + stops
        mat, _ = build_distance_matrix(net, nodes, early_stop=True)
        t3 = time.perf_counter()
        nn_tour, nn_km = nearest_neighbour_tsp(mat, "HUB", stops)
        t4 = time.perf_counter()
        t_naive, _ = two_opt_naive(mat, nn_tour)
        t5 = time.perf_counter()
        t_fast, fast_km = two_opt_delta(mat, nn_tour)
        t_or, or_km = or_opt_relocate(mat, t_fast)
        t6 = time.perf_counter()

        # Also measure full Dijkstra (without early stop) for comparison
        t_d_full0 = time.perf_counter()
        build_distance_matrix(net, nodes, early_stop=False)
        t_d_full1 = time.perf_counter()

        rows.append(
            {
                "dataset": tag,
                "parcels": len(parcels),
                "hubs": len(net.nodes()),
                "capacity_kg": cap,
                "chosen": len(chosen),
                "stops": len(stops),
                "utility": val,
                "sort_ms": round((t1 - t0) * 1e3, 3),
                "knapsack_ms": round((t2 - t1) * 1e3, 3),
                "dijkstra_early_ms": round((t3 - t2) * 1e3, 3),
                "dijkstra_full_ms": round((t_d_full1 - t_d_full0) * 1e3, 3),
                "nn_tsp_ms": round((t4 - t3) * 1e3, 3),
                "two_opt_naive_ms": round((t5 - t4) * 1e3, 3),
                "refined_opt_ms": round((t6 - t5) * 1e3, 3),
                "nn_km": round(nn_km, 1),
                "refined_km": round(or_km, 1),
            }
        )
    return rows


def main() -> None:
    print("=" * 76)
    print("  MINI-COURIER PLANNER -- PERFORMANCE BENCHMARKS")
    print("=" * 76)

    sorting_res = benchmark_sorting()
    print("\n[1] SORTING (ms, best of repeats)  n =", sorting_res["sizes"])
    for name, vals in sorting_res["series_ms"].items():
        print(f"  {name:<20}: {vals}")

    knap_res = benchmark_knapsack()
    print(f"\n[2] KNAPSACK (W={knap_res['capacity_kg']} kg, ms)  n =", knap_res["sizes"])
    for name, vals in knap_res["series_ms"].items():
        print(f"  {name:<20}: {vals}")

    dijk_res = benchmark_dijkstra()
    print("\n[3] DIJKSTRA (ms)  V =", dijk_res["vertices"], " E =", dijk_res["edges"])
    print(f"  Full-graph Dijkstra : {dijk_res['full_ms']}")
    print(f"  Early-stop (k=20)   : {dijk_res['early_exit_20_ms']}")

    tsp_res = benchmark_tsp()
    print("\n[4] TSP HEURISTICS  k =", tsp_res["k_stops"])
    print(f"  NN time (ms)        : {tsp_res['nn_ms']}")
    print(f"  2-opt naive (ms)    : {tsp_res['two_opt_naive_ms']}")
    print(f"  2-opt delta (ms)    : {tsp_res['two_opt_delta_ms']}")
    print(f"  2-opt + Or-opt (ms) : {tsp_res['two_opt_plus_oropt_ms']}")
    print(f"  NN length (km)      : {tsp_res['nn_km']}")
    print(f"  2-opt length (km)   : {tsp_res['two_opt_km']}")
    print(f"  2-opt+Or-opt (km)   : {tsp_res['or_opt_km']}")

    pipe_res = benchmark_pipeline()
    print("\n[5] END-TO-END PIPELINE (ms per stage)")
    print(
        f"{'Dataset':<8}{'Parcels':>8}{'Hubs':>6}{'Cap':>5}{'Pick':>6}{'Stops':>6}"
        f"{'Sort':>8}{'Knap':>9}{'Dijk(E)':>9}{'Dijk(F)':>9}{'NN':>7}{'2opt-N':>10}{'FastOpt':>9}"
        f"{'NN km':>8}{'Opt km':>8}"
    )
    for r in pipe_res:
        print(
            f"{r['dataset']:<8}{r['parcels']:>8}{r['hubs']:>6}{r['capacity_kg']:>5}"
            f"{r['chosen']:>6}{r['stops']:>6}{r['sort_ms']:>8.3f}{r['knapsack_ms']:>9.3f}"
            f"{r['dijkstra_early_ms']:>9.3f}{r['dijkstra_full_ms']:>9.3f}"
            f"{r['nn_tsp_ms']:>7.3f}{r['two_opt_naive_ms']:>10.3f}{r['refined_opt_ms']:>9.3f}"
            f"{r['nn_km']:>8.1f}{r['refined_km']:>8.1f}"
        )

    metrics = {
        "sorting": sorting_res,
        "knapsack": knap_res,
        "dijkstra": dijk_res,
        "tsp": tsp_res,
        "pipeline": pipe_res,
    }
    out_json = os.path.join(OUT_DIR, "benchmark_metrics.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"\nSaved metrics to {out_json}")


if __name__ == "__main__":
    main()
