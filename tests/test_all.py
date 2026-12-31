"""Comprehensive unit, integration, and 5,000-op differential fuzz test suite."""

from __future__ import annotations

import io
import random
from pathlib import Path

import pytest

from task_manager_dsa.cli.cli import CliApp
from task_manager_dsa.dsa import (
    INVALID_HEAP_INDEX,
    DoublyLinkedList,
    DynamicArray,
    HashTable,
    IndexedMaxHeap,
    merge_sort,
)
from task_manager_dsa.task import (
    EditFields,
    ErrorCode,
    Status,
    Task,
    TaskManager,
    load_from_file,
    save_to_file,
    task_deadline_comes_before,
    task_has_higher_priority,
)
from task_manager_dsa.task.validation import (
    format_timestamp,
    is_leap_year,
    parse_status,
    parse_timestamp,
    parse_uint_strict,
)


def test_dynamic_array() -> None:
    arr: DynamicArray[int] = DynamicArray()
    assert arr.empty and len(arr) == 0
    with pytest.raises(IndexError):
        _ = arr[0]
    with pytest.raises(IndexError):
        arr.pop()

    for i in range(100):
        arr.append(i * 3)
    assert len(arr) == 100 and arr.capacity >= 100
    assert arr[0] == 0 and arr[10] == 30 and arr[99] == 297

    copy = arr.copy()
    copy[50] = -1
    assert arr[50] == 150
    assert copy.pop() == 297
    assert len(copy) == 99
    copy.clear()
    assert copy.empty


def test_doubly_linked_list() -> None:
    lst: DoublyLinkedList[int] = DoublyLinkedList()
    assert lst.empty and lst.verify_links()

    n1 = lst.push_back(10)
    n2 = lst.push_back(20)
    n3 = lst.push_back(30)
    assert len(lst) == 3 and lst.verify_links()

    lst.erase(n2)
    assert list(lst) == [10, 30] and lst.verify_links()

    other: DoublyLinkedList[int] = DoublyLinkedList()
    DoublyLinkedList.transfer_node(lst, other, n1)
    assert list(lst) == [30] and lst.verify_links()
    assert list(other) == [10] and other.verify_links()

    lst.erase(n3)
    other.erase(n1)
    assert lst.empty and other.empty
    assert lst.verify_links() and other.verify_links()


def test_hash_table() -> None:
    ht: HashTable[int, str] = HashTable()
    assert ht.empty and ht.find(42) is None and not ht.erase(42)

    for i in range(1, 501):
        assert ht.insert(i * 100, f"v{i}")
    assert len(ht) == 500
    assert ht.load_factor <= HashTable.MAX_LOAD_FACTOR + 1e-9
    assert not ht.insert(100, "duplicate")
    assert ht.find(100) == "v1"
    assert ht.find(50000) == "v500"

    for i in range(2, 501, 2):
        assert ht.erase(i * 100)
    assert len(ht) == 250
    for i in range(1, 501):
        if i % 2 == 1:
            assert ht.find(i * 100) == f"v{i}"
        else:
            assert ht.find(i * 100) is None


def test_indexed_max_heap() -> None:
    class Item:
        def __init__(self, item_id: int, key: int) -> None:
            self.id = item_id
            self.key = key
            self.idx = INVALID_HEAP_INDEX

    heap: IndexedMaxHeap[Item] = IndexedMaxHeap(
        has_higher_priority=lambda a, b: (a.key > b.key) if a.key != b.key else (a.id < b.id),
        get_index=lambda a: a.idx,
        set_index=lambda a, i: setattr(a, "idx", i),
    )
    with pytest.raises(IndexError):
        heap.peek()
    with pytest.raises(IndexError):
        heap.extract_max()

    a, b, c, d, e = Item(1, 10), Item(2, 30), Item(3, 20), Item(4, 30), Item(5, 5)
    for x in (a, b, c, d, e):
        heap.push(x)
    assert len(heap) == 5 and heap.verify_invariants()
    assert heap.peek() is b

    with pytest.raises(ValueError):
        heap.push(a)

    e.key = 100
    assert heap.update(e) and heap.verify_invariants() and heap.peek() is e
    e.key = 1
    assert heap.update(e) and heap.verify_invariants() and heap.peek() is b

    assert heap.remove(c) and c.idx == INVALID_HEAP_INDEX
    assert not heap.remove(c)
    assert heap.verify_invariants() and len(heap) == 4

    assert [heap.extract_max() for _ in range(4)] == [b, d, a, e]
    assert heap.empty and heap.verify_invariants()


def test_merge_sort_and_stability() -> None:
    empty: DynamicArray[tuple[int, int]] = DynamicArray()
    merge_sort(empty, lambda a, b: a[0] < b[0])
    assert empty.empty

    rng = random.Random(999111)
    arr: DynamicArray[tuple[int, int]] = DynamicArray()
    for i in range(2000):
        arr.append((rng.randrange(25), i))
    merge_sort(arr, lambda a, b: a[0] < b[0])
    for i in range(1, len(arr)):
        assert arr[i - 1][0] <= arr[i][0]
        if arr[i - 1][0] == arr[i][0]:
            assert arr[i - 1][1] < arr[i][1]


