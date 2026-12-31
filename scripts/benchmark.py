"""Empirical benchmark for TaskManagerDSA (Python Edition).

Compares custom HashTable O(1) vs linear scan O(n), IndexedMaxHeap peek O(1)
vs linear max scan O(n), Merge Sort O(n log n), and add/extract_max O(log n).
"""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from task_manager_dsa.task.manager import TaskManager
from task_manager_dsa.task.models import task_has_higher_priority
from task_manager_dsa.task.types import Status


def run_for_n(n: int) -> dict[str, float | int]:
    rng = random.Random(0xC0FFEE + n)
    base_dl = 1767225600
    base_cr = 1764547200
    tm = TaskManager()
    ids = [(i + 1) * 7 + 13 for i in range(n)]

    t0 = time.perf_counter()
    for i, tid in enumerate(ids):
        tm.add_task(tid, "Task benchmark item", rng.randint(1, 5), base_dl + rng.randrange(1_000_000), Status.TODO, base_cr + i)
    add_avg_us = (time.perf_counter() - t0) * 1e6 / n

    stats = tm.stats()
    queries = [ids[rng.randrange(n)] for _ in range(5000)]

    t0 = time.perf_counter()
    for q in queries:
        tm.find_by_id(q)
    hash_find_ns = (time.perf_counter() - t0) * 1e9 / len(queries)

    snapshot = tm.list_all().to_list()
    lin_queries = queries[:120]
    t0 = time.perf_counter()
    for target in lin_queries:
        for t in snapshot:
            if t.id == target:
                break
    lin_find_ns = (time.perf_counter() - t0) * 1e9 / len(lin_queries)

    peek_n = 10000
    t0 = time.perf_counter()
    for _ in range(peek_n):
        tm.peek_next_task()
    heap_peek_ns = (time.perf_counter() - t0) * 1e9 / peek_n

    lmax_n = 40 if n <= 5000 else 15
    t0 = time.perf_counter()
    for _ in range(lmax_n):
        best = snapshot[0]
        for t in snapshot[1:]:
            if task_has_higher_priority(t, best):
                best = t
    lin_max_us = (time.perf_counter() - t0) * 1e6 / lmax_n

    t0 = time.perf_counter()
    tm.sort_by_deadline(True)
    merge_ms = (time.perf_counter() - t0) * 1e3

    t0 = time.perf_counter()
    for _ in range(n):
        tm.complete_next_task()
    pop_avg_us = (time.perf_counter() - t0) * 1e6 / n

    return {
        "n": n,
        "add_avg_us": add_avg_us,
        "hash_find_ns": hash_find_ns,
        "linear_find_ns": lin_find_ns,
        "heap_peek_ns": heap_peek_ns,
        "linear_max_us": lin_max_us,
        "merge_sort_ms": merge_ms,
        "extract_max_avg_us": pop_avg_us,
        "load_factor": stats.hash_load_factor,
        "max_chain": stats.hash_max_chain,
    }


def main() -> None:
    out_path = ""
    args = sys.argv[1:]
    for i in range(len(args)):
        if args[i] == "--out" and i + 1 < len(args):
            out_path = args[i + 1]

    lines = [
        "n,add_avg_us,hash_find_ns,linear_find_ns,heap_peek_ns,linear_max_us,merge_sort_ms,extract_max_avg_us,load_factor,max_chain"
    ]
    for n in (100, 1000, 5000, 10000):
        r = run_for_n(n)
        lines.append(
            f"{r['n']},{r['add_avg_us']:.3f},{r['hash_find_ns']:.1f},{r['linear_find_ns']:.1f},"
            f"{r['heap_peek_ns']:.1f},{r['linear_max_us']:.3f},{r['merge_sort_ms']:.3f},"
            f"{r['extract_max_avg_us']:.3f},{r['load_factor']:.3f},{r['max_chain']}"
        )
    content = "\n".join(lines) + "\n"
    sys.stdout.write(content)
    if out_path:
        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
