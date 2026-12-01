"""
Viva Questions & Answers PDF Generator
======================================
Creates a clean, easy-to-read Viva Preparation PDF
(DAA_Capstone_Viva_QA_Vansh_Negi.pdf) tailored specifically to the
Mini-Courier Planner capstone project.

Run:  python3 build_viva_pdf.py
"""

from __future__ import annotations

import html
import os
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "outputs")
PDF_PATH = os.path.join(BASE_DIR, "DAA_Capstone_Viva_QA_Vansh_Negi.pdf")
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def qa_card(num: int, question: str, answer_html: str, tip: str = "") -> str:
    tip_html = (
        f'<div class="tip"><strong>Quick Viva Tip:</strong> {html.escape(tip)}</div>'
        if tip
        else ""
    )
    return (
        f'<div class="qa-card">'
        f'<div class="q-line"><span class="q-num">Q{num}.</span> {html.escape(question)}</div>'
        f'<div class="a-body">{answer_html}</div>'
        f'{tip_html}'
        f'</div>'
    )


def make_table(headers: list[str], rows: list[list[str]]) -> str:
    ths = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    trs = []
    for r in rows:
        tds = "".join(f"<td>{html.escape(c)}</td>" for c in r)
        trs.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>"


def build_html() -> str:
    sec1 = "".join([
        qa_card(
            1,
            "Explain your entire Mini-Courier Planner project in simple words.",
            "<p>Suppose a courier hub has 15 parcels waiting, a van that can only carry 45 kg, and a city road map. "
            "My program decides <strong>what to load</strong> and <strong>which route to drive</strong> in 4 steps:</p>"
            "<ol>"
            "<li><strong>Sort (Merge Sort):</strong> Puts urgent parcels first (earliest deadline, then highest priority, then EXPRESS).</li>"
            "<li><strong>Pack (0/1 Knapsack DP):</strong> Picks the best mix of parcels within 45 kg so total value (utility) is maximum.</li>"
            "<li><strong>Measure Roads (Dijkstra):</strong> Finds the shortest road distance between the hub and every stop we need to visit.</li>"
            "<li><strong>Plan Route (Nearest-Neighbour TSP + 2-opt &amp; Or-opt):</strong> Orders the stops into a short round trip, checks if every parcel reaches before its deadline, and schedules leftover parcels for Trip #2, #3, etc.</li>"
            "</ol>",
            "Keep this 4-step story ready — professors love when you explain the big picture before diving into code."
        ),
        qa_card(
            2,
            "Why did you split the project into multiple files inside planner/ instead of one file?",
            "<p>Each folder/file has one clear job: <code>models.py</code> holds data classes and CSV readers, "
            "<code>sorting.py</code> handles sorting, <code>knapsack.py</code> handles DP packing, <code>routing.py</code> "
            "handles graphs and TSP, and <code>engine.py</code> connects them. This makes it easy to test each algorithm "
            "separately in <code>tests.py</code> and swap algorithms without breaking the rest of the code.</p>"
        ),
        qa_card(
            3,
            "How did you represent the road network in memory, and why?",
            "<p>I used an <strong>adjacency list</strong> inside the <code>RoadNetwork</code> class: a dictionary mapping "
            "each hub to a list of <code>(neighbor, distance_km)</code> pairs.</p>"
            "<p><strong>Why not a 2D matrix?</strong> City road maps are <em>sparse</em> (each hub connects to only a few neighbors). "
            "An adjacency matrix wastes <code>O(V&sup2;)</code> memory on mostly empty entries, whereas an adjacency list takes only "
            "<code>O(V + E)</code> space and lets Dijkstra loop only over real roads.</p>"
        ),
        qa_card(
            4,
            "How do you calculate a parcel's 'utility' (value) for the Knapsack?",
            "<p>In <code>models.py</code>, every parcel gets an integer score:</p>"
            "<pre>utility = priority * 15 + max(0, round((16 - deadline_hr) * 2)) + tier_bonus</pre>"
            "<p>Here <code>priority</code> is 1 to 5, tighter deadlines under 16 hours add extra urgency points, and "
            "<code>EXPRESS</code> adds +10. We keep it an <strong>integer</strong> because standard 0/1 Knapsack DP indexes columns "
            "by integer capacity and maximizes integer value cleanly.</p>"
        ),
        qa_card(
            5,
            "What happens if a parcel is heavier than the truck capacity, or its destination has no road from HUB?",
            "<p>In <code>plan_single_trip()</code> (inside <code>planner/engine.py</code>), we first run Dijkstra from <code>HUB</code> "
            "and check every parcel before Knapsack runs:</p>"
            "<ul>"
            "<li>If <code>dist == INF</code> (disconnected island), it goes to <code>unreachable_parcels</code>.</li>"
            "<li>If <code>weight_kg &gt; capacity_kg</code>, it goes straight to <code>deferred_parcels</code>.</li>"
            "</ul>"
            "<p>This prevents <code>INF</code> distances from ever entering the TSP distance matrix (tested in <code>test_13</code>).</p>"
        ),
    ])

    sec2 = "".join([
        qa_card(
            6,
            "How does Merge Sort work, and why did you choose it as the main sorting algorithm?",
            "<p>Merge Sort uses <strong>Divide and Conquer</strong>: it splits the list in half recursively until size 1, "
            "then merges two sorted halves in linear time.</p>"
            "<p>I chose it for two reasons:</p>"
            "<ul>"
            "<li><strong>Guaranteed O(n log n):</strong> Even on already-sorted or worst-case inputs, it never degrades to O(n&sup2;) like Quick Sort can.</li>"
            "<li><strong>Stability:</strong> Using <code>&lt;=</code> during merging keeps tied parcels in their original arrival order. For example, in our small dataset, <code>CR104</code> and <code>CR106</code> both have deadline <code>4.0h</code>, priority <code>4</code>, and <code>EXPRESS</code> tier — Merge Sort keeps <code>CR104</code> before <code>CR106</code>.</li>"
            "</ul>"
        ),
        qa_card(
            7,
            "Why did 3-Way Quick Sort run faster than Merge Sort in your benchmark (7.90 ms vs 24.04 ms at n = 5,000)?",
            "<p>In our parcel data, many parcels share the same deadline (like 4.0h, 6.0h, 8.0h). Standard Quick Sort wastes time "
            "re-sorting equal keys, whereas <strong>3-Way Quick Sort</strong> (Dutch National Flag partitioning) splits elements into "
            "<code>&lt; pivot</code>, <code>== pivot</code>, and <code>&gt; pivot</code>, locking all equal elements in place in one pass. "
            "It also sorts in-place without creating new lists at every level like Merge Sort. However, it is <strong>unstable</strong>, "
            "so we keep Merge Sort in the main pipeline for fairness on ties.</p>"
        ),
        qa_card(
            8,
            "When would you prefer Heap Sort or Insertion Sort?",
            "<ul>"
            "<li><strong>Heap Sort:</strong> Best when memory is very tight because it runs in-place in <code>O(1)</code> extra space while guaranteeing <code>O(n log n)</code> worst-case time (though unstable).</li>"
            "<li><strong>Insertion Sort:</strong> Best only for tiny lists (say <code>n &lt; 20</code>) or nearly sorted lists, where its runtime is nearly <code>O(n)</code>. On 5,000 random parcels it took <code>1,417.66 ms</code> because of <code>O(n&sup2;)</code> shifts.</li>"
            "</ul>"
        ),
    ])

    sec3 = "".join([
        qa_card(
            9,
            "Why can't we use a simple Greedy approach instead of 0/1 Knapsack Dynamic Programming?",
            "<p>Because parcels cannot be cut into fractions — you either take the whole parcel or leave it (0/1). "
            "Taking the parcel with the highest <code>utility/weight</code> ratio or earliest deadline can leave awkward empty space in the van.</p>"
            "<p><strong>Exact proof from our small dataset (capacity = 45 kg):</strong></p>"
            "<ul>"
            "<li><strong>0/1 Knapsack DP:</strong> Picks 6 parcels (<code>CR103, CR104, CR106, CR111, CR109, CR110</code>) &rarr; <strong>45/45 kg, utility = 550</strong>.</li>"
            "<li><strong>Greedy (Utility/Weight):</strong> Gets <strong>526</strong> (24 points worse).</li>"
            "<li><strong>Greedy (Earliest Deadline):</strong> Takes <code>CR101</code> (14 kg) first and gets only <strong>493</strong> (57 points worse).</li>"
            "</ul>"
            "<p>Notice DP smartly <em>skips</em> <code>CR101</code> (14 kg) so smaller high-density parcels fit together with zero wasted space!</p>",
            "Remember the number pair: DP = 550 vs Greedy Ratio = 526 vs Greedy Deadline = 493."
        ),
        qa_card(
            10,
            "Explain the DP state dp[i][w] and recurrence formula in simple words.",
            "<p><code>dp[i][w]</code> means: <em>\"What is the maximum utility I can get using only the first <code>i</code> parcels "
            "with a truck capacity of <code>w</code> kg?\"</em></p>"
            "<p>For each parcel <code>i</code> (weight <code>wt</code>, value <code>val</code>), we have two choices:</p>"
            "<ul>"
            "<li>If <code>wt &gt; w</code>: it doesn't fit, so <code>dp[i][w] = dp[i-1][w]</code>.</li>"
            "<li>Otherwise, take the better of skipping it or packing it: <code>max(dp[i-1][w], dp[i-1][w - wt] + val)</code>.</li>"
            "</ul>"
            "<p>Time and space complexity are both <code>O(n &times; W)</code>, which is <strong>pseudo-polynomial</strong> "
            "(depends on the numeric value of capacity <code>W</code>).</p>"
        ),
        qa_card(
            11,
            "How do you find out WHICH parcels were actually chosen from the DP table?",
            "<p>We trace backwards from the bottom-right corner <code>dp[n][W]</code> up to row <code>1</code>:</p>"
            "<p>At row <code>i</code> and remaining weight <code>w</code>, compare <code>dp[i][w]</code> with <code>dp[i-1][w]</code> "
            "(the cell directly above it). If they are <strong>different</strong>, parcel <code>i</code> must have been used to improve the score, "
            "so we add parcel <code>i</code> to our list and do <code>w = w - weight[i]</code>. If they are equal, we skipped parcel <code>i</code> "
            "and move straight up to <code>i - 1</code>.</p>"
        ),
        qa_card(
            12,
            "What is the difference between 2D DP, 1D DP, and Top-Down Memoized DP in your code?",
            "<ul>"
            "<li><strong>2D DP (<code>knapsack_dp_2d</code>):</strong> Stores all rows (<code>O(nW)</code> space). Needed in our main app so we can trace back which parcels were packed. Took <code>16.25 ms</code> at <code>n = 900</code>.</li>"
            "<li><strong>1D DP (<code>knapsack_dp_1d</code>):</strong> Keeps just one array of size <code>W + 1</code> (<code>O(W)</code> space) by looping <code>w</code> backwards from <code>W</code> down to <code>wt</code>. About 31% faster (<code>11.23 ms</code>), but only gives the max score (no item list).</li>"
            "<li><strong>Top-Down Memo DP (<code>knapsack_dp_memo</code>):</strong> Uses recursion + dictionary cache. Much slower in Python (<code>198.99 ms</code> at <code>n = 900</code>) because of function-call and dict-hashing overhead.</li>"
            "</ul>",
            "If asked why the 1D DP loops backwards: looping forwards would let the same parcel be picked multiple times (Unbounded Knapsack)!"
        ),
    ])

    sec4 = "".join([
        qa_card(
            13,
            "Explain how Dijkstra's Algorithm works in your project.",
            "<p>Dijkstra finds the shortest road path from one starting hub to all other hubs when road distances are non-negative:</p>"
            "<ol>"
            "<li>Set distance to start hub = <code>0</code> and all other hubs = <code>INF</code>. Push <code>(0, start)</code> into a min-heap (<code>heapq</code>).</li>"
            "<li>Pop the closest unsettled hub <code>u</code>. If <code>d &gt; dist[u]</code>, skip it (stale entry).</li>"
            "<li>For each neighbor <code>v</code> with road length <code>w</code>, if <code>dist[u] + w &lt; dist[v]</code>, update <code>dist[v]</code>, record <code>prev[v] = u</code>, and push <code>(dist[v], v)</code>.</li>"
            "</ol>"
            "<p>Time complexity with a binary heap is <code>O((V + E) log V)</code> and space is <code>O(V)</code>.</p>"
        ),
        qa_card(
            14,
            "Why do we write 'if d > dist[u]: continue' inside Dijkstra?",
            "<p>Python's <code>heapq</code> doesn't have an efficient <code>decrease-key</code> operation. So when we find a shorter path "
            "to hub <code>v</code>, we simply push a <em>new</em> tuple <code>(new_dist, v)</code> into the heap without deleting the old larger one. "
            "Later, when the outdated larger distance pops out, <code>d &gt; dist[u]</code> detects it's stale and skips it safely.</p>"
        ),
        qa_card(
            15,
            "Why does Dijkstra fail if a graph has negative edge weights? And how did you verify Dijkstra?",
            "<p>Dijkstra is greedy: once a hub is popped from the min-heap, it assumes no shorter path to it can exist later. "
            "A negative edge somewhere further ahead could reduce a path cost after a hub was already finalized.</p>"
            "<p>In <code>models.py</code>, <code>add_road()</code> raises a <code>ValueError</code> on negative distances, and in <code>tests.py</code> "
            "(<code>test_08</code>), we verify Dijkstra matches <strong>Floyd-Warshall</strong> (<code>O(V&sup3;)</code>) across all pairs on a 35-node random graph.</p>"
        ),
        qa_card(
            16,
            "Why do we run Dijkstra from every selected stop instead of just from HUB?",
            "<p>Running Dijkstra only from <code>HUB</code> tells us distances like <code>HUB &rarr; SOH</code> and <code>HUB &rarr; GCR</code>, "
            "but it does NOT tell us the road distance <code>SOH &rarr; GCR</code> between two delivery stops! "
            "The TSP route planner needs a full <code>(k+1) &times; (k+1)</code> distance matrix between every pair of active stops.</p>"
        ),
        qa_card(
            17,
            "You implemented Early-Exit Dijkstra (dijkstra_targets). Why wasn't it faster than Full Dijkstra in your benchmark?",
            "<p>Great observation from Phase 4! On a 2,000-node graph with 20 <em>randomly scattered</em> stops, the farthest stop usually sits near "
            "the edge of the graph. So Dijkstra ends up visiting ~95%+ of the nodes anyway before all 20 targets settle, and checking "
            "<code>settled</code> / <code>remaining</code> sets on every pop adds slight overhead (<code>3.031 ms</code> vs <code>2.710 ms</code>). "
            "Early-exit only wins when delivery stops are clustered close to the hub.</p>"
        ),
    ])

    sec5 = "".join([
        qa_card(
            18,
            "What is the Travelling Salesman Problem (TSP), and why use an approximation here?",
            "<p>TSP asks for the shortest closed loop that visits every selected stop once and returns to <code>HUB</code>. "
            "It is <strong>NP-hard</strong> — no known polynomial-time exact algorithm exists. Exact solvers like brute force "
            "(<code>O(k!)</code>) or Held-Karp DP (<code>O(k&sup2; &middot; 2^k)</code>) blow up as soon as <code>k</code> grows beyond ~15–20 stops. "
            "So for real-time dispatch (like 125 stops on our large dataset), we use fast heuristics.</p>"
        ),
        qa_card(
            19,
            "How do Nearest-Neighbour TSP, 2-opt, and Or-opt work together?",
            "<ul>"
            "<li><strong>Nearest-Neighbour (<code>O(k&sup2;)</code>):</strong> Starts at <code>HUB</code> and repeatedly jumps to the closest unvisited stop. Fast, but often paints itself into a corner (e.g., on our small dataset it gave <code>48.5 km</code> with a long <code>13.5 km</code> jump <code>SOH &rarr; UDY</code> at the end).</li>"
            "<li><strong>2-opt Local Search:</strong> Looks for two crossing/bad edges <code>(a, b)</code> and <code>(c, d)</code> and reverses the segment between them so they become <code>(a, c)</code> and <code>(b, d)</code>. On our small dataset this drops distance from <code>48.5 km</code> to <strong>37.5 km</strong> (saving 22.7%).</li>"
            "<li><strong>Or-opt Relocation:</strong> Tries moving a single stop out of its current spot and inserting it between a better pair of neighbors. On our 75-stop benchmark, Or-opt trimmed another <strong>28.4 km</strong> beyond 2-opt!</li>"
            "</ul>"
        ),
        qa_card(
            20,
            "Explain the O(1) delta optimization in 2-opt. Why did it make the program 31x–46x faster?",
            "<p>The naive 2-opt (<code>two_opt_naive</code>) reversed a segment and re-summed the entire tour of length <code>k</code> for every candidate pair "
            "(<code>O(k&sup3;)</code> per pass, taking <code>506.40 ms</code> on our large dataset).</p>"
            "<p>Instead, <code>two_opt_delta</code> notices that reversing <code>tour[i..j]</code> only changes <strong>4 edges</strong>:</p>"
            "<pre>delta = (D[a][c] + D[b][d]) - (D[a][b] + D[c][d])</pre>"
            "<p>where <code>a = tour[i-1], b = tour[i], c = tour[j], d = tour[j+1]</code>. Checking those 4 numbers takes <code>O(1)</code> time! "
            "At <code>k = 100</code> stops, runtime dropped from <code>298.41 ms</code> to <code>6.39 ms</code> (<strong>46.7x speedup</strong>).</p>",
            "Remember the 4 letters: a=tour[i-1], b=tour[i], c=tour[j], d=tour[j+1]. Old edges (a,b)+(c,d), new edges (a,c)+(b,d)."
        ),
        qa_card(
            21,
            "What is Held-Karp TSP in routing.py, and why is it included?",
            "<p>Held-Karp is an <strong>exact Dynamic Programming</strong> algorithm for TSP using bitmasks to track subsets of visited stops "
            "(<code>O(k&sup2; &middot; 2^k)</code> time). We don't run it on large datasets, but for small stop counts (<code>k &le; 12</code>) it proves "
            "how close our heuristic got. On our small dataset (<code>k = 6</code>), Held-Karp gave <code>37.5 km</code> — proving our 2-opt route "
            "achieved the exact global optimum (ratio = <code>1.000</code>)!</p>"
        ),
    ])

    trace_sec = (
        '<div class="trace-box">'
        '<h3>Hand-Tracing Walkthrough on the Small Dataset (15 Parcels, Capacity = 45 kg)</h3>'
        '<ol>'
        '<li><strong>Step 1 — Merge Sort:</strong> Sorts 15 parcels by <code>(deadline_hr, -priority, tier_rank)</code>. Top 5: '
        '<code>CR101(3.0h, P5, 14kg)</code>, <code>CR103(3.5h, P5, 6kg)</code>, <code>CR104(4.0h, P4, 9kg)</code>, '
        '<code>CR106(4.0h, P4, 5kg)</code>, <code>CR102(4.0h, P4, STD, 11kg)</code>.</li>'
        '<li><strong>Step 2 — 0/1 Knapsack DP:</strong> Builds a <code>16 &times; 46</code> table. Optimal value at <code>dp[15][45]</code> = '
        '<strong>550</strong>. Traceback picks <code>[CR103, CR104, CR106, CR111, CR109, CR110]</code> = exact <strong>45 kg</strong> '
        'across 6 hubs (<code>DLF, GCR, MGR, S14, SOH, UDY</code>). Remaining 9 parcels wait for Trips #2–#4.</li>'
        '<li><strong>Step 3 — Dijkstra:</strong> Computes shortest roads between <code>HUB</code> and the 6 hubs. For example, '
        '<code>HUB &rarr; GCR</code> goes <code>HUB &rarr; HUD &rarr; GCR</code> (<code>5.0 + 4.0 = 9.0 km</code>) and '
        '<code>HUB &rarr; DLF</code> goes <code>HUB &rarr; S14 &rarr; MGR &rarr; DLF</code> (<code>3.5 + 4.5 + 3.5 = 11.5 km</code>).</li>'
        '<li><strong>Step 4 — Nearest-Neighbour + 2-opt + Road Expansion:</strong> NN gives <code>48.5 km</code>; 2-opt fixes it to '
        '<code>HUB &rarr; SOH &rarr; GCR &rarr; DLF &rarr; MGR &rarr; UDY &rarr; S14 &rarr; HUB</code> (<strong>37.5 km</strong>). '
        'Expanding via predecessor maps gives the 9-hop path <code>HUB &rarr; SOH &rarr; HUD &rarr; GCR &rarr; DLF &rarr; MGR &rarr; CYB &rarr; UDY &rarr; S14 &rarr; HUB</code> '
        'taking <code>1.44 hr</code> at 40 km/h + 5 min/stop. All 6 parcels arrive on time!</li>'
        '</ol>'
        '</div>'
    )

    sec6 = "".join([
        qa_card(
            22,
            "Code Modification: How would you change the code if roads are one-way (directed) instead of two-way?",
            "<p>In <code>planner/models.py</code> inside <code>RoadNetwork.add_road()</code>, remove the reverse edge line:</p>"
            "<pre>self.adj.setdefault(v, []).append((u, float(distance_km)))  # remove for directed</pre>"
            "<p>Also note: in <code>two_opt_delta()</code>, reversing a sub-segment <code>[i..j]</code> assumes symmetric distances "
            "(<code>D[x][y] == D[y][x]</code>). For directed graphs, segment reversal would require summing reversed edge weights instead of O(1) 4-edge delta.</p>"
        ),
        qa_card(
            23,
            "Code Modification: How do you run the program on a brand-new unseen CSV file or different truck capacity?",
            "<p>You can pass CLI flags directly to <code>main.py</code>, e.g. <code>python3 main.py --dataset medium --capacity 180 --all-trips</code>, "
            "or point <code>load_parcels()</code> and <code>load_network()</code> in <code>main.py</code> to any CSV with columns "
            "<code>parcel_id,destination,weight_kg,priority,deadline_hr,service_tier</code> and <code>source,target,distance_km</code>.</p>"
        ),
        qa_card(
            24,
            "Code Modification: How would you change sorting to prioritize Priority FIRST and Deadline second?",
            "<p>Just swap the first two tuple items in <code>parcel_priority_key()</code> inside <code>planner/sorting.py</code>:</p>"
            "<pre>return (-parcel.priority, parcel.deadline_hr, tier_rank)</pre>"
            "<p>Because every sorting function takes <code>key=parcel_priority_key</code>, all 4 sorts update automatically.</p>"
        ),
        qa_card(
            25,
            "Spot the Bug: What happens if someone writes the 1D Knapsack loop forwards (range(wt, capacity + 1))?",
            "<p>That turns <strong>0/1 Knapsack</strong> into <strong>Unbounded Knapsack</strong>! Because <code>dp[w - wt]</code> was already updated "
            "in the same parcel iteration, the algorithm would accidentally pack the same parcel multiple times into the truck. Iterating "
            "backwards (<code>range(capacity, wt - 1, -1)</code>) ensures <code>dp[w - wt]</code> still holds the value from the <em>previous</em> row.</p>"
        ),
    ])

    sec7 = "".join([
        qa_card(
            26,
            "How does your HTML/CSS/JS frontend talk to the Python DAA algorithms?",
            "<p><code>app.py</code> starts a local Python web server on port <code>8000</code> and serves <code>frontend/index.html</code>, "
            "<code>styles.css</code>, and <code>app.js</code>. Whenever you change the capacity slider, switch datasets, or add a new parcel, "
            "<code>app.js</code> sends a <code>POST /api/plan</code> request with JSON data. <code>app.py</code> runs the real Python functions "
            "(Merge Sort, 0/1 Knapsack DP, Dijkstra, 2-opt, Or-opt, Held-Karp) and returns the updated route, DP table, and ETAs in milliseconds.</p>"
        ),
        qa_card(
            27,
            "Why did you use Python's built-in http.server in app.py instead of Flask or Django?",
            "<p>Because the assignment requires pure Python without heavy setup. Using Python's built-in <code>ThreadingHTTPServer</code> "
            "means anyone (including the examiner) can run <code>python3 app.py</code> right away with <strong>zero pip installs</strong>, "
            "while keeping one shared Python source of truth for the CLI, unit tests, and Web UI.</p>"
        ),
        qa_card(
            28,
            "How is the interactive road map drawn in the browser?",
            "<p><code>app.js</code> draws the 12-hub Gurugram network inside an <code>&lt;svg&gt;</code> element using hub coordinates from "
            "<code>app.py</code>. It draws gray road lines, red arrows along the expanded Dijkstra road path, and optional dashed indigo lines "
            "for the Nearest-Neighbour tour so you can visually see the suboptimal crossing that 2-opt removes. Hovering over any hub shows its ETA and parcels.</p>"
        ),
        qa_card(
            29,
            "How did you test that the web API actually works properly?",
            "<p>In <code>tests.py</code>, test <code>T14</code> (<code>test_14_web_api_payload_and_custom_parcel</code>) calls "
            "<code>run_plan_payload()</code> directly, verifies the small preset returns utility <code>550</code> and <code>37.5 km</code>, "
            "and checks that adding a custom express parcel dynamically increases the optimal utility (all <strong>14/14</strong> tests pass).</p>"
        ),
    ])

    comp_tbl = make_table(
        ["Algorithm", "Best Time", "Average Time", "Worst Time", "Extra Space", "Key Property"],
        [
            ["Merge Sort", "O(n log n)", "O(n log n)", "O(n log n)", "O(n)", "Stable, guaranteed speed"],
            ["3-Way Quick Sort", "O(n)", "O(n log n)", "O(n^2)", "O(log n)", "Fast on duplicate keys, unstable"],
            ["Heap Sort", "O(n log n)", "O(n log n)", "O(n log n)", "O(1)", "In-place, unstable"],
            ["Insertion Sort", "O(n)", "O(n^2)", "O(n^2)", "O(1)", "Good only for tiny/nearly sorted"],
            ["0/1 Knapsack (2D DP)", "O(nW)", "O(nW)", "O(nW)", "O(nW)", "Exact + supports traceback"],
            ["0/1 Knapsack (1D DP)", "O(nW)", "O(nW)", "O(nW)", "O(W)", "Value only, loops w backwards"],
            ["Dijkstra (Min-Heap)", "O((V+E) log V)", "O((V+E) log V)", "O((V+E) log V)", "O(V)", "Requires weights >= 0"],
            ["Nearest-Neighbour TSP", "O(k^2)", "O(k^2)", "O(k^2)", "O(k)", "Fast greedy heuristic"],
            ["2-opt (Delta) / Or-opt", "O(k^2)/pass", "O(k^2)/pass", "O(k^2)/pass", "O(k)", "O(1) per move check"],
            ["Held-Karp TSP", "O(k^2 2^k)", "O(k^2 2^k)", "O(k^2 2^k)", "O(k 2^k)", "Exact DP for small k <= 12"],
        ],
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>DAA Capstone Viva Q&amp;A — Vansh Negi</title>
<style>
  @page {{
    size: A4;
    margin: 14mm 14mm 15mm 14mm;
  }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 10pt;
    line-height: 1.48;
    color: #0f172a;
    margin: 0;
  }}
  .banner {{
    background: #0f766e;
    color: #ffffff;
    padding: 16px 20px;
    border-radius: 8px;
    margin-bottom: 14px;
  }}
  .banner .small {{ font-size: 9.5pt; opacity: 0.9; }}
  .banner h1 {{
    margin: 4px 0 6px 0;
    font-size: 18pt;
    color: #ffffff;
    border: none;
    padding: 0;
  }}
  .banner .meta {{ font-size: 9.5pt; opacity: 0.95; }}
  h2.sec-head {{
    font-size: 12.5pt;
    color: #0f766e;
    border-bottom: 2px solid #cbd5e1;
    padding-bottom: 3px;
    margin-top: 16px;
    margin-bottom: 10px;
    break-after: avoid;
  }}
  .qa-card {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #0f766e;
    border-radius: 6px;
    padding: 9px 12px;
    margin-bottom: 10px;
    break-inside: avoid;
  }}
  .q-line {{
    font-weight: 700;
    font-size: 10.3pt;
    color: #0f172a;
    margin-bottom: 5px;
  }}
  .q-num {{ color: #0f766e; }}
  .a-body p {{ margin: 4px 0; }}
  .a-body ul, .a-body ol {{ margin: 4px 0 4px 18px; padding: 0; }}
  .a-body li {{ margin-bottom: 3px; }}
  .tip {{
    margin-top: 6px;
    padding: 5px 8px;
    background: #fef3c7;
    border-radius: 4px;
    font-size: 9pt;
    color: #78350f;
  }}
  code {{
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    font-family: "Menlo", "Courier New", monospace;
    font-size: 8.8pt;
    color: #0f172a;
  }}
  pre {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    padding: 6px 9px;
    font-family: "Menlo", "Courier New", monospace;
    font-size: 8.5pt;
    margin: 5px 0;
    white-space: pre-wrap;
  }}
  .trace-box {{
    background: #f0fdfa;
    border: 1px solid #99f6e4;
    border-radius: 6px;
    padding: 10px 14px;
    margin: 12px 0;
    break-inside: avoid;
  }}
  .trace-box h3 {{
    margin: 0 0 6px 0;
    color: #0f766e;
    font-size: 11pt;
  }}
  .trace-box ol {{ margin: 4px 0 2px 18px; padding: 0; }}
  .trace-box li {{ margin-bottom: 5px; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px 0;
    font-size: 8.8pt;
    break-inside: avoid;
  }}
  th {{
    background: #0f766e;
    color: #ffffff;
    text-align: left;
    padding: 6px 7px;
    border: 1px solid #0f766e;
  }}
  td {{
    padding: 5px 7px;
    border: 1px solid #cbd5e1;
  }}
  tbody tr:nth-child(even) td {{ background: #f8fafc; }}
</style>
</head>
<body>
  <div class="banner">
    <div class="small">K.R. Mangalam University &bull; Design &amp; Analysis of Algorithms (ETCCDA302) &bull; Faculty: Dr. Shweta Agarwal</div>
    <h1>Mini-Courier Planner — Viva Questions &amp; Answers</h1>
    <div class="meta">Student: <strong>Vansh Negi</strong> &nbsp;|&nbsp; Roll No.: <strong>2501730158</strong> &nbsp;|&nbsp; Plain-English Revision &amp; Code-Modification Guide</div>
  </div>

  <h2 class="sec-head">Part A: Big Picture &amp; System Design (Phase 1)</h2>
  {sec1}

  <h2 class="sec-head">Part B: Parcel Sorting (Phase 2a)</h2>
  {sec2}

  <h2 class="sec-head">Part C: 0/1 Knapsack Dynamic Programming (Phase 2b)</h2>
  {sec3}

  <h2 class="sec-head">Part D: Graph &amp; Dijkstra's Algorithm (Phase 3a)</h2>
  {sec4}

  <h2 class="sec-head">Part E: TSP Approximation, 2-opt, Or-opt &amp; Held-Karp (Phase 3b &amp; 4)</h2>
  {sec5}

  <h2 class="sec-head">Part F: Sample Dataset Hand-Trace Cheat Sheet</h2>
  {trace_sec}

  <h2 class="sec-head">Part G: Live Code Modification &amp; Bug-Finding Questions</h2>
  {sec6}

  <h2 class="sec-head">Part H: Dynamic Web Frontend (HTML, CSS, JS &amp; app.py)</h2>
  {sec7}

  <h2 class="sec-head">Part I: Complexity Cheat Sheet (Last-Minute Revision)</h2>
  {comp_tbl}
</body>
</html>
"""


def main() -> None:
    tmp_html = os.path.join(OUT_DIR, "_viva_render.html")
    with open(tmp_html, "w", encoding="utf-8") as f:
        f.write(build_html())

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
    print(f"Created Viva Q&A PDF: {PDF_PATH}")


if __name__ == "__main__":
    main()
