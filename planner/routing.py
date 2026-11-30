"""Graph shortest paths (Dijkstra / Floyd-Warshall) and TSP route planners."""

from __future__ import annotations

import heapq
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .models import INF, RoadNetwork


def dijkstra(
    network: RoadNetwork, source: str
) -> Tuple[Dict[str, float], Dict[str, Optional[str]]]:
    """Standard single-source shortest path using a binary min-heap.

    Time: O((V + E) log V), Space: O(V). Requires non-negative edge weights.
    """
    dist: Dict[str, float] = {v: INF for v in network.nodes()}
    prev: Dict[str, Optional[str]] = {v: None for v in network.nodes()}
    if source not in network:
        return dist, prev

    dist[source] = 0.0
    pq: List[Tuple[float, str]] = [(0.0, source)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in network.neighbors(u):
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))

    return dist, prev


def dijkstra_targets(
    network: RoadNetwork, source: str, targets: Iterable[str]
) -> Tuple[Dict[str, float], Dict[str, Optional[str]]]:
    """Target-aware Dijkstra that terminates as soon as all target stops settle.

    Since a courier trip visits k << V stops, stopping once every required stop
    is popped from the min-heap avoids relaxing the rest of a large city graph.
    """
    dist: Dict[str, float] = {v: INF for v in network.nodes()}
    prev: Dict[str, Optional[str]] = {v: None for v in network.nodes()}
    if source not in network:
        return dist, prev

    remaining: Set[str] = set(targets) & set(network.nodes())
    dist[source] = 0.0
    pq: List[Tuple[float, str]] = [(0.0, source)]
    settled: Set[str] = set()

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u] or u in settled:
            continue
        settled.add(u)
        remaining.discard(u)
        if not remaining:
            break
        for v, w in network.neighbors(u):
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))

    return dist, prev


def floyd_warshall(network: RoadNetwork) -> Dict[str, Dict[str, float]]:
    """All-pairs shortest paths in O(V^3) used as an independent test oracle."""
    nodes = network.nodes()
    dist = {u: {v: (0.0 if u == v else INF) for v in nodes} for u in nodes}
    for u in nodes:
        for v, w in network.neighbors(u):
            if w < dist[u][v]:
                dist[u][v] = w
    for k in nodes:
        dk = dist[k]
        for i in nodes:
            dik = dist[i][k]
            if dik == INF:
                continue
            di = dist[i]
            for j in nodes:
                cand = dik + dk[j]
                if cand < di[j]:
                    di[j] = cand
    return dist


def reconstruct_path(
    prev: Dict[str, Optional[str]], source: str, target: str
) -> List[str]:
    """Rebuild road path from source to target using Dijkstra predecessor links."""
    path: List[str] = []
    cur: Optional[str] = target
    while cur is not None:
        path.append(cur)
        if cur == source:
            break
        cur = prev.get(cur)
    path.reverse()
    return path if path and path[0] == source else []


def build_distance_matrix(
    network: RoadNetwork, stops: List[str], early_stop: bool = True
) -> Tuple[Dict[str, Dict[str, float]], Dict[str, Dict[str, Optional[str]]]]:
    """Run Dijkstra from each stop (plus depot) to build pairwise distances."""
    matrix: Dict[str, Dict[str, float]] = {}
    prev_maps: Dict[str, Dict[str, Optional[str]]] = {}
    stop_set = set(stops)
    for src in stops:
        if early_stop:
            dist, prev = dijkstra_targets(network, src, stop_set - {src})
        else:
            dist, prev = dijkstra(network, src)
        matrix[src] = {dst: dist.get(dst, INF) for dst in stops}
        prev_maps[src] = prev
    return matrix, prev_maps


def tour_distance(matrix: Dict[str, Dict[str, float]], tour: List[str]) -> float:
    """Total distance of a closed delivery tour."""
    return sum(matrix[tour[i]][tour[i + 1]] for i in range(len(tour) - 1))


def nearest_neighbour_tsp(
    matrix: Dict[str, Dict[str, float]], depot: str, stops: List[str]
) -> Tuple[List[str], float]:
    """Nearest-Neighbour TSP approximation starting and ending at depot.

    Time: O(k^2) for k delivery stops. Uses lexicographic tie-breaking for
    deterministic, reproducible tours.
    """
    unvisited = set(stops) - {depot}
    tour = [depot]
    cur = depot
    total = 0.0
    while unvisited:
        nxt = min(unvisited, key=lambda s: (matrix[cur][s], s))
        total += matrix[cur][nxt]
        tour.append(nxt)
        unvisited.remove(nxt)
        cur = nxt
    total += matrix[cur][depot]
    tour.append(depot)
    return tour, total


