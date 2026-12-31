"""جدول هش (HashTable) — پیاده‌سازی ساده و آموزشی (بدون استفاده از dict پایتون).

تصور کن یک کتابخانه با ۱۷ تا قفسه (bucket) داری.
به‌جای اینکه برای پیدا کردن کتاب شماره ۱۰۳ کل کتابخانه را بگردی،
یک ماشین حساب (تابع هش) شماره ۱۰۳ را می‌گیرد و سریع می‌گوید:
«برو مستقیم قفسه شماره ۵!»

اگر دو کتاب به یک قفسه بیفتند (برخورد / Collision)،
آن‌ها را مثل یک زنجیره کوچک پشت سر هم داخل همان قفسه می‌گذاریم (Separate Chaining).

اگر کتابخانه شلوغ شد (بیشتر از ۷۵٪ قفسه‌ها پر شد)،
قفسه‌های بزرگ‌تر می‌سازیم (مثلاً ۱۷ ← ۳۷ ← ۷۹) و کتاب‌ها را دوباره پخش می‌کنیم (rehash).
"""

_MASK_64 = (1 << 64) - 1

# لیست ظرفیت‌های «عدد اول» — اعداد اول کمک می‌کنند کتاب‌ها پخش‌تر بچینند.
_PRIME_CAPACITIES = (
    17, 37, 79, 163, 331, 673, 1361, 2729, 5471, 10949,
    21911, 43853, 87719, 175447, 350899, 701819, 1403641,
)


def splitmix64(x):
    """عدد ورودی را مثل بُر زدن ورق کاملاً پخش می‌کند تا همه در یک قفسه نریزند."""
    z = (x + 0x9E3779B97F4A7C15) & _MASK_64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK_64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK_64
    return (z ^ (z >> 31)) & _MASK_64


def _is_prime(n):
    """بررسی ساده اینکه عدد n اول هست یا نه."""
    if n < 2:
        return False
    if n == 2 or n == 3:
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i = i + 6
    return True


def _next_prime(min_n):
    """کوچک‌ترین عدد اول بزرگ‌تر یا مساوی min_n را برمی‌گرداند."""
    for p in _PRIME_CAPACITIES:
        if p >= min_n:
            return p
    candidate = min_n + 1 if min_n % 2 == 0 else min_n
    while not _is_prime(candidate):
        candidate = candidate + 2
    return candidate


class _HashEntry:
    """یک جفت (کلید، مقدار) داخل زنجیره‌ی یکی از قفسه‌ها."""

    def __init__(self, key, value, next_entry=None):
        self.key = key
        self.value = value
        self.next = next_entry


class HashTable:
    """جدول هش دست‌ساز با روش Separate Chaining و رد کردن کلید تکراری."""

    MAX_LOAD_FACTOR = 0.75  # اگر بیشتر از ۷۵٪ شلوغ شد، جدول را بزرگ‌تر کن.

    def __init__(self, min_buckets=17, hash_fn=splitmix64):
        self._bucket_count = _next_prime(min_buckets)
        self._buckets = [None] * self._bucket_count
        self._size = 0
        self._hash_fn = hash_fn

    def __len__(self):
        return self._size

    @property
    def empty(self):
        return self._size == 0

    @property
    def bucket_count(self):
        return self._bucket_count

    @property
    def load_factor(self):
        """ضریب پر بودن جدول = تعداد کل آیتم‌ها تقسیم بر تعداد قفسه‌ها."""
        if self._bucket_count == 0:
            return 0.0
        return self._size / self._bucket_count

    @property
    def max_chain_length(self):
        """طولانی‌ترین زنجیره داخل قفسه‌ها (هرچه کوچک‌تر باشد، جدول سریع‌تر است!)."""
        best = 0
        for head in self._buckets:
            length = 0
            cur = head
            while cur is not None:
                length = length + 1
                cur = cur.next
            if length > best:
                best = length
        return best

    def _bucket_index(self, key):
        """شماره قفسه‌ای که این کلید باید در آن قرار بگیرد."""
        return self._hash_fn(int(key)) % self._bucket_count

    def insert(self, key, value):
        """یک کلید و مقدار جدید اضافه می‌کند. اگر کلید تکراری بود False برمی‌گرداند."""
        if self.contains(key):
            return False

        # اگر با اضافه کردن این آیتم جدول خیلی شلوغ می‌شود، بزرگ‌ترش کن.
        if (self._size + 1) > self._bucket_count * self.MAX_LOAD_FACTOR:
            self.rehash(_next_prime(self._bucket_count * 2))

        idx = self._bucket_index(key)
        # آیتم جدید را اول زنجیره این قفسه می‌گذاریم (O(1)).
        self._buckets[idx] = _HashEntry(key, value, self._buckets[idx])
        self._size = self._size + 1
        return True

    def find(self, key):
        """مقدار مربوط به key را برمی‌گرداند؛ اگر پیدا نشد None."""
        idx = self._bucket_index(key)
        cur = self._buckets[idx]
        while cur is not None:
            if cur.key == key:
                return cur.value
            cur = cur.next
        return None

    def contains(self, key):
        """آیا این کلید در جدول وجود دارد؟"""
        return self.find(key) is not None

    def erase(self, key):
        """کلید را از جدول حذف می‌کند. اگر پیدا و حذف شد True برمی‌گرداند."""
        idx = self._bucket_index(key)
        prev = None
        cur = self._buckets[idx]
        while cur is not None:
            if cur.key == key:
                if prev is not None:
                    prev.next = cur.next
                else:
                    self._buckets[idx] = cur.next
                self._size = self._size - 1
                return True
            prev = cur
            cur = cur.next
        return False

    def clear(self):
        """همه آیتم‌ها را پاک می‌کند."""
        for i in range(self._bucket_count):
            self._buckets[i] = None
        self._size = 0

    def rehash(self, min_buckets):
        """جدول را بزرگ‌تر می‌کند و همه آیتم‌ها را دوباره در قفسه‌های جدید می‌چیند."""
        new_count = _next_prime(min_buckets)
        new_buckets = [None] * new_count

        for head in self._buckets:
            cur = head
            while cur is not None:
                nxt = cur.next
                new_idx = self._hash_fn(int(cur.key)) % new_count
                cur.next = new_buckets[new_idx]
                new_buckets[new_idx] = cur
                cur = nxt

        self._buckets = new_buckets
        self._bucket_count = new_count
