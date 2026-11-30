"""
Visual Asset Generator for Mini-Courier Planner
===============================================
Reads outputs/benchmark_metrics.json and runs the small sample scenario to
generate publication-grade diagrams, benchmark charts, and terminal captures.

Run:  python3 visuals.py
"""

from __future__ import annotations

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont

from planner.engine import plan_single_trip
from planner.models import load_network, load_parcels

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(OUT_DIR, exist_ok=True)

PALETTE = {
    "teal": "#0f766e",
    "indigo": "#3730a3",
    "amber": "#d97706",
    "coral": "#e11d48",
    "slate": "#475569",
    "sky": "#0284c7",
}


def draw_architecture_diagram() -> None:
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")

    stages = [
        (0.4, 3.2, 2.2, 1.8, "#e0f2fe", "#0369a1", "1. Input Manifest", "parcels.csv\nnetwork.csv\n15 parcels, 12 hubs"),
        (3.1, 3.2, 2.3, 1.8, "#fef3c7", "#b45309", "2. Merge Sort", "Key: (deadline, -prio)\nStable O(n log n)\nTies kept in order"),
        (5.9, 3.2, 2.5, 1.8, "#ffe4e6", "#be123c", "3. 0/1 Knapsack DP", "2D DP + Traceback\nMax utility <= W\nTime/Space: O(nW)"),
        (8.9, 3.2, 2.7, 1.8, "#dcfce7", "#15803d", "4. Dijkstra Matrix", "Binary min-heap\n(k+1)x(k+1) matrix\nO((V+E) log V) / src"),
    ]

    for x, y, w, h, fc, ec, title, desc in stages:
        ax.add_patch(
            FancyBboxPatch(
                (x, y), w, h,
                boxstyle="round,pad=0.06,rounding_size=0.18",
                fc=fc, ec=ec, lw=1.8,
            )
        )
        ax.text(x + w / 2, y + h - 0.38, title, ha="center", va="center",
                fontsize=10.5, fontweight="bold", color="#0f172a")
        ax.text(x + w / 2, y + 0.68, desc, ha="center", va="center",
                fontsize=8.6, color="#334155", linespacing=1.35)

    # Top horizontal arrows
    for (x1, w1), (x2, _) in zip([(0.4, 2.2), (3.1, 2.3), (5.9, 2.5)], [(3.1, 2.3), (5.9, 2.5), (8.9, 2.7)]):
        ax.add_patch(
            FancyArrowPatch((x1 + w1 + 0.06, 4.1), (x2 - 0.06, 4.1),
                            arrowstyle="-|>", mutation_scale=15, lw=1.8, color="#334155")
        )

    # Bottom row (TSP + Output)
    bottom_boxes = [
        (6.4, 0.6, 5.2, 1.7, "#ede9fe", "#6d28d9",
         "5. Nearest-Neighbour TSP + 2-opt & Or-opt",
         "Constructive tour O(k^2) -> O(1) delta 2-opt + 1-node Or-opt\nVerified against Held-Karp exact DP (O(k^2 2^k))"),
        (0.4, 0.6, 5.2, 1.7, "#f1f5f9", "#334155",
         "6. Dispatch Plan, SLA Check & Multi-Trip Queue",
         "Road-by-road route expansion, ETA vs Deadline slack,\nand deferred parcel scheduling for subsequent trips"),
    ]
    for x, y, w, h, fc, ec, title, desc in bottom_boxes:
        ax.add_patch(
            FancyBboxPatch(
                (x, y), w, h,
                boxstyle="round,pad=0.06,rounding_size=0.18",
                fc=fc, ec=ec, lw=1.8,
            )
        )
        ax.text(x + w / 2, y + h - 0.38, title, ha="center", va="center",
                fontsize=10.5, fontweight="bold", color="#0f172a")
        ax.text(x + w / 2, y + 0.62, desc, ha="center", va="center",
                fontsize=8.6, color="#334155", linespacing=1.35)

    # Arrow from Stage 4 down to Stage 5, and Stage 5 left to Stage 6
    ax.add_patch(
        FancyArrowPatch((10.25, 3.12), (10.25, 2.38),
                        arrowstyle="-|>", mutation_scale=15, lw=1.8, color="#334155")
    )
    ax.add_patch(
        FancyArrowPatch((6.32, 1.45), (5.68, 1.45),
                        arrowstyle="-|>", mutation_scale=15, lw=1.8, color="#334155")
    )

    ax.set_title("Mini-Courier Planner: End-to-End Algorithmic Architecture",
                 fontsize=13, fontweight="bold", pad=10, color="#0f172a")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig_architecture.png"), dpi=180)
    plt.close()


