"""Generate a clean publication-grade benchmark chart for TaskManagerDSA-Python."""

import csv
from pathlib import Path
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
CSV_PATH = BASE / "benchmark_results.csv"
OUT_PATH = BASE / "benchmark_chart.png"

rows = []
with CSV_PATH.open("r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append({k: float(v) for k, v in r.items()})

ns = [r["n"] for r in rows]
add_us = [r["add_avg_us"] for r in rows]
hash_ns = [r["hash_find_ns"] for r in rows]
lin_find_ns = [r["linear_find_ns"] for r in rows]
heap_peek_us = [r["heap_peek_ns"] / 1000.0 for r in rows]
lin_max_us = [r["linear_max_us"] for r in rows]
merge_ms = [r["merge_sort_ms"] for r in rows]
pop_us = [r["extract_max_avg_us"] for r in rows]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": "#cbd5e1",
    "axes.linewidth": 0.9,
})

fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6), dpi=180)
fig.patch.set_facecolor("#ffffff")
fig.suptitle(
    "TaskManagerDSA-Python — Empirical Performance Benchmark (Custom DSA)",
    fontsize=14,
    fontweight="bold",
    color="#0f172a",
    y=0.98,
)

C_BLUE = "#1d4ed8"
C_TEAL = "#0f766e"
C_RED = "#dc2626"
C_AMBER = "#d97706"
C_SLATE = "#334155"
C_PURPLE = "#6d28d9"

ax = axes[0, 0]
ax.plot(ns, lin_find_ns, marker="o", linewidth=2.2, color=C_RED, label="Linear Scan — O(n)")
ax.plot(ns, hash_ns, marker="s", linewidth=2.2, color=C_BLUE, label="Custom HashTable — O(1) avg")
ax.set_title("Find Task by ID (ns / query)", fontweight="bold", color=C_SLATE)
ax.set_xlabel("Number of Tasks (N)")
ax.set_ylabel("Average Latency (ns, log scale)")
ax.set_yscale("log")
ax.grid(True, which="both", linestyle="--", alpha=0.35, color="#94a3b8")
ax.legend(frameon=True, facecolor="#f8fafc", edgecolor="#e2e8f0")

ax = axes[0, 1]
ax.plot(ns, lin_max_us, marker="o", linewidth=2.2, color=C_RED, label="Linear Max Scan — O(n)")
ax.plot(ns, heap_peek_us, marker="s", linewidth=2.2, color=C_TEAL, label="IndexedMaxHeap Peek — O(1)")
ax.set_title("Peek Next Task (us / query)", fontweight="bold", color=C_SLATE)
ax.set_xlabel("Number of Tasks (N)")
ax.set_ylabel("Average Latency (us, log scale)")
ax.set_yscale("log")
ax.grid(True, which="both", linestyle="--", alpha=0.35, color="#94a3b8")
ax.legend(frameon=True, facecolor="#f8fafc", edgecolor="#e2e8f0")

ax = axes[1, 0]
ax.plot(ns, merge_ms, marker="D", linewidth=2.2, color=C_PURPLE, label="Custom Merge Sort — O(n log n)")
ax.set_title("Sort All Tasks by Deadline (ms)", fontweight="bold", color=C_SLATE)
ax.set_xlabel("Number of Tasks (N)")
ax.set_ylabel("Total Sort Time (ms)")
ax.grid(True, linestyle="--", alpha=0.35, color="#94a3b8")
for x, y in zip(ns, merge_ms):
    if x == 100:
        continue
    offset = (0, 8) if x >= 5000 else (18, 7)
    ax.annotate(f"{y:.1f}", (x, y), textcoords="offset points", xytext=offset, ha="center", fontsize=8.4, color=C_PURPLE)
ax.legend(frameon=True, facecolor="#f8fafc", edgecolor="#e2e8f0")

ax = axes[1, 1]
ax.plot(ns, add_us, marker="^", linewidth=2.2, color=C_AMBER, label="Add Task (all indexes) — O(log n)")
ax.plot(ns, pop_us, marker="v", linewidth=2.2, color=C_BLUE, label="Complete Next (Extract-Max) — O(log n)")
ax.set_title("Amortized Mutation Latency (us / op)", fontweight="bold", color=C_SLATE)
ax.set_xlabel("Number of Tasks (N)")
ax.set_ylabel("Average Time per Operation (us)")
ax.grid(True, linestyle="--", alpha=0.35, color="#94a3b8")
ax.legend(frameon=True, facecolor="#f8fafc", edgecolor="#e2e8f0")

plt.tight_layout(rect=[0, 0.01, 1, 0.94])
fig.savefig(OUT_PATH, dpi=180, facecolor="#ffffff")
print(f"Saved chart to {OUT_PATH}")
