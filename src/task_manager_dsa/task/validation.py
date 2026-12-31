"""توابع بررسی ورودی کاربر و تبدیل دقیق تاریخ و ساعت — نسخه ساده و آموزشی."""

import time

from task_manager_dsa.task.types import (
    MAX_PRIORITY,
    MAX_TITLE_CODEPOINTS,
    MIN_PRIORITY,
    ErrorCode,
    OperationResult,
    Status,
)


def trim_whitespace(text):
    """فاصله‌های اضافه اول و آخر متن را حذف می‌کند."""
    return text.strip()


def parse_uint_strict(raw):
    """فقط عدد صحیح بدون علامت (مثل "105") را قبول می‌کند؛ اگر خراب بود None برمی‌گرداند."""
    s = raw.strip()
    if s == "":
        return None
    for ch in s:
        if ch < "0" or ch > "9":
            return None
    return int(s)


def parse_int_strict(raw):
    """عدد صحیح (مثبت یا منفی) را دقیق بررسی می‌کند؛ اگر حروف اضافه داشت None برمی‌گرداند."""
    s = raw.strip()
    if s == "":
        return None
    start = 1 if s[0] in ("-", "+") else 0
    if start == len(s):
        return None
    for ch in s[start:]:
        if ch < "0" or ch > "9":
            return None
    return int(s)


def validate_task_id(task_id):
    """شناسه باید یک عدد مثبت (بزرگ‌تر از صفر) باشد."""
    if task_id <= 0:
        return OperationResult.failure(
            ErrorCode.INVALID_ID,
            "شناسه وظیفه باید یک عدد صحیح مثبت (بزرگ‌تر از صفر) باشد.",
        )
    return OperationResult.success()


def validate_priority(priority):
    """اولویت فقط می‌تواند یکی از عددهای ۱، ۲، ۳، ۴ یا ۵ باشد."""
    if priority < MIN_PRIORITY or priority > MAX_PRIORITY:
        return OperationResult.failure(
            ErrorCode.INVALID_PRIORITY,
            "اولویت باید عددی بین ۱ تا ۵ باشد.",
        )
    return OperationResult.success()


def validate_and_normalize_title(raw_title):
    """عنوان را تمیز و بررسی می‌کند. خروجی: (نتیجه، عنوان_تمیز)."""
    trimmed = raw_title.strip()
    if trimmed == "":
        return (
            OperationResult.failure(ErrorCode.INVALID_TITLE, "عنوان وظیفه نمی‌تواند خالی باشد."),
            "",
        )

    for ch in trimmed:
        code = ord(ch)
        if code < 0x20 or code == 0x7F:
            return (
                OperationResult.failure(
                    ErrorCode.INVALID_TITLE,
                    "عنوان وظیفه نباید شامل کاراکترهای کنترلی باشد.",
                ),
                "",
            )

    if len(trimmed) > MAX_TITLE_CODEPOINTS:
        return (
            OperationResult.failure(
                ErrorCode.INVALID_TITLE,
                "عنوان وظیفه نباید بیشتر از ۲۰۰ کاراکتر باشد.",
            ),
            "",
        )

    return OperationResult.success(), trimmed


def is_leap_year(year):
    """آیا سال میلادی کبیسه است؟ (مثلاً 2024 و 2000 بله، ولی 1900 و 2025 خیر)."""
    return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)


def days_in_month(year, month):
    """تعداد روزهای یک ماه میلادی را برمی‌گرداند."""
    days = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    if month < 1 or month > 12:
        return 0
    if month == 2 and is_leap_year(year):
        return 29
    return days[month - 1]


def _days_from_civil(year, month, day):
    """فرمول دقیق ریاضی Hinnant: تاریخ میلادی ← تعداد روز از 1970-01-01."""
    y = year - (1 if month <= 2 else 0)
    era = y // 400 if y >= 0 else (y - 399) // 400
    yoe = y - era * 400
    mp = month - 3 if month > 2 else month + 9
    doy = (153 * mp + 2) // 5 + day - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def _civil_from_days(z):
    """برعکس فرمول بالا: تعداد روز از 1970-01-01 ← (سال، ماه، روز)."""
    z = z + 719468
    era = z // 146097 if z >= 0 else (z - 146096) // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    y = y + (1 if m <= 2 else 0)
    return y, m, d


