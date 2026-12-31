"""موتور اصلی سامانه (`TaskManager`) — ساده، شفاف و آموزشی.

این کلاس مثل یک مدیر دفتر منظم است که ۵ ابزار دست‌ساز دارد:
  1. `_all_tasks`      : لیست دوطرفه اصلی (همه کارها اینجا زندگی می‌کنند)
  2. `_id_index`       : جدول هش (برای پیدا کردن فوری کار با ID در O(1))
  3. `_status_lists`   : ۳ صف جدا (انجام‌نشده، در حال انجام، تکمیل‌شده)
  4. `_priority_lists` : ۵ سطل جدا (اولویت ۱ تا ۵)
  5. `_active_heap`    : هرم بیشینه ایندکس‌دار (فقط کارهای فعال؛ برای انتخاب مهم‌ترین کار در O(1))
"""

from task_manager_dsa.dsa.doubly_linked_list import DoublyLinkedList
from task_manager_dsa.dsa.dynamic_array import DynamicArray
from task_manager_dsa.dsa.hash_table import HashTable
from task_manager_dsa.dsa.indexed_max_heap import INVALID_HEAP_INDEX, IndexedMaxHeap
from task_manager_dsa.dsa.merge_sort import merge_sort
from task_manager_dsa.task.models import (
    Task,
    TaskRecord,
    task_deadline_comes_before,
    task_has_higher_priority,
)
from task_manager_dsa.task.types import (
    MAX_PRIORITY,
    MIN_PRIORITY,
    PRIORITY_LEVELS,
    STATUS_COUNT,
    ErrorCode,
    OperationResult,
    Status,
    SystemStats,
    TaskResult,
    priority_index,
)
from task_manager_dsa.task.validation import (
    current_local_timestamp,
    validate_and_normalize_title,
    validate_priority,
    validate_task_id,
)


def _is_active(status):
    """آیا این کار هنوز تمام نشده است؟ (کارهای تکمیل‌شده داخل هیپ نمی‌مانند)."""
    return status != Status.DONE


def _compare_records_for_heap(rec_a, rec_b):
    """تابع ساده مقایسه دو رکورد برای هیپ."""
    return task_has_higher_priority(rec_a.data, rec_b.data)


def _get_record_heap_index(rec):
    """شماره خانه فعلی رکورد در هیپ را برمی‌گرداند."""
    return rec.heap_index


def _set_record_heap_index(rec, index):
    """شماره خانه جدید رکورد در هیپ را ذخیره می‌کند."""
    rec.heap_index = index


def _compare_records_for_deadline_sort(rec_a, rec_b):
    """تابع ساده مقایسه دو رکورد برای مرتب‌سازی بر اساس مهلت انجام."""
    return task_deadline_comes_before(rec_a.data, rec_b.data)