def test_validation_and_calendar() -> None:
    assert is_leap_year(2000) and is_leap_year(2024)
    assert not is_leap_year(1900) and not is_leap_year(2025)

    ts = parse_timestamp("2024-02-29")
    assert ts is not None and format_timestamp(ts) == "2024-02-29 23:59:59"
    ts2 = parse_timestamp("2000-02-29T08:30")
    assert ts2 is not None and format_timestamp(ts2) == "2000-02-29 08:30:00"

    for bad in ("2025-02-29", "1900-02-29", "2026-13-01", "2026-04-31", "2026-05-01 24:00", "2026-5-1"):
        assert parse_timestamp(bad) is None

    assert parse_status("todo") == Status.TODO
    assert parse_status("1") == Status.TODO
    assert parse_status("انجام‌نشده") == Status.TODO
    assert parse_status("in_progress") == Status.IN_PROGRESS
    assert parse_status("در حال انجام") == Status.IN_PROGRESS
    assert parse_status("done") == Status.DONE
    assert parse_status("تکمیل‌شده") == Status.DONE
    assert parse_status("nope") is None

    assert parse_uint_strict("12345") == 12345
    assert parse_uint_strict("-1") is None
    assert parse_uint_strict("12abc") is None


def test_task_manager_core_and_edges() -> None:
    tm = TaskManager()
    assert tm.empty and tm.verify_invariants()
    assert tm.peek_next_task().error == ErrorCode.EMPTY_HEAP
    assert tm.complete_next_task().error == ErrorCode.EMPTY_HEAP
    assert tm.delete_task(99).error == ErrorCode.NOT_FOUND

    d1 = parse_timestamp("2026-06-10 12:00")
    d2 = parse_timestamp("2026-06-05 12:00")
    c1 = parse_timestamp("2026-06-01 09:00:00")
    assert d1 is not None and d2 is not None and c1 is not None

    assert tm.add_task(0, "Bad ID", 3, d1).error == ErrorCode.INVALID_ID
    assert tm.add_task(1, "   ", 3, d1).error == ErrorCode.INVALID_TITLE
    assert tm.add_task(1, "Bad prio", 0, d1).error == ErrorCode.INVALID_PRIORITY
    assert tm.add_task(1, "Bad prio", 6, d1).error == ErrorCode.INVALID_PRIORITY

    assert tm.add_task(1, "Low", 2, d2, Status.TODO, c1).ok
    assert tm.add_task(1, "Dup", 5, d2, Status.TODO, c1).error == ErrorCode.DUPLICATE_ID
    assert tm.add_task(2, "High later", 5, d1, Status.TODO, c1).ok
    assert tm.add_task(3, "High closer later created", 5, d2, Status.TODO, c1 + 60).ok
    assert tm.add_task(4, "High closer seq 1st", 5, d2, Status.TODO, c1).ok
    assert tm.add_task(5, "High closer seq 2nd", 5, d2, Status.TODO, c1).ok
    assert tm.verify_invariants()

    assert tm.peek_next_task().value.id == 4  # type: ignore[union-attr]
    assert tm.change_status(4, Status.DONE).ok
    assert tm.active_size == 4 and tm.verify_invariants()
    assert tm.peek_next_task().value.id == 5  # type: ignore[union-attr]

    assert tm.edit_task(1, EditFields(update_priority=True, priority=5)).ok
    assert tm.verify_invariants()
    assert tm.peek_next_task().value.id == 1  # type: ignore[union-attr]
    p5 = tm.find_by_priority(5)
    assert p5.ok and p5.value is not None and len(p5.value) == 5

    assert tm.change_status(4, Status.IN_PROGRESS).ok
    assert tm.active_size == 5 and tm.verify_invariants()
    popped = tm.complete_next_task()
    assert popped.ok and popped.value is not None and popped.value.id == 1
    assert tm.peek_next_task().value.id == 4  # type: ignore[union-attr]


def test_storage_round_trip_and_atomicity(tmp_path: Path) -> None:
    file_path = tmp_path / "tasks.tsv"
    tm = TaskManager()
    d1 = parse_timestamp("2026-07-01 10:00")
    d2 = parse_timestamp("2026-07-02 15:30")
    c1 = parse_timestamp("2026-06-15 08:00:00")
    assert d1 is not None and d2 is not None and c1 is not None

    assert tm.add_task(10, "گزارش نهایی \\ تست", 4, d1, Status.IN_PROGRESS, c1).ok
    assert tm.add_task(20, "Task Two", 5, d2, Status.DONE, c1).ok
    assert save_to_file(tm, str(file_path)).ok

    loaded = TaskManager()
    assert load_from_file(loaded, str(file_path)).ok
    assert len(loaded) == 2 and loaded.active_size == 1 and loaded.verify_invariants()
    assert loaded.find_by_id(10).value.title == "گزارش نهایی \\ تست"  # type: ignore[union-attr]
    assert loaded.find_by_id(20).value.status == Status.DONE  # type: ignore[union-attr]

    # Corrupt file must leave loaded state intact
    file_path.write_text("# TaskManagerDSA v1\n10\t99\ttodo\t2026-06-15 08:00:00\t1\t2026-07-01 10:00:00\tBad\n", encoding="utf-8")
    assert not load_from_file(loaded, str(file_path)).ok
    assert len(loaded) == 2 and loaded.verify_invariants()


