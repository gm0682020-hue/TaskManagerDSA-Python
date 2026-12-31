"""Custom Indexed Binary Max-Heap built on DynamicArray (does not use heapq).

By tracking every item's current heap array index through intrusive callbacks
(``get_index`` and ``set_index``), arbitrary removal and priority/deadline updates
run in strict worst-case O(log n) time with zero stale lazy-deletion entries.
"""

from __future__ import annotations

from typing import Callable, Generic, TypeVar

from task_manager_dsa.dsa.dynamic_array import DynamicArray

T = TypeVar("T")

INVALID_HEAP_INDEX: int = -1


class IndexedMaxHeap(Generic[T]):
    """Binary Max-Heap supporting O(1) peek and O(log n) push/pop/remove/update."""

    def __init__(
        self,
        has_higher_priority: Callable[[T, T], bool],
        get_index: Callable[[T], int],
        set_index: Callable[[T, int], None],
    ) -> None:
        self._data: DynamicArray[T] = DynamicArray()
        self._comp = has_higher_priority
        self._get_index = get_index
        self._set_index = set_index

    def __len__(self) -> int:
        return len(self._data)

    @property
    def empty(self) -> bool:
        return self._data.empty

    def peek(self) -> T:
        """Returns the highest-priority item without removing it in O(1)."""
        if self._data.empty:
            raise IndexError("IndexedMaxHeap.peek on empty heap")
        return self._data[0]

    def push(self, item: T) -> None:
        """Inserts ``item`` into the heap in worst-case O(log n)."""
        if self._get_index(item) != INVALID_HEAP_INDEX:
            raise ValueError("Item is already present in a heap")
        idx = len(self._data)
        self._data.append(item)
        self._set_index(item, idx)
        self._sift_up(idx)

    def extract_max(self) -> T:
        """Removes and returns the highest-priority item in worst-case O(log n)."""
        if self._data.empty:
            raise IndexError("IndexedMaxHeap.extract_max on empty heap")
        return self._remove_at(0)

    def remove(self, item: T) -> bool:
        """Removes an arbitrary item from the heap in worst-case O(log n)."""
        idx = self._get_index(item)
        if idx == INVALID_HEAP_INDEX:
            return False
        if idx < 0 or idx >= len(self._data):
            raise RuntimeError("Corrupted heap index")
        self._remove_at(idx)
        return True

    def update(self, item: T) -> bool:
        """Restores heap order after ``item``'s key increases or decreases in O(log n)."""
        idx = self._get_index(item)
        if idx == INVALID_HEAP_INDEX:
            return False
        if idx < 0 or idx >= len(self._data):
            raise RuntimeError("Corrupted heap index")
        moved = self._sift_up(idx)
        self._sift_down(moved)
        return True

    def clear(self) -> None:
        """Resets tracked indices and removes all elements."""
        for i in range(len(self._data)):
            self._set_index(self._data[i], INVALID_HEAP_INDEX)
        self._data.clear()

    def element_at(self, index: int) -> T:
        """Read-only indexed access used by invariant verification."""
        return self._data[index]

    def verify_invariants(self) -> bool:
        """Verifies both heap-index synchronization and max-heap ordering."""
        for i in range(len(self._data)):
            item = self._data[i]
            if self._get_index(item) != i:
                return False
            if i > 0:
                parent = (i - 1) // 2
                if self._comp(item, self._data[parent]):
                    return False
        return True

    def _remove_at(self, idx: int) -> T:
        removed = self._data[idx]
        self._set_index(removed, INVALID_HEAP_INDEX)
        last_idx = len(self._data) - 1
        if idx == last_idx:
            self._data.pop()
            return removed
        replacement = self._data.pop()
        self._data[idx] = replacement
        self._set_index(replacement, idx)
        moved = self._sift_up(idx)
        self._sift_down(moved)
        return removed

    def _swap_at(self, i: int, j: int) -> None:
        a = self._data[i]
        b = self._data[j]
        self._data[i] = b
        self._data[j] = a
        self._set_index(b, i)
        self._set_index(a, j)

    def _sift_up(self, idx: int) -> int:
        while idx > 0:
            parent = (idx - 1) // 2
            if not self._comp(self._data[idx], self._data[parent]):
                break
            self._swap_at(idx, parent)
            idx = parent
        return idx

    def _sift_down(self, idx: int) -> int:
        n = len(self._data)
        while True:
            left = 2 * idx + 1
            right = left + 1
            best = idx
            if left < n and self._comp(self._data[left], self._data[best]):
                best = left
            if right < n and self._comp(self._data[right], self._data[best]):
                best = right
            if best == idx:
                break
            self._swap_at(idx, best)
            idx = best
        return idx
