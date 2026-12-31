# سامانه مدیریت و اولویت‌بندی وظایف — نسخه پایتون (`TaskManagerDSA-Python`)

بازنویسی کامل، تمیز و کاملاً مستقل پروژه درس **ساختمان داده و الگوریتم** به زبان **Python 3.11+** (بدون هیچ وابستگی خارجی و بدون استفاده از `dict`، `heapq`، `sorted()`، `list.sort()` یا `collections.deque` برای ساختمان داده‌های اصلی).

> **نسخه اصلی C++20:** [`gm0682020-hue/TaskManagerDSA`](https://github.com/gm0682020-hue/TaskManagerDSA)

## ساختمان داده‌ها و الگوریتم‌های پیاده‌سازی‌شده (دستی)

| ماژول | مسیر فایل | نقش در سامانه | پیچیدگی زمانی |
| --- | --- | --- | --- |
| `DynamicArray[T]` | `src/task_manager_dsa/dsa/dynamic_array.py` | بافر پویا با دو برابر شدن ظرفیت (`×2`) | دسترسی `O(1)`، `append` سرشکن `O(1)` |
| `DoublyLinkedList[T]` | `src/task_manager_dsa/dsa/doubly_linked_list.py` | مخزن اصلی، ۳ لیست وضعیت و ۵ سطل اولویت | درج/حذف/انتقال `O(1)` |
| `HashTable[K, V]` | `src/task_manager_dsa/dsa/hash_table.py` | نمایه شناسه یکتا (Separate Chaining + `SplitMix64` + ظرفیت اول) | جست‌وجو/درج/حذف میانگین `O(1)` |
| `IndexedMaxHeap[T]` | `src/task_manager_dsa/dsa/indexed_max_heap.py` | انتخاب وظیفه بعدی + حذف/به‌روزرسانی دلخواه | `peek` در `O(1)`؛ `push`/`pop`/`remove`/`update` در `O(log n)` |
| `merge_sort` | `src/task_manager_dsa/dsa/merge_sort.py` | مرتب‌سازی پایدار وظایف بر اساس مهلت | `O(n log n)` تضمینی |

## شروع سریع

```bash
# نصب در حالت ویرایش (اختیاری)
python -m pip install -e .

# اجرای منوی تعاملی با داده‌های نمونه
python -m task_manager_dsa --demo

# یا بدون نصب، با PYTHONPATH=src
PYTHONPATH=src python -m task_manager_dsa --script samples/scenario_01_basic.txt
```

در Windows PowerShell (بدون نصب):
```powershell
$env:PYTHONPATH = "src"
python -m task_manager_dsa --demo
```

## اجرای تست‌ها و بنچمارک

```bash
python -m pip install pytest
pytest -v
python scripts/benchmark.py
```

> **تازه شروع کردی؟** اول از [`docs/SIMPLE_GUIDE.md`](docs/SIMPLE_GUIDE.md) شروع کن! کل پروژه با مثال‌های خیلی ساده (دفتر، صف، قفسه کتابخانه و تورنمنت) در ۳ دقیقه توضیح داده شده است.

## مستندات آموزشی، گزارش فنی و راهنمای استفاده
- **آموزش خیلی ساده از صفرِ صفر (پیشنهاد اول):** [`docs/SIMPLE_GUIDE.md`](docs/SIMPLE_GUIDE.md)
- **توضیح ساده و فایل‌به‌فایل کل کد:** [`docs/CODE_WALKTHROUGH.md`](docs/CODE_WALKTHROUGH.md)
- **راهنمای کامل استفاده از برنامه:** [`docs/USAGE_GUIDE.md`](docs/USAGE_GUIDE.md)
- **گزارش فنی نهایی (نسخه PDF چاپی فارسی):** [`docs/REPORT.pdf`](docs/REPORT.pdf)
- **گزارش فنی (متن Markdown):** [`docs/REPORT.md`](docs/REPORT.md)
- **نمودار و داده خام بنچمارک تجربی:** [`docs/benchmark_chart.png`](docs/benchmark_chart.png) و [`docs/benchmark_results.csv`](docs/benchmark_results.csv)
- **سناریوهای ورودی و خروجی واقعی:** پوشه [`samples/`](samples/)
