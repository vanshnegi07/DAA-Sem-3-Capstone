"""End-to-end courier planning orchestrator (single-trip and multi-trip)."""

from __future__ import annotations

from typing import Dict, List, Tuple

from .knapsack import knapsack_dp_2d
from .models import INF, Parcel, RoadNetwork, TripSummary
from .routing import (
    build_distance_matrix,
    dijkstra,
    expand_full_route,
    nearest_neighbour_tsp,
    or_opt_relocate,
    two_opt_delta,
)
from .sorting import merge_sort


def plan_single_trip(
    parcels: List[Parcel],
    network: RoadNetwork,
    depot: str = "HUB",
    capacity_kg: int = 45,
    speed_kmph: float = 40.0,
    service_hr_per_stop: float = 5.0 / 60.0,
    trip_number: int = 1,
    apply_or_opt: bool = True,
) -> TripSummary:
    """Execute the full 4-stage algorithmic pipeline for one vehicle trip."""
    if depot not in network:
        raise ValueError(f"Depot '{depot}' does not exist in road network.")

    # Phase 2a: Prioritise parcels stably by (deadline, -priority, tier)
    sorted_parcels = merge_sort(parcels)

    # Guard against disconnected stops or overweight parcels before knapsack
    depot_dists, _ = dijkstra(network, depot)
    unreachable: List[Parcel] = []
    overweight: List[Parcel] = []
    eligible: List[Parcel] = []
    for p in sorted_parcels:
        if p.destination not in network or depot_dists.get(p.destination, INF) == INF:
            unreachable.append(p)
        elif p.weight_kg > capacity_kg:
            overweight.append(p)
        else:
            eligible.append(p)

    # Phase 2b: 0/1 Knapsack DP on eligible parcels
    best_val, selected, dp_table = knapsack_dp_2d(eligible, capacity_kg)
    selected_ids = {p.parcel_id for p in selected}
    deferred = [p for p in eligible if p.parcel_id not in selected_ids] + overweight

    # Phase 3a: Build pairwise shortest-path distance matrix using target-aware Dijkstra
    unique_stops = sorted({p.destination for p in selected if p.destination != depot})
    nodes = [depot] + unique_stops
    dist_matrix, prev_maps = build_distance_matrix(network, nodes, early_stop=True)

    # Phase 3b: Nearest-Neighbour TSP + Phase 4 local-search refinement
    nn_tour, nn_dist = nearest_neighbour_tsp(dist_matrix, depot, unique_stops)
    refined_tour, refined_dist = two_opt_delta(dist_matrix, nn_tour)
    if apply_or_opt:
        refined_tour, refined_dist = or_opt_relocate(dist_matrix, refined_tour)

    full_path = expand_full_route(prev_maps, refined_tour)

    # Phase 4 / Operational SLA check: compute ETA at every delivery stop
    arrival_eta: Dict[str, float] = {}
    elapsed = 0.0
    for u, v in zip(refined_tour, refined_tour[1:]):
        elapsed += dist_matrix[u][v] / speed_kmph
        if v != depot:
            arrival_eta[v] = elapsed
            elapsed += service_hr_per_stop

    missed: List[Tuple[str, str, float, float]] = []
    for p in selected:
        eta = 0.0 if p.destination == depot else arrival_eta[p.destination]
        if eta > p.deadline_hr:
            missed.append((p.parcel_id, p.destination, round(eta, 2), p.deadline_hr))

    return TripSummary(
        trip_number=trip_number,
        depot=depot,
        capacity_kg=capacity_kg,
        sorted_parcels=sorted_parcels,
        dp_table=dp_table,
        optimal_utility=best_val,
        selected_parcels=selected,
        deferred_parcels=deferred,
        unreachable_parcels=unreachable,
        stops=nodes,
        dist_matrix=dist_matrix,
        prev_maps=prev_maps,
        nn_tour=nn_tour,
        nn_distance_km=nn_dist,
        refined_tour=refined_tour,
        refined_distance_km=refined_dist,
        full_road_path=full_path,
        arrival_eta_hr=arrival_eta,
        missed_deadlines=missed,
        total_trip_hr=elapsed,
    )


def plan_all_trips(
    parcels: List[Parcel],
    network: RoadNetwork,
    depot: str = "HUB",
    capacity_kg: int = 45,
    speed_kmph: float = 40.0,
    service_hr_per_stop: float = 5.0 / 60.0,
) -> List[TripSummary]:
    """Repeatedly schedule trips until no more fitting parcels remain."""
    trips: List[TripSummary] = []
    remaining = list(parcels)
    trip_no = 1

    while remaining:
        summary = plan_single_trip(
            remaining,
            network,
            depot=depot,
            capacity_kg=capacity_kg,
            speed_kmph=speed_kmph,
            service_hr_per_stop=service_hr_per_stop,
            trip_number=trip_no,
        )
        if not summary.selected_parcels:
            break
        trips.append(summary)
        remaining = [
            p for p in summary.deferred_parcels if p.weight_kg <= capacity_kg
        ]
        trip_no += 1

    return trips
