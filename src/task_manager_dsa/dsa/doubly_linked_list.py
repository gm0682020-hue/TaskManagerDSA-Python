"""Custom doubly linked list with O(1) node removal and zero-allocation transfer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterator, Optional, TypeVar

T = TypeVar("T")


@dataclass(slots=True)
class ListNode(Generic[T]):
    """A single node inside :class:`DoublyLinkedList`."""

    value: T
    prev: Optional[ListNode[T]] = None
    next: Optional[ListNode[T]] = None


class DoublyLinkedList(Generic[T]):
    """Doubly linked list with stable node objects and O(1) unlink/transfer."""

    def __init__(self) -> None:
        self._head: Optional[ListNode[T]] = None
        self._tail: Optional[ListNode[T]] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    @property
    def empty(self) -> bool:
        return self._size == 0

    @property
    def head(self) -> Optional[ListNode[T]]:
        return self._head

    @property
    def tail(self) -> Optional[ListNode[T]]:
        return self._tail

    def push_back(self, value: T) -> ListNode[T]:
        """Appends ``value`` at the tail in O(1) and returns its stable node handle."""
        node = ListNode(value=value)
        self._append_node(node)
        return node

    def erase(self, node: ListNode[T]) -> None:
        """Unlinks ``node`` from this list in O(1) time without scanning."""
        self._unlink_node(node)

    @staticmethod
    def transfer_node(
        source: DoublyLinkedList[T],
        target: DoublyLinkedList[T],
        node: ListNode[T],
    ) -> None:
        """Atomically moves ``node`` from ``source`` to the tail of ``target`` in O(1)."""
        source._unlink_node(node)
        target._append_node(node)

    def clear(self) -> None:
        """Disconnects all nodes and resets size to zero."""
        cur = self._head
        while cur is not None:
            nxt = cur.next
            cur.prev = None
            cur.next = None
            cur = nxt
        self._head = None
        self._tail = None
        self._size = 0

    def __iter__(self) -> Iterator[T]:
        cur = self._head
        while cur is not None:
            yield cur.value
            cur = cur.next

    def verify_links(self) -> bool:
        """Verifies forward/backward link symmetry and exact node count."""
        if self._size == 0:
            return self._head is None and self._tail is None
        if self._head is None or self._tail is None:
            return False
        if self._head.prev is not None or self._tail.next is not None:
            return False
        count = 0
        prev: Optional[ListNode[T]] = None
        cur = self._head
        while cur is not None:
            if cur.prev is not prev:
                return False
            count += 1
            if count > self._size:
                return False
            prev = cur
            cur = cur.next
        return count == self._size and prev is self._tail

    def _unlink_node(self, node: ListNode[T]) -> None:
        if node.prev is not None:
            node.prev.next = node.next
        else:
            self._head = node.next
        if node.next is not None:
            node.next.prev = node.prev
        else:
            self._tail = node.prev
        node.prev = None
        node.next = None
        self._size -= 1

    def _append_node(self, node: ListNode[T]) -> None:
        node.prev = self._tail
        node.next = None
        if self._tail is not None:
            self._tail.next = node
        else:
            self._head = node
        self._tail = node
        self._size += 1
