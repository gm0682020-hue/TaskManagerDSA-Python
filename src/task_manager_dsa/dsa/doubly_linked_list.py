"""لیست پیوندی دوطرفه (DoublyLinkedList) — پیاده‌سازی ساده و آموزشی.

تصور کن آدم‌ها در یک صف ایستاده‌اند و هر نفر دست نفر قبلی و بعدی‌اش را گرفته:

    None <- [A] <-> [B] <-> [C] -> None
             ^               ^
            head            tail

مهم‌ترین مزیت این ساختار داده چیه؟
1. اگر کارت/گره [B] را داشته باشی، می‌تونی در زمان O(1) (فقط با عوض کردن ۲ تا دست!)
   او را از صف بیرون بیاوری — لازم نیست کل صف را بگردی!
2. با متد `transfer_node` می‌تونی یک کار را بدون ساختن گره جدید و در O(1) از یک صف
   (مثلاً «انجام‌نشده») به صف دیگری (مثلاً «تکمیل‌شده») منتقل کنی.
"""


class ListNode:
    """یک گره (نفر) در صف دوطرفه."""

    def __init__(self, value):
        self.value = value  # داده‌ای که داخل این گره نگهداری می‌شود
        self.prev = None    # اشاره به گره قبلی (دست چپ)
        self.next = None    # اشاره به گره بعدی (دست راست)


class DoublyLinkedList:
    """صف دوطرفه با قابلیت حذف و انتقال بسیار سریع در O(1)."""

    def __init__(self):
        self._head = None  # نفر اول صف
        self._tail = None  # نفر آخر صف
        self._size = 0     # تعداد کل نفرهای صف

    def __len__(self):
        """تعداد گره‌های داخل لیست."""
        return self._size

    @property
    def empty(self):
        """آیا لیست خالی است؟"""
        return self._size == 0

    @property
    def head(self):
        """اولین گره لیست (یا None اگر خالی باشد)."""
        return self._head

    @property
    def tail(self):
        """آخرین گره لیست (یا None اگر خالی باشد)."""
        return self._tail

    def push_back(self, value):
        """یک مقدار جدید به آخر صف اضافه می‌کند و گره آن را برمی‌گرداند (O(1))."""
        node = ListNode(value)
        self._append_node(node)
        return node

    def erase(self, node):
        """یک گره مشخص را بدون گشتن کل لیست در O(1) حذف می‌کند."""
        self._unlink_node(node)

    @staticmethod
    def transfer_node(source, target, node):
        """یک گره را در O(1) از لیست source جدا کرده و به آخر لیست target می‌چسباند."""
        source._unlink_node(node)
        target._append_node(node)

    def clear(self):
        """همه گره‌ها را از هم جدا می‌کند و لیست را خالی می‌کند."""
        cur = self._head
        while cur is not None:
            nxt = cur.next
            cur.prev = None
            cur.next = None
            cur = nxt
        self._head = None
        self._tail = None
        self._size = 0

    def __iter__(self):
        """اجازه می‌دهد با حلقه‌ی for از اول تا آخر لیست حرکت کنیم."""
        cur = self._head
        while cur is not None:
            yield cur.value
            cur = cur.next

    def verify_links(self):
        """بررسی می‌کند همه دست‌ها (prev و next) و تعداد کل گره‌ها سالم باشند."""
        if self._size == 0:
            return self._head is None and self._tail is None

        if self._head is None or self._tail is None:
            return False
        if self._head.prev is not None or self._tail.next is not None:
            return False

        count = 0
        prev = None
        cur = self._head
        while cur is not None:
            if cur.prev is not prev:
                return False
            count = count + 1
            if count > self._size:
                return False
            prev = cur
            cur = cur.next

        return count == self._size and prev is self._tail

    def _unlink_node(self, node):
        """وصل کردن گره قبلی و بعدی مستقیم به هم، تا `node` از وسط صف بیرون بیاید."""
        if node.prev is not None:
            node.prev.next = node.next
        else:
            # اگر نفر اول بود، نفر دوم می‌شود اول!
            self._head = node.next

        if node.next is not None:
            node.next.prev = node.prev
        else:
            # اگر نفر آخر بود، نفر قبلی می‌شود آخر!
            self._tail = node.prev

        node.prev = None
        node.next = None
        self._size = self._size - 1

    def _append_node(self, node):
        """چسباندن یک گره به انتهای صف."""
        node.prev = self._tail
        node.next = None

        if self._tail is not None:
            self._tail.next = node
        else:
            # اگر صف خالی بود، همین گره هم اول است هم آخر!
            self._head = node

        self._tail = node
        self._size = self._size + 1
