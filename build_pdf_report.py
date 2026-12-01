"""
HTML + Headless Chrome PDF Report Builder
========================================
Generates DAA_Capstone_Report_Vansh_Negi.pdf with crisp typography, tables,
embedded diagrams/charts/terminal screenshots, and source-code appendices.

Run:  python3 build_pdf_report.py
"""

from __future__ import annotations

import base64
import html
import json
import os
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "outputs")
PDF_PATH = os.path.join(BASE_DIR, "DAA_Capstone_Report_Vansh_Negi.pdf")
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def img_tag(filename: str, caption: str, max_w: str = "92%") -> str:
    path = os.path.join(OUT_DIR, filename)
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return (
        f'<figure style="text-align:center; margin:14px auto; break-inside:avoid;">'
        f'<img src="data:image/png;base64,{b64}" style="max-width:{max_w}; height:auto; border:1px solid #e2e8f0; border-radius:6px;" />'
        f'<figcaption style="font-size:9.5pt; color:#475569; font-style:italic; margin-top:5px;">{html.escape(caption)}</figcaption>'
        f'</figure>'
    )


def make_table(headers: list[str], rows: list[list[str]]) -> str:
    ths = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    trs = []
    for r in rows:
        tds = "".join(f"<td>{html.escape(str(c))}</td>" for c in r)
        trs.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>"


def code_block(title: str, rel_path: str) -> str:
    with open(os.path.join(BASE_DIR, rel_path), encoding="utf-8") as f:
        src = html.escape(f.read())
    return (
        f'<div class="appendix-file">'
        f'<h3>{html.escape(title)}</h3>'
        f'<pre><code>{src}</code></pre>'
        f'</div>'
    )


