"""Core domain constants, enums, and structured result types."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Generic, Optional, TypeVar

MIN_PRIORITY: int = 1
MAX_PRIORITY: int = 5
PRIORITY_LEVELS: int = MAX_PRIORITY - MIN_PRIORITY + 1
STATUS_COUNT: int = 3
MAX_TITLE_CODEPOINTS: int = 200

T = TypeVar("T")


class Status(IntEnum):
    """Lifecycle state of a task."""

    TODO = 0         # انجام‌نشده
    IN_PROGRESS = 1  # در حال انجام
    DONE = 2         # تکمیل‌شده


def priority_index(priority: int) -> int:
    """Maps priority 1..5 to 0-based bucket index 0..4."""
    return priority - MIN_PRIORITY


class ErrorCode(str, Enum):
    """Machine-readable error codes matching the C++20 implementation."""

    NONE = "NONE"
    INVALID_ID = "INVALID_ID"
    DUPLICATE_ID = "DUPLICATE_ID"
    NOT_FOUND = "NOT_FOUND"
    INVALID_TITLE = "INVALID_TITLE"
    INVALID_PRIORITY = "INVALID_PRIORITY"
    INVALID_TIMESTAMP = "INVALID_TIMESTAMP"
    INVALID_STATUS = "INVALID_STATUS"
    EMPTY_HEAP = "EMPTY_HEAP"
    NO_FIELDS_TO_EDIT = "NO_FIELDS_TO_EDIT"
    STORAGE_IO_ERROR = "STORAGE_IO_ERROR"
    STORAGE_FORMAT_ERROR = "STORAGE_FORMAT_ERROR"


@dataclass(frozen=True, slots=True)
class OperationResult:
    """Result object for operations that do not return a payload."""

    ok: bool = True
    error: ErrorCode = ErrorCode.NONE
    message: str = ""

    @staticmethod
    def success(message: str = "") -> OperationResult:
        return OperationResult(ok=True, error=ErrorCode.NONE, message=message)

    @staticmethod
    def failure(error: ErrorCode, message: str) -> OperationResult:
        return OperationResult(ok=False, error=error, message=message)


@dataclass(frozen=True, slots=True)
class TaskResult(Generic[T]):
    """Result object carrying an optional payload value."""

    ok: bool
    error: ErrorCode = ErrorCode.NONE
    message: str = ""
    value: Optional[T] = None

    @staticmethod
    def success(value: T, message: str = "") -> TaskResult[T]:
        return TaskResult(ok=True, error=ErrorCode.NONE, message=message, value=value)

    @staticmethod
    def failure(error: ErrorCode, message: str) -> TaskResult[T]:
        return TaskResult(ok=False, error=error, message=message, value=None)


@dataclass(slots=True)
class EditFields:
    """Optional subset of editable task attributes."""

    update_title: bool = False
    title: str = ""
    update_priority: bool = False
    priority: int = MIN_PRIORITY
    update_deadline: bool = False
    deadline: int = 0


@dataclass(slots=True)
class SystemStats:
    """Diagnostic snapshot of TaskManager and its underlying data structures."""

    total_tasks: int = 0
    active_heap_size: int = 0
    todo_count: int = 0
    in_progress_count: int = 0
    done_count: int = 0
    priority_counts: list[int] = field(default_factory=lambda: [0] * PRIORITY_LEVELS)
    hash_bucket_count: int = 0
    hash_load_factor: float = 0.0
    hash_max_chain: int = 0
