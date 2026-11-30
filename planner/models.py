"""Data models and CSV I/O for the Mini-Courier Planner."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from typing import Dict, List, Tuple


INF = float("inf")


@dataclass(frozen=True)
class Parcel:
    """Represents a single customer parcel waiting at the courier hub."""

    parcel_id: str
    destination: str
    weight_kg: int
    priority: int          # 1 (lowest) .. 5 (highest)
    deadline_hr: float     # hours from dispatch time
    service_tier: str = "STANDARD"  # "EXPRESS" or "STANDARD"

    @property
    def utility(self) -> int:
        """Integer utility score used as the 0/1 Knapsack value.

        Combines customer priority, deadline urgency, and service tier bonus:
          utility = priority * 15 + urgency_bonus + tier_bonus
        where urgency_bonus = max(0, round((16 - deadline_hr) * 2))
        and tier_bonus = 10 for EXPRESS parcels, 0 for STANDARD.
        """
        urgency_bonus = max(0, int(round((16.0 - self.deadline_hr) * 2)))
        tier_bonus = 10 if self.service_tier.upper() == "EXPRESS" else 0
        return self.priority * 15 + urgency_bonus + tier_bonus


class RoadNetwork:
    """Undirected weighted graph stored as an adjacency list."""

    def __init__(self) -> None:
        self.adj: Dict[str, List[Tuple[str, float]]] = {}

    def add_road(self, u: str, v: str, distance_km: float) -> None:
        if distance_km < 0:
            raise ValueError(f"Road weight must be non-negative, got {distance_km}")
        self.adj.setdefault(u, []).append((v, float(distance_km)))
        self.adj.setdefault(v, []).append((u, float(distance_km)))

    def nodes(self) -> List[str]:
        return list(self.adj.keys())

    def neighbors(self, node: str) -> List[Tuple[str, float]]:
        return self.adj.get(node, [])

    def edge_count(self) -> int:
        return sum(len(nbrs) for nbrs in self.adj.values()) // 2

    def __contains__(self, node: str) -> bool:
        return node in self.adj


@dataclass
class TripSummary:
    """Holds all intermediate and final artifacts for one courier trip."""

    trip_number: int
    depot: str
    capacity_kg: int
    sorted_parcels: List[Parcel]
    dp_table: List[List[int]]
    optimal_utility: int
    selected_parcels: List[Parcel]
    deferred_parcels: List[Parcel]
    unreachable_parcels: List[Parcel]
    stops: List[str]
    dist_matrix: Dict[str, Dict[str, float]]
    prev_maps: Dict[str, Dict[str, str | None]]
    nn_tour: List[str]
    nn_distance_km: float
    refined_tour: List[str]
    refined_distance_km: float
    full_road_path: List[str]
    arrival_eta_hr: Dict[str, float] = field(default_factory=dict)
    missed_deadlines: List[Tuple[str, str, float, float]] = field(default_factory=list)
    total_trip_hr: float = 0.0

    @property
    def loaded_weight_kg(self) -> int:
        return sum(p.weight_kg for p in self.selected_parcels)


def load_parcels(csv_path: str) -> List[Parcel]:
    """Read parcel records from a CSV file."""
    parcels: List[Parcel] = []
    with open(csv_path, mode="r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            parcels.append(
                Parcel(
                    parcel_id=row["parcel_id"].strip(),
                    destination=row["destination"].strip(),
                    weight_kg=int(row["weight_kg"]),
                    priority=int(row["priority"]),
                    deadline_hr=float(row["deadline_hr"]),
                    service_tier=row.get("service_tier", "STANDARD").strip() or "STANDARD",
                )
            )
    return parcels


def load_network(csv_path: str) -> RoadNetwork:
    """Read undirected road segments from a CSV file into a RoadNetwork."""
    net = RoadNetwork()
    with open(csv_path, mode="r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            net.add_road(
                row["source"].strip(),
                row["target"].strip(),
                float(row["distance_km"]),
            )
    return net
