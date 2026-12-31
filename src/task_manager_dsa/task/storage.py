"""Dependency-free UTF-8 persistence using escaped TSV format (v1 compatible with C++20)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from task_manager_dsa.task.manager import TaskManager
from task_manager_dsa.task.models import Task
from task_manager_dsa.task.types import ErrorCode, OperationResult
from task_manager_dsa.task.validation import (
    format_timestamp,
    parse_int_strict,
    parse_status,
    parse_timestamp,
    parse_uint_strict,
    status_to_code,
)

FORMAT_HEADER = "# TaskManagerDSA v1"


def _escape_field(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("\t", "\\t")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )


def _unescape_field(text: str) -> Optional[str]:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        if i + 1 >= n:
            return None
        nxt = text[i + 1]
        if nxt == "\\":
            out.append("\\")
        elif nxt == "t":
            out.append("\t")
        elif nxt == "n":
            out.append("\n")
        elif nxt == "r":
            out.append("\r")
        else:
            return None
        i += 2
    return "".join(out)


def save_to_file(manager: TaskManager, file_path: str) -> OperationResult:
    clean = file_path.strip()
    if not clean:
        return OperationResult.failure(ErrorCode.STORAGE_IO_ERROR, "مسیر فایل نمی‌تواند خالی باشد.")
    try:
        path = Path(clean)
        lines: list[str] = [FORMAT_HEADER]
        for task in manager.list_all():
            lines.append(
                "\t".join(
                    (
                        str(task.id),
                        str(task.priority),
                        status_to_code(task.status),
                        format_timestamp(task.created_at),
                        str(task.created_seq),
                        format_timestamp(task.deadline),
                        _escape_field(task.title),
                    )
                )
            )
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        return OperationResult.failure(
            ErrorCode.STORAGE_IO_ERROR,
            "باز کردن یا نوشتن فایل برای ذخیره‌سازی ناموفق بود.",
        )
    return OperationResult.success("ذخیره‌سازی با موفقیت انجام شد.")


def load_from_file(manager: TaskManager, file_path: str) -> OperationResult:
    """Loads tasks atomically; corrupt files never alter ``manager``."""
    clean = file_path.strip()
    if not clean:
        return OperationResult.failure(ErrorCode.STORAGE_IO_ERROR, "مسیر فایل نمی‌تواند خالی باشد.")
    try:
        raw_lines = Path(clean).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return OperationResult.failure(
            ErrorCode.STORAGE_IO_ERROR,
            "فایل مورد نظر یافت نشد یا قابل خواندن نیست.",
        )

    if not raw_lines:
        return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, "فایل خالی است.")
    if raw_lines[0] != FORMAT_HEADER:
        return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, "سربرگ فایل نامعتبر است.")

    staged = TaskManager()
    for line_no, line in enumerate(raw_lines[1:], start=2):
        if not line:
            continue
        cols = line.split("\t")
        if len(cols) != 7:
            return OperationResult.failure(
                ErrorCode.STORAGE_FORMAT_ERROR,
                f"تعداد ستون‌ها در خط {line_no} نامعتبر است.",
            )
        task_id = parse_uint_strict(cols[0])
        priority = parse_int_strict(cols[1])
        status = parse_status(cols[2])
        created_at = parse_timestamp(cols[3])
        created_seq = parse_uint_strict(cols[4])
        deadline = parse_timestamp(cols[5])
        title = _unescape_field(cols[6])

        if task_id is None:
            return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, f"شناسه نامعتبر در خط {line_no}")
        if priority is None:
            return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, f"اولویت نامعتبر در خط {line_no}")
        if status is None:
            return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, f"وضعیت نامعتبر در خط {line_no}")
        if created_at is None:
            return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, f"زمان ثبت نامعتبر در خط {line_no}")
        if created_seq is None:
            return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, f"شماره ترتیب نامعتبر در خط {line_no}")
        if deadline is None:
            return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, f"مهلت انجام نامعتبر در خط {line_no}")
        if title is None:
            return OperationResult.failure(ErrorCode.STORAGE_FORMAT_ERROR, f"فرار کاراکتر نامعتبر در خط {line_no}")

        res = staged.import_task_exact(
            Task(
                id=task_id,
                title=title,
                priority=priority,
                created_at=created_at,
                created_seq=created_seq,
                deadline=deadline,
                status=status,
            )
        )
        if not res.ok:
            return OperationResult.failure(res.error, f"خطا در خط {line_no}: {res.message}")

    manager.swap_state(staged)
    return OperationResult.success("بازیابی وظایف با موفقیت انجام شد.")
