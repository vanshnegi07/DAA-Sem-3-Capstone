"""0/1 Knapsack Dynamic Programming and Greedy baselines (Phase 2b)."""

from __future__ import annotations

import sys
from typing import Dict, List, Tuple

from .models import Parcel


def knapsack_dp_2d(
    parcels: List[Parcel], capacity: int
) -> Tuple[int, List[Parcel], List[List[int]]]:
    """Bottom-up 2D Dynamic Programming for exact 0/1 Knapsack.

    Recurrence:
        dp[i][w] = dp[i-1][w]                                     if weight_i > w
        dp[i][w] = max(dp[i-1][w], dp[i-1][w - weight_i] + val_i) otherwise

    Time: O(n * W), Space: O(n * W) to enable exact parcel traceback.
    Returns (optimal_utility, selected_parcels, dp_table).
    """
    if capacity <= 0 or not parcels:
        return 0, [], [[0] * (max(0, capacity) + 1) for _ in range(len(parcels) + 1)]

    n = len(parcels)
    dp: List[List[int]] = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        p = parcels[i - 1]
        wt, val = p.weight_kg, p.utility
        prev_row = dp[i - 1]
        cur_row = dp[i]
        for w in range(capacity + 1):
            best = prev_row[w]
            if wt <= w:
                take = prev_row[w - wt] + val
                if take > best:
                    best = take
            cur_row[w] = best

    # Traceback to recover chosen parcels in sorted order
    selected: List[Parcel] = []
    rem_w = capacity
    for i in range(n, 0, -1):
        if dp[i][rem_w] != dp[i - 1][rem_w]:
            chosen_p = parcels[i - 1]
            selected.append(chosen_p)
            rem_w -= chosen_p.weight_kg
    selected.reverse()

    return dp[n][capacity], selected, dp


def knapsack_dp_memo(parcels: List[Parcel], capacity: int) -> Tuple[int, List[Parcel]]:
    """Top-down memoized 0/1 Knapsack DP (demonstrates overlapping subproblems)."""
    if capacity <= 0 or not parcels:
        return 0, []

    old_limit = sys.getrecursionlimit()
    needed = len(parcels) + 50
    if needed > old_limit:
        sys.setrecursionlimit(needed)

    memo: Dict[Tuple[int, int], int] = {}

    def _solve(idx: int, rem: int) -> int:
        if idx < 0 or rem <= 0:
            return 0
        state = (idx, rem)
        if state in memo:
            return memo[state]
        p = parcels[idx]
        best = _solve(idx - 1, rem)
        if p.weight_kg <= rem:
            take = _solve(idx - 1, rem - p.weight_kg) + p.utility
            if take > best:
                best = take
        memo[state] = best
        return best

    try:
        best_val = _solve(len(parcels) - 1, capacity)
        selected: List[Parcel] = []
        rem_w = capacity
        for idx in range(len(parcels) - 1, -1, -1):
            if _solve(idx, rem_w) != _solve(idx - 1, rem_w):
                selected.append(parcels[idx])
                rem_w -= parcels[idx].weight_kg
        selected.reverse()
        return best_val, selected
    finally:
        if needed > old_limit:
            sys.setrecursionlimit(old_limit)


def knapsack_dp_1d(parcels: List[Parcel], capacity: int) -> int:
    """Space-optimized 1D Knapsack DP (value only).

    Time: O(n * W), Space: O(W). Iterates capacity backwards to prevent
    re-using the same parcel multiple times (0/1 constraint).
    """
    if capacity <= 0 or not parcels:
        return 0
    dp = [0] * (capacity + 1)
    for p in parcels:
        wt, val = p.weight_kg, p.utility
        if wt > capacity:
            continue
        for w in range(capacity, wt - 1, -1):
            cand = dp[w - wt] + val
            if cand > dp[w]:
                dp[w] = cand
    return dp[capacity]


def knapsack_greedy_ratio(parcels: List[Parcel], capacity: int) -> Tuple[int, List[Parcel]]:
    """Greedy baseline sorted by utility-to-weight ratio (suboptimal for 0/1)."""
    ranked = sorted(
        parcels,
        key=lambda p: (p.utility / p.weight_kg, p.utility),
        reverse=True,
    )
    total_val = 0
    total_wt = 0
    chosen: List[Parcel] = []
    for p in ranked:
        if total_wt + p.weight_kg <= capacity:
            chosen.append(p)
            total_wt += p.weight_kg
            total_val += p.utility
    return total_val, chosen


def knapsack_greedy_deadline(parcels: List[Parcel], capacity: int) -> Tuple[int, List[Parcel]]:
    """Greedy baseline taking parcels strictly in already-sorted deadline order."""
    total_val = 0
    total_wt = 0
    chosen: List[Parcel] = []
    for p in parcels:
        if total_wt + p.weight_kg <= capacity:
            chosen.append(p)
            total_wt += p.weight_kg
            total_val += p.utility
    return total_val, chosen
