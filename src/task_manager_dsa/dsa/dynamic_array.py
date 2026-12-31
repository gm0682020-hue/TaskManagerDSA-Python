"""Custom contiguous dynamic array with explicit geometric doubling.

Instead of delegating growth to ``list.append``, this class manages a fixed-size
backing buffer (``[None] * capacity``) and doubles its capacity whenever full so
students can clearly inspect amortized O(1) resizing behavior.
"""

from __future__ import annotations

from typing import Generic, Iterator, Optional, TypeVar

T = TypeVar("T")


class DynamicArray(Generic[T]):
    """Fixed-capacity-backed dynamic array with geometric doubling (base=8)."""

    def __init__(self, initial_count: int = 0, fill_value: Optional[T] = None) -> None:
        if initial_count < 0:
            raise ValueError("initial_count must be non-negative")
        self._size: int = initial_count
        self._capacity: int = initial_count
        self._data: list[Optional[T]] = [fill_value] * initial_count if initial_count > 0 else []

    def __len__(self) -> int:
        return self._size

    @property
    def capacity(self) -> int:
        """Current allocated buffer capacity."""
        return self._capacity

    @property
    def empty(self) -> bool:
        """Returns True if the array contains no elements."""
        return self._size == 0

    def reserve(self, new_capacity: int) -> None:
        """Grows backing storage to at least ``new_capacity`` without losing items."""
        if new_capacity <= self._capacity:
            return
        new_buffer: list[Optional[T]] = [None] * new_capacity
        for i in range(self._size):
            new_buffer[i] = self._data[i]
        self._data = new_buffer
        self._capacity = new_capacity

    def append(self, value: T) -> None:
        """Appends ``value`` at the end in amortized O(1) time."""
        if self._size == self._capacity:
            next_cap = 8 if self._capacity == 0 else self._capacity * 2
            self.reserve(next_cap)
        self._data[self._size] = value
        self._size += 1

    def pop(self) -> T:
        """Removes and returns the last element in O(1) time."""
        if self._size == 0:
            raise IndexError("DynamicArray.pop on empty array")
        self._size -= 1
        value = self._data[self._size]
        self._data[self._size] = None  # Avoid retaining dead object references
        return value  # type: ignore[return-value]

    def clear(self) -> None:
        """Removes all elements while keeping current buffer capacity."""
        for i in range(self._size):
            self._data[i] = None
        self._size = 0

    def __getitem__(self, index: int) -> T:
        if index < 0 or index >= self._size:
            raise IndexError(f"DynamicArray index out of range: {index}")
        return self._data[index]  # type: ignore[return-value]

    def __setitem__(self, index: int, value: T) -> None:
        if index < 0 or index >= self._size:
            raise IndexError(f"DynamicArray index out of range: {index}")
        self._data[index] = value

    def __iter__(self) -> Iterator[T]:
        for i in range(self._size):
            yield self._data[i]  # type: ignore[misc]

    def copy(self) -> DynamicArray[T]:
        """Creates a shallow copy with an independent backing buffer."""
        out: DynamicArray[T] = DynamicArray()
        out.reserve(self._size)
        for i in range(self._size):
            out.append(self._data[i])  # type: ignore[arg-type]
        return out

    def to_list(self) -> list[T]:
        """Returns a plain Python list snapshot for convenient display/interoperability."""
        return [self._data[i] for i in range(self._size)]  # type: ignore[misc]
