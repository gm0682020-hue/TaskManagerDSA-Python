"""آرایه پویا (DynamicArray) — پیاده‌سازی ساده و آموزشی.

تصور کن یک دفتر یادداشت داری که اول ۸ تا صفحه دارد.
هر وقت صفحه‌های دفتر پر شد، یک دفتر جدید می‌خری که **۲ برابر** بزرگ‌تر است
(۸ ← ۱۶ ← ۳۲ ← ۶۴ ...) و یادداشت‌ها را کپی می‌کنی داخلش.

چرا ۲ برابر می‌کنیم و یکی‌یکی اضافه نمی‌کنیم؟
چون اگر یکی‌یکی اضافه کنیم، برای ۱۰۰۰ تا کار باید ۱۰۰۰ بار کپی کنیم (خیلی کند!).
ولی وقتی ۲ برابر می‌کنیم، خیلی کم کپی می‌کنیم و سرعت میانگین عالی می‌ماند: O(1).
"""


class DynamicArray:
    """یک لیست دست‌ساز که خودش در صورت پر شدن، ۲ برابر بزرگ‌تر می‌شود."""

    def __init__(self, initial_count=0, fill_value=None):
        # اگر تعداد اولیه منفی بود، خطا می‌دهیم.
        if initial_count < 0:
            raise ValueError("تعداد اولیه نباید منفی باشد.")

        # _size = الان چند تا چیز واقعی داخل آرایه داریم.
        self._size = initial_count
        # _capacity = کل جاهایی که رزرو کرده‌ایم (خالی + پر).
        self._capacity = initial_count
        # _data = آرایه واقعی با اندازه ثابت.
        if initial_count > 0:
            self._data = [fill_value] * initial_count
        else:
            self._data = []

    def __len__(self):
        """تعداد آیتم‌های واقعی داخل آرایه را برمی‌گرداند."""
        return self._size

    @property
    def capacity(self):
        """کل ظرفیت رزروشده فعلی (پر + خالی)."""
        return self._capacity

    @property
    def empty(self):
        """آیا آرایه خالی است؟ (True یا False)"""
        return self._size == 0

    def reserve(self, new_capacity):
        """اگر جا کم بود، یک آرایه بزرگ‌تر می‌سازد و آیتم‌های قبلی را منتقل می‌کند."""
        if new_capacity <= self._capacity:
            return

        new_buffer = [None] * new_capacity
        for i in range(self._size):
            new_buffer[i] = self._data[i]

        self._data = new_buffer
        self._capacity = new_capacity

    def append(self, value):
        """یک آیتم جدید به آخر آرایه اضافه می‌کند (میانگین O(1))."""
        # اگر دفتر پر شده بود، ظرفیت را ۲ برابر کن (اولین بار ۸ تا جا می‌سازیم).
        if self._size == self._capacity:
            if self._capacity == 0:
                next_cap = 8
            else:
                next_cap = self._capacity * 2
            self.reserve(next_cap)

        self._data[self._size] = value
        self._size = self._size + 1

    def pop(self):
        """آخرین آیتم آرایه را برمی‌دارد و حذف می‌کند (O(1))."""
        if self._size == 0:
            raise IndexError("آرایه خالی است؛ چیزی برای حذف نیست.")

        self._size = self._size - 1
        value = self._data[self._size]
        # خانه آزادشده را خالی می‌کنیم تا حافظه اضافه اشغال نشود.
        self._data[self._size] = None
        return value

    def clear(self):
        """همه آیتم‌ها را پاک می‌کند ولی ظرفیت را نگه می‌دارد."""
        for i in range(self._size):
            self._data[i] = None
        self._size = 0

    def __getitem__(self, index):
        """خواندن آیتم با شماره خانه (O(1))."""
        if index < 0 or index >= self._size:
            raise IndexError(f"شماره خانه نامعتبر است: {index}")
        return self._data[index]

    def __setitem__(self, index, value):
        """نوشتن مقدار جدید در یک خانه مشخص (O(1))."""
        if index < 0 or index >= self._size:
            raise IndexError(f"شماره خانه نامعتبر است: {index}")
        self._data[index] = value

    def __iter__(self):
        """اجازه می‌دهد با حلقه‌ی for روی آرایه بچرخیم."""
        for i in range(self._size):
            yield self._data[i]

    def copy(self):
        """یک کپی مستقل از آرایه می‌سازد."""
        new_arr = DynamicArray()
        new_arr.reserve(self._size)
        for i in range(self._size):
            new_arr.append(self._data[i])
        return new_arr

    def to_list(self):
        """خروجی را به‌صورت لیست معمولی پایتون برمی‌گرداند (برای نمایش راحت)."""
        result = []
        for i in range(self._size):
            result.append(self._data[i])
        return result
