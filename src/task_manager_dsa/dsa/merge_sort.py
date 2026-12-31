"""Custom stable top-down Merge Sort for DynamicArray (does not use sorted()/sort()).

Guarantees:
    - O(n log n) time in best, average, and worst cases.
    - O(n) auxiliary space using ONE reusable buffer allocated once.
    - Strictly stable: equal keys preserve their original relative order.
"""

from __future__ import annotations

from typing import Callable, TypeVar

from task_manager_dsa.dsa.dynamic_array import DynamicArray

T = TypeVar("T")


def merge_sort(arr: DynamicArray[T], comes_before: Callable[[T, T], bool]) -> None:
    """Sorts ``arr`` in place using ``comes_before(a, b)`` (True iff ``a`` precedes ``b``)."""
    n = len(arr)
    if n <= 1:
        return
    buffer: DynamicArray[T] = DynamicArray(n)
    _merge_sort_recursive(arr, buffer, 0, n, comes_before)


def _merge_sort_recursive(
    arr: DynamicArray[T],
    buffer: DynamicArray[T],
    left: int,
    right: int,
    comes_before: Callable[[T, T], bool],
) -> None:
    if right - left <= 1:
        return
    mid = left + (right - left) // 2
    _merge_sort_recursive(arr, buffer, left, mid, comes_before)
    _merge_sort_recursive(arr, buffer, mid, right, comes_before)
    # Short-circuit when boundary is already ordered (preserves O(n log n) worst case).
    if not comes_before(arr[mid], arr[mid - 1]):
        return
    _merge_ranges(arr, buffer, left, mid, right, comes_before)


def _merge_ranges(
    arr: DynamicArray[T],
    buffer: DynamicArray[T],
    left: int,
    mid: int,
    right: int,
    comes_before: Callable[[T, T], bool],
) -> None:
    i = left
    j = mid
    k = left
    while i < mid and j < right:
        # Taking left on ties guarantees stability: pick right only when strictly smaller.
        if comes_before(arr[j], arr[i]):
            buffer[k] = arr[j]
            j += 1
        else:
            buffer[k] = arr[i]
            i += 1
        k += 1
    while i < mid:
        buffer[k] = arr[i]
        i += 1
        k += 1
    while j < right:
        buffer[k] = arr[j]
        j += 1
        k += 1
    for idx in range(left, right):
        arr[idx] = buffer[idx]
