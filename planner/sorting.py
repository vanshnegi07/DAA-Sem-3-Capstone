"""Sorting algorithms for parcel prioritization (Phase 2a)."""

from __future__ import annotations

from typing import Callable, List, TypeVar

from .models import Parcel

T = TypeVar("T")


def parcel_priority_key(parcel: Parcel) -> tuple:
    """Sort key: earliest deadline first, then highest priority, then EXPRESS tier."""
    tier_rank = 0 if parcel.service_tier.upper() == "EXPRESS" else 1
    return (parcel.deadline_hr, -parcel.priority, tier_rank)


def merge_sort(items: List[T], key: Callable[[T], object] = parcel_priority_key) -> List[T]:
    """Stable Merge Sort.

    Time: O(n log n) in best, average, and worst cases.
    Space: O(n) auxiliary space.
    Stability: Preserves original arrival order on equal keys via '<='.
    """
    n = len(items)
    if n <= 1:
        return list(items)

    mid = n // 2
    left = merge_sort(items[:mid], key=key)
    right = merge_sort(items[mid:], key=key)
    return _merge(left, right, key)


def _merge(left: List[T], right: List[T], key: Callable[[T], object]) -> List[T]:
    merged: List[T] = []
    i = j = 0
    len_l, len_r = len(left), len(right)
    while i < len_l and j < len_r:
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    if i < len_l:
        merged.extend(left[i:])
    if j < len_r:
        merged.extend(right[j:])
    return merged


def quick_sort(items: List[T], key: Callable[[T], object] = parcel_priority_key) -> List[T]:
    """3-way Quick Sort with median-of-three pivot selection (unstable).

    3-way partitioning handles duplicate deadlines/priorities cleanly in linear
    pass per level. Average O(n log n), worst-case O(n^2), Space O(log n).
    """
    arr = list(items)

    def _partition_3way(lo: int, hi: int) -> None:
        while lo < hi:
            mid = (lo + hi) // 2
            # Median-of-three pivot value
            a, b, c = key(arr[lo]), key(arr[mid]), key(arr[hi])
            if (a <= b <= c) or (c <= b <= a):
                pivot_idx = mid
            elif (b <= a <= c) or (c <= a <= b):
                pivot_idx = lo
            else:
                pivot_idx = hi
            arr[lo], arr[pivot_idx] = arr[pivot_idx], arr[lo]
            pivot = key(arr[lo])

            lt, gt, i = lo, hi, lo + 1
            while i <= gt:
                cur_k = key(arr[i])
                if cur_k < pivot:
                    arr[lt], arr[i] = arr[i], arr[lt]
                    lt += 1
                    i += 1
                elif cur_k > pivot:
                    arr[i], arr[gt] = arr[gt], arr[i]
                    gt -= 1
                else:
                    i += 1

            # Recurse on smaller side first to bound stack depth to O(log n)
            if lt - lo < hi - gt:
                _partition_3way(lo, lt - 1)
                lo = gt + 1
            else:
                _partition_3way(gt + 1, hi)
                hi = lt - 1

    _partition_3way(0, len(arr) - 1)
    return arr


def heap_sort(items: List[T], key: Callable[[T], object] = parcel_priority_key) -> List[T]:
    """In-place Heap Sort using a binary max-heap (unstable).

    Time: O(n log n) in best, average, and worst cases.
    Space: O(1) auxiliary beyond the copied output array.
    """
    arr = list(items)
    n = len(arr)

    def _sift_down(start: int, end: int) -> None:
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            if child + 1 <= end and key(arr[child]) < key(arr[child + 1]):
                child += 1
            if key(arr[root]) < key(arr[child]):
                arr[root], arr[child] = arr[child], arr[root]
                root = child
            else:
                break

    # Bottom-up O(n) heapify
    for start in range((n - 2) // 2, -1, -1):
        _sift_down(start, n - 1)

    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]
        _sift_down(0, end - 1)

    return arr


def insertion_sort(items: List[T], key: Callable[[T], object] = parcel_priority_key) -> List[T]:
    """Stable Insertion Sort baseline.

    Time: O(n^2) average/worst, O(n) on already-sorted input. Space: O(1).
    """
    arr = list(items)
    for i in range(1, len(arr)):
        current = arr[i]
        cur_k = key(current)
        j = i - 1
        while j >= 0 and key(arr[j]) > cur_k:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = current
    return arr
