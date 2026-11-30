"""
Mini-Courier Planner CLI -- DAA Capstone Project (ETCCDA302)
============================================================
Runs the integrated 4-stage algorithmic pipeline:
  1. Parcel Prioritization  : Stable Merge Sort (compared with Quick, Heap, Insertion)
  2. Vehicle Box Filling    : 0/1 Knapsack Dynamic Programming (vs Greedy baselines)
  3. Shortest Road Matrix   : Target-aware Binary-Heap Dijkstra
  4. Route Optimization     : Nearest-Neighbour TSP + 2-opt + Or-opt (+ Held-Karp check)

Usage:
  python3 main.py
  python3 main.py --all-trips --capacity 45
  python3 main.py --dataset medium --capacity 140 --export-json outputs/trip_plan.json
"""

from __future__ import annotations

import argparse
import json
import os
from typing import Dict

from planner.engine import plan_all_trips, plan_single_trip
from planner.knapsack import knapsack_greedy_deadline, knapsack_greedy_ratio
from planner.models import load_network, load_parcels
from planner.routing import dijkstra, held_karp_tsp, reconstruct_path, two_opt_delta
from planner.sorting import (
    heap_sort,
    insertion_sort,
    parcel_priority_key,
    quick_sort,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

DATASET_DEFAULTS: Dict[str, int] = {
    "small": 45,
    "medium": 140,
    "large": 420,
}


def print_header(title: str) -> None:
    bar = "=" * 76
    print(f"\n{bar}\n  {title}\n{bar}")


def run_demo(
    dataset: str = "small",
    capacity_kg: int | None = None,
    depot: str = "HUB",
    all_trips: bool = False,
    export_json: str | None = None,
) -> None:
    cap = capacity_kg if capacity_kg is not None else DATASET_DEFAULTS[dataset]
    parcels_path = os.path.join(DATA_DIR, f"parcels_{dataset}.csv")
    network_path = os.path.join(DATA_DIR, f"network_{dataset}.csv")

    parcels = load_parcels(parcels_path)
    network = load_network(network_path)

    print_header(
        f"MINI-COURIER PLANNER | Dataset: {dataset.upper()} "
        f"({len(parcels)} parcels, {len(network.nodes())} hubs, {network.edge_count()} roads)"
    )

    if dataset == "small":
        print("\n[PHASE 1] Incoming Parcel Manifest (arrival order):")
        print(
            f"{'ID':<7}{'Hub':<6}{'Wt(kg)':<8}{'Prio':<6}"
            f"{'Deadline':<10}{'Tier':<10}{'Utility'}"
        )
        for p in parcels:
            print(
                f"{p.parcel_id:<7}{p.destination:<6}{p.weight_kg:<8}"
                f"{p.priority:<6}{p.deadline_hr:<10.1f}{p.service_tier:<10}{p.utility}"
            )

    summary = plan_single_trip(parcels, network, depot=depot, capacity_kg=cap)

    # Phase 2a report
    print(f"\n[PHASE 2a] Parcel Prioritization via Merge Sort (stable, O(n log n))")
    if dataset == "small":
        print(
            f"{'Rank':<6}{'ID':<7}{'Hub':<6}{'Wt(kg)':<8}{'Prio':<6}"
            f"{'Deadline':<10}{'Tier':<10}{'Utility'}"
        )
        for idx, p in enumerate(summary.sorted_parcels, 1):
            print(
                f"{idx:<6}{p.parcel_id:<7}{p.destination:<6}{p.weight_kg:<8}"
                f"{p.priority:<6}{p.deadline_hr:<10.1f}{p.service_tier:<10}{p.utility}"
            )

    key_seq = lambda seq: [parcel_priority_key(x) for x in seq]
    assert (
        key_seq(summary.sorted_parcels)
        == key_seq(quick_sort(parcels))
        == key_seq(heap_sort(parcels))
        == key_seq(insertion_sort(parcels))
    ), "Sorting algorithm mismatch detected!"
    print(
        "  -> Key order verified identical across Merge, 3-Way Quick, Heap, and Insertion Sort."
    )

    # Phase 2b report
    print(f"\n[PHASE 2b] 0/1 Knapsack Dynamic Programming (capacity = {cap} kg)")
    if dataset == "small":
        cols = list(range(0, cap + 1, 5))
        print("  DP Table Snapshot (capacity step = 5 kg):")
        print("           " + "".join(f"{c:>5}" for c in cols))
        for i in range(len(summary.sorted_parcels) + 1):
            label = "EMPTY" if i == 0 else summary.sorted_parcels[i - 1].parcel_id
            print(f"  {label:<9}" + "".join(f"{summary.dp_table[i][c]:>5}" for c in cols))

    greedy_ratio_val, _ = knapsack_greedy_ratio(summary.sorted_parcels, cap)
    greedy_dl_val, _ = knapsack_greedy_deadline(summary.sorted_parcels, cap)
    print(f"\n  Optimal Utility (DP)      : {summary.optimal_utility}")
    print(
        f"  Greedy (Utility/Weight)   : {greedy_ratio_val} "
        f"(DP gain: +{summary.optimal_utility - greedy_ratio_val})"
    )
    print(
        f"  Greedy (Earliest Deadline): {greedy_dl_val} "
        f"(DP gain: +{summary.optimal_utility - greedy_dl_val})"
    )
    print(
        f"  Selected Parcels ({len(summary.selected_parcels)})    : "
        f"{[p.parcel_id for p in summary.selected_parcels]}"
    )
    print(f"  Vehicle Weight Loaded     : {summary.loaded_weight_kg} / {cap} kg")

    # Phase 3a report
    print("\n[PHASE 3a] Dijkstra Shortest-Path Distance Matrix (km)")
    stops = summary.stops
    if len(stops) <= 15:
        print("        " + "".join(f"{s:>7}" for s in stops))
        for u in stops:
            print(f"  {u:<6}" + "".join(f"{summary.dist_matrix[u][v]:>7.1f}" for v in stops))
        print("\n  Shortest Paths from HUB:")
        _, full_prev = dijkstra(network, depot)
        for s in stops[1:]:
            road = " -> ".join(reconstruct_path(full_prev, depot, s))
            print(f"    {depot} -> {s:<4}: {road:<30} ({summary.dist_matrix[depot][s]:.1f} km)")
    else:
        print(f"  Built {len(stops)}x{len(stops)} shortest-path matrix across active delivery hubs.")

    # Phase 3b + Phase 4 report
    print("\n[PHASE 3b] Nearest-Neighbour TSP Approximation")
    print(f"  NN Stop Tour     : {' -> '.join(summary.nn_tour)}")
    print(f"  NN Total Distance: {summary.nn_distance_km:.1f} km")

    two_opt_tour, two_opt_dist = two_opt_delta(summary.dist_matrix, summary.nn_tour)
    print("\n[PHASE 4] Route Local-Search Refinement (2-opt + Or-opt)")
    print(f"  After 2-opt      : {' -> '.join(two_opt_tour)} ({two_opt_dist:.1f} km)")
    print(
        f"  After 2-opt+OrOpt: {' -> '.join(summary.refined_tour)} "
        f"({summary.refined_distance_km:.1f} km)"
    )

    if len(stops) - 1 <= 12:
        opt_tour, opt_dist = held_karp_tsp(summary.dist_matrix, depot, stops[1:])
        print(
            f"  Held-Karp Exact  : {' -> '.join(opt_tour)} ({opt_dist:.1f} km) "
            f"[NN gap: +{(summary.nn_distance_km - opt_dist):.1f} km, "
            f"Refined ratio: {summary.refined_distance_km / opt_dist:.3f}]"
        )

    print(f"\n  Expanded Road Path : {' -> '.join(summary.full_road_path)}")
    print(f"  Estimated Trip Time: {summary.total_trip_hr:.2f} hr (40 km/h + 5 min/stop)")

    print("\n  Delivery SLA Check (ETA vs Deadline):")
    for p in summary.selected_parcels:
        eta = 0.0 if p.destination == depot else summary.arrival_eta_hr[p.destination]
        slack = p.deadline_hr - eta
        status = "ON TIME" if slack >= 0 else "LATE"
        print(
            f"    {p.parcel_id} @ {p.destination:<4} | ETA {eta:5.2f}h / "
            f"DL {p.deadline_hr:4.1f}h | slack {slack:+5.2f}h [{status}]"
        )

    deferred_ids = [p.parcel_id for p in summary.deferred_parcels]
    print(f"\n  Deferred for Next Trip ({len(deferred_ids)}): {deferred_ids}")

    if all_trips:
        print_header("MULTI-TRIP DISPATCH SCHEDULE (ALL REMAINING PARCELS)")
        trips = plan_all_trips(parcels, network, depot=depot, capacity_kg=cap)
        for tr in trips:
            print(
                f"  Trip #{tr.trip_number}: {len(tr.selected_parcels):>2} parcels "
                f"({tr.loaded_weight_kg:>3}/{cap} kg, utility {tr.optimal_utility:>4}) | "
                f"{len(tr.stops) - 1:>2} stops | {tr.refined_distance_km:6.1f} km | "
                f"{tr.total_trip_hr:5.2f}h | late={len(tr.missed_deadlines)}"
            )

    if export_json:
        os.makedirs(os.path.dirname(os.path.abspath(export_json)), exist_ok=True)
        payload = {
            "dataset": dataset,
            "capacity_kg": cap,
            "depot": depot,
            "optimal_utility": summary.optimal_utility,
            "loaded_weight_kg": summary.loaded_weight_kg,
            "selected_parcels": [p.parcel_id for p in summary.selected_parcels],
            "deferred_parcels": deferred_ids,
            "nn_tour": summary.nn_tour,
            "nn_distance_km": summary.nn_distance_km,
            "refined_tour": summary.refined_tour,
            "refined_distance_km": summary.refined_distance_km,
            "full_road_path": summary.full_road_path,
            "total_trip_hr": round(summary.total_trip_hr, 3),
            "missed_deadlines": summary.missed_deadlines,
        }
        with open(export_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        print(f"\n  Exported trip summary to {export_json}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Mini-Courier Planner (DAA Capstone)")
    parser.add_argument(
        "--dataset",
        choices=["small", "medium", "large"],
        default="small",
        help="Dataset size to load from data/",
    )
    parser.add_argument(
        "--capacity",
        type=int,
        default=None,
        help="Override vehicle weight capacity in kg",
    )
    parser.add_argument(
        "--all-trips",
        action="store_true",
        help="Simulate sequential trips until all fitting parcels are dispatched",
    )
    parser.add_argument(
        "--export-json",
        type=str,
        default=None,
        help="Optional path to export JSON trip plan",
    )
    args = parser.parse_args()
    run_demo(
        dataset=args.dataset,
        capacity_kg=args.capacity,
        all_trips=args.all_trips,
        export_json=args.export_json,
    )


if __name__ == "__main__":
    main()