def two_opt_naive(
    matrix: Dict[str, Dict[str, float]], tour: List[str]
) -> Tuple[List[str], float]:
    """Baseline 2-opt that recomputes full tour distance per candidate (O(k^3)/pass)."""
    best = list(tour)
    best_len = tour_distance(matrix, best)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best) - 2):
            for j in range(i + 1, len(best) - 1):
                cand = best[:i] + best[i : j + 1][::-1] + best[j + 1 :]
                cand_len = tour_distance(matrix, cand)
                if cand_len < best_len - 1e-9:
                    best, best_len, improved = cand, cand_len, True
    return best, best_len


def two_opt_delta(
    matrix: Dict[str, Dict[str, float]], tour: List[str]
) -> Tuple[List[str], float]:
    """O(1) delta-evaluated 2-opt local search (O(k^2) per pass).

    Reversing segment [i..j] replaces edges (a, b) and (c, d) with (a, c) and (b, d),
    where a = tour[i-1], b = tour[i], c = tour[j], d = tour[j+1].
    """
    best = list(tour)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best) - 2):
            for j in range(i + 1, len(best) - 1):
                a, b, c, d = best[i - 1], best[i], best[j], best[j + 1]
                delta = (matrix[a][c] + matrix[b][d]) - (matrix[a][b] + matrix[c][d])
                if delta < -1e-9:
                    best[i : j + 1] = best[i : j + 1][::-1]
                    improved = True
    return best, tour_distance(matrix, best)


def or_opt_relocate(
    matrix: Dict[str, Dict[str, float]], tour: List[str]
) -> Tuple[List[str], float]:
    """Or-opt (1-node relocation) local search refined after 2-opt.

    Moves a single stop from position i to a better gap between (p, q) in O(1)
    delta evaluation, often escaping local minima that 2-opt alone misses.
    """
    best = list(tour)
    n = len(best)
    if n <= 4:
        return best, tour_distance(matrix, best)

    improved = True
    while improved:
        improved = False
        for i in range(1, n - 1):
            u = best[i]
            prev_u, next_u = best[i - 1], best[i + 1]
            remove_gain = matrix[prev_u][next_u] - (matrix[prev_u][u] + matrix[u][next_u])

            best_pos = -1
            best_delta = -1e-9
            for j in range(0, n - 1):
                if j == i - 1 or j == i:
                    continue
                p, q = best[j], best[j + 1]
                insert_cost = (matrix[p][u] + matrix[u][q]) - matrix[p][q]
                delta = remove_gain + insert_cost
                if delta < best_delta:
                    best_delta = delta
                    best_pos = j

            if best_pos != -1:
                node = best.pop(i)
                target_idx = best_pos + 1 if best_pos < i else best_pos
                best.insert(target_idx, node)
                improved = True
                break
    return best, tour_distance(matrix, best)


def held_karp_tsp(
    matrix: Dict[str, Dict[str, float]], depot: str, stops: List[str]
) -> Tuple[List[str], float]:
    """Exact TSP solver using Held-Karp bitmask Dynamic Programming.

    Time: O(k^2 * 2^k), Space: O(k * 2^k). Exponential, so only used to verify
    heuristic quality on small stop counts (k <= 14).
    """
    others = [s for s in stops if s != depot]
    k = len(others)
    if k == 0:
        return [depot, depot], 0.0

    # dp[(mask, last_idx)] = (min_cost, parent_idx)
    dp: Dict[Tuple[int, int], Tuple[float, int]] = {}
    for i, node in enumerate(others):
        dp[(1 << i, i)] = (matrix[depot][node], -1)

    for mask in range(1, 1 << k):
        for last in range(k):
            if not (mask & (1 << last)):
                continue
            cur_cost, _ = dp[(mask, last)]
            u = others[last]
            for nxt in range(k):
                if mask & (1 << nxt):
                    continue
                nmask = mask | (1 << nxt)
                ncost = cur_cost + matrix[u][others[nxt]]
                state = (nmask, nxt)
                if state not in dp or ncost < dp[state][0]:
                    dp[state] = (ncost, last)

    full_mask = (1 << k) - 1
    best_cost = INF
    best_last = -1
    for last in range(k):
        cand = dp[(full_mask, last)][0] + matrix[others[last]][depot]
        if cand < best_cost:
            best_cost = cand
            best_last = last

    # Reconstruct optimal tour
    order: List[str] = []
    mask = full_mask
    cur = best_last
    while cur != -1:
        order.append(others[cur])
        _, parent = dp[(mask, cur)]
        mask ^= 1 << cur
        cur = parent
    order.reverse()
    return [depot, *order, depot], best_cost


def expand_full_route(
    prev_maps: Dict[str, Dict[str, Optional[str]]], tour: List[str]
) -> List[str]:
    """Expand high-level stop sequence into full road-by-road node sequence."""
    if not tour:
        return []
    full = [tour[0]]
    for u, v in zip(tour, tour[1:]):
        leg = reconstruct_path(prev_maps[u], u, v)
        full.extend(leg[1:])
    return full