def build_html() -> str:
    with open(os.path.join(OUT_DIR, "benchmark_metrics.json"), encoding="utf-8") as f:
        metrics = json.load(f)

    s_data = metrics["sorting"]
    s_rows = [[name] + [f"{v:.3f}" for v in vals] for name, vals in s_data["series_ms"].items()]
    k_data = metrics["knapsack"]
    k_rows = [[name] + [f"{v:.3f}" for v in vals] for name, vals in k_data["series_ms"].items()]
    p_rows = [
        [
            r["dataset"], str(r["parcels"]), str(r["hubs"]), f"{r['chosen']}/{r['stops']}",
            f"{r['sort_ms']:.3f}", f"{r['knapsack_ms']:.3f}", f"{r['dijkstra_full_ms']:.3f}",
            f"{r['nn_tsp_ms']:.3f}", f"{r['two_opt_naive_ms']:.3f}", f"{r['refined_opt_ms']:.3f}",
            f"{r['nn_km']:.1f} -> {r['refined_km']:.1f}",
        ]
        for r in metrics["pipeline"]
    ]

    meta_tbl = make_table(
        ["Field", "Details"],
        [
            ["Course Title & Code", "Design & Analysis of Algorithms (ETCCDA302)"],
            ["Programme & Semester", "B.Tech CSE & Specializations"],
            ["Faculty Name", "Dr. Shweta Agarwal"],
            ["Assessment Type", "Coding-based Capstone (CO1, CO2, CO3, CO4; Bloom's L5)"],
            ["Maximum Marks", "100 (scaled down to 10 marks)"],
            ["Language / Tools", "Python 3.13 (Standard Library for algorithms; matplotlib + Pillow for charts)"],
            ["Student Name", "Vansh Negi"],
            ["Roll No.", "2501730158"],
        ],
    )

    parcel_schema = make_table(
        ["Attribute", "Type", "Role in Pipeline"],
        [
            ["parcel_id", "string", "Unique identifier, e.g. CR101"],
            ["destination", "string", "Target hub code in the road network (e.g., SOH, GCR, DLF)"],
            ["weight_kg", "int", "Weight consumed against the vehicle's capacity limit W"],
            ["priority", "int (1..5)", "Customer priority rating (5 = highest urgency)"],
            ["deadline_hr", "float", "Delivery SLA window in hours from dispatch"],
            ["service_tier", "string", "EXPRESS (+10 bonus) or STANDARD (+0)"],
            ["utility (derived)", "int", "priority * 15 + max(0, round((16 - deadline_hr) * 2)) + tier_bonus"],
        ],
    )

    dataset_tbl = make_table(
        ["Dataset", "Parcels (n)", "Hubs (V)", "Roads (E)", "Capacity (W)", "Purpose"],
        [
            ["small", "15", "12", "20", "45 kg", "Gurugram hub network for hand-tracing & viva"],
            ["medium", "250", "120", "300", "140 kg", "Connected random network (seed = 2026)"],
            ["large", "1,200", "350", "875", "420 kg", "Stress test for runtime & bottleneck analysis"],
        ],
    )

    algo_tbl = make_table(
        ["Sub-Problem", "Selected Algorithm", "Why Chosen Over Alternatives", "Time / Space"],
        [
            ["Rank parcels", "Merge Sort", "Guaranteed O(n log n) worst case and stable on equal keys (unlike Quick Sort or Heap Sort).", "O(n log n) / O(n)"],
            ["Select trip load", "0/1 Knapsack (2D DP)", "Indivisible parcels cause greedy rules to miss optimal combinations; 2D DP supports traceback.", "O(nW) / O(nW)"],
            ["Hub distances", "Dijkstra (min-heap)", "Non-negative road lengths; computes shortest paths from HUB and each chosen stop.", "O((V+E) log V) / O(V)"],
            ["Initial route", "Nearest-Neighbour TSP", "Exact TSP is NP-hard; NN constructs a valid tour quickly in quadratic time.", "O(k^2) / O(k)"],
            ["Route cleanup", "2-opt (Delta) + Or-opt", "Eliminates crossing legs in O(1) per check and relocates misplaced stops.", "O(k^2) / pass"],
        ],
    )

    sorted_tbl = make_table(
        ["Rank", "Parcel", "Hub", "Wt (kg)", "Prio", "Deadline (h)", "Tier", "Utility"],
        [
            ["1", "CR101", "CYB", "14", "5", "3.0", "EXPRESS", "111"],
            ["2", "CR103", "SOH", "6", "5", "3.5", "EXPRESS", "110"],
            ["3", "CR104", "GCR", "9", "4", "4.0", "EXPRESS", "94"],
            ["4", "CR106", "DLF", "5", "4", "4.0", "EXPRESS", "94"],
            ["5", "CR102", "HUD", "11", "4", "4.0", "STANDARD", "84"],
            ["6", "CR111", "MGR", "10", "5", "5.0", "EXPRESS", "107"],
            ["7", "CR109", "UDY", "7", "4", "5.5", "STANDARD", "81"],
            ["8", "CR105", "PAL", "13", "3", "6.5", "STANDARD", "64"],
            ["9", "CR110", "S14", "8", "3", "6.5", "STANDARD", "64"],
            ["10", "CR107", "BDP", "16", "3", "7.5", "STANDARD", "62"],
            ["11", "CR113", "IMT", "9", "4", "8.0", "STANDARD", "76"],
            ["12", "CR108", "IMT", "12", "2", "9.0", "STANDARD", "44"],
            ["13", "CR115", "PAL", "5", "2", "10.0", "STANDARD", "42"],
            ["14", "CR112", "BDP", "4", "2", "11.0", "STANDARD", "40"],
            ["15", "CR114", "GCR", "6", "1", "12.5", "STANDARD", "22"],
        ],
    )

    pack_tbl = make_table(
        ["Parcel", "Destination", "Weight (kg)", "Utility", "Packing Role"],
        [
            ["CR103", "SOH", "6", "110", "High utility density (18.33/kg), 3.5h EXPRESS"],
            ["CR104", "GCR", "9", "94", "4.0h EXPRESS"],
            ["CR106", "DLF", "5", "94", "Highest density (18.80/kg), 4.0h EXPRESS"],
            ["CR111", "MGR", "10", "107", "Priority 5 EXPRESS"],
            ["CR109", "UDY", "7", "81", "Mid-weight high-priority stop"],
            ["CR110", "S14", "8", "64", "Fills remaining 8 kg to hit 45/45 kg"],
            ["Total", "6 stops", "45 / 45 kg", "550", "Optimal subset (9 parcels deferred to Trips #2-#4)"],
        ],
    )

    dist_tbl = make_table(
        ["From \\ To", "HUB", "DLF", "GCR", "MGR", "S14", "SOH", "UDY"],
        [
            ["HUB", "0.0", "11.5", "9.0", "8.0", "3.5", "4.0", "9.5"],
            ["DLF", "11.5", "0.0", "4.5", "3.5", "8.0", "13.0", "6.0"],
            ["GCR", "9.0", "4.5", "0.0", "8.0", "12.5", "9.5", "10.5"],
            ["MGR", "8.0", "3.5", "8.0", "0.0", "4.5", "9.5", "6.5"],
            ["S14", "3.5", "8.0", "12.5", "4.5", "0.0", "7.5", "6.0"],
            ["SOH", "4.0", "13.0", "9.5", "9.5", "7.5", "0.0", "13.5"],
            ["UDY", "9.5", "6.0", "10.5", "6.5", "6.0", "13.5", "0.0"],
        ],
    )

    eta_tbl = make_table(
        ["Parcel", "Stop", "ETA (hr)", "Deadline (hr)", "Slack (hr)", "Status"],
        [
            ["CR103", "SOH", "0.10", "3.5", "+3.40", "ON TIME"],
            ["CR104", "GCR", "0.42", "4.0", "+3.58", "ON TIME"],
            ["CR106", "DLF", "0.62", "4.0", "+3.38", "ON TIME"],
            ["CR111", "MGR", "0.79", "5.0", "+4.21", "ON TIME"],
            ["CR109", "UDY", "1.03", "5.5", "+4.47", "ON TIME"],
            ["CR110", "S14", "1.27", "6.5", "+5.23", "ON TIME"],
        ],
    )

    test_tbl = make_table(
        ["Test IDs", "Verification Scope", "Result"],
        [
            ["T01–T04", "Merge, 3-Way Quick, Heap & Insertion Sort match sorted(); stability on ties; empty/single lists", "PASS (4/4)"],
            ["T05–T07", "2D DP matches exhaustive 2^n brute force (15 trials), Top-Down Memo DP & 1D DP; cap=0 & overweight", "PASS (3/3)"],
            ["T08–T10", "Dijkstra & Early-Exit Dijkstra match Floyd-Warshall (O(V^3)); negative edge weight rejected", "PASS (3/3)"],
            ["T11–T14", "Held-Karp exact TSP bounds Or-opt <= 2-opt <= NN; multi-trip completeness; island guard; live Web API test", "PASS (4/4)"],
        ],
    )

    viva_tbl = make_table(
        ["Viva Question", "Concise Answer"],
        [
            ["Why choose Merge Sort over 3-Way Quick Sort?", "Merge Sort is stable (preserves arrival order on tied deadlines) and guarantees O(n log n) worst-case time."],
            ["Why did DP skip CR101 (3.0h deadline)?", "CR101 is 14 kg; skipping it allows packing smaller high-density parcels to utilize all 45/45 kg for 550 utility vs 526 greedy."],
            ["How does 2D Knapsack traceback work?", "Walk i from n down to 1: if dp[i][w] != dp[i-1][w], parcel i was selected, so subtract weight_i from w."],
            ["Why does Dijkstra fail with negative weights?", "Once a node is popped from the min-heap it is treated as final; a negative edge later could offer a shorter path."],
            ["Why wasn't Early-Exit Dijkstra faster here?", "Random city-wide stops sit near the graph perimeter, so ~95%+ of vertices settle anyway and Python set checks add overhead."],
            ["How does O(1) delta 2-opt work?", "Reversing segment [i..j] alters only 4 edges: delta = D[a][c] + D[b][d] - D[a][b] - D[c][d], evaluated in O(1) time."],
        ],
    )

    appendices_html = (
        '<div class="page-break"></div>'
        "<h1>Appendices: Complete Python Source Code</h1>"
        + code_block("Appendix A1: planner/models.py", "planner/models.py")
        + code_block("Appendix A2: planner/sorting.py", "planner/sorting.py")
        + code_block("Appendix B: planner/knapsack.py", "planner/knapsack.py")
        + code_block("Appendix C: planner/routing.py", "planner/routing.py")
        + code_block("Appendix D1: planner/engine.py", "planner/engine.py")
        + code_block("Appendix D2: main.py", "main.py")
        + code_block("Appendix E1: tests.py", "tests.py")
        + code_block("Appendix E2: benchmarks.py", "benchmarks.py")
        + code_block("Appendix F1: app.py", "app.py")
        + code_block("Appendix F2: frontend/index.html", "frontend/index.html")
        + code_block("Appendix F3: frontend/styles.css", "frontend/styles.css")
        + code_block("Appendix F4: frontend/app.js", "frontend/app.js")
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>DAA Capstone Report — Vansh Negi (2501730158)</title>
<style>
  @page {{
    size: A4;
    margin: 15mm 15mm 16mm 15mm;
  }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 10.5pt;
    line-height: 1.5;
    color: #0f172a;
    margin: 0;
  }}
  .title-block {{
    text-align: center;
    padding: 12px 0 18px 0;
    border-bottom: 2px solid #0f766e;
    margin-bottom: 18px;
  }}
  .title-block .univ {{ font-size: 13pt; font-weight: 700; color: #334155; }}
  .title-block .sub {{ font-size: 10.5pt; color: #64748b; margin-top: 2px; }}
  .title-block .main-title {{ font-size: 22pt; font-weight: 800; color: #0f766e; margin: 10px 0 4px 0; letter-spacing: 0.4px; }}
  .title-block .tags {{ font-size: 10pt; color: #475569; }}
  h1 {{
    font-size: 14pt;
    color: #0f766e;
    border-bottom: 1px solid #cbd5e1;
    padding-bottom: 4px;
    margin-top: 20px;
    margin-bottom: 8px;
    break-after: avoid;
  }}
  h2 {{
    font-size: 11.5pt;
    color: #1e293b;
    margin-top: 14px;
    margin-bottom: 6px;
    break-after: avoid;
  }}
  h3 {{
    font-size: 10.5pt;
    color: #0f766e;
    margin-top: 14px;
    margin-bottom: 4px;
    break-after: avoid;
  }}
  p {{ margin: 6px 0 9px 0; }}
  ul {{ margin: 6px 0 10px 20px; padding: 0; }}
  li {{ margin-bottom: 4px; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0 14px 0;
    font-size: 9.2pt;
    break-inside: avoid;
  }}
  th {{
    background: #0f766e;
    color: #ffffff;
    text-align: left;
    padding: 6px 8px;
    font-weight: 600;
    border: 1px solid #0f766e;
  }}
  td {{
    padding: 5px 8px;
    border: 1px solid #cbd5e1;
    vertical-align: top;
  }}
  tbody tr:nth-child(even) td {{ background: #f8fafc; }}
  pre {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 8px 10px;
    font-family: "Menlo", "Courier New", monospace;
    font-size: 7.4pt;
    line-height: 1.35;
    white-space: pre-wrap;
    word-break: break-word;
    margin: 4px 0 12px 0;
  }}
  .toc {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 10px 16px;
    margin-top: 10px;
  }}
  .page-break {{ page-break-before: always; }}
  .sig-box {{
    margin-top: 14px;
    padding: 10px 12px;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    break-inside: avoid;
  }}
</style>
</head>
<body>
  <div class="title-block">
    <div class="univ">K.R. Mangalam University, Gurugram, Haryana</div>
    <div class="sub">Capstone Assignment Report — Design &amp; Analysis of Algorithms</div>
    <div class="main-title">MINI-COURIER PLANNER</div>
    <div class="tags">Merge Sort &bull; 0/1 Knapsack DP &bull; Dijkstra &bull; TSP Approximation (2-opt + Or-opt)</div>
  </div>

  {meta_tbl}

  <div class="toc">
    <strong>Table of Contents</strong>
    <ol style="margin:6px 0 2px 20px; line-height:1.55;">
      <li>Overview</li>
      <li>Phase 1: Courier Problem Design and Planning</li>
      <li>Phase 2: Package Prioritization and Box Filling</li>
      <li>Phase 3: Route Maker and Graph Processing</li>
      <li>Phase 4: Performance Testing and Optimization</li>
      <li>Phase 5: Final Report, Interactive Web UI &amp; Viva Readiness</li>
      <li>Appendices A–F: Full Modular Python &amp; Frontend Source Code</li>
    </ol>
  </div>

  <div class="page-break"></div>

  <h1>1. Overview</h1>
  <p>
    This report documents the <strong>Mini-Courier Planner</strong>, a modular Python prototype built for
    Design &amp; Analysis of Algorithms (<code>ETCCDA302</code>). Given an incoming parcel manifest and a city road
    network, the system produces (a) an urgency-ranked parcel list, (b) an optimal weight-constrained loading
    plan for one or more vehicle trips, and (c) an optimized delivery route with per-stop SLA ETA checks.
  </p>
  <ul>
    <li><strong>Sorting (Merge Sort):</strong> Ranks parcels stably by delivery deadline, priority, and <code>EXPRESS</code> tier.</li>
    <li><strong>Dynamic Programming (0/1 Knapsack):</strong> Selects the highest-utility subset fitting vehicle capacity <code>W</code>.</li>
    <li><strong>Graph Algorithms (Dijkstra):</strong> Computes exact shortest road distances between <code>HUB</code> and each active stop.</li>
    <li><strong>Approximation &amp; Local Search (NN-TSP + 2-opt + Or-opt):</strong> Builds and refines a closed delivery tour, verified against Held-Karp exact DP.</li>
  </ul>
  <p>
    Verified with <strong>14 automated unit tests</strong> (14/14 passing) and profiled on 15, 250, and 1,200 parcels
    across 12, 120, and 350 road hubs, plus a live HTML/CSS/JS web UI (<code>app.py</code>), the pipeline reveals that naive <code>O(k^3)</code> 2-opt was the large-scale
    bottleneck (506.40 ms). Replacing it with <code>O(1)</code> edge-delta 2-opt + Or-opt cut routing refinement to
    <strong>16.26 ms</strong> (<strong>31.1x speedup</strong>), bringing the full 1,200-parcel pipeline down to <strong>126.3 ms</strong>.
  </p>

  <h1>2. Phase 1: Courier Problem Design and Planning</h1>
  <h2>2.1 Problem Statement</h2>
  <p>
    A regional courier depot (<code>HUB</code>) dispatches vans across an undirected weighted road network. Each van
    carries up to <code>W</code> kg. The planner must decide which parcels go on the current trip, compute shortest road
    paths between chosen hubs, sequence the stops into a compact round trip back to <code>HUB</code>, confirm deadline
    compliance, and defer leftover parcels to subsequent trips.
  </p>
  <h2>2.2 Data Design &amp; Graph Format</h2>
  {parcel_schema}
  <p>
    Roads are loaded from CSV (<code>source,target,distance_km</code>) into an adjacency list <code>RoadNetwork</code>
    (<code>O(V + E)</code> space), matching sparse urban road networks and supporting binary-heap Dijkstra directly.
  </p>
  {dataset_tbl}
  <h2>2.3 Algorithm Selection &amp; Architecture</h2>
  {algo_tbl}
  {img_tag("fig_architecture.png", "Figure 1: End-to-end architecture connecting sorting, 0/1 Knapsack DP, Dijkstra, and TSP refinement.")}

  <h1>3. Phase 2: Package Prioritization and Box Filling</h1>
  <h2>3.1 Parcel Prioritization via Merge Sort</h2>
  <p>
    Merge Sort orders parcels by <code>(deadline_hr, -priority, tier_rank)</code>. Equal-key ties such as
    <code>(CR104, CR106)</code> and <code>(CR105, CR110)</code> retain their arrival order due to Merge Sort's
    <code>&lt;=</code> stability check. All four implemented sorts (Merge, 3-Way Quick, Heap, Insertion) are cross-checked.
  </p>
  {sorted_tbl}
  {img_tag("screen_1_manifest_sort.png", "Screenshot 1: Incoming manifest and Merge Sort output with 4-sort verification.")}

  <h2>3.2 Optimal Box Filling via 0/1 Knapsack DP</h2>
  <p>
    With <code>W = 45 kg</code>, <code>dp[i][w]</code> stores the maximum utility from the first <code>i</code> parcels
    within weight <code>w</code>. Traceback from <code>dp[15][45] = 550</code> recovers the optimal subset.
    Notably, DP skips <code>CR101</code> (14 kg, utility 111) to combine smaller high-density items for a full
    <code>45/45 kg</code> load worth <strong>550</strong> — beating Greedy (Utility/Weight) at <strong>526</strong> (+24) and
    Greedy (Earliest Deadline) at <strong>493</strong> (+57).
  </p>
  {img_tag("screen_2_knapsack.png", "Screenshot 2: 0/1 Knapsack DP table snapshot and greedy comparison.")}
  {pack_tbl}

  <h1>4. Phase 3: Route Maker and Graph Processing</h1>
  <h2>4.1 Dijkstra Shortest-Path Distance Matrix</h2>
  <p>Running binary-heap Dijkstra from <code>HUB</code> and the 6 chosen stops produces the 7&times;7 matrix (km):</p>
  {dist_tbl}
  <h2>4.2 Nearest-Neighbour TSP, 2-opt + Or-opt &amp; SLA Verification</h2>
  <p>
    Nearest-Neighbour produces <code>HUB -&gt; S14 -&gt; MGR -&gt; DLF -&gt; GCR -&gt; SOH -&gt; UDY -&gt; HUB</code> (<strong>48.5 km</strong>).
    Refining with 2-opt + Or-opt yields <code>HUB -&gt; SOH -&gt; GCR -&gt; DLF -&gt; MGR -&gt; UDY -&gt; S14 -&gt; HUB</code> at
    <strong>37.5 km</strong> (saving 11.0 km / 22.7%), which Held-Karp bitmask DP confirms is globally optimal (ratio 1.000).
    Expanding legs via predecessor maps yields the 9-hop road route <code>HUB -&gt; SOH -&gt; HUD -&gt; GCR -&gt; DLF -&gt; MGR -&gt; CYB -&gt; UDY -&gt; S14 -&gt; HUB</code> (1.44 hr).
  </p>
  {img_tag("fig_route_map.png", "Figure 2: Sample Gurugram network map showing Trip #1's optimal 37.5 km road route.", max_w="82%")}
  {eta_tbl}
  {img_tag("screen_3_routing_sla.png", "Screenshot 3: Dijkstra matrix, TSP refinement, Held-Karp check, SLA table, and multi-trip schedule.")}

  <h1>5. Phase 4: Performance Testing and Optimization</h1>
  <h2>5.1 Automated Verification Suite (14/14 Passing)</h2>
  {test_tbl}
  {img_tag("screen_4_tests.png", "Screenshot 4: Unit test verification output (14/14 passing in 0.257 s).")}

  <h2>5.2 Component Runtime Benchmarks</h2>
  {make_table(["Sorting Algorithm", "n=100", "n=500", "n=1,000", "n=2,500", "n=5,000"], s_rows)}
  {img_tag("chart_sorting.png", "Figure 3: Sorting runtime vs parcel count n (log scale).", max_w="86%")}
  <p>
    Insertion Sort grows quadratically (1,417.66 ms at n=5,000). 3-Way Quick Sort (7.90 ms) beats Merge Sort (24.04 ms)
    and Heap Sort (42.25 ms) due to repeated deadline keys, while Merge Sort is kept in the pipeline for stability.
  </p>
  {make_table(["Knapsack Variant (W=220)", "n=50", "n=150", "n=300", "n=600", "n=900"], k_rows)}
  {img_tag("chart_knapsack.png", "Figure 4: Knapsack runtime scaling (left) and DP vs Greedy utility across capacities (right).")}
  {img_tag("chart_dijkstra_tsp.png", "Figure 5: Dijkstra scaling, TSP heuristic runtimes (log scale), and route distance comparison.", max_w="98%")}
  <p>
    <strong>Empirical Findings:</strong> (1) On 2,000 hubs with 20 uniformly scattered targets, Early-Exit Dijkstra (3.031 ms)
    slightly trails Full Dijkstra (2.710 ms) because ~95%+ of nodes settle anyway before the farthest target is reached;
    (2) <code>O(1)</code>-delta 2-opt cuts <code>k=100</code> refinement from 298.41 ms to 6.389 ms (46.7x speedup), and Or-opt
    further shortens routes by up to 28.4 km (at <code>k=75</code>).
  </p>

  <h2>5.3 End-to-End Pipeline Breakdown</h2>
  {make_table(["Set", "n", "V", "Pick/Stop", "Sort", "Knap", "Dijk", "NN", "2opt-N", "FastOpt", "NN -> Opt km"], p_rows)}
  {img_tag("chart_pipeline_breakdown.png", "Figure 6: End-to-end optimized pipeline breakdown across small, medium, and large datasets.", max_w="86%")}
  {img_tag("screen_5_benchmarks.png", "Screenshot 5: Complete benchmark terminal output from benchmarks.py.")}

  <h1>6. Phase 5: Final Report, Interactive Web UI &amp; Viva Readiness</h1>
  <h2>6.1 Dynamic HTML / CSS / JS Web Frontend (app.py + frontend/)</h2>
  <p>
    To support live interactive demonstrations, a zero-dependency Python HTTP server (<code>app.py</code>) serves a
    responsive dashboard built with HTML5, CSS Grid (<code>frontend/styles.css</code>), and JavaScript
    (<code>frontend/app.js</code>). Users can switch datasets, drag the vehicle capacity slider, toggle Or-opt or
    Nearest-Neighbour route overlays, add/remove parcels on the fly, inspect the 0/1 Knapsack DP heatmap, and hover
    over hubs on the interactive SVG Gurugram map to inspect arrival ETAs.
  </p>
  {img_tag("screen_6_frontend_ui.png", "Screenshot 6: Live interactive HTML/CSS/JS frontend connected to the Python backend.", max_w="98%")}

  <h2>6.2 Execution Steps</h2>
  <pre><code>cd daa_courier_capstone
python3 app.py                  # Launch interactive Web UI at http://127.0.0.1:8000
python3 main.py --all-trips     # Sample Gurugram dispatch + multi-trip schedule
python3 tests.py                # Verify 14/14 correctness tests
python3 benchmarks.py           # Run scaling benchmarks &amp; export metrics JSON
python3 visuals.py              # Regenerate diagrams, charts &amp; terminal screenshots</code></pre>

  <h2>6.3 Viva Questions &amp; Answers</h2>
  {viva_tbl}

  <h2>6.4 Originality Declaration</h2>
  <div class="sig-box">
    <p style="margin-top:0;">
      I declare that this capstone assignment has been completed individually. All source code, datasets, tests,
      benchmarks, and figures were created and executed for this submission, and I can trace and explain every
      algorithm implemented.
    </p>
    <p style="margin-bottom:0;">
      <strong>Student Name:</strong> Vansh Negi &nbsp;&nbsp;&nbsp;&nbsp;
      <strong>Roll No.:</strong> 2501730158 &nbsp;&nbsp;&nbsp;&nbsp;
      <strong>Signature:</strong> ______________________
    </p>
  </div>

  {appendices_html}
</body>
</html>
"""


def main() -> None:
    html_str = build_html()
    tmp_html = os.path.join(OUT_DIR, "_report_render.html")
    with open(tmp_html, "w", encoding="utf-8") as f:
        f.write(html_str)

    cmd = [
        CHROME_BIN,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        f"file://{tmp_html}",
    ]
    subprocess.run(cmd, check=True)
    os.remove(tmp_html)
    print(f"Created PDF report: {PDF_PATH}")


if __name__ == "__main__":
    main()
