# آموزش ساده و فایل‌به‌فایل `TaskManagerDSA-Python`

این سند تمام کدهای نسخه پایتونی را به زبان ساده توضیح می‌دهد و تفاوت‌های کلیدی آن با نسخه **C++20** را نشان می‌دهد تا هم برای یادگیری و هم برای امتحان پایان‌ترم کاملاً آماده باشید.

---

## ۱. نقشه فایل‌ها

```text
src/task_manager_dsa/
├── dsa/                    # ساختمان داده‌ها و الگوریتم‌ها (کاملاً دستی)
│   ├── dynamic_array.py    # آرایه پویا با رشد ×2
│   ├── doubly_linked_list.py # لیست دوطرفه با انتقال O(1) گره‌ها
│   ├── hash_table.py       # جدول هش Separate Chaining + SplitMix64
│   ├── indexed_max_heap.py # Max-Heap ایندکس‌دار
│   └── merge_sort.py       # مرتب‌سازی ادغامی پایدار
├── task/                   # منطق برنامه
│   ├── types.py            # Enum وضعیت‌ها، کدهای خطا و کلاس‌های خروجی
│   ├── models.py           # Task، TaskRecord و توابع مقایسه
│   ├── validation.py       # اعتبارسنجی و تقویم دقیق گرگوری (Hinnant)
│   ├── manager.py          # کلاس TaskManager و verify_invariants()
│   └── storage.py          # ذخیره/بازیابی UTF-8 TSV سازگار با نسخه C++
└── cli/
    └── cli.py              # منوی تعاملی فارسی + حالت دسته‌ای/اسکریپت
```

---

## ۲. هر فایل دقیقاً چه کار می‌کند؟

### لایه ساختمان داده‌ها (`dsa/`)
1. **`dynamic_array.py` (`DynamicArray[T]`):**  
   با اینکه پایتون `list` آماده دارد، ما برای هدف آموزشی با یک بافر ثابت (`[None] * capacity`) عمل دو برابر شدن ظرفیت (`8 → 16 → 32`) را صریح پیاده‌سازی کرده‌ایم تا مکانیزم `O(1)` سرشکن کاملاً شفاف باشد. هنگام `pop()` خانه آزادشده `None` می‌شود تا رفرنس اضافه در حافظه نماند.
2. **`doubly_linked_list.py` (`DoublyLinkedList[T]`):**  
   هر گره (`ListNode`) دارای `value`، `prev` و `next` است. چون گره‌ها تا لحظه حذف ثابت می‌مانند، متد `transfer_node(source, target, node)` بدون ساختن گره جدید و در زمان **`O(1)`** یک وظیفه را بین لیست‌های وضعیت یا اولویت جابه‌جا می‌کند.
3. **`hash_table.py` (`HashTable[K, V]`):**  
   به‌جای `dict` آماده پایتون، از آرایه‌ای از سطل‌ها (`_buckets`) با طول **عدد اول**، تابع هش `splitmix64` (دقیقاً مشابه نسخه C++ با ماسک ۶۴ بیتی `_MASK_64`) و `rehash` خودکار در ضریب بار `0.75` استفاده می‌کند.
4. **`indexed_max_heap.py` (`IndexedMaxHeap[T]`):**  
   به‌جای `heapq` آماده، از `DynamicArray` خودش استفاده می‌کند و با دو callback به نام `get_index` و `set_index` جای دقیق هر `TaskRecord` را داخل آرایه هیپ نگه می‌دارد؛ بنابراین:
   - `peek()` → **`O(1)`**
   - `push()` / `extract_max()` / `remove()` / `update()` → **`O(log n)` قطعی** (بدون حذف تنبل!)
5. **`merge_sort.py` (`merge_sort`):**  
   به‌جای `sorted()` و `list.sort()`، مرتب‌سازی ادغامی بازگشتی با **یک بافر کمکی مشترک** نوشته شده است. شرط `if comes_before(arr[j], arr[i]):` باعث می‌شود در حالت تساوی، عنصر چپ اول انتخاب شود (**پایداری**).

### لایه دامنه (`task/`)
- **`types.py`:** تعریف `Status` (`TODO=0`, `IN_PROGRESS=1`, `DONE=2`)، `ErrorCode`، `OperationResult`، `TaskResult[T]` و `EditFields`.
- **`models.py`:** `Task` (نسخه immutable با `frozen=True`)، `TaskRecord` (شامل هندل‌های داخلی لیست‌ها و `heap_index`) و دو تابع مقایسه:
  - `task_has_higher_priority` (برای `IndexedMaxHeap`)
  - `task_deadline_comes_before` (برای `merge_sort`)
- **`validation.py`:** فرمول ریاضی گرگوری Hinnant برای تبدیل دقیق تاریخ به عدد ثانیه و برعکس (بدون تکیه بر `strptime` و با کنترل دقیق سال کبیسه).
- **`manager.py`:** مغز سامانه (`TaskManager`). تمام ۴ ایندکس را همگام نگه می‌دارد. قبل از هر تغییر در `edit_task` همه فیلدها اعتبارسنجی می‌شوند. متد `verify_invariants()` تمام پیوندها و تطابق بین ساختار داده‌ها را چک می‌کند.
- **`storage.py`:** ذخیره و بازیابی با قالب `# TaskManagerDSA v1` (دقیقاً سازگار با فایل‌های ذخیره‌شده نسخه C++20!). در `load_from_file` ابتدا همه‌چیز داخل یک `TaskManager` موقت بارگذاری می‌شود و فقط اگر کل فایل سالم بود، با `swap_state` جایگزین می‌شود.

### تست‌ها (`tests/test_all.py`)
شامل تست تک‌تک ساختمان داده‌ها، تست پایداری `merge_sort` روی ۲۰۰۰ عنصر، تست سال کبیسه و ذخیره اتمی، تست CLI و یک **آزمون Differential Fuzz با ۵٬۰۰۰ عملیات تصادفی** مقابل یک دیکشنری مرجع ساده.

---

## ۳. مقایسه آموزشی نسخه پایتون با نسخه C++20

| جنبه | نسخه C++20 (`TaskManagerDSA`) | نسخه Python (`TaskManagerDSA-Python`) |
| --- | --- | --- |
| مدیریت حافظه | دستی با RAII و Rule of Five (`new`/`delete`) | Garbage Collector پایتون (پاک‌سازی رفرنس در `pop`/`clear`) |
| آدرس پایدار گره | اشاره‌گر خام `TaskRecord*` داخل `DoublyLinkedList` | رفرنس شیء پایتون `TaskRecord` |
| عدد صحیح ۶۴ بیتی | `std::uint64_t` ذاتاً ۶۴ بیتی | `int` بی‌کران + ماسک صریح `_MASK_64` در `splitmix64` |
| امنیت تغییر `Task` | کپی مقدار `Task` | `dataclass(frozen=True, slots=True)` |
| سرعت اجرا | بسیار بالا (مناسب سیستم‌های بزرگ و بلادرنگ) | کندتر، اما خواناتر و فوق‌العاده برای آموزش و آزمایش سریع |
| فرمت فایل ذخیره | `# TaskManagerDSA v1` (TSV UTF-8) | **کاملاً یکسان و قابل تبادل بین دو نسخه!** |
