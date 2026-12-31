# راهنمای جامع استفاده از `TaskManagerDSA-Python`

این راهنما به زبان ساده توضیح می‌دهد چگونه نسخه پایتونی پروژه را اجرا و استفاده کنید.

---

## ۱. روش‌های اجرا

### بدون نصب (سریع‌ترین روش)
در Windows PowerShell:
```powershell
$env:PYTHONPATH = "src"
python -m task_manager_dsa --demo
```
در Linux / macOS:
```bash
PYTHONPATH=src python3 -m task_manager_dsa --demo
```

### با نصب پکیج
```bash
python -m pip install -e .
task-manager-dsa --demo
```

| آرگومان | توضیح |
| --- | --- |
| بدون آرگومان | منوی تعاملی با لیست خالی |
| `--demo` | بارگذاری ۷ وظیفه فارسی نمونه و ورود به منوی تعاملی |
| `--script <file>` | اجرای دستورات از یک فایل (مثل `samples/scenario_01_basic.txt`) |
| `--batch` | خواندن دستورات خط‌به‌خط از `stdin` |
| `--help` / `--version` | راهنما و نسخه برنامه |

---

## ۲. گزینه‌های منوی تعاملی (۰ تا ۱۶)

| گزینه | عملکرد | ساختار داده درگیر |
| :---: | --- | --- |
| `1` | افزودن وظیفه جدید | `HashTable` + `DoublyLinkedList` + `IndexedMaxHeap` |
| `2` | حذف وظیفه با شناسه | `HashTable` + unlink `O(1)` + `Heap.remove` |
| `3` | ویرایش عنوان / اولویت / مهلت | `HashTable` + `transfer_node` + `Heap.update` |
| `4` | تغییر وضعیت وظیفه | `transfer_node` + ورود/خروج `Heap` |
| `5` | نمایش همه وظایف | پیمایش `all_tasks` |
| `6` | جست‌وجو با شناسه | `HashTable` (`O(1)` میانگین) |
| `7` | فیلتر بر اساس وضعیت | `status_lists` (`O(k)`) |
| `8` | دسترسی بر اساس اولویت (`1..5` یا `0` همه) | `priority_lists` (`O(k)`) |
| `9` | مرتب‌سازی بر اساس مهلت انجام | `merge_sort` (`O(n log n)` پایدار) |
| `10` | مشاهده وظیفه بعدی (Peek) | `IndexedMaxHeap.peek` (`O(1)`) |
| `11` | برداشتن و تکمیل وظیفه بعدی | `IndexedMaxHeap.extract_max` (`O(log n)`) |
| `12` | آمار سامانه و جدول هش | `stats()` |
| `13` / `14` | ذخیره / بازیابی اتمی در فایل TSV | `storage.py` (فرمت سازگار با نسخه C++20!) |
| `15` | بارگذاری داده‌های نمونه | `load_demo_data()` |
| `16` | بررسی صحت ساختاری ایندکس‌ها | `verify_invariants()` |
| `0` | خروج | — |

---

## ۳. فرمت ورودی‌های مجاز

- **تاریخ و ساعت:** `2026-05-10` (پیش‌فرض `23:59:59`)، `2026-05-10 14:30`، یا `2026-05-10T14:30:00`. سال کبیسه (`2024-02-29`) دقیق بررسی می‌شود و `2025-02-29` رد می‌شود.
- **وضعیت:**
  - `انجام‌نشده` ← `1` ، `todo` ، `pending` ، `انجام‌نشده` ، `انجام نشده`
  - `در حال انجام` ← `2` ، `in_progress` ، `progress` ، `doing` ، `در حال انجام`
  - `تکمیل‌شده` ← `3` ، `done` ، `completed` ، `تکمیل‌شده` ، `تکمیل شده`

---

## ۴. دستورات حالت اسکریپت (`--script` / `--batch`)

```text
ADD <id> | <priority 1-5> | <deadline> | <title> [| <status>] [| <created_at>]
DELETE <id>
EDIT <id> | title=<...> | priority=<1-5> | deadline=<...>
STATUS <id> | <status>
FIND <id>
FILTER <status>
PRIORITY <1-5|ALL>
LIST
SORT [ALL|ACTIVE]
NEXT
COMPLETE_NEXT
SAVE <path>
LOAD <path>
STATS
VERIFY
DEMO
CLEAR
HELP
EXIT
```

---

## ۵. استفاده کتابخانه‌ای داخل کد پایتون

```python
from task_manager_dsa.task import TaskManager, Status, EditFields
from task_manager_dsa.task.validation import parse_timestamp

tm = TaskManager()
dl = parse_timestamp("2026-06-10 12:00")
tm.add_task(1, "ارسال گزارش پروژه", priority=5, deadline=dl, initial_status=Status.TODO)
print(tm.peek_next_task().value)
tm.edit_task(1, EditFields(update_priority=True, priority=4))
```
