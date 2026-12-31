"""مرتب‌سازی ادغامی (Merge Sort) — پیاده‌سازی ساده، پایدار و آموزشی (بدون sorted).

روش کار در ۲ کلمه: «تقسیم کن و بچسبان»!
    [5, 2, 4, 1]
      /      \\
  [5, 2]    [4, 1]      ← نصف کردن
   /  \\      /  \\
 [5]  [2]  [4]  [1]     ← وقتی یکی شد، خودش مرتب است!
   \\  /      \\  /
  [2, 5]    [1, 4]      ← ادغام دو دسته‌ی مرتب
      \\      /
    [1, 2, 4, 5]        ← نتیجه نهایی مرتب!

مزایا:
- همیشه (حتی در بدترین حالت) سرعتش O(n log n) است.
- پایدار (Stable) است: اگر دو کار تاریخ مساوی داشته باشند، ترتیب قبلی‌شان حفظ می‌شود!
"""

from task_manager_dsa.dsa.dynamic_array import DynamicArray


def merge_sort(arr, comes_before):
    """آرایه `arr` را بر اساس تابع مقایسه `comes_before(a, b)` مرتب می‌کند.

    اگر comes_before(a, b) برابر True باشد یعنی a باید جلوتر از b بیاید.
    """
    n = len(arr)
    if n <= 1:
        return

    # فقط یک بار یک آرایه کمکی می‌سازیم و در همه مراحل از آن استفاده می‌کنیم.
    buffer = DynamicArray(n)
    _sort_range(arr, buffer, 0, n, comes_before)


def _sort_range(arr, buffer, left, right, comes_before):
    """بخش [left, right) را به‌صورت بازگشتی نصف کرده و ادغام می‌کند."""
    # شرط توقف: اگر ۰ یا ۱ عنصر مانده، خودش مرتب است.
    if right - left <= 1:
        return

    mid = left + (right - left) // 2

    # نیمه چپ و نیمه راست را جداگانه مرتب کن.
    _sort_range(arr, buffer, left, mid, comes_before)
    _sort_range(arr, buffer, mid, right, comes_before)

    # اگر همین الان هم ترتیب بین دو نیمه درست بود، لازم نیست ادغام کنیم!
    if not comes_before(arr[mid], arr[mid - 1]):
        return

    _merge(arr, buffer, left, mid, right, comes_before)


def _merge(arr, buffer, left, mid, right, comes_before):
    """دو نیمه‌ی مرتب [left, mid) و [mid, right) را مثل دو دسته کارت مرتب ادغام می‌کند."""
    i = left  # اشاره به عنصر فعلی در نیمه چپ
    j = mid   # اشاره به عنصر فعلی در نیمه راست
    k = left  # اشاره به جای خالی بعدی در buffer

    while i < mid and j < right:
        # راز پایداری: فقط وقتی سمت راست *اکیداً* جلوتر باشد برمی‌داریم؛
        # در حالت مساوی همیشه سمت چپ را اول می‌گذاریم!
        if comes_before(arr[j], arr[i]):
            buffer[k] = arr[j]
            j = j + 1
        else:
            buffer[k] = arr[i]
            i = i + 1
        k = k + 1

    # اگر چیزی در نیمه چپ باقی ماند، همه را کپی کن.
    while i < mid:
        buffer[k] = arr[i]
        i = i + 1
        k = k + 1

    # اگر چیزی در نیمه راست باقی ماند، همه را کپی کن.
    while j < right:
        buffer[k] = arr[j]
        j = j + 1
        k = k + 1

    # نتیجه مرتب‌شده را از buffer برگردان به آرایه اصلی.
    for idx in range(left, right):
        arr[idx] = buffer[idx]