def _parse_fixed_digits(text, start, count):
    """دقیقاً `count` رقم را از موقعیت `start` می‌خواند."""
    if start + count > len(text):
        return None
    chunk = text[start : start + count]
    for ch in chunk:
        if ch < "0" or ch > "9":
            return None
    return int(chunk)


def parse_timestamp(raw):
    """متن تاریخ را به عدد ثانیه تبدیل می‌کند.

    قالب‌های مجاز:
      - "2026-05-10"           (ساعت پیش‌فرض: 23:59:59)
      - "2026-05-10 14:30"     (ثانیه پیش‌فرض: 00)
      - "2026-05-10 14:30:00"  (یا با حرف T به‌جای فاصله)
    """
    s = raw.strip()
    if len(s) not in (10, 16, 19):
        return None
    if s[4] != "-" or s[7] != "-":
        return None

    year = _parse_fixed_digits(s, 0, 4)
    month = _parse_fixed_digits(s, 5, 2)
    day = _parse_fixed_digits(s, 8, 2)
    if year is None or month is None or day is None:
        return None
    if year < 1 or year > 9999 or month < 1 or month > 12:
        return None
    if day < 1 or day > days_in_month(year, month):
        return None

    hour, minute, second = 23, 59, 59
    if len(s) >= 16:
        if s[10] not in (" ", "T") or s[13] != ":":
            return None
        hour = _parse_fixed_digits(s, 11, 2)
        minute = _parse_fixed_digits(s, 14, 2)
        if hour is None or minute is None:
            return None
        second = 0

    if len(s) == 19:
        if s[16] != ":":
            return None
        second = _parse_fixed_digits(s, 17, 2)
        if second is None:
            return None

    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        return None

    total_days = _days_from_civil(year, month, day)
    return total_days * 86400 + hour * 3600 + minute * 60 + second


def format_timestamp(ts):
    """عدد ثانیه را دوباره به متن خوانا مثل '2026-05-10 14:30:00' تبدیل می‌کند."""
    days = ts // 86400
    secs_in_day = ts % 86400
    hour = secs_in_day // 3600
    minute = (secs_in_day % 3600) // 60
    second = secs_in_day % 60
    year, month, day = _civil_from_days(days)
    return f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}"


def current_local_timestamp():
    """ساعت فعلی کامپیوتر کاربر را به عدد ثانیه تبدیل می‌کند."""
    now = time.localtime()
    days = _days_from_civil(now.tm_year, now.tm_mon, now.tm_mday)
    return days * 86400 + now.tm_hour * 3600 + now.tm_min * 60 + now.tm_sec


def parse_status(raw):
    """وضعیت را از عدد (1/2/3)، متن انگلیسی یا متن فارسی می‌فهمد."""
    trimmed = raw.strip()
    lower = trimmed.lower()

    if lower in ("1", "todo", "pending", "not_done") or trimmed in ("انجام‌نشده", "انجام نشده"):
        return Status.TODO
    if lower in ("2", "in_progress", "inprogress", "progress", "doing") or trimmed in (
        "در حال انجام",
        "درحال انجام",
    ):
        return Status.IN_PROGRESS
    if lower in ("3", "done", "completed", "complete") or trimmed in ("تکمیل‌شده", "تکمیل شده"):
        return Status.DONE
    return None


def status_to_code(status):
    """تبدیل وضعیت به اسم انگلیسی کوتاه برای ذخیره در فایل."""
    if status == Status.TODO:
        return "todo"
    if status == Status.IN_PROGRESS:
        return "in_progress"
    return "done"


def status_to_persian(status):
    """تبدیل وضعیت به متن فارسی برای نمایش به کاربر."""
    if status == Status.TODO:
        return "انجام‌نشده"
    if status == Status.IN_PROGRESS:
        return "در حال انجام"
    if status == Status.DONE:
        return "تکمیل‌شده"
    return "نامشخص"
