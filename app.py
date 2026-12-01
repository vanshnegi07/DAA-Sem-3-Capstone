"""
Dynamic Web UI Backend for Mini-Courier Planner (DAA Capstone)
==============================================================
Lightweight Python standard-library HTTP server (no external frameworks needed)
that serves frontend/ static files and exposes live JSON APIs backed by the
real algorithms in planner/.

Run:  python3 app.py
Then open: http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List
from urllib.parse import urlparse

from planner.engine import plan_all_trips, plan_single_trip
from planner.knapsack import knapsack_greedy_deadline, knapsack_greedy_ratio
from planner.models import Parcel, RoadNetwork, load_network, load_parcels
from planner.routing import held_karp_tsp, two_opt_delta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

SMALL_COORDS: Dict[str, List[float]] = {
    "PAL": [-3.6, 5.2],
    "UDY": [-1.4, 5.8],
    "CYB": [1.0, 5.6],
    "DLF": [2.9, 4.7],
    "S14": [-2.0, 3.1],
    "MGR": [0.4, 3.5],
    "GCR": [3.4, 2.2],
    "HUB": [-1.5, 0.7],
    "HUD": [1.1, 1.4],
    "SOH": [0.6, -1.3],
    "BDP": [3.3, -1.6],
    "IMT": [-2.6, -2.5],
}

PRESET_CAPS = {"small": 45, "medium": 140, "large": 420}


def _parcel_to_dict(p: Parcel) -> Dict[str, Any]:
    return {
        "parcel_id": p.parcel_id,
        "destination": p.destination,
        "weight_kg": p.weight_kg,
        "priority": p.priority,
        "deadline_hr": p.deadline_hr,
        "service_tier": p.service_tier,
        "utility": p.utility,
    }


def _network_edges(net: RoadNetwork) -> List[Dict[str, Any]]:
    edges: List[Dict[str, Any]] = []
    seen = set()
    for u in net.nodes():
        for v, w in net.neighbors(u):
            if (v, u) not in seen:
                edges.append({"source": u, "target": v, "distance_km": w})
                seen.add((u, v))
    return edges


def run_plan_payload(body: Dict[str, Any]) -> Dict[str, Any]:
    dataset = body.get("dataset", "small")
    if dataset not in PRESET_CAPS:
        dataset = "small"

    net = load_network(os.path.join(DATA_DIR, f"network_{dataset}.csv"))
    depot = str(body.get("depot", "HUB"))
    capacity_kg = int(body.get("capacity_kg", PRESET_CAPS[dataset]))
    speed_kmph = float(body.get("speed_kmph", 40.0))
    stop_minutes = float(body.get("stop_minutes", 5.0))
    apply_or_opt = bool(body.get("apply_or_opt", True))
    include_multi_trip = bool(body.get("multi_trip", True))

    custom_parcels = body.get("parcels")
    if isinstance(custom_parcels, list) and custom_parcels:
        parcels = [
            Parcel(
                parcel_id=str(item["parcel_id"]).strip(),
                destination=str(item["destination"]).strip(),
                weight_kg=max(1, int(item["weight_kg"])),
                priority=max(1, min(5, int(item["priority"]))),
                deadline_hr=max(0.5, float(item["deadline_hr"])),
                service_tier=str(item.get("service_tier", "STANDARD")).upper(),
            )
            for item in custom_parcels
        ]
    else:
        parcels = load_parcels(os.path.join(DATA_DIR, f"parcels_{dataset}.csv"))

    t0 = time.perf_counter()
    summary = plan_single_trip(
        parcels,
        net,
        depot=depot,
        capacity_kg=capacity_kg,
        speed_kmph=speed_kmph,
        service_hr_per_stop=stop_minutes / 60.0,
        apply_or_opt=apply_or_opt,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    greedy_ratio_val, greedy_ratio_items = knapsack_greedy_ratio(summary.sorted_parcels, capacity_kg)
    greedy_dl_val, greedy_dl_items = knapsack_greedy_deadline(summary.sorted_parcels, capacity_kg)
    two_opt_tour, two_opt_km = two_opt_delta(summary.dist_matrix, summary.nn_tour)

    held_karp_data = None
    if len(summary.stops) - 1 <= 11:
        hk_tour, hk_km = held_karp_tsp(summary.dist_matrix, depot, summary.stops[1:])
        held_karp_data = {"tour": hk_tour, "distance_km": round(hk_km, 2)}

    # Sample DP table columns (up to 16 evenly spaced columns so UI renders smoothly)
    step = 1 if capacity_kg <= 20 else max(1, capacity_kg // 12)
    dp_cols = list(range(0, capacity_kg + 1, step))
    if dp_cols[-1] != capacity_kg:
        dp_cols.append(capacity_kg)
    selected_ids = {p.parcel_id for p in summary.selected_parcels}

    dp_rows = []
    if len(summary.sorted_parcels) <= 30:
        for i in range(len(summary.sorted_parcels) + 1):
            label = "EMPTY" if i == 0 else summary.sorted_parcels[i - 1].parcel_id
            picked = False if i == 0 else (summary.sorted_parcels[i - 1].parcel_id in selected_ids)
            dp_rows.append(
                {
                    "label": label,
                    "selected": picked,
                    "values": [summary.dp_table[i][c] for c in dp_cols],
                }
            )

    sla_rows = []
    for p in summary.selected_parcels:
        eta = 0.0 if p.destination == depot else summary.arrival_eta_hr[p.destination]
        slack = p.deadline_hr - eta
        sla_rows.append(
            {
                "parcel_id": p.parcel_id,
                "destination": p.destination,
                "weight_kg": p.weight_kg,
                "utility": p.utility,
                "eta_hr": round(eta, 2),
                "deadline_hr": p.deadline_hr,
                "slack_hr": round(slack, 2),
                "on_time": slack >= 0,
            }
        )

    multi_trips_data = []
    if include_multi_trip:
        trips = plan_all_trips(
            parcels,
            net,
            depot=depot,
            capacity_kg=capacity_kg,
            speed_kmph=speed_kmph,
            service_hr_per_stop=stop_minutes / 60.0,
        )
        for tr in trips:
            multi_trips_data.append(
                {
                    "trip_number": tr.trip_number,
                    "parcel_ids": [p.parcel_id for p in tr.selected_parcels],
                    "parcel_count": len(tr.selected_parcels),
                    "loaded_kg": tr.loaded_weight_kg,
                    "capacity_kg": tr.capacity_kg,
                    "utility": tr.optimal_utility,
                    "stops": len(tr.stops) - 1,
                    "tour": tr.refined_tour,
                    "distance_km": round(tr.refined_distance_km, 2),
                    "duration_hr": round(tr.total_trip_hr, 2),
                    "late_count": len(tr.missed_deadlines),
                }
            )

    return {
        "dataset": dataset,
        "runtime_ms": round(elapsed_ms, 3),
        "depot": depot,
        "capacity_kg": capacity_kg,
        "hub_count": len(net.nodes()),
        "road_count": net.edge_count(),
        "coords": SMALL_COORDS if dataset == "small" else None,
        "edges": _network_edges(net) if dataset == "small" else [],
        "nodes": net.nodes(),
        "sorted_parcels": [_parcel_to_dict(p) for p in summary.sorted_parcels],
        "selected_parcels": [_parcel_to_dict(p) for p in summary.selected_parcels],
        "deferred_parcels": [_parcel_to_dict(p) for p in summary.deferred_parcels],
        "unreachable_parcels": [_parcel_to_dict(p) for p in summary.unreachable_parcels],
        "knapsack": {
            "optimal_utility": summary.optimal_utility,
            "loaded_weight_kg": summary.loaded_weight_kg,
            "greedy_ratio_utility": greedy_ratio_val,
            "greedy_ratio_ids": [p.parcel_id for p in greedy_ratio_items],
            "greedy_deadline_utility": greedy_dl_val,
            "greedy_deadline_ids": [p.parcel_id for p in greedy_dl_items],
            "dp_columns": dp_cols,
            "dp_rows": dp_rows,
        },
        "routing": {
            "stops": summary.stops,
            "dist_matrix": summary.dist_matrix if len(summary.stops) <= 20 else {},
            "nn_tour": summary.nn_tour,
            "nn_distance_km": round(summary.nn_distance_km, 2),
            "two_opt_tour": two_opt_tour,
            "two_opt_distance_km": round(two_opt_km, 2),
            "refined_tour": summary.refined_tour,
            "refined_distance_km": round(summary.refined_distance_km, 2),
            "full_road_path": summary.full_road_path,
            "held_karp": held_karp_data,
            "total_trip_hr": round(summary.total_trip_hr, 2),
            "arrival_eta_hr": {k: round(v, 2) for k, v in summary.arrival_eta_hr.items()},
        },
        "sla_rows": sla_rows,
        "multi_trips": multi_trips_data,
    }


class CourierRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: Any) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _serve_file(self, disk_path: str) -> None:
        if not os.path.isfile(disk_path):
            self.send_error(404, "File not found")
            return
        ctype, _ = mimetypes.guess_type(disk_path)
        with open(disk_path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path).path
        if parsed == "/api/health":
            self._send_json(200, {"status": "ok"})
            return
        if parsed == "/api/benchmarks":
            metrics_path = os.path.join(OUT_DIR, "benchmark_metrics.json")
            with open(metrics_path, encoding="utf-8") as f:
                self._send_json(200, json.load(f))
            return
        if parsed.startswith("/api/preset/"):
            tag = parsed.split("/api/preset/", 1)[1]
            if tag not in PRESET_CAPS:
                self._send_json(404, {"error": f"Unknown preset '{tag}'"})
                return
            parcels = load_parcels(os.path.join(DATA_DIR, f"parcels_{tag}.csv"))
            net = load_network(os.path.join(DATA_DIR, f"network_{tag}.csv"))
            self._send_json(
                200,
                {
                    "dataset": tag,
                    "default_capacity_kg": PRESET_CAPS[tag],
                    "nodes": net.nodes(),
                    "parcels": [_parcel_to_dict(p) for p in parcels],
                },
            )
            return

        rel = "index.html" if parsed in ("/", "") else parsed.lstrip("/")
        safe_path = os.path.normpath(os.path.join(FRONTEND_DIR, rel))
        if not safe_path.startswith(os.path.abspath(FRONTEND_DIR)):
            self.send_error(403, "Forbidden")
            return
        self._serve_file(safe_path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path).path
        if parsed != "/api/plan":
            self.send_error(404, "Unknown endpoint")
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
            result = run_plan_payload(body)
            self._send_json(200, result)
        except Exception as exc:
            self._send_json(400, {"error": str(exc)})

    def log_message(self, fmt: str, *args: Any) -> None:
        # Clean concise request logs
        print(f"[HTTP] {self.address_string()} - {fmt % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Mini-Courier Planner Web UI Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), CourierRequestHandler)
    print(f"Mini-Courier Planner Web UI running at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        server.server_close()


if __name__ == "__main__":
    main()