class TaskManager:
    """مدیریت همه کارها با همگام‌سازی کامل ساختمان داده‌های دست‌ساز."""

    def __init__(self):
        # ۱. لیست اصلی همه کارها
        self._all_tasks = DoublyLinkedList()
        # ۲. جدول هش برای جست‌وجوی فوری با شناسه (ID)
        self._id_index = HashTable()
        # ۳. سه صف وضعیت: [0]=انجام‌نشده، [1]=در حال انجام، [2]=تکمیل‌شده
        self._status_lists = [DoublyLinkedList() for _ in range(STATUS_COUNT)]
        # ۴. پنج سطل اولویت: [0]=اولویت ۱ ... [4]=اولویت ۵
        self._priority_lists = [DoublyLinkedList() for _ in range(PRIORITY_LEVELS)]
        # ۵. هرم بیشینه ایندکس‌دار برای کارهای فعال
        self._active_heap = IndexedMaxHeap(
            has_higher_priority=_compare_records_for_heap,
            get_index=_get_record_heap_index,
            set_index=_set_record_heap_index,
        )
        # شمارنده نوبت ثبت (۱، ۲، ۳، ...) برای شکستن تساوی ثبت‌های هم‌ثانیه
        self._next_seq = 1

    def __len__(self):
        return len(self._all_tasks)

    @property
    def active_size(self):
        """تعداد کارهای فعالی که الان داخل هیپ هستند."""
        return len(self._active_heap)

    @property
    def empty(self):
        return self._all_tasks.empty

    def _insert_validated(self, task):
        """کار بررسی‌شده را هم‌زمان در همه ساختار داده‌ها ثبت می‌کند."""
        if self._id_index.contains(task.id):
            return OperationResult.failure(
                ErrorCode.DUPLICATE_ID,
                "وظیفه‌ای با این شناسه قبلاً ثبت شده است.",
            )

        record = TaskRecord(task)
        record.master_node = self._all_tasks.push_back(record)
        self._id_index.insert(task.id, record)
        record.status_node = self._status_lists[int(task.status)].push_back(record)
        record.priority_node = self._priority_lists[priority_index(task.priority)].push_back(record)

        if _is_active(task.status):
            self._active_heap.push(record)

        if task.created_seq >= self._next_seq:
            self._next_seq = task.created_seq + 1

        return OperationResult.success()

    def add_task(
        self,
        task_id,
        raw_title,
        priority,
        deadline,
        initial_status=Status.TODO,
        created_at_override=-1,
    ):
        """یک کار جدید ثبت می‌کند — زمان میانگین: O(log n)."""
        res = validate_task_id(task_id)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)

        res, title = validate_and_normalize_title(raw_title)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)

        res = validate_priority(priority)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)

        if not isinstance(initial_status, Status):
            return TaskResult.failure(ErrorCode.INVALID_STATUS, "وضعیت نامعتبر است.")

        if self._id_index.contains(task_id):
            return TaskResult.failure(
                ErrorCode.DUPLICATE_ID,
                "شناسه تکراری است؛ وظیفه دیگری با این شناسه وجود دارد.",
            )

        created_time = created_at_override if created_at_override >= 0 else current_local_timestamp()
        task = Task(
            id=task_id,
            title=title,
            priority=priority,
            created_at=created_time,
            created_seq=self._next_seq,
            deadline=deadline,
            status=initial_status,
        )

        ins = self._insert_validated(task)
        if not ins.ok:
            return TaskResult.failure(ins.error, ins.message)
        return TaskResult.success(task, "وظیفه با موفقیت ثبت شد.")

    def import_task_exact(self, task):
        """یک کار را با همان زمان ثبت و شماره نوبت قبلی وارد می‌کند (موقع خواندن از فایل)."""
        res = validate_task_id(task.id)
        if not res.ok:
            return res

        res, title = validate_and_normalize_title(task.title)
        if not res.ok:
            return res

        res = validate_priority(task.priority)
        if not res.ok:
            return res

        if not isinstance(task.status, Status):
            return OperationResult.failure(ErrorCode.INVALID_STATUS, "وضعیت نامعتبر در داده ورودی.")

        if self._id_index.contains(task.id):
            return OperationResult.failure(ErrorCode.DUPLICATE_ID, "شناسه تکراری در داده ورودی.")

        clean_seq = task.created_seq if task.created_seq > 0 else self._next_seq
        clean_task = Task(
            id=task.id,
            title=title,
            priority=task.priority,
            created_at=task.created_at,
            created_seq=clean_seq,
            deadline=task.deadline,
            status=task.status,
        )
        return self._insert_validated(clean_task)

    def delete_task(self, task_id):
        """یک کار را از همه ۵ ساختار داده پاک می‌کند — زمان میانگین: O(log n)."""
        res = validate_task_id(task_id)
        if not res.ok:
            return res

        record = self._id_index.find(task_id)
        if record is None:
            return OperationResult.failure(ErrorCode.NOT_FOUND, "وظیفه‌ای با این شناسه یافت نشد.")

        # اگر کار داخل هیپ بود، اول از هیپ برش دار.
        if record.heap_index != INVALID_HEAP_INDEX:
            self._active_heap.remove(record)

        # حالا از صف وضعیت، سطل اولویت، جدول هش و لیست اصلی حذفش کن.
        self._status_lists[int(record.data.status)].erase(record.status_node)
        self._priority_lists[priority_index(record.data.priority)].erase(record.priority_node)
        self._id_index.erase(task_id)
        self._all_tasks.erase(record.master_node)

        return OperationResult.success("وظیفه با موفقیت حذف شد.")

    def edit_task(self, task_id, fields):
        """عنوان، اولویت و/یا مهلت کار را به‌صورت امن ویرایش می‌کند — زمان میانگین: O(log n)."""
        res = validate_task_id(task_id)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)

        if not (fields.update_title or fields.update_priority or fields.update_deadline):
            return TaskResult.failure(
                ErrorCode.NO_FIELDS_TO_EDIT,
                "هیچ فیلدی برای ویرایش مشخص نشده است.",
            )

        record = self._id_index.find(task_id)
        if record is None:
            return TaskResult.failure(ErrorCode.NOT_FOUND, "وظیفه‌ای با این شناسه یافت نشد.")

        # اول همه چیز را بررسی می‌کنیم تا اگر خطایی بود، هیچ چیزی خراب نشود.
        new_title = record.data.title
        if fields.update_title:
            res, new_title = validate_and_normalize_title(fields.title)
            if not res.ok:
                return TaskResult.failure(res.error, res.message)

        new_priority = record.data.priority
        if fields.update_priority:
            res = validate_priority(fields.priority)
            if not res.ok:
                return TaskResult.failure(res.error, res.message)
            new_priority = fields.priority

        new_deadline = fields.deadline if fields.update_deadline else record.data.deadline

        old_priority = record.data.priority
        old_deadline = record.data.deadline

        record.data = Task(
            id=record.data.id,
            title=new_title,
            priority=new_priority,
            created_at=record.data.created_at,
            created_seq=record.data.created_seq,
            deadline=new_deadline,
            status=record.data.status,
        )

        # اگر اولویت عوض شد، گره را در O(1) از سطل قبلی به سطل جدید ببر.
        if new_priority != old_priority:
            DoublyLinkedList.transfer_node(
                self._priority_lists[priority_index(old_priority)],
                self._priority_lists[priority_index(new_priority)],
                record.priority_node,
            )

        # اگر اولویت یا مهلت عوض شده و کار داخل هیپ است، جایش در هیپ را آپدیت کن.
        heap_key_changed = (new_priority != old_priority) or (new_deadline != old_deadline)
        if heap_key_changed and record.heap_index != INVALID_HEAP_INDEX:
            self._active_heap.update(record)

        return TaskResult.success(record.data, "اطلاعات وظیفه با موفقیت ویرایش شد.")

    def change_status(self, task_id, new_status):
        """وضعیت کار را عوض می‌کند و اگر لازم بود وارد یا خارج هیپ می‌کند — O(log n)."""
        res = validate_task_id(task_id)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)

        if not isinstance(new_status, Status):
            return TaskResult.failure(ErrorCode.INVALID_STATUS, "وضعیت نامعتبر است.")

        record = self._id_index.find(task_id)
        if record is None:
            return TaskResult.failure(ErrorCode.NOT_FOUND, "وظیفه‌ای با این شناسه یافت نشد.")

        old_status = record.data.status
        if old_status == new_status:
            return TaskResult.success(record.data, "وضعیت وظیفه بدون تغییر باقی ماند.")

        was_active = _is_active(old_status)
        now_active = _is_active(new_status)

        # اگر کار تمام شده بود و دوباره فعال شد، برش گردان داخل هیپ.
        if not was_active and now_active:
            self._active_heap.push(record)
        # اگر فعال بود و الان تمام شد، از هیپ بیرونش بیاور.
        elif was_active and not now_active:
            self._active_heap.remove(record)

        record.data = Task(
            id=record.data.id,
            title=record.data.title,
            priority=record.data.priority,
            created_at=record.data.created_at,
            created_seq=record.data.created_seq,
            deadline=record.data.deadline,
            status=new_status,
        )

        # گره را در O(1) از صف وضعیت قبلی به صف وضعیت جدید منتقل کن.
        DoublyLinkedList.transfer_node(
            self._status_lists[int(old_status)],
            self._status_lists[int(new_status)],
            record.status_node,
        )
        return TaskResult.success(record.data, "وضعیت وظیفه با موفقیت تغییر یافت.")

    def find_by_id(self, task_id):
        """جست‌وجوی فوری کار با شناسه در جدول هش — میانگین O(1)."""
        res = validate_task_id(task_id)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)

        record = self._id_index.find(task_id)
        if record is None:
            return TaskResult.failure(ErrorCode.NOT_FOUND, "وظیفه‌ای با این شناسه یافت نشد.")
        return TaskResult.success(record.data)

    def list_all(self):
        """همه کارها را به ترتیب زمان ثبت برمی‌گرداند — O(n)."""
        out = DynamicArray()
        out.reserve(len(self._all_tasks))
        for rec in self._all_tasks:
            out.append(rec.data)
        return out

    def find_by_status(self, status):
        """فقط کارهای یک وضعیت مشخص را برمی‌گرداند — O(k)."""
        out = DynamicArray()
        if not isinstance(status, Status):
            return out

        lst = self._status_lists[int(status)]
        out.reserve(len(lst))
        for rec in lst:
            out.append(rec.data)
        return out

    def find_by_priority(self, priority):
        """فقط کارهای یک سطح اولویت (۱ تا ۵) را برمی‌گرداند — O(k)."""
        res = validate_priority(priority)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)

        lst = self._priority_lists[priority_index(priority)]
        out = DynamicArray()
        out.reserve(len(lst))
        for rec in lst:
            out.append(rec.data)
        return TaskResult.success(out)

    def list_grouped_by_priority(self):
        """همه کارها را از اولویت ۵ پایین تا اولویت ۱ دسته‌بندی می‌کند — O(n)."""
        out = DynamicArray()
        out.reserve(len(self._all_tasks))
        for p in range(MAX_PRIORITY, MIN_PRIORITY - 1, -1):
            for rec in self._priority_lists[priority_index(p)]:
                out.append(rec.data)
        return out

    def sort_by_deadline(self, include_done=True):
        """کارها را با الگوریتم Merge Sort دست‌ساز بر اساس مهلت مرتب می‌کند — O(n log n)."""
        records = DynamicArray()
        for rec in self._all_tasks:
            if include_done or _is_active(rec.data.status):
                records.append(rec)

        merge_sort(records, _compare_records_for_deadline_sort)

        out = DynamicArray()
        out.reserve(len(records))
        for rec in records:
            out.append(rec.data)
        return out

    def peek_next_task(self):
        """مهم‌ترین کار فعال را بدون حذف نشان می‌دهد — زمان O(1)!"""
        if self._active_heap.empty:
            return TaskResult.failure(
                ErrorCode.EMPTY_HEAP,
                "هیچ وظیفه فعالی (انجام‌نشده یا در حال انجام) برای اجرا وجود ندارد.",
            )
        return TaskResult.success(self._active_heap.peek().data)

    def complete_next_task(self):
        """مهم‌ترین کار فعال را از هیپ برمی‌دارد و وضعیتش را تکمیل‌شده می‌گذارد — O(log n)."""
        if self._active_heap.empty:
            return TaskResult.failure(
                ErrorCode.EMPTY_HEAP,
                "هیچ وظیفه فعالی برای برداشتن و تکمیل وجود ندارد.",
            )

        top = self._active_heap.extract_max()
        old_status = top.data.status
        top.data = Task(
            id=top.data.id,
            title=top.data.title,
            priority=top.data.priority,
            created_at=top.data.created_at,
            created_seq=top.data.created_seq,
            deadline=top.data.deadline,
            status=Status.DONE,
        )
        DoublyLinkedList.transfer_node(
            self._status_lists[int(old_status)],
            self._status_lists[int(Status.DONE)],
            top.status_node,
        )
        return TaskResult.success(
            top.data,
            "بالاترین اولویت از صف برداشته شد و به‌عنوان تکمیل‌شده علامت‌گذاری گردید.",
        )

    def clear(self):
        """همه کارها را پاک می‌کند و سامانه را صفر می‌کند."""
        self._active_heap.clear()
        for lst in self._status_lists:
            lst.clear()
        for lst in self._priority_lists:
            lst.clear()
        self._id_index.clear()
        self._all_tasks.clear()
        self._next_seq = 1

    def stats(self):
        """آمار فعلی سامانه و جدول هش را برمی‌گرداند."""
        return SystemStats(
            total_tasks=len(self._all_tasks),
            active_heap_size=len(self._active_heap),
            todo_count=len(self._status_lists[int(Status.TODO)]),
            in_progress_count=len(self._status_lists[int(Status.IN_PROGRESS)]),
            done_count=len(self._status_lists[int(Status.DONE)]),
            priority_counts=[len(lst) for lst in self._priority_lists],
            hash_bucket_count=self._id_index.bucket_count,
            hash_load_factor=self._id_index.load_factor,
            hash_max_chain=self._id_index.max_chain_length,
        )

    def swap_state(self, other):
        """همه اطلاعات داخلی را با یک TaskManager دیگر جابه‌جا می‌کند (برای بارگذاری امن فایل)."""
        self._all_tasks = other._all_tasks
        self._id_index = other._id_index
        self._status_lists = other._status_lists
        self._priority_lists = other._priority_lists
        self._active_heap = other._active_heap
        self._next_seq = other._next_seq

    def verify_invariants(self):
        """بررسی کامل سلامت همه ۵ ساختار داده و هماهنگی بین آن‌ها."""
        if not self._all_tasks.verify_links():
            return False
        if not self._active_heap.verify_invariants():
            return False
        if len(self._id_index) != len(self._all_tasks):
            return False

        total_status = 0
        for lst in self._status_lists:
            if not lst.verify_links():
                return False
            total_status = total_status + len(lst)
        if total_status != len(self._all_tasks):
            return False

        total_priority = 0
        for lst in self._priority_lists:
            if not lst.verify_links():
                return False
            total_priority = total_priority + len(lst)
        if total_priority != len(self._all_tasks):
            return False

        expected_active = 0
        cur = self._all_tasks.head
        while cur is not None:
            rec = cur.value
            if rec.master_node is not cur:
                return False
            if self._id_index.find(rec.data.id) is not rec:
                return False
            if rec.status_node is None or rec.status_node.value is not rec:
                return False
            if rec.priority_node is None or rec.priority_node.value is not rec:
                return False

            if _is_active(rec.data.status):
                expected_active = expected_active + 1
                if rec.heap_index < 0 or rec.heap_index >= len(self._active_heap):
                    return False
                if self._active_heap.element_at(rec.heap_index) is not rec:
                    return False
            else:
                if rec.heap_index != INVALID_HEAP_INDEX:
                    return False
            cur = cur.next

        if expected_active != len(self._active_heap):
            return False
        return True
