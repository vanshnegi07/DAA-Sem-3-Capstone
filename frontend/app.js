(() => {
  const state = {
    dataset: "small",
    parcels: [],
    nodes: [],
    lastResult: null,
    liveBackend: false,
  };

  const els = {
    backendStatus: document.getElementById("backendStatus"),
    runBtn: document.getElementById("runBtn"),
    datasetSelect: document.getElementById("datasetSelect"),
    capacityRange: document.getElementById("capacityRange"),
    capacityValue: document.getElementById("capacityValue"),
    speedInput: document.getElementById("speedInput"),
    stopMinInput: document.getElementById("stopMinInput"),
    orOptToggle: document.getElementById("orOptToggle"),
    nnOverlayToggle: document.getElementById("nnOverlayToggle"),
    multiTripToggle: document.getElementById("multiTripToggle"),
    customParcelPanel: document.getElementById("customParcelPanel"),
    addParcelForm: document.getElementById("addParcelForm"),
    resetParcelsBtn: document.getElementById("resetParcelsBtn"),
    pId: document.getElementById("pId"),
    pDest: document.getElementById("pDest"),
    pWeight: document.getElementById("pWeight"),
    pPrio: document.getElementById("pPrio"),
    pDeadline: document.getElementById("pDeadline"),
    pTier: document.getElementById("pTier"),
    manifestCount: document.getElementById("manifestCount"),
    manifestList: document.getElementById("manifestList"),
    kpiUtility: document.getElementById("kpiUtility"),
    kpiUtilitySub: document.getElementById("kpiUtilitySub"),
    kpiWeight: document.getElementById("kpiWeight"),
    weightBar: document.getElementById("weightBar"),
    kpiDistance: document.getElementById("kpiDistance"),
    kpiDistanceSub: document.getElementById("kpiDistanceSub"),
    kpiSla: document.getElementById("kpiSla"),
    kpiRuntime: document.getElementById("kpiRuntime"),
    tourOptBadge: document.getElementById("tourOptBadge"),
    networkSvg: document.getElementById("networkSvg"),
    mapTooltip: document.getElementById("mapTooltip"),
    tourSummaryBox: document.getElementById("tourSummaryBox"),
    slaTableBody: document.querySelector("#slaTable tbody"),
    greedyBars: document.getElementById("greedyBars"),
    sortedCountBadge: document.getElementById("sortedCountBadge"),
    sortedTableBody: document.querySelector("#sortedTable tbody"),
    dpTableWrap: document.getElementById("dpTableWrap"),
    dijkstraMatrixWrap: document.getElementById("dijkstraMatrixWrap"),
    multiTripWrap: document.getElementById("multiTripWrap"),
    benchmarkWrap: document.getElementById("benchmarkWrap"),
  };

  function setupTabs() {
    document.querySelectorAll(".tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(btn.dataset.tab).classList.add("active");
      });
    });
  }

  function renderManifestList() {
    const isSmall = state.dataset === "small";
    els.customParcelPanel.style.opacity = isSmall ? "1" : "0.6";
    els.addParcelForm.querySelectorAll("input, select, button").forEach((el) => {
      el.disabled = !isSmall;
    });
    els.manifestCount.textContent = isSmall
      ? `${state.parcels.length} parcels in editable manifest`
      : `Preset mode (${state.parcels.length} parcels loaded from CSV)`;

    els.manifestList.innerHTML = "";
    const preview = state.parcels.slice(0, 40);
    preview.forEach((p, idx) => {
      const div = document.createElement("div");
      div.className = "manifest-item";
      div.innerHTML = `
        <span><strong>${p.parcel_id}</strong> &rarr; ${p.destination} | ${p.weight_kg}kg | P${p.priority} | ${p.deadline_hr}h (${p.service_tier})</span>
        ${isSmall ? `<button type="button" title="Remove" data-idx="${idx}">&times;</button>` : ""}
      `;
      if (isSmall) {
        div.querySelector("button").addEventListener("click", () => {
          state.parcels.splice(idx, 1);
          renderManifestList();
          runPlanner();
        });
      }
      els.manifestList.appendChild(div);
    });
  }

  async function loadPreset(tag) {
    state.dataset = tag;
    const res = await fetch(`/api/preset/${tag}`);
    const data = await res.json();
    state.parcels = data.parcels;
    state.nodes = data.nodes;
    els.capacityRange.max = tag === "small" ? "100" : tag === "medium" ? "260" : "600";
    els.capacityRange.value = String(data.default_capacity_kg);
    els.capacityValue.textContent = `${data.default_capacity_kg} kg`;

    els.pDest.innerHTML = data.nodes
      .filter((n) => n !== "HUB")
      .map((n) => `<option value="${n}">${n}</option>`)
      .join("");
    renderManifestList();
  }

  async function runPlanner() {
    els.runBtn.disabled = true;
    els.runBtn.textContent = "Computing...";
    try {
      const payload = {
        dataset: state.dataset,
        capacity_kg: Number(els.capacityRange.value),
        speed_kmph: Number(els.speedInput.value),
        stop_minutes: Number(els.stopMinInput.value),
        apply_or_opt: els.orOptToggle.checked,
        multi_trip: els.multiTripToggle.checked,
        parcels: state.dataset === "small" ? state.parcels : null,
      };
      const res = await fetch("/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Planning error");
      state.lastResult = data;
      renderResults(data);
    } catch (err) {
      alert("Planner error: " + err.message);
    } finally {
      els.runBtn.disabled = false;
      els.runBtn.textContent = "Run Planner";
    }
  }

  function renderResults(data) {
    const kn = data.knapsack;
    const rt = data.routing;
    const pct = Math.min(100, Math.round((kn.loaded_weight_kg / data.capacity_kg) * 100));
    const gainRatio = kn.optimal_utility - kn.greedy_ratio_utility;
    const gainDl = kn.optimal_utility - kn.greedy_deadline_utility;

    els.kpiUtility.textContent = `${kn.optimal_utility}`;
    els.kpiUtilitySub.textContent = `+${gainRatio} vs Ratio Greedy | +${gainDl} vs Deadline Greedy`;

    els.kpiWeight.textContent = `${kn.loaded_weight_kg} / ${data.capacity_kg} kg`;
    els.weightBar.style.width = `${pct}%`;

    const savedKm = (rt.nn_distance_km - rt.refined_distance_km).toFixed(1);
    const savedPct = rt.nn_distance_km > 0 ? ((100 * (rt.nn_distance_km - rt.refined_distance_km)) / rt.nn_distance_km).toFixed(1) : "0.0";
    els.kpiDistance.textContent = `${rt.refined_distance_km} km`;
    els.kpiDistanceSub.textContent = `NN was ${rt.nn_distance_km} km (-${savedKm} km / ${savedPct}%)`;

    const lateCount = data.sla_rows.filter((r) => !r.on_time).length;
    els.kpiSla.textContent = lateCount === 0 ? "100% On Time" : `${lateCount} Late`;
    els.kpiSla.style.color = lateCount === 0 ? "var(--emerald)" : "var(--coral)";
    els.kpiRuntime.textContent = `Executed in ${data.runtime_ms} ms (${rt.total_trip_hr}h trip)`;

    if (rt.held_karp) {
      const ratio = (rt.refined_distance_km / Math.max(0.01, rt.held_karp.distance_km)).toFixed(3);
      els.tourOptBadge.textContent = `Held-Karp Exact: ${rt.held_karp.distance_km} km (ratio ${ratio})`;
    } else {
      els.tourOptBadge.textContent = `${rt.stops.length - 1} delivery stops`;
    }

    renderNetworkSvg(data);
    renderTourAndSla(data);
    renderKnapsackTab(data);
    renderDijkstraTab(data);
    renderMultiTripTab(data);
  }

  function renderNetworkSvg(data) {
    const svg = els.networkSvg;
    svg.innerHTML = "";
    if (!data.coords) {
      svg.innerHTML = `
        <text x="0" y="1.4" text-anchor="middle" fill="#475569" font-size="0.42" font-weight="600">
          ${data.hub_count}-Hub Graph (${data.road_count} roads) — ${data.routing.stops.length - 1} active stops
        </text>
        <text x="0" y="2.2" text-anchor="middle" fill="#64748b" font-size="0.32">
          Interactive geometric map is shown for the 12-hub Gurugram preset; tour &amp; SLA tables update for all sizes.
        </text>`;
      return;
    }

    // Invert Y axis so north hubs sit near top
    const mapPt = (name) => {
      const [x, y] = data.coords[name];
      return [x, 3.6 - y];
    };

    const defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");
    defs.innerHTML = `
      <marker id="arrowCoral" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#e11d48" />
      </marker>`;
    svg.appendChild(defs);

    // Draw base roads
    data.edges.forEach((e) => {
      const [x1, y1] = mapPt(e.source);
      const [x2, y2] = mapPt(e.target);
      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", x1);
      line.setAttribute("y1", y1);
      line.setAttribute("x2", x2);
      line.setAttribute("y2", y2);
      line.setAttribute("stroke", "#cbd5e1");
      line.setAttribute("stroke-width", "0.06");
      svg.appendChild(line);

      const lbl = document.createElementNS("http://www.w3.org/2000/svg", "text");
      lbl.setAttribute("x", (x1 + x2) / 2);
      lbl.setAttribute("y", (y1 + y2) / 2);
      lbl.setAttribute("fill", "#64748b");
      lbl.setAttribute("font-size", "0.24");
      lbl.setAttribute("text-anchor", "middle");
      lbl.textContent = String(e.distance_km);
      svg.appendChild(lbl);
    });

    // Optional Nearest-Neighbour overlay (straight stop-to-stop dashed indigo)
    if (els.nnOverlayToggle.checked && data.routing.nn_tour.length > 1) {
      const pts = data.routing.nn_tour.map((n) => mapPt(n).join(",")).join(" ");
      const poly = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
      poly.setAttribute("points", pts);
      poly.setAttribute("fill", "none");
      poly.setAttribute("stroke", "#4338ca");
      poly.setAttribute("stroke-width", "0.09");
      poly.setAttribute("stroke-dasharray", "0.18 0.14");
      poly.setAttribute("opacity", "0.75");
      svg.appendChild(poly);
    }

    // Draw optimized road route
    const road = data.routing.full_road_path;
    for (let i = 0; i < road.length - 1; i++) {
      const [x1, y1] = mapPt(road[i]);
      const [x2, y2] = mapPt(road[i + 1]);
      const dx = x2 - x1;
      const dy = y2 - y1;
      const len = Math.hypot(dx, dy) || 1;
      const sx1 = x1 + (dx / len) * 0.42;
      const sy1 = y1 + (dy / len) * 0.42;
      const sx2 = x2 - (dx / len) * 0.48;
      const sy2 = y2 - (dy / len) * 0.48;

      const path = document.createElementNS("http://www.w3.org/2000/svg", "line");
      path.setAttribute("x1", sx1);
      path.setAttribute("y1", sy1);
      path.setAttribute("x2", sx2);
      path.setAttribute("y2", sy2);
      path.setAttribute("stroke", "#e11d48");
      path.setAttribute("stroke-width", "0.11");
      path.setAttribute("marker-end", "url(#arrowCoral)");
      svg.appendChild(path);
    }

    // Draw nodes
    const activeStops = new Set(data.routing.stops.filter((s) => s !== data.depot));
    Object.keys(data.coords).forEach((name) => {
      const [cx, cy] = mapPt(name);
      const isDepot = name === data.depot;
      const isStop = activeStops.has(name);
      const fill = isDepot ? "#10b981" : isStop ? "#f59e0b" : "#e2e8f0";

      const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
      g.style.cursor = "pointer";

      const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
      circle.setAttribute("cx", cx);
      circle.setAttribute("cy", cy);
      circle.setAttribute("r", "0.42");
      circle.setAttribute("fill", fill);
      circle.setAttribute("stroke", "#0f172a");
      circle.setAttribute("stroke-width", "0.06");
      g.appendChild(circle);

      const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
      text.setAttribute("x", cx);
      text.setAttribute("y", cy + 0.08);
      text.setAttribute("text-anchor", "middle");
      text.setAttribute("font-size", "0.24");
      text.setAttribute("font-weight", "700");
      text.setAttribute("fill", "#0f172a");
      text.textContent = name;
      g.appendChild(text);

      g.addEventListener("mouseenter", () => {
        const eta = data.routing.arrival_eta_hr[name];
        const here = data.selected_parcels.filter((p) => p.destination === name).map((p) => p.parcel_id);
        els.mapTooltip.innerHTML = isDepot
          ? `<strong>${name} (Central Hub)</strong><br/>Trip start &amp; return depot`
          : isStop
          ? `<strong>${name}</strong><br/>ETA: ${eta} hr<br/>Parcels: ${here.join(", ")}`
          : `<strong>${name}</strong><br/>Transit / unvisited on Trip #1`;
        els.mapTooltip.classList.remove("hidden");
      });
      g.addEventListener("mouseleave", () => els.mapTooltip.classList.add("hidden"));
      svg.appendChild(g);
    });
  }

  function renderTourAndSla(data) {
    const rt = data.routing;
    els.tourSummaryBox.innerHTML = `
      <div><strong>Nearest-Neighbour Tour:</strong> ${rt.nn_tour.join(" &rarr; ")} (<strong>${rt.nn_distance_km} km</strong>)</div>
      <div><strong>After 2-opt:</strong> ${rt.two_opt_tour.join(" &rarr; ")} (<strong>${rt.two_opt_distance_km} km</strong>)</div>
      <div><strong>Final Refined Tour:</strong> ${rt.refined_tour.join(" &rarr; ")} (<strong>${rt.refined_distance_km} km</strong>)</div>
      <div><strong>Expanded Physical Road Path:</strong> ${rt.full_road_path.join(" &rarr; ")}</div>
    `;

    els.slaTableBody.innerHTML = data.sla_rows
      .map(
        (r) => `
      <tr>
        <td><strong>${r.parcel_id}</strong></td>
        <td>${r.destination}</td>
        <td>${r.eta_hr.toFixed(2)}h</td>
        <td>${r.deadline_hr.toFixed(1)}h</td>
        <td>${r.slack_hr >= 0 ? "+" : ""}${r.slack_hr.toFixed(2)}h</td>
        <td><span class="badge ${r.on_time ? "badge-green" : "badge-red"}">${r.on_time ? "ON TIME" : "LATE"}</span></td>
      </tr>`
      )
      .join("");
  }

  function renderKnapsackTab(data) {
    const kn = data.knapsack;
    const maxU = Math.max(1, kn.optimal_utility, kn.greedy_ratio_utility, kn.greedy_deadline_utility);
    const bars = [
      { label: "0/1 Knapsack DP (Exact)", val: kn.optimal_utility, color: "#0f766e" },
      { label: "Greedy (Utility / Weight)", val: kn.greedy_ratio_utility, color: "#d97706" },
      { label: "Greedy (Earliest Deadline)", val: kn.greedy_deadline_utility, color: "#e11d48" },
    ];
    els.greedyBars.innerHTML = bars
      .map(
        (b) => `
      <div class="bar-row">
        <strong>${b.label}</strong>
        <div class="bar-track"><div class="bar-fill" style="width:${((b.val / maxU) * 100).toFixed(1)}%; background:${b.color};"></div></div>
        <span><strong>${b.val}</strong> util</span>
      </div>`
      )
      .join("");

    const selectedSet = new Set(data.selected_parcels.map((p) => p.parcel_id));
    els.sortedCountBadge.textContent = `${data.sorted_parcels.length} parcels`;
    els.sortedTableBody.innerHTML = data.sorted_parcels
      .slice(0, 120)
      .map((p, idx) => {
        const picked = selectedSet.has(p.parcel_id);
        return `
        <tr class="${picked ? "row-picked" : ""}">
          <td>${idx + 1}</td>
          <td>${p.parcel_id}</td>
          <td>${p.destination}</td>
          <td>${p.weight_kg}</td>
          <td>${p.priority}</td>
          <td>${p.deadline_hr}h</td>
          <td>${p.service_tier}</td>
          <td>${p.utility}</td>
          <td><span class="badge ${picked ? "badge-green" : "badge-slate"}">${picked ? "PACKED" : "LATER"}</span></td>
        </tr>`;
      })
      .join("");

    if (!kn.dp_rows.length) {
      els.dpTableWrap.innerHTML = `<p style="padding:12px; color:var(--muted);">DP table preview is shown for manifests up to 30 parcels (current: ${data.sorted_parcels.length}). Optimal DP utility = <strong>${kn.optimal_utility}</strong>.</p>`;
      return;
    }

    const ths = kn.dp_columns.map((c) => `<th>${c}kg</th>`).join("");
    const trs = kn.dp_rows
      .map(
        (row) => `
      <tr class="${row.selected ? "row-picked" : ""}">
        <td><strong>${row.label}</strong></td>
        ${row.values.map((v) => `<td>${v}</td>`).join("")}
      </tr>`
      )
      .join("");
    els.dpTableWrap.innerHTML = `<table><thead><tr><th>Item</th>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
  }

  function renderDijkstraTab(data) {
    const mat = data.routing.dist_matrix;
    const stops = Object.keys(mat);
    if (!stops.length) {
      els.dijkstraMatrixWrap.innerHTML = `<p style="padding:12px; color:var(--muted);">Matrix contains ${data.routing.stops.length}&times;${data.routing.stops.length} entries (display capped at 20&times;20 stops for readability).</p>`;
      return;
    }
    const ths = stops.map((s) => `<th>${s}</th>`).join("");
    const trs = stops
      .map(
        (u) => `
      <tr>
        <th>${u}</th>
        ${stops.map((v) => `<td>${mat[u][v].toFixed(1)}</td>`).join("")}
      </tr>`
      )
      .join("");
    els.dijkstraMatrixWrap.innerHTML = `<table><thead><tr><th>From \\ To</th>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
  }

  function renderMultiTripTab(data) {
    if (!data.multi_trips.length) {
      els.multiTripWrap.innerHTML = `<p style="color:var(--muted);">Enable "Compute Multi-Trip Queue" in the left panel to schedule all remaining trips.</p>`;
      return;
    }
    els.multiTripWrap.innerHTML = data.multi_trips
      .map(
        (tr) => `
      <div class="trip-card">
        <h4>Trip #${tr.trip_number} &mdash; ${tr.distance_km} km (${tr.duration_hr}h)</h4>
        <div><strong>Load:</strong> ${tr.loaded_kg} / ${tr.capacity_kg} kg (${tr.parcel_count} parcels, utility ${tr.utility})</div>
        <div><strong>Stops (${tr.stops}):</strong> ${tr.tour.join(" &rarr; ")}</div>
        <div><strong>Parcels:</strong> ${tr.parcel_ids.join(", ")}</div>
        <div style="margin-top:4px;"><span class="badge ${tr.late_count === 0 ? "badge-green" : "badge-red"}">${tr.late_count === 0 ? "0 Late" : `${tr.late_count} Late`}</span></div>
      </div>`
      )
      .join("");
  }

  async function loadBenchmarks() {
    try {
      const res = await fetch("/api/benchmarks");
      const b = await res.json();
      const sortRows = Object.entries(b.sorting.series_ms)
        .map(([k, vals]) => `<tr><td>${k}</td>${vals.map((v) => `<td>${v}</td>`).join("")}</tr>`)
        .join("");
      const pipeRows = b.pipeline
        .map(
          (r) =>
            `<tr><td>${r.dataset}</td><td>${r.parcels}</td><td>${r.sort_ms}</td><td>${r.knapsack_ms}</td><td>${r.dijkstra_full_ms}</td><td>${r.two_opt_naive_ms}</td><td><strong>${r.refined_opt_ms}</strong></td><td>${r.nn_km} &rarr; ${r.refined_km}</td></tr>`
        )
        .join("");

      els.benchmarkWrap.innerHTML = `
        <div class="bench-box">
          <h4>Sorting Runtime (ms)</h4>
          <table><thead><tr><th>Algorithm</th>${b.sorting.sizes.map((s) => `<th>n=${s}</th>`).join("")}</tr></thead><tbody>${sortRows}</tbody></table>
        </div>
        <div class="bench-box">
          <h4>End-to-End Pipeline Comparison (ms)</h4>
          <table><thead><tr><th>Set</th><th>n</th><th>Sort</th><th>DP</th><th>Dijk</th><th>2opt-N</th><th>FastOpt</th><th>km</th></tr></thead><tbody>${pipeRows}</tbody></table>
        </div>`;
    } catch {
      els.benchmarkWrap.innerHTML = `<p>Benchmark metrics unavailable.</p>`;
    }
  }

  async function init() {
    setupTabs();
    try {
      const health = await fetch("/api/health");
      if (!health.ok) throw new Error("offline");
      state.liveBackend = true;
      els.backendStatus.textContent = "Live Python Engine";
      els.backendStatus.className = "status-pill status-live";
    } catch {
      els.backendStatus.textContent = "Start server: python3 app.py";
      els.backendStatus.className = "status-pill status-offline";
      return;
    }

    els.capacityRange.addEventListener("input", () => {
      els.capacityValue.textContent = `${els.capacityRange.value} kg`;
    });
    els.capacityRange.addEventListener("change", runPlanner);
    els.datasetSelect.addEventListener("change", async () => {
      await loadPreset(els.datasetSelect.value);
      await runPlanner();
    });
    els.orOptToggle.addEventListener("change", runPlanner);
    els.multiTripToggle.addEventListener("change", runPlanner);
    els.nnOverlayToggle.addEventListener("change", () => {
      if (state.lastResult) renderNetworkSvg(state.lastResult);
    });
    els.runBtn.addEventListener("click", runPlanner);
    els.resetParcelsBtn.addEventListener("click", async () => {
      await loadPreset("small");
      await runPlanner();
    });

    els.addParcelForm.addEventListener("submit", (e) => {
      e.preventDefault();
      state.parcels.push({
        parcel_id: els.pId.value.trim() || `CR${116 + state.parcels.length}`,
        destination: els.pDest.value,
        weight_kg: Number(els.pWeight.value),
        priority: Number(els.pPrio.value),
        deadline_hr: Number(els.pDeadline.value),
        service_tier: els.pTier.value,
      });
      els.pId.value = `CR${101 + state.parcels.length}`;
      renderManifestList();
      runPlanner();
    });

    await loadPreset("small");
    await Promise.all([runPlanner(), loadBenchmarks()]);
  }

  init();
})();
