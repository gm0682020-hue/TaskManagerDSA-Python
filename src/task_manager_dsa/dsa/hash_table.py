"""Custom Separate-Chaining Hash Table (does not use Python's built-in dict).

Features:
    - Prime bucket capacities to reduce clustering.
    - SplitMix64 integer hash mixer for strong bit avalanche on sequential IDs.
    - Automatic rehashing whenever load factor would exceed 0.75.
    - Separate chaining avoids tombstone degradation under heavy deletions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Generic, Optional, TypeVar

K = TypeVar("K")
V = TypeVar("V")

_MASK_64 = (1 << 64) - 1

_PRIME_CAPACITIES: tuple[int, ...] = (
    17, 37, 79, 163, 331, 673, 1361, 2729, 5471, 10949,
    21911, 43853, 87719, 175447, 350899, 701819, 1403641,
)


def splitmix64(x: int) -> int:
    """Deterministic 64-bit mixing function matching the C++20 implementation."""
    z = (x + 0x9E3779B97F4A7C15) & _MASK_64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK_64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK_64
    return (z ^ (z >> 31)) & _MASK_64


def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


def _next_prime(min_n: int) -> int:
    for p in _PRIME_CAPACITIES:
        if p >= min_n:
            return p
    candidate = min_n + 1 if min_n % 2 == 0 else min_n
    while not _is_prime(candidate):
        candidate += 2
    return candidate


@dataclass(slots=True)
class _Entry(Generic[K, V]):
    key: K
    value: V
    next: Optional[_Entry[K, V]] = None


class HashTable(Generic[K, V]):
    """Separate-chaining hash table rejecting duplicate keys on insert."""

    MAX_LOAD_FACTOR: float = 0.75

    def __init__(
        self,
        min_buckets: int = 17,
        hash_fn: Callable[[int], int] = splitmix64,
    ) -> None:
        self._bucket_count: int = _next_prime(min_buckets)
        self._buckets: list[Optional[_Entry[K, V]]] = [None] * self._bucket_count
        self._size: int = 0
        self._hash_fn: Callable[[int], int] = hash_fn

    def __len__(self) -> int:
        return self._size

    @property
    def empty(self) -> bool:
        return self._size == 0

    @property
    def bucket_count(self) -> int:
        return self._bucket_count

    @property
    def load_factor(self) -> float:
        if self._bucket_count == 0:
            return 0.0
        return self._size / self._bucket_count

    @property
    def max_chain_length(self) -> int:
        best = 0
        for head in self._buckets:
            length = 0
            cur = head
            while cur is not None:
                length += 1
                cur = cur.next
            if length > best:
                best = length
        return best

    def _bucket_index(self, key: K) -> int:
        return self._hash_fn(int(key)) % self._bucket_count  # type: ignore[arg-type]

    def insert(self, key: K, value: V) -> bool:
        """Inserts ``(key, value)`` only if ``key`` is absent. Returns False on duplicate."""
        if self.contains(key):
            return False
        if (self._size + 1) > self._bucket_count * self.MAX_LOAD_FACTOR:
            self.rehash(_next_prime(self._bucket_count * 2))
        idx = self._bucket_index(key)
        self._buckets[idx] = _Entry(key=key, value=value, next=self._buckets[idx])
        self._size += 1
        return True

    def find(self, key: K) -> Optional[V]:
        """Returns the value associated with ``key``, or ``None`` if absent."""
        idx = self._bucket_index(key)
        cur = self._buckets[idx]
        while cur is not None:
            if cur.key == key:
                return cur.value
            cur = cur.next
        return None

    def contains(self, key: K) -> bool:
        """Returns True iff ``key`` exists in the table."""
        idx = self._bucket_index(key)
        cur = self._buckets[idx]
        while cur is not None:
            if cur.key == key:
                return True
            cur = cur.next
        return False

    def erase(self, key: K) -> bool:
        """Removes ``key`` if present. Returns True if removed, else False."""
        idx = self._bucket_index(key)
        prev: Optional[_Entry[K, V]] = None
        cur = self._buckets[idx]
        while cur is not None:
            if cur.key == key:
                if prev is not None:
                    prev.next = cur.next
                else:
                    self._buckets[idx] = cur.next
                self._size -= 1
                return True
            prev = cur
            cur = cur.next
        return False

    def clear(self) -> None:
        """Removes all entries without shrinking bucket array."""
        for i in range(self._bucket_count):
            self._buckets[i] = None
        self._size = 0

    def rehash(self, min_buckets: int) -> None:
        """Reallocates buckets to the next prime >= ``min_buckets`` and redistributes nodes."""
        new_count = _next_prime(min_buckets)
        new_buckets: list[Optional[_Entry[K, V]]] = [None] * new_count
        for head in self._buckets:
            cur = head
            while cur is not None:
                nxt = cur.next
                new_idx = self._hash_fn(int(cur.key)) % new_count  # type: ignore[arg-type]
                cur.next = new_buckets[new_idx]
                new_buckets[new_idx] = cur
                cur = nxt
        self._buckets = new_buckets
        self._bucket_count = new_count
