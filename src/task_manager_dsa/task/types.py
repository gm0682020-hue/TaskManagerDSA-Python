"""انواع پایه، ثابت‌ها، وضعیت‌ها و قالب نتیجه عملیات‌ها — نسخه ساده و آموزشی."""

from dataclasses import dataclass, field
from enum import Enum, IntEnum

MIN_PRIORITY = 1          # کمترین اولویت
MAX_PRIORITY = 5          # بیشترین اولویت
PRIORITY_LEVELS = 5       # تعداد سطل‌های اولویت (۱ تا ۵)
STATUS_COUNT = 3          # تعداد وضعیت‌ها (انجام‌نشده، در حال انجام، تکمیل‌شده)
MAX_TITLE_CODEPOINTS = 200  # حداکثر طول مجاز عنوان


class Status(IntEnum):
    """سه وضعیت ممکن برای هر کار."""

    TODO = 0         # انجام‌نشده
    IN_PROGRESS = 1  # در حال انجام
    DONE = 2         # تکمیل‌شده


def priority_index(priority):
    """اولویت ۱..۵ را به شماره سطل ۰..۴ تبدیل می‌کند (مثلاً اولویت 1 ← سطل 0)."""
    return priority - MIN_PRIORITY


class ErrorCode(str, Enum):
    """کد خطاهای واضح تا برنامه بداند دقیقاً چه اشتباهی رخ داده است."""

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


@dataclass
class OperationResult:
    """نتیجه یک عملیات ساده که فقط می‌گوید موفق شد یا خطا داد."""

    ok: bool = True
    error: ErrorCode = ErrorCode.NONE
    message: str = ""

    @staticmethod
    def success(message=""):
        return OperationResult(ok=True, error=ErrorCode.NONE, message=message)

    @staticmethod
    def failure(error, message):
        return OperationResult(ok=False, error=error, message=message)


@dataclass
class TaskResult:
    """نتیجه یک عملیات که هم وضعیت موفقیت دارد و هم مقدار برگشتی (`value`)."""

    ok: bool
    error: ErrorCode = ErrorCode.NONE
    message: str = ""
    value: object = None

    @staticmethod
    def success(value, message=""):
        return TaskResult(ok=True, error=ErrorCode.NONE, message=message, value=value)

    @staticmethod
    def failure(error, message):
        return TaskResult(ok=False, error=error, message=message, value=None)


@dataclass
class EditFields:
    """فیلدهایی که کاربر می‌خواهد در یک کار ویرایش کند."""

    update_title: bool = False
    title: str = ""
    update_priority: bool = False
    priority: int = MIN_PRIORITY
    update_deadline: bool = False
    deadline: int = 0


@dataclass
class SystemStats:
    """گزارش آماری کوتاه از وضعیت سامانه و ساختار داده‌ها."""

    total_tasks: int = 0
    active_heap_size: int = 0
    todo_count: int = 0
    in_progress_count: int = 0
    done_count: int = 0
    priority_counts: list = field(default_factory=lambda: [0] * PRIORITY_LEVELS)
    hash_bucket_count: int = 0
    hash_load_factor: float = 0.0
    hash_max_chain: int = 0