def draw_route_map() -> None:
    net = load_network(os.path.join(DATA_DIR, "network_small.csv"))
    parcels = load_parcels(os.path.join(DATA_DIR, "parcels_small.csv"))
    trip = plan_single_trip(parcels, net, depot="HUB", capacity_kg=45)

    # Clean geographic-style coordinates for the 12 Gurugram hubs
    coords = {
        "PAL": (-3.6, 5.2),
        "UDY": (-1.4, 5.8),
        "CYB": (1.0, 5.6),
        "DLF": (2.9, 4.7),
        "S14": (-2.0, 3.1),
        "MGR": (0.4, 3.5),
        "GCR": (3.4, 2.2),
        "HUB": (-1.5, 0.7),
        "HUD": (1.1, 1.4),
        "SOH": (0.6, -1.3),
        "BDP": (3.3, -1.6),
        "IMT": (-2.6, -2.5),
    }

    delivery_stops = set(trip.refined_tour) - {"HUB"}
    route_edges = list(zip(trip.full_road_path, trip.full_road_path[1:]))

    fig, ax = plt.subplots(figsize=(9.2, 6.8))
    drawn = set()
    for u in net.nodes():
        for v, w in net.neighbors(u):
            if (v, u) in drawn:
                continue
            drawn.add((u, v))
            x1, y1 = coords[u]
            x2, y2 = coords[v]
            ax.plot([x1, x2], [y1, y2], color="#cbd5e1", lw=1.5, zorder=1)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx, my, f"{w:g}", fontsize=8, color="#475569", ha="center", va="center",
                    bbox=dict(fc="white", ec="none", pad=0.8), zorder=2)

    for step_idx, (u, v) in enumerate(route_edges, 1):
        ax.add_patch(
            FancyArrowPatch(
                coords[u], coords[v],
                arrowstyle="-|>", mutation_scale=16, lw=2.5,
                color=PALETTE["coral"], shrinkA=16, shrinkB=16,
                connectionstyle="arc3,rad=0.11", zorder=3,
            )
        )
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        # Offset leg number slightly off midpoint
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5 or 1.0
        nx, ny = -dy / norm * 0.28, dx / norm * 0.28
        ax.text((x1 + x2) / 2 + nx, (y1 + y2) / 2 + ny, f"#{step_idx}",
                fontsize=7.5, fontweight="bold", color=PALETTE["coral"],
                ha="center", va="center", zorder=6)

    for node, (x, y) in coords.items():
        if node == "HUB":
            color = "#10b981"
        elif node in delivery_stops:
            color = "#f59e0b"
        else:
            color = "#e2e8f0"
        ax.scatter(x, y, s=780, color=color, edgecolor="#0f172a", linewidth=1.4, zorder=4)
        ax.text(x, y, node, ha="center", va="center", fontweight="bold", fontsize=9.5, color="#0f172a", zorder=5)

    ax.scatter([], [], s=160, color="#10b981", edgecolor="#0f172a", label="Central Depot (HUB)")
    ax.scatter([], [], s=160, color="#f59e0b", edgecolor="#0f172a", label="Active Delivery Stop")
    ax.scatter([], [], s=160, color="#e2e8f0", edgecolor="#0f172a", label="Transit / Unvisited Hub")
    ax.plot([], [], color=PALETTE["coral"], lw=2.5, label="Optimized Road Route")

    ax.set_title(
        f"Trip #1 Delivery Network & Optimal Route ({trip.refined_distance_km:.1f} km)\n"
        + " -> ".join(trip.full_road_path),
        fontsize=10.5, fontweight="bold", pad=12, color="#0f172a",
    )
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.02),
        ncol=2,
        frameon=True,
        facecolor="white",
        edgecolor="#cbd5e1",
        fontsize=9,
    )
    ax.axis("off")
    ax.set_aspect("equal")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig_route_map.png"), dpi=180, bbox_inches="tight")
    plt.close()


