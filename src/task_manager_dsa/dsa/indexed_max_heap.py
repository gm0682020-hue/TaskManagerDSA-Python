"""هیپ بیشینه ایندکس‌دار (IndexedMaxHeap) — پیاده‌سازی ساده و آموزشی (بدون heapq).

تصور کن یک هرم (درخت دودویی) داریم که **مهم‌ترین کار همیشه نوکِ هرم (خانه 0)** است!

نمای درختی:               نمای آرایه:
        [i=0]              data[0] = ریشه (مهم‌ترین کار!)
       /     \\             parent(i) = (i - 1) // 2
   [i=1]     [i=2]         left(i)   = 2 * i + 1
   /   \\                   right(i)  = 2 * i + 2
[i=3] [i=4]

چرا «ایندکس‌دار» است؟
چون هر کار، شماره خانه‌اش در این آرایه (`heap_index`) را خودش می‌داند!
پس اگر اولویت یک کار عوض شد یا خواستیم حذفش کنیم،
دیگر لازم نیست کل هرم را بگردیم — مستقیم می‌رویم سراغ همان خانه و جابه‌جایش می‌کنیم: O(log n).
"""

from task_manager_dsa.dsa.dynamic_array import DynamicArray

# وقتی یک کار داخل هیپ نیست، شماره خانه‌اش را -1 می‌گذاریم.
INVALID_HEAP_INDEX = -1


def _parent(index):
    return (index - 1) // 2


def _left(index):
    return 2 * index + 1


def _right(index):
    return 2 * index + 2


class IndexedMaxHeap:
    """Max-Heap دست‌ساز روی DynamicArray با پشتیبانی O(log n) برای حذف و ویرایش."""

    def __init__(self, has_higher_priority, get_index, set_index):
        self._data = DynamicArray()
        # تابع مقایسه: اگر has_higher_priority(a, b) برابر True باشد یعنی a مهم‌تر از b است.
        self._comp = has_higher_priority
        self._get_index = get_index
        self._set_index = set_index

    def __len__(self):
        return len(self._data)

    @property
    def empty(self):
        return self._data.empty

    def peek(self):
        """مهم‌ترین کار (نوک هرم) را بدون حذف نشان می‌دهد — زمان O(1)!"""
        if self._data.empty:
            raise IndexError("هیپ خالی است؛ کاری برای نمایش وجود ندارد.")
        return self._data[0]

    def push(self, item):
        """یک کار جدید را وارد هرم می‌کند و اگر مهم بود بالا می‌آورد — O(log n)."""
        if self._get_index(item) != INVALID_HEAP_INDEX:
            raise ValueError("این کار از قبل داخل هیپ است.")

        idx = len(self._data)
        self._data.append(item)
        self._set_index(item, idx)
        self._sift_up(idx)

    def extract_max(self):
        """مهم‌ترین کار را از نوک هرم برمی‌دارد و حذف می‌کند — O(log n)."""
        if self._data.empty:
            raise IndexError("هیپ خالی است؛ کاری برای برداشتن وجود ندارد.")
        return self._remove_at(0)

    def remove(self, item):
        """یک کار دلخواه را از هرجای هرم حذف می‌کند — O(log n)."""
        idx = self._get_index(item)
        if idx == INVALID_HEAP_INDEX:
            return False
        if idx < 0 or idx >= len(self._data):
            raise RuntimeError("شماره خانه هیپ خراب شده است.")
        self._remove_at(idx)
        return True

    def update(self, item):
        """بعد از تغییر اولویت یا مهلت یک کار، جای درستش را دوباره پیدا می‌کند — O(log n)."""
        idx = self._get_index(item)
        if idx == INVALID_HEAP_INDEX:
            return False
        if idx < 0 or idx >= len(self._data):
            raise RuntimeError("شماره خانه هیپ خراب شده است.")

        # اگر مهم‌تر شده بود می‌رود بالا، اگر کم‌اهمیت‌تر شده بود می‌رود پایین!
        new_idx = self._sift_up(idx)
        self._sift_down(new_idx)
        return True

    def clear(self):
        """همه کارها را از هیپ خارج می‌کند و اندیس‌ها را -1 می‌گذارد."""
        for i in range(len(self._data)):
            self._set_index(self._data[i], INVALID_HEAP_INDEX)
        self._data.clear()

    def element_at(self, index):
        """خواندن یک خانه مشخص (برای تست و بررسی سلامت هیپ)."""
        return self._data[index]

    def verify_invariants(self):
        """بررسی می‌کند هم اندیس‌ها درست باشند و هم هیچ فرزندی از پدرش مهم‌تر نباشد."""
        for i in range(len(self._data)):
            item = self._data[i]
            if self._get_index(item) != i:
                return False
            if i > 0:
                p = _parent(i)
                if self._comp(item, self._data[p]):
                    return False
        return True

    def _remove_at(self, idx):
        """حذف عنصر در خانه idx و پر کردن جایش با آخرین عنصر هیپ."""
        removed = self._data[idx]
        self._set_index(removed, INVALID_HEAP_INDEX)

        last_idx = len(self._data) - 1
        if idx == last_idx:
            self._data.pop()
            return removed

        # آخرین عنصر را می‌آوریم جای عنصر حذف‌شده و جایش را تنظیم می‌کنیم.
        replacement = self._data.pop()
        self._data[idx] = replacement
        self._set_index(replacement, idx)

        moved = self._sift_up(idx)
        self._sift_down(moved)
        return removed

    def _swap_at(self, i, j):
        """دو عنصر را جابه‌جا می‌کند و شماره خانه جدید هر دو را هم ثبت می‌کند."""
        a = self._data[i]
        b = self._data[j]
        self._data[i] = b
        self._data[j] = a
        self._set_index(b, i)
        self._set_index(a, j)

    def _sift_up(self, idx):
        """تا وقتی از پدرش مهم‌تر است، با پدرش جابه‌جا می‌شود و بالا می‌رود."""
        while idx > 0:
            p = _parent(idx)
            if not self._comp(self._data[idx], self._data[p]):
                break
            self._swap_at(idx, p)
            idx = p
        return idx

    def _sift_down(self, idx):
        """تا وقتی از یکی از بچه‌هایش کم‌اهمیت‌تر است، با مهم‌ترین بچه جابه‌جا می‌شود."""
        n = len(self._data)
        while True:
            l_idx = _left(idx)
            r_idx = _right(idx)
            best = idx

            if l_idx < n and self._comp(self._data[l_idx], self._data[best]):
                best = l_idx
            if r_idx < n and self._comp(self._data[r_idx], self._data[best]):
                best = r_idx

            if best == idx:
                break

            self._swap_at(idx, best)
            idx = best
        return idx
