"""Unit and property-based verification suite for Mini-Courier Planner."""

from __future__ import annotations

import itertools
import os
import random
import unittest

from planner.engine import plan_all_trips, plan_single_trip
from planner.knapsack import (
    knapsack_dp_1d,
    knapsack_dp_2d,
    knapsack_dp_memo,
)
from planner.models import INF, Parcel, RoadNetwork, load_network, load_parcels
from planner.routing import (
    build_distance_matrix,
    dijkstra,
    dijkstra_targets,
    floyd_warshall,
    held_karp_tsp,
    nearest_neighbour_tsp,
    or_opt_relocate,
    reconstruct_path,
    two_opt_delta,
    two_opt_naive,
)
from planner.sorting import (
    heap_sort,
    insertion_sort,
    merge_sort,
    parcel_priority_key,
    quick_sort,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _make_random_network(num_nodes: int, seed: int = 101) -> RoadNetwork:
    rng = random.Random(seed)
    net = RoadNetwork()
    names = ["HUB"] + [f"H{i:03d}" for i in range(1, num_nodes)]
    # Spanning tree first so graph is guaranteed connected
    for i in range(1, num_nodes):
        parent = rng.randrange(0, i)
        net.add_road(names[parent], names[i], round(rng.uniform(1.5, 18.0), 1))
    # Extra cross-links
    seen = set()
    for u in names:
        for v, _ in net.neighbors(u):
            seen.add((u, v))
    for _ in range(num_nodes * 2):
        u, v = rng.sample(names, 2)
        if (u, v) not in seen:
            net.add_road(u, v, round(rng.uniform(1.5, 22.0), 1))
            seen.add((u, v))
            seen.add((v, u))
    return net


def _make_random_parcels(count: int, hubs: list[str], seed: int = 101) -> list[Parcel]:
    rng = random.Random(seed)
    return [
        Parcel(
            parcel_id=f"P{i:04d}",
            destination=rng.choice(hubs),
            weight_kg=rng.randint(2, 18),
            priority=rng.randint(1, 5),
            deadline_hr=float(rng.choice([3, 4, 5, 6, 8, 10, 12, 15])),
            service_tier=rng.choice(["EXPRESS", "STANDARD"]),
        )
        for i in range(count)
    ]


class TestSortingAlgorithms(unittest.TestCase):
    def setUp(self) -> None:
        self.hubs = [f"H{i:02d}" for i in range(1, 20)]
        self.parcels = _make_random_parcels(250, self.hubs, seed=7)

    def test_01_merge_sort_matches_builtin(self) -> None:
        expected = [parcel_priority_key(p) for p in sorted(self.parcels, key=parcel_priority_key)]
        actual = [parcel_priority_key(p) for p in merge_sort(self.parcels)]
        self.assertEqual(actual, expected)

    def test_02_merge_sort_is_stable_on_ties(self) -> None:
        tied = [
            Parcel("A", "H1", 5, 4, 5.0, "EXPRESS"),
            Parcel("B", "H2", 8, 4, 5.0, "EXPRESS"),
            Parcel("C", "H3", 3, 4, 5.0, "EXPRESS"),
        ]
        res = merge_sort(tied)
        self.assertEqual([p.parcel_id for p in res], ["A", "B", "C"])

    def test_03_quick_heap_insertion_agree(self) -> None:
        ref = [parcel_priority_key(p) for p in merge_sort(self.parcels)]
        for fn in (quick_sort, heap_sort, insertion_sort):
            with self.subTest(algorithm=fn.__name__):
                self.assertEqual([parcel_priority_key(p) for p in fn(self.parcels)], ref)

    def test_04_empty_and_single_edge_cases(self) -> None:
        for fn in (merge_sort, quick_sort, heap_sort, insertion_sort):
            self.assertEqual(fn([]), [])
            self.assertEqual(fn(self.parcels[:1]), self.parcels[:1])


class TestKnapsackDP(unittest.TestCase):
    def test_05_2d_dp_matches_bruteforce(self) -> None:
        for trial in range(15):
            sample = _make_random_parcels(11, ["H1", "H2", "H3"], seed=50 + trial)
            cap = 35
            bf_best = max(
                sum(p.utility for p in comb)
                for r in range(len(sample) + 1)
                for comb in itertools.combinations(sample, r)
                if sum(p.weight_kg for p in comb) <= cap
            )
            val, chosen, _ = knapsack_dp_2d(sample, cap)
            self.assertEqual(val, bf_best)
            self.assertLessEqual(sum(p.weight_kg for p in chosen), cap)
            self.assertEqual(sum(p.utility for p in chosen), val)

    def test_06_memo_and_1d_agree_with_2d(self) -> None:
        sample = _make_random_parcels(50, ["H1", "H2", "H3"], seed=88)
        cap = 110
        v2d, chosen_2d, _ = knapsack_dp_2d(sample, cap)
        vmemo, chosen_memo = knapsack_dp_memo(sample, cap)
        v1d = knapsack_dp_1d(sample, cap)
        self.assertEqual(v2d, vmemo)
        self.assertEqual(v2d, v1d)
        self.assertEqual(sum(p.utility for p in chosen_memo), vmemo)
        self.assertLessEqual(sum(p.weight_kg for p in chosen_2d), cap)

    def test_07_zero_capacity_and_overweight_item(self) -> None:
        heavy = [Parcel("HVY", "H1", 99, 5, 2.0, "EXPRESS")]
        v0, ch0, _ = knapsack_dp_2d(heavy, 0)
        self.assertEqual((v0, ch0), (0, []))
        v1, ch1, _ = knapsack_dp_2d(heavy, 20)
        self.assertEqual((v1, ch1), (0, []))


class TestGraphAndTSP(unittest.TestCase):
    def test_08_dijkstra_matches_floyd_warshall(self) -> None:
        net = _make_random_network(35, seed=19)
        fw = floyd_warshall(net)
        for src in net.nodes()[:10]:
            dist, _ = dijkstra(net, src)
            for dst in net.nodes():
                self.assertAlmostEqual(dist[dst], fw[src][dst], places=7)

    def test_09_early_stop_dijkstra_matches_full(self) -> None:
        net = _make_random_network(80, seed=23)
        targets = net.nodes()[5:20]
        full_d, _ = dijkstra(net, "HUB")
        early_d, early_prev = dijkstra_targets(net, "HUB", targets)
        for t in targets:
            self.assertAlmostEqual(early_d[t], full_d[t], places=7)
            path = reconstruct_path(early_prev, "HUB", t)
            self.assertEqual(path[0], "HUB")
            self.assertEqual(path[-1], t)

    def test_10_negative_road_weight_rejected(self) -> None:
        net = RoadNetwork()
        with self.assertRaises(ValueError):
            net.add_road("HUB", "A", -2.5)

    def test_11_held_karp_bounds_nn_and_local_search(self) -> None:
        net = _make_random_network(30, seed=31)
        stops = net.nodes()[1:9]
        matrix, _ = build_distance_matrix(net, ["HUB"] + stops)
        nn_tour, nn_len = nearest_neighbour_tsp(matrix, "HUB", stops)
        self.assertEqual(nn_tour[0], "HUB")
        self.assertEqual(nn_tour[-1], "HUB")
        self.assertEqual(sorted(nn_tour[:-1]), sorted(["HUB"] + stops))

        t2_naive, l2_naive = two_opt_naive(matrix, nn_tour)
        t2_delta, l2_delta = two_opt_delta(matrix, nn_tour)
        self.assertEqual(t2_naive, t2_delta)
        self.assertAlmostEqual(l2_naive, l2_delta, places=7)

        _, l_or = or_opt_relocate(matrix, t2_delta)
        _, exact_len = held_karp_tsp(matrix, "HUB", stops)
        self.assertLessEqual(exact_len, l_or + 1e-7)
        self.assertLessEqual(l_or, l2_delta + 1e-7)
        self.assertLessEqual(l2_delta, nn_len + 1e-7)


class TestEndToEndEngine(unittest.TestCase):
    def test_12_small_dataset_and_multi_trip_dispatch(self) -> None:
        net = load_network(os.path.join(BASE_DIR, "data", "network_small.csv"))
        parcels = load_parcels(os.path.join(BASE_DIR, "data", "parcels_small.csv"))
        trips = plan_all_trips(parcels, net, depot="HUB", capacity_kg=45)
        dispatched_ids = [p.parcel_id for tr in trips for p in tr.selected_parcels]
        self.assertEqual(sorted(dispatched_ids), sorted(p.parcel_id for p in parcels))
        self.assertEqual(len(trips[0].missed_deadlines), 0)

    def test_13_unreachable_destination_isolated_cleanly(self) -> None:
        net = load_network(os.path.join(BASE_DIR, "data", "network_small.csv"))
        net.add_road("ISLAND_A", "ISLAND_B", 5.0)
        parcels = [
            Parcel("OK1", "S14", 5, 4, 5.0, "EXPRESS"),
            Parcel("BAD", "ISLAND_A", 5, 5, 3.0, "EXPRESS"),
        ]
        summary = plan_single_trip(parcels, net, depot="HUB", capacity_kg=20)
        self.assertEqual([p.parcel_id for p in summary.selected_parcels], ["OK1"])
        self.assertEqual([p.parcel_id for p in summary.unreachable_parcels], ["BAD"])
        self.assertEqual(summary.dist_matrix["HUB"]["S14"], 3.5)
        self.assertNotEqual(summary.dist_matrix["HUB"]["S14"], INF)

    def test_14_web_api_payload_and_custom_parcel(self) -> None:
        from app import run_plan_payload

        res = run_plan_payload({"dataset": "small", "capacity_kg": 45})
        self.assertEqual(res["knapsack"]["optimal_utility"], 550)
        self.assertEqual(res["routing"]["refined_distance_km"], 37.5)
        self.assertEqual(len(res["multi_trips"]), 4)

        custom = list(res["sorted_parcels"]) + [
            {
                "parcel_id": "CR999",
                "destination": "CYB",
                "weight_kg": 3,
                "priority": 5,
                "deadline_hr": 2.0,
                "service_tier": "EXPRESS",
            }
        ]
        res2 = run_plan_payload({"dataset": "small", "capacity_kg": 45, "parcels": custom})
        self.assertGreater(res2["knapsack"]["optimal_utility"], 550)


if __name__ == "__main__":
    unittest.main(verbosity=2)