def draw_benchmark_charts(metrics: dict) -> None:
    # 1. Sorting chart
    s = metrics["sorting"]
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    colors = [PALETTE["teal"], PALETTE["indigo"], PALETTE["amber"], PALETTE["coral"], PALETTE["slate"]]
    for (name, vals), col in zip(s["series_ms"].items(), colors):
        ax.plot(s["sizes"], vals, marker="o", lw=2.1, label=name, color=col)
    ax.set_yscale("log")
    ax.set_title("Parcel Prioritization: Sorting Runtime vs Input Size (n)", fontweight="bold")
    ax.set_xlabel("Number of Parcels (n)")
    ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.3)
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "chart_sorting.png"), dpi=170)
    plt.close()

    # 2. Knapsack dual panel (Runtime + Optimality Gap)
    k = metrics["knapsack"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))
    k_cols = [PALETTE["teal"], PALETTE["coral"], PALETTE["indigo"], PALETTE["amber"]]
    for (name, vals), col in zip(k["series_ms"].items(), k_cols):
        ax1.plot(k["sizes"], vals, marker="o", lw=2.0, label=name, color=col)
    ax1.set_yscale("log")
    ax1.set_title(f"0/1 Knapsack Runtime (W = {k['capacity_kg']} kg)", fontweight="bold")
    ax1.set_xlabel("Number of Parcels (n)")
    ax1.set_ylabel("Runtime (ms, log scale)")
    ax1.grid(alpha=0.3)
    ax1.legend(fontsize=8.5)

    from planner.knapsack import (
        knapsack_dp_1d,
        knapsack_greedy_deadline,
        knapsack_greedy_ratio,
    )
    from planner.sorting import merge_sort

    small_sorted = merge_sort(load_parcels(os.path.join(DATA_DIR, "parcels_small.csv")))
    caps = [20, 30, 40, 45, 55, 65]
    dp_u = [knapsack_dp_1d(small_sorted, c) for c in caps]
    gr_u = [knapsack_greedy_ratio(small_sorted, c)[0] for c in caps]
    gd_u = [knapsack_greedy_deadline(small_sorted, c)[0] for c in caps]
    x_pos = range(len(caps))
    w = 0.26
    ax2.bar([p - w for p in x_pos], dp_u, width=w, color=PALETTE["teal"], label="0/1 Knapsack DP (Exact)")
    ax2.bar(list(x_pos), gr_u, width=w, color=PALETTE["amber"], label="Greedy (Utility/Weight)")
    ax2.bar([p + w for p in x_pos], gd_u, width=w, color=PALETTE["coral"], label="Greedy (Earliest Deadline)")
    ax2.set_xticks(list(x_pos))
    ax2.set_xticklabels([f"{c} kg" for c in caps])
    ax2.set_title("Optimality Comparison on Small Manifest", fontweight="bold")
    ax2.set_xlabel("Vehicle Capacity (W)")
    ax2.set_ylabel("Total Utility Achieved")
    ax2.grid(axis="y", alpha=0.3)
    ax2.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "chart_knapsack.png"), dpi=170)
    plt.close()

    # 3. Dijkstra + TSP Runtime & Route Quality
    d = metrics["dijkstra"]
    t = metrics["tsp"]
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.5, 4.3))

    ax1.plot(d["vertices"], d["full_ms"], marker="o", lw=2.1, color=PALETTE["indigo"], label="Full-Graph Dijkstra")
    ax1.plot(d["vertices"], d["early_exit_20_ms"], marker="s", lw=2.1, color=PALETTE["teal"], label="Early-Stop (20 stops)")
    ax1.set_title("Dijkstra Runtime vs Graph Size", fontweight="bold")
    ax1.set_xlabel("Hubs / Vertices (V)")
    ax1.set_ylabel("Runtime (ms)")
    ax1.grid(alpha=0.3)
    ax1.legend(fontsize=8.5)

    ax2.plot(t["k_stops"], t["nn_ms"], marker="o", lw=2, color=PALETTE["sky"], label="Nearest-Neighbour")
    ax2.plot(t["k_stops"], t["two_opt_naive_ms"], marker="o", lw=2, color=PALETTE["coral"], label="2-opt Naive O(k^3)")
    ax2.plot(t["k_stops"], t["two_opt_delta_ms"], marker="o", lw=2, color=PALETTE["teal"], label="2-opt Delta O(k^2)")
    ax2.plot(t["k_stops"], t["two_opt_plus_oropt_ms"], marker="s", lw=2, color=PALETTE["indigo"], label="2-opt + Or-opt")
    ax2.set_yscale("log")
    ax2.set_title("TSP Heuristic Runtime vs Stops", fontweight="bold")
    ax2.set_xlabel("Delivery Stops (k)")
    ax2.set_ylabel("Runtime (ms, log scale)")
    ax2.grid(alpha=0.3)
    ax2.legend(fontsize=8)

    ax3.plot(t["k_stops"], t["nn_km"], marker="o", lw=2, color=PALETTE["coral"], label="Nearest-Neighbour")
    ax3.plot(t["k_stops"], t["two_opt_km"], marker="o", lw=2, color=PALETTE["amber"], label="NN + 2-opt")
    ax3.plot(t["k_stops"], t["or_opt_km"], marker="s", lw=2, color=PALETTE["teal"], label="NN + 2-opt + Or-opt")
    ax3.set_title("Tour Distance vs Stops (Quality)", fontweight="bold")
    ax3.set_xlabel("Delivery Stops (k)")
    ax3.set_ylabel("Total Route Distance (km)")
    ax3.grid(alpha=0.3)
    ax3.legend(fontsize=8.5)

    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "chart_dijkstra_tsp.png"), dpi=170)
    plt.close()

    # 4. Pipeline Stacked Breakdown
    rows = metrics["pipeline"]
    labels = [f"{r['dataset'].capitalize()}\n({r['parcels']}p, {r['hubs']}h)" for r in rows]
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    bottom = [0.0] * len(rows)
    stages = [
        ("sort_ms", "Merge Sort", PALETTE["sky"]),
        ("knapsack_ms", "0/1 Knapsack DP", PALETTE["amber"]),
        ("dijkstra_early_ms", "Dijkstra Matrix", PALETTE["teal"]),
        ("nn_tsp_ms", "Nearest-Neighbour TSP", PALETTE["indigo"]),
        ("refined_opt_ms", "2-opt + Or-opt (Fast)", PALETTE["coral"]),
    ]
    for key, label, col in stages:
        vals = [r[key] for r in rows]
        ax.bar(labels, vals, bottom=bottom, label=label, color=col, width=0.48)
        bottom = [b + v for b, v in zip(bottom, vals)]
    for idx, total in enumerate(bottom):
        ax.text(idx, total + 1.8, f"{total:.1f} ms", ha="center", va="bottom", fontweight="bold", fontsize=9)
    ax.set_ylabel("Runtime (ms)")
    ax.set_title("End-to-End Optimized Pipeline Breakdown by Stage", fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.5)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "chart_pipeline_breakdown.png"), dpi=170)
    plt.close()