def test_cli_batch_smoke() -> None:
    script = (
        "# comment\n"
        "ADD 1 | 5 | 2026-05-10 12:00 | رفع خطای سیستم | todo | 2026-05-01 09:00:00\n"
        "ADD 1 | 3 | 2026-05-12 | تکراری\n"
        "NEXT\n"
        "SORT ALL\n"
        "VERIFY\n"
        "EXIT\n"
    )
    out = io.StringIO()
    cli = CliApp(TaskManager(), io.StringIO(script), out)
    assert cli.run_batch(True) == 0
    text = out.getvalue()
    assert "DUPLICATE_ID" in text
    assert "رفع خطای سیستم" in text
    assert "Invariants OK" in text


def test_differential_fuzz_5000_ops() -> None:
    rng = random.Random(20261231)
    tm = TaskManager()
    oracle: dict[int, Task] = {}
    base = 1770000000

    for step in range(5000):
        op = rng.randrange(100)
        tid = rng.randint(1, 120)

        if op < 30:
            prio = rng.randint(1, 5)
            dl = base + rng.randrange(20) * 3600
            cr = base - rng.randrange(10) * 60
            st = Status(rng.randrange(3))
            res = tm.add_task(tid, f"T{tid}", prio, dl, st, cr)
            if tid not in oracle:
                assert res.ok and res.value is not None
                oracle[tid] = res.value
            else:
                assert not res.ok and res.error == ErrorCode.DUPLICATE_ID
        elif op < 45:
            res = tm.delete_task(tid)
            if tid not in oracle:
                assert not res.ok and res.error == ErrorCode.NOT_FOUND
            else:
                assert res.ok
                del oracle[tid]
        elif op < 65:
            ut = bool(rng.randrange(2))
            up = bool(rng.randrange(2))
            ud = bool(rng.randrange(2))
            if not (ut or up or ud):
                up = True
            ef = EditFields(
                update_title=ut,
                title=f"E{step}",
                update_priority=up,
                priority=rng.randint(1, 5),
                update_deadline=ud,
                deadline=base + rng.randrange(20) * 3600,
            )
            res = tm.edit_task(tid, ef)
            if tid not in oracle:
                assert not res.ok and res.error == ErrorCode.NOT_FOUND
            else:
                assert res.ok and res.value is not None
                old = oracle[tid]
                oracle[tid] = Task(
                    id=old.id,
                    title=ef.title if ut else old.title,
                    priority=ef.priority if up else old.priority,
                    created_at=old.created_at,
                    created_seq=old.created_seq,
                    deadline=ef.deadline if ud else old.deadline,
                    status=old.status,
                )
                assert res.value == oracle[tid]
        elif op < 80:
            st = Status(rng.randrange(3))
            res = tm.change_status(tid, st)
            if tid not in oracle:
                assert not res.ok and res.error == ErrorCode.NOT_FOUND
            else:
                assert res.ok and res.value is not None
                old = oracle[tid]
                oracle[tid] = Task(
                    id=old.id,
                    title=old.title,
                    priority=old.priority,
                    created_at=old.created_at,
                    created_seq=old.created_seq,
                    deadline=old.deadline,
                    status=st,
                )
        elif op < 90:
            active = [t for t in oracle.values() if t.status != Status.DONE]
            res = tm.complete_next_task()
            if not active:
                assert not res.ok and res.error == ErrorCode.EMPTY_HEAP
            else:
                best = active[0]
                for cand in active[1:]:
                    if task_has_higher_priority(cand, best):
                        best = cand
                assert res.ok and res.value is not None and res.value.id == best.id
                oracle[best.id] = Task(
                    id=best.id,
                    title=best.title,
                    priority=best.priority,
                    created_at=best.created_at,
                    created_seq=best.created_seq,
                    deadline=best.deadline,
                    status=Status.DONE,
                )
        else:
            res = tm.find_by_id(tid)
            assert res.ok == (tid in oracle)
            if res.ok and res.value is not None:
                assert res.value == oracle[tid]

        active = [t for t in oracle.values() if t.status != Status.DONE]
        assert len(tm) == len(oracle)
        assert tm.active_size == len(active)
        peek = tm.peek_next_task()
        assert peek.ok == bool(active)
        if active:
            best = active[0]
            for cand in active[1:]:
                if task_has_higher_priority(cand, best):
                    best = cand
            assert peek.value is not None and peek.value.id == best.id

        if step % 50 == 0 or step == 4999:
            assert tm.verify_invariants()

    sorted_tasks = tm.sort_by_deadline(include_done=True)
    assert len(sorted_tasks) == len(oracle)
    for i in range(1, len(sorted_tasks)):
        assert not task_deadline_comes_before(sorted_tasks[i], sorted_tasks[i - 1])
