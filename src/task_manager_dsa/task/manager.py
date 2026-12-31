"""Core TaskManager engine synchronizing all custom data structures.

Data-structure architecture (exact parity with the C++20 implementation):
    1. ``_all_tasks``       (DoublyLinkedList[TaskRecord])   -> Master store
    2. ``_id_index``        (HashTable[int, TaskRecord])     -> O(1) avg ID lookup
    3. ``_status_lists``    (3 DoublyLinkedLists)            -> O(k) filter / O(1) transfer
    4. ``_priority_lists``  (5 DoublyLinkedLists)            -> O(k) priority buckets / O(1) transfer
    5. ``_active_heap``     (IndexedMaxHeap[TaskRecord])     -> O(1) peek / O(log n) pop/remove/update
    6. ``merge_sort``                                        -> O(n log n) stable sort by deadline
"""

from __future__ import annotations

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
    EditFields,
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


def _is_active(status: Status) -> bool:
    return status != Status.DONE


class TaskManager:
    """Task management and prioritization engine backed strictly by custom DS."""

    def __init__(self) -> None:
        self._all_tasks: DoublyLinkedList[TaskRecord] = DoublyLinkedList()
        self._id_index: HashTable[int, TaskRecord] = HashTable()
        self._status_lists: tuple[DoublyLinkedList[TaskRecord], ...] = tuple(
            DoublyLinkedList() for _ in range(STATUS_COUNT)
        )
        self._priority_lists: tuple[DoublyLinkedList[TaskRecord], ...] = tuple(
            DoublyLinkedList() for _ in range(PRIORITY_LEVELS)
        )
        self._active_heap: IndexedMaxHeap[TaskRecord] = IndexedMaxHeap(
            has_higher_priority=lambda a, b: task_has_higher_priority(a.data, b.data),
            get_index=lambda rec: rec.heap_index,
            set_index=lambda rec, idx: setattr(rec, "heap_index", idx),
        )
        self._next_seq: int = 1

    def __len__(self) -> int:
        return len(self._all_tasks)

    @property
    def active_size(self) -> int:
        return len(self._active_heap)

    @property
    def empty(self) -> bool:
        return self._all_tasks.empty

    def _insert_validated(self, task: Task) -> OperationResult:
        record = TaskRecord(data=task)
        if self._id_index.contains(task.id):
            return OperationResult.failure(
                ErrorCode.DUPLICATE_ID,
                "وظیفه‌ای با این شناسه قبلاً ثبت شده است.",
            )
        record.master_node = self._all_tasks.push_back(record)
        assert self._id_index.insert(task.id, record)
        record.status_node = self._status_lists[int(task.status)].push_back(record)
        record.priority_node = self._priority_lists[priority_index(task.priority)].push_back(record)
        if _is_active(task.status):
            self._active_heap.push(record)
        if task.created_seq >= self._next_seq:
            self._next_seq = task.created_seq + 1
        return OperationResult.success()

    def add_task(
        self,
        task_id: int,
        raw_title: str,
        priority: int,
        deadline: int,
        initial_status: Status = Status.TODO,
        created_at_override: int = -1,
    ) -> TaskResult[Task]:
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

        task = Task(
            id=task_id,
            title=title,
            priority=priority,
            created_at=created_at_override if created_at_override >= 0 else current_local_timestamp(),
            created_seq=self._next_seq,
            deadline=deadline,
            status=initial_status,
        )
        ins = self._insert_validated(task)
        if not ins.ok:
            return TaskResult.failure(ins.error, ins.message)
        return TaskResult.success(task, "وظیفه با موفقیت ثبت شد.")

    def import_task_exact(self, task: Task) -> OperationResult:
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

        clean = Task(
            id=task.id,
            title=title,
            priority=task.priority,
            created_at=task.created_at,
            created_seq=task.created_seq if task.created_seq > 0 else self._next_seq,
            deadline=task.deadline,
            status=task.status,
        )
        return self._insert_validated(clean)

    def delete_task(self, task_id: int) -> OperationResult:
        res = validate_task_id(task_id)
        if not res.ok:
            return res
        record = self._id_index.find(task_id)
        if record is None:
            return OperationResult.failure(ErrorCode.NOT_FOUND, "وظیفه‌ای با این شناسه یافت نشد.")

        if record.heap_index != INVALID_HEAP_INDEX:
            self._active_heap.remove(record)
        assert record.status_node is not None and record.priority_node is not None and record.master_node is not None
        self._status_lists[int(record.data.status)].erase(record.status_node)
        self._priority_lists[priority_index(record.data.priority)].erase(record.priority_node)
        self._id_index.erase(task_id)
        self._all_tasks.erase(record.master_node)
        return OperationResult.success("وظیفه با موفقیت حذف شد.")

    def edit_task(self, task_id: int, fields: EditFields) -> TaskResult[Task]:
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

        # Validate every requested field BEFORE mutating any data structure.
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
        heap_key_changed = (new_priority != old_priority) or (new_deadline != record.data.deadline)

        record.data = Task(
            id=record.data.id,
            title=new_title,
            priority=new_priority,
            created_at=record.data.created_at,
            created_seq=record.data.created_seq,
            deadline=new_deadline,
            status=record.data.status,
        )

        if new_priority != old_priority:
            assert record.priority_node is not None
            DoublyLinkedList.transfer_node(
                self._priority_lists[priority_index(old_priority)],
                self._priority_lists[priority_index(new_priority)],
                record.priority_node,
            )

        if heap_key_changed and record.heap_index != INVALID_HEAP_INDEX:
            self._active_heap.update(record)

        return TaskResult.success(record.data, "اطلاعات وظیفه با موفقیت ویرایش شد.")

    def change_status(self, task_id: int, new_status: Status) -> TaskResult[Task]:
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
        if not was_active and now_active:
            self._active_heap.push(record)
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
        assert record.status_node is not None
        DoublyLinkedList.transfer_node(
            self._status_lists[int(old_status)],
            self._status_lists[int(new_status)],
            record.status_node,
        )
        return TaskResult.success(record.data, "وضعیت وظیفه با موفقیت تغییر یافت.")

    def find_by_id(self, task_id: int) -> TaskResult[Task]:
        res = validate_task_id(task_id)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)
        record = self._id_index.find(task_id)
        if record is None:
            return TaskResult.failure(ErrorCode.NOT_FOUND, "وظیفه‌ای با این شناسه یافت نشد.")
        return TaskResult.success(record.data)

    def list_all(self) -> DynamicArray[Task]:
        out: DynamicArray[Task] = DynamicArray()
        out.reserve(len(self._all_tasks))
        for rec in self._all_tasks:
            out.append(rec.data)
        return out

    def find_by_status(self, status: Status) -> DynamicArray[Task]:
        out: DynamicArray[Task] = DynamicArray()
        if not isinstance(status, Status):
            return out
        lst = self._status_lists[int(status)]
        out.reserve(len(lst))
        for rec in lst:
            out.append(rec.data)
        return out

    def find_by_priority(self, priority: int) -> TaskResult[DynamicArray[Task]]:
        res = validate_priority(priority)
        if not res.ok:
            return TaskResult.failure(res.error, res.message)
        lst = self._priority_lists[priority_index(priority)]
        out: DynamicArray[Task] = DynamicArray()
        out.reserve(len(lst))
        for rec in lst:
            out.append(rec.data)
        return TaskResult.success(out)

    def list_grouped_by_priority(self) -> DynamicArray[Task]:
        out: DynamicArray[Task] = DynamicArray()
        out.reserve(len(self._all_tasks))
        for p in range(MAX_PRIORITY, MIN_PRIORITY - 1, -1):
            for rec in self._priority_lists[priority_index(p)]:
                out.append(rec.data)
        return out

    def sort_by_deadline(self, include_done: bool = True) -> DynamicArray[Task]:
        records: DynamicArray[TaskRecord] = DynamicArray()
        records.reserve(len(self._all_tasks) if include_done else len(self._active_heap))
        for rec in self._all_tasks:
            if include_done or _is_active(rec.data.status):
                records.append(rec)

        merge_sort(records, lambda a, b: task_deadline_comes_before(a.data, b.data))

        out: DynamicArray[Task] = DynamicArray()
        out.reserve(len(records))
        for rec in records:
            out.append(rec.data)
        return out

    def peek_next_task(self) -> TaskResult[Task]:
        if self._active_heap.empty:
            return TaskResult.failure(
                ErrorCode.EMPTY_HEAP,
                "هیچ وظیفه فعالی (انجام‌نشده یا در حال انجام) برای اجرا وجود ندارد.",
            )
        return TaskResult.success(self._active_heap.peek().data)

    def complete_next_task(self) -> TaskResult[Task]:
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
        assert top.status_node is not None
        DoublyLinkedList.transfer_node(
            self._status_lists[int(old_status)],
            self._status_lists[int(Status.DONE)],
            top.status_node,
        )
        return TaskResult.success(
            top.data,
            "بالاترین اولویت از صف برداشته شد و به‌عنوان تکمیل‌شده علامت‌گذاری گردید.",
        )

    def clear(self) -> None:
        self._active_heap.clear()
        for lst in self._status_lists:
            lst.clear()
        for lst in self._priority_lists:
            lst.clear()
        self._id_index.clear()
        self._all_tasks.clear()
        self._next_seq = 1

    def stats(self) -> SystemStats:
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

    def swap_state(self, other: TaskManager) -> None:
        """Atomically replaces this manager's internal state with ``other``."""
        self._all_tasks = other._all_tasks
        self._id_index = other._id_index
        self._status_lists = other._status_lists
        self._priority_lists = other._priority_lists
        self._active_heap = other._active_heap
        self._next_seq = other._next_seq

    def verify_invariants(self) -> bool:
        """Exhaustively validates structural and cross-index invariants."""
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
            total_status += len(lst)
        if total_status != len(self._all_tasks):
            return False

        total_priority = 0
        for lst in self._priority_lists:
            if not lst.verify_links():
                return False
            total_priority += len(lst)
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
                expected_active += 1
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
        if expected_active != (
            len(self._status_lists[int(Status.TODO)])
            + len(self._status_lists[int(Status.IN_PROGRESS)])
        ):
            return False

        for s_idx, lst in enumerate(self._status_lists):
            for rec in lst:
                if int(rec.data.status) != s_idx:
                    return False
        for p_idx, lst in enumerate(self._priority_lists):
            for rec in lst:
                if priority_index(rec.data.priority) != p_idx:
                    return False
        return True
