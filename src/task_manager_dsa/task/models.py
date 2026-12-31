"""مدل هر وظیفه (`Task` و `TaskRecord`) و قوانین مقایسه کارها."""

from dataclasses import dataclass

from task_manager_dsa.dsa.indexed_max_heap import INVALID_HEAP_INDEX
from task_manager_dsa.task.types import MIN_PRIORITY, Status


@dataclass(frozen=True)
class Task:
    """کارت اطلاعات یک کار که به کاربر نشان داده می‌شود (غیرقابل‌تغییر مستقیم)."""

    id: int                 # شماره یکتای کار (مثلاً 101)
    title: str              # عنوان کوتاه کار
    priority: int = MIN_PRIORITY  # اولویت بین ۱ تا ۵ (۵ از همه مهم‌تر است)
    created_at: int = 0     # زمان ثبت (به ثانیه)
    created_seq: int = 0    # شماره نوبت ثبت (برای شکستن تساوی وقتی ۲ کار در یک ثانیه ثبت شوند)
    deadline: int = 0       # مهلت انجام (به ثانیه)
    status: Status = Status.TODO  # وضعیت فعلی کار


class TaskRecord:
    """پوشه‌ی داخلی یک کار که علاوه بر کارت `data`، آدرس جایش در همه ساختار داده‌ها را نگه می‌دارد."""

    def __init__(self, data):
        self.data = data                         # کارت Task
        self.master_node = None                  # جایش در لیست اصلی همه کارها
        self.status_node = None                  # جایش در صف وضعیت (انجام‌نشده / در حال انجام / تکمیل‌شده)
        self.priority_node = None                # جایش در سطل اولویت (۱ تا ۵)
        self.heap_index = INVALID_HEAP_INDEX     # شماره خانه‌اش داخل هرم (اگر -1 باشد یعنی داخل هرم نیست)


def task_has_higher_priority(a, b):
    """تصمیم می‌گیرد کدام کار باید *زودتر* انجام شود (برای Max-Heap).

    خروجی True یعنی کار `a` مهم‌تر از کار `b` است.
    """
    # قانون ۱: اولویت بزرگ‌تر برنده است (۵ > ۴ > ۳ > ۲ > ۱).
    if a.priority != b.priority:
        return a.priority > b.priority

    # قانون ۲: اگر اولویت برابر بود، کار با مهلت نزدیک‌تر (عدد کوچک‌تر) برنده است.
    if a.deadline != b.deadline:
        return a.deadline < b.deadline

    # قانون ۳: اگر مهلت هم برابر بود، کاری که زودتر ثبت شده برنده است.
    if a.created_at != b.created_at:
        return a.created_at < b.created_at

    # قانون ۴: اگر حتی در یک ثانیه ثبت شده بودند، شماره نوبت کمتر برنده است.
    return a.created_seq < b.created_seq


def task_deadline_comes_before(a, b):
    """مقایسه برای مرتب‌سازی بر اساس مهلت انجام (برای Merge Sort).

    خروجی True یعنی کار `a` باید جلوتر از کار `b` قرار بگیرد.
    """
    # اول مهلت نزدیک‌تر جلوتر است.
    if a.deadline != b.deadline:
        return a.deadline < b.deadline

    # اگر مهلت مساوی بود، اولویت بالاتر جلوتر است.
    if a.priority != b.priority:
        return a.priority > b.priority

    # اگر باز هم مساوی بود، زمان ثبت زودتر جلوتر است.
    if a.created_at != b.created_at:
        return a.created_at < b.created_at

    return a.created_seq < b.created_seq