def render_terminal_capture(lines: list[str], out_name: str, window_title: str) -> None:
    font_path = "/System/Library/Fonts/Menlo.ttc"
    font = ImageFont.truetype(font_path, 14)
    line_h = 20
    pad = 16
    header_h = 34
    max_w = max((int(font.getlength(line)) for line in lines), default=400) + 2 * pad
    width = max(max_w, 720)
    height = header_h + pad + line_h * len(lines)

    img = Image.new("RGB", (width, height), "#0f172a")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, header_h - 4], fill="#1e293b")
    for idx, dot in enumerate(["#ef4444", "#f59e0b", "#10b981"]):
        draw.ellipse([14 + idx * 20, 9, 25 + idx * 20, 20], fill=dot)
    draw.text((88, 7), window_title, font=font, fill="#cbd5e1")

    for idx, line in enumerate(lines):
        col = "#e2e8f0"
        if line.startswith("[PHASE") or line.startswith("===") or line.strip().startswith("MINI-COURIER"):
            col = "#38bdf8"
        elif "[ON TIME]" in line or "ok" in line.lower() or "verified" in line.lower() or line.startswith("OK"):
            col = "#34d399"
        elif "[LATE]" in line or "FAIL" in line:
            col = "#fb7185"
        draw.text((pad, header_h + idx * line_h), line, font=font, fill=col)

    img.save(os.path.join(OUT_DIR, out_name))


def generate_terminal_screenshots() -> None:
    with open(os.path.join(OUT_DIR, "sample_run.txt"), encoding="utf-8") as f:
        sample_lines = f.read().strip("\n").splitlines()

    i_p2b = next(i for i, l in enumerate(sample_lines) if l.startswith("[PHASE 2b]"))
    i_p3a = next(i for i, l in enumerate(sample_lines) if l.startswith("[PHASE 3a]"))
    render_terminal_capture(sample_lines[:i_p2b], "screen_1_manifest_sort.png", "python3 main.py  (Phase 1 & 2a)")
    render_terminal_capture(sample_lines[i_p2b:i_p3a], "screen_2_knapsack.png", "python3 main.py  (Phase 2b DP)")
    render_terminal_capture(sample_lines[i_p3a:], "screen_3_routing_sla.png", "python3 main.py  (Phase 3, 4 & Multi-Trip)")

    with open(os.path.join(OUT_DIR, "test_run.txt"), encoding="utf-8") as f:
        test_lines = f.read().strip("\n").splitlines()
    render_terminal_capture(test_lines, "screen_4_tests.png", "python3 tests.py  (13/13 Unit Tests)")

    with open(os.path.join(OUT_DIR, "benchmark_run.txt"), encoding="utf-8") as f:
        bench_lines = f.read().strip("\n").splitlines()
    render_terminal_capture(bench_lines, "screen_5_benchmarks.png", "python3 benchmarks.py  (Runtime Profiling)")


def main() -> None:
    with open(os.path.join(OUT_DIR, "benchmark_metrics.json"), encoding="utf-8") as f:
        metrics = json.load(f)
    draw_architecture_diagram()
    draw_route_map()
    draw_benchmark_charts(metrics)
    generate_terminal_screenshots()
    print("Generated all diagrams, charts, and terminal screenshots in outputs/")


if __name__ == "__main__":
    main()
