"""Task snapshot DTO, internal TaskRecord with intrusive handles, and comparators."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from task_manager_dsa.dsa.doubly_linked_list import ListNode
from task_manager_dsa.dsa.indexed_max_heap import INVALID_HEAP_INDEX
from task_manager_dsa.task.types import MIN_PRIORITY, Status


@dataclass(frozen=True, slots=True)
class Task:
    """Immutable public view of a task returned to CLI, storage, and callers."""

    id: int
    title: str
    priority: int = MIN_PRIORITY
    created_at: int = 0
    created_seq: int = 0  # Strictly monotonic tie-breaker within the same second
    deadline: int = 0
    status: Status = Status.TODO


@dataclass(slots=True)
class TaskRecord:
    """Internal mutable node storing intrusive handles across all 4 data structures."""

    data: Task
    master_node: Optional[ListNode[TaskRecord]] = None
    status_node: Optional[ListNode[TaskRecord]] = None
    priority_node: Optional[ListNode[TaskRecord]] = None
    heap_index: int = INVALID_HEAP_INDEX


def task_has_higher_priority(a: Task, b: Task) -> bool:
    """Max-Heap comparator: returns True iff ``a`` should execute before ``b``.

    Priority rules:
        1. Higher priority value wins (5 > 4 > 3 > 2 > 1).
        2. Earlier (closer) deadline wins on priority ties.
        3. Earlier creation timestamp wins if both tie.
        4. Lower monotonic ``created_seq`` breaks same-second ties deterministically.
    """
    if a.priority != b.priority:
        return a.priority > b.priority
    if a.deadline != b.deadline:
        return a.deadline < b.deadline
    if a.created_at != b.created_at:
        return a.created_at < b.created_at
    return a.created_seq < b.created_seq


def task_deadline_comes_before(a: Task, b: Task) -> bool:
    """Merge Sort comparator: orders tasks by deadline ascending (with deterministic ties)."""
    if a.deadline != b.deadline:
        return a.deadline < b.deadline
    if a.priority != b.priority:
        return a.priority > b.priority
    if a.created_at != b.created_at:
        return a.created_at < b.created_at
    return a.created_seq < b.created_seq
