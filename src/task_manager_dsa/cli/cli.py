"""Interactive Persian CLI and deterministic batch/script runner."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Optional, TextIO

from task_manager_dsa.dsa.dynamic_array import DynamicArray
from task_manager_dsa.task.manager import TaskManager
from task_manager_dsa.task.models import Task
from task_manager_dsa.task.storage import load_from_file, save_to_file
from task_manager_dsa.task.types import EditFields, MAX_PRIORITY, MIN_PRIORITY, Status, priority_index
from task_manager_dsa.task.validation import (
    format_timestamp,
    parse_int_strict,
    parse_status,
    parse_timestamp,
    parse_uint_strict,
    status_to_code,
    status_to_persian,
)


def _pad_right(text: str, width: int) -> str:
    if len(text) >= width:
        return text
    return text + (" " * (width - len(text)))


def _configure_utf8_streams() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            try:
                stream.reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass


class CliApp:
    """Handles both interactive numbered menu mode and batch command mode."""

    def __init__(
        self,
        manager: TaskManager,
        inp: Optional[TextIO] = None,
        out: Optional[TextIO] = None,
    ) -> None:
        self._manager = manager
        self._in: TextIO = sys.stdin if inp is None else inp
        self._out: TextIO = sys.stdout if out is None else out

    def _write(self, text: str) -> None:
        self._out.write(text)
        self._out.flush()

    def _read_line(self) -> Optional[str]:
        line = self._in.readline()
        if line == "":
            return None
        return line.rstrip("\r\n")

    def _print_banner(self) -> None:
        self._write(
            "=================================================================\n"
            "  سامانه مدیریت و اولویت‌بندی وظایف — نسخه پایتون (TaskManagerDSA)\n"
            "  پیاده‌سازی دستی: DynamicArray | DoublyLinkedList | HashTable\n"
            "                   IndexedMaxHeap | MergeSort (Python 3.11+)\n"
            "=================================================================\n"
        )

    def _print_menu(self) -> None:
        self._write(
            "\n--- منوی اصلی ---\n"
            "  1. افزودن وظیفه جدید\n"
            "  2. حذف وظیفه بر اساس شناسه\n"
            "  3. ویرایش اطلاعات وظیفه (عنوان / اولویت / مهلت)\n"
            "  4. تغییر وضعیت وظیفه\n"
            "  5. نمایش همه وظایف\n"
            "  6. جست‌وجوی وظیفه بر اساس شناسه (Hash Table - O(1))\n"
            "  7. جست‌وجوی وظایف بر اساس وضعیت (Status List - O(k))\n"
            "  8. دسترسی به وظایف بر اساس اولویت (Priority Buckets)\n"
            "  9. مرتب‌سازی وظایف بر اساس مهلت انجام (Merge Sort - O(n log n))\n"
            " 10. نمایش وظیفه بعدی برای اجرا (Heap Peek - O(1))\n"
            " 11. برداشتن و تکمیل وظیفه بعدی (Heap Extract-Max - O(log n))\n"
            " 12. نمایش آمار و وضعیت ساختار داده‌ها\n"
            " 13. ذخیره در فایل\n"
            " 14. بازیابی از فایل\n"
            " 15. بارگذاری داده‌های نمونه (Demo)\n"
            " 16. بررسی صحت ساختاری ایندکس‌ها (Invariant Check)\n"
            "  0. خروج\n"
            "انتخاب شما: "
        )

    def _print_single_task(self, task: Task, heading: str = "") -> None:
        if heading:
            self._write(f"\n[{heading}]\n")
        self._write(
            f"  شناسه    : {task.id}\n"
            f"  عنوان    : {task.title}\n"
            f"  اولویت   : {task.priority} از 5\n"
            f"  زمان ثبت : {format_timestamp(task.created_at)} (seq={task.created_seq})\n"
            f"  مهلت     : {format_timestamp(task.deadline)}\n"
            f"  وضعیت    : {status_to_persian(task.status)} ({status_to_code(task.status)})\n"
        )

    def _print_task_list(self, tasks: DynamicArray[Task], heading: str) -> None:
        self._write(f"\n--- {heading} (تعداد: {len(tasks)}) ---\n")
        if tasks.empty:
            self._write("  (موردی برای نمایش وجود ندارد)\n")
            return
        self._write(
            f"{_pad_right('ID', 6)} | {_pad_right('P', 3)} | {_pad_right('وضعیت', 13)} | "
            f"{_pad_right('زمان ثبت', 19)} | {_pad_right('مهلت انجام', 19)} | عنوان\n"
            f"{'-' * 86}\n"
        )
        for t in tasks:
            self._write(
                f"{_pad_right(str(t.id), 6)} | {_pad_right(str(t.priority), 3)} | "
                f"{_pad_right(status_to_persian(t.status), 13)} | "
                f"{_pad_right(format_timestamp(t.created_at), 19)} | "
                f"{_pad_right(format_timestamp(t.deadline), 19)} | {t.title}\n"
            )

    def _print_stats(self) -> None:
        s = self._manager.stats()
        prio_text = " | ".join(
            f"P{p}={s.priority_counts[priority_index(p)]}"
            for p in range(MAX_PRIORITY, MIN_PRIORITY - 1, -1)
        )
        self._write(
            "\n--- آمار سامانه و ساختار داده‌ها ---\n"
            f"  کل وظایف               : {s.total_tasks}\n"
            f"  وظایف فعال در Heap     : {s.active_heap_size}\n"
            f"  تفکیک وضعیت            : انجام‌نشده={s.todo_count} | در حال انجام={s.in_progress_count} | تکمیل‌شده={s.done_count}\n"
            f"  تفکیک اولویت (5 به 1)  : {prio_text}\n"
            f"  جدول هش (ID Index)     : buckets={s.hash_bucket_count} | load_factor={s.hash_load_factor:.6g} | max_chain={s.hash_max_chain}\n"
        )

    def _print_batch_help(self) -> None:
        self._write(
            "دستورات حالت اسکریپت/دسته:\n"
            "  ADD <id> | <priority 1-5> | <deadline> | <title> [| <status>] [| <created_at>]\n"
            "  DELETE <id>\n"
            "  EDIT <id> | title=<...> | priority=<1-5> | deadline=<...>\n"
            "  STATUS <id> | <todo|in_progress|done|1|2|3|فارسی>\n"
            "  FIND <id>\n"
            "  FILTER <status>\n"
            "  PRIORITY <1-5|ALL>\n"
            "  LIST\n"
            "  SORT [ALL|ACTIVE]\n"
            "  NEXT\n"
            "  COMPLETE_NEXT\n"
            "  STATS\n"
            "  VERIFY\n"
            "  DEMO\n"
            "  SAVE <path>\n"
            "  LOAD <path>\n"
            "  CLEAR\n"
            "  EXIT\n"
        )

    def load_demo_data(self) -> None:
        seeds = (
            (101, "رفع باگ احراز هویت سرور", 5, "2026-05-10 12:00:00", Status.TODO, "2026-05-01 09:00:00"),
            (102, "آماده‌سازی اسلاید ارائه درس", 3, "2026-05-15 18:00:00", Status.IN_PROGRESS, "2026-05-01 09:30:00"),
            (103, "ارسال گزارش آزمایشگاه شبکه", 5, "2026-05-08 23:59:00", Status.TODO, "2026-05-01 10:00:00"),
            (104, "مرور Pull Request هم‌تیمی", 4, "2026-05-12 16:00:00", Status.TODO, "2026-05-01 10:15:00"),
            (105, "پشتیبان‌گیری هفتگی پایگاه داده", 5, "2026-05-08 23:59:00", Status.TODO, "2026-05-01 08:45:00"),
            (106, "مستندسازی API پروژه", 2, "2026-05-20 17:00:00", Status.DONE, "2026-04-30 14:00:00"),
            (107, "بهینه‌سازی کوئری گزارش‌گیری", 4, "2026-05-09 15:00:00", Status.IN_PROGRESS, "2026-05-01 11:00:00"),
        )
        added = 0
        for tid, title, prio, dl_str, st, cr_str in seeds:
            dl = parse_timestamp(dl_str)
            cr = parse_timestamp(cr_str)
            assert dl is not None and cr is not None
            if self._manager.add_task(tid, title, prio, dl, st, cr).ok:
                added += 1
        self._write(f"[موفق] {added} وظیفه نمونه بارگذاری شد.\n")

    def _prompt_line(self, prompt: str) -> Optional[str]:
        self._write(prompt)
        return self._read_line()

    def _handle_add(self) -> None:
        raw_id = self._prompt_line("شناسه یکتا (عدد صحیح مثبت): ")
        if raw_id is None:
            return
        tid = parse_uint_strict(raw_id)
        if tid is None:
            self._write("[خطا] مقدار عددی نامعتبر است.\n")
            return
        title = self._prompt_line("عنوان وظیفه: ")
        if title is None:
            return
        raw_p = self._prompt_line("اولویت (1 تا 5؛ عدد بزرگ‌تر = مهم‌تر): ")
        if raw_p is None:
            return
        prio = parse_int_strict(raw_p)
        if prio is None:
            self._write("[خطا] عدد صحیح نامعتبر است.\n")
            return
        raw_dl = self._prompt_line("مهلت انجام (YYYY-MM-DD یا YYYY-MM-DD HH:MM): ")
        if raw_dl is None:
            return
        dl = parse_timestamp(raw_dl)
        if dl is None:
            self._write("[خطا] فرمت تاریخ نامعتبر است. قالب مجاز: YYYY-MM-DD یا YYYY-MM-DD HH:MM\n")
            return
        raw_st = self._prompt_line("وضعیت اولیه [Enter برای انجام‌نشده | 1/2/3]: ")
        if raw_st is None:
            return
        status = Status.TODO
        if raw_st.strip():
            parsed = parse_status(raw_st)
            if parsed is None:
                self._write("[خطا] وضعیت نامعتبر است. گزینه‌ها: 1=انجام‌نشده، 2=در حال انجام، 3=تکمیل‌شده\n")
                return
            status = parsed

        res = self._manager.add_task(tid, title, prio, dl, status)
        if not res.ok:
            self._write(f"[خطا - {res.error.value}] {res.message}\n")
        elif res.value is not None:
            self._print_single_task(res.value, "وظیفه با موفقیت ثبت شد")

    def _handle_edit(self) -> None:
        raw_id = self._prompt_line("شناسه وظیفه برای ویرایش: ")
        if raw_id is None:
            return
        tid = parse_uint_strict(raw_id)
        if tid is None:
            self._write("[خطا] مقدار عددی نامعتبر است.\n")
            return
        existing = self._manager.find_by_id(tid)
        if not existing.ok or existing.value is None:
            self._write(f"[خطا - {existing.error.value}] {existing.message}\n")
            return
        self._print_single_task(existing.value, "اطلاعات فعلی")

        fields = EditFields()
        title_line = self._prompt_line("عنوان جدید [Enter برای بدون تغییر]: ")
        if title_line is None:
            return
        if title_line.strip():
            fields.update_title = True
            fields.title = title_line

        prio_line = self._prompt_line("اولویت جدید (1-5) [Enter برای بدون تغییر]: ")
        if prio_line is None:
            return
        if prio_line.strip():
            p = parse_int_strict(prio_line)
            if p is None:
                self._write("[خطا] اولویت نامعتبر است.\n")
                return
            fields.update_priority = True
            fields.priority = p

        dl_line = self._prompt_line("مهلت جدید (YYYY-MM-DD [HH:MM]) [Enter برای بدون تغییر]: ")
        if dl_line is None:
            return
        if dl_line.strip():
            dl = parse_timestamp(dl_line)
            if dl is None:
                self._write("[خطا] فرمت تاریخ نامعتبر است.\n")
                return
            fields.update_deadline = True
            fields.deadline = dl

        res = self._manager.edit_task(tid, fields)
        if not res.ok:
            self._write(f"[خطا - {res.error.value}] {res.message}\n")
        elif res.value is not None:
            self._print_single_task(res.value, "وظیفه پس از ویرایش")

    def run_interactive(self) -> int:
        self._print_banner()
        while True:
            self._print_menu()
            choice_line = self._read_line()
            if choice_line is None:
                self._write("\nخروج از برنامه.\n")
                return 0
            choice = parse_int_strict(choice_line)
            if choice is None:
                self._write("[خطا] لطفاً شماره یک گزینه معتبر از منو را وارد کنید.\n")
                continue

            if choice == 0:
                self._write("خروج از برنامه. موفق باشید!\n")
                return 0
            if choice == 1:
                self._handle_add()
            elif choice == 2:
                raw = self._prompt_line("شناسه وظیفه برای حذف: ")
                if raw is None:
                    continue
                tid = parse_uint_strict(raw)
                if tid is None:
                    self._write("[خطا] مقدار عددی نامعتبر است.\n")
                    continue
                res = self._manager.delete_task(tid)
                prefix = "[موفق]" if res.ok else f"[خطا - {res.error.value}]"
                self._write(f"{prefix} {res.message}\n")
            elif choice == 3:
                self._handle_edit()
            elif choice == 4:
                raw_id = self._prompt_line("شناسه وظیفه: ")
                raw_st = self._prompt_line("وضعیت جدید (1=انجام‌نشده، 2=در حال انجام، 3=تکمیل‌شده): ")
                if raw_id is None or raw_st is None:
                    continue
                tid = parse_uint_strict(raw_id)
                st = parse_status(raw_st)
                if tid is None or st is None:
                    self._write("[خطا] شناسه یا وضعیت نامعتبر است.\n")
                    continue
                res = self._manager.change_status(tid, st)
                if not res.ok:
                    self._write(f"[خطا - {res.error.value}] {res.message}\n")
                elif res.value is not None:
                    self._print_single_task(res.value, res.message)
            elif choice == 5:
                self._print_task_list(self._manager.list_all(), "فهرست همه وظایف ثبت‌شده")
            elif choice == 6:
                raw = self._prompt_line("شناسه وظیفه: ")
                if raw is None:
                    continue
                tid = parse_uint_strict(raw)
                if tid is None:
                    self._write("[خطا] مقدار عددی نامعتبر است.\n")
                    continue
                res = self._manager.find_by_id(tid)
                if not res.ok or res.value is None:
                    self._write(f"[خطا - {res.error.value}] {res.message}\n")
                else:
                    self._print_single_task(res.value, "نتیجه جست‌وجو")
            elif choice == 7:
                raw = self._prompt_line("وضعیت مورد نظر (1=انجام‌نشده، 2=در حال انجام، 3=تکمیل‌شده): ")
                if raw is None:
                    continue
                st = parse_status(raw)
                if st is None:
                    self._write("[خطا] وضعیت نامعتبر است.\n")
                    continue
                self._print_task_list(self._manager.find_by_status(st), f"وظایف با وضعیت {status_to_persian(st)}")
            elif choice == 8:
                raw = self._prompt_line("سطح اولویت (1 تا 5) یا 0 برای نمایش همه به‌ترتیب نزولی: ")
                if raw is None:
                    continue
                p = parse_int_strict(raw)
                if p is None:
                    self._write("[خطا] ورودی نامعتبر است.\n")
                    continue
                if p == 0:
                    self._print_task_list(self._manager.list_grouped_by_priority(), "وظایف گروه‌بندی‌شده بر اساس اولویت (5 به 1)")
                else:
                    res = self._manager.find_by_priority(p)
                    if not res.ok or res.value is None:
                        self._write(f"[خطا - {res.error.value}] {res.message}\n")
                    else:
                        self._print_task_list(res.value, f"وظایف با اولویت {p}")
            elif choice == 9:
                raw = self._prompt_line("نمایش وظایف تکمیل‌شده نیز در خروجی مرتب‌سازی؟ [Y/n]: ")
                if raw is None:
                    continue
                include_done = raw.strip().upper() not in ("N", "NO")
                heading = (
                    "مرتب‌سازی همه وظایف بر اساس مهلت (Merge Sort)"
                    if include_done
                    else "مرتب‌سازی وظایف فعال بر اساس مهلت (Merge Sort)"
                )
                self._print_task_list(self._manager.sort_by_deadline(include_done), heading)
            elif choice == 10:
                res = self._manager.peek_next_task()
                if not res.ok or res.value is None:
                    self._write(f"[خطا - {res.error.value}] {res.message}\n")
                else:
                    self._print_single_task(res.value, "وظیفه بعدی پیشنهادی برای اجرا (Max-Heap Peek)")
            elif choice == 11:
                res = self._manager.complete_next_task()
                if not res.ok or res.value is None:
                    self._write(f"[خطا - {res.error.value}] {res.message}\n")
                else:
                    self._print_single_task(res.value, res.message)
            elif choice == 12:
                self._print_stats()
            elif choice == 13:
                path = self._prompt_line("مسیر فایل مقصد (مثال: tasks.tsv): ")
                if path is None:
                    continue
                res = save_to_file(self._manager, path)
                prefix = "[موفق]" if res.ok else f"[خطا - {res.error.value}]"
                self._write(f"{prefix} {res.message}\n")
            elif choice == 14:
                path = self._prompt_line("مسیر فایل مبدا (مثال: tasks.tsv): ")
                if path is None:
                    continue
                res = load_from_file(self._manager, path)
                prefix = "[موفق]" if res.ok else f"[خطا - {res.error.value}]"
                extra = f" (تعداد کل: {len(self._manager)})" if res.ok else ""
                self._write(f"{prefix} {res.message}{extra}\n")
            elif choice == 15:
                self.load_demo_data()
            elif choice == 16:
                ok = self._manager.verify_invariants()
                self._write(
                    "[موفق] تمامی قیود و همگام‌سازی ساختمان داده‌ها سالم است.\n"
                    if ok
                    else "[خطا] ناسازگاری ساختاری شناسایی شد!\n"
                )
            else:
                self._write("[خطا] گزینه نامعتبر است.\n")

    def execute_batch_line(self, raw_line: str, echo_commands: bool = True) -> bool:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            return True
        if echo_commands:
            self._write(f"\n> {line}\n")

        parts_top = line.split(None, 1)
        cmd = parts_top[0].upper()
        args_str = parts_top[1].strip() if len(parts_top) > 1 else ""

        if cmd in ("EXIT", "QUIT"):
            return False
        if cmd == "HELP":
            self._print_batch_help()
            return True
        if cmd == "DEMO":
            self.load_demo_data()
            return True
        if cmd == "CLEAR":
            self._manager.clear()
            self._write("[موفق] همه وظایف پاک شدند.\n")
            return True
        if cmd == "LIST":
            self._print_task_list(self._manager.list_all(), "فهرست همه وظایف")
            return True
        if cmd == "STATS":
            self._print_stats()
            return True
        if cmd == "VERIFY":
            self._write("[موفق] Invariants OK\n" if self._manager.verify_invariants() else "[خطا] Invariants FAILED\n")
            return True
        if cmd == "NEXT":
            res = self._manager.peek_next_task()
            if not res.ok or res.value is None:
                self._write(f"[خطا - {res.error.value}] {res.message}\n")
            else:
                self._print_single_task(res.value, "وظیفه بعدی (Peek)")
            return True
        if cmd == "COMPLETE_NEXT":
            res = self._manager.complete_next_task()
            if not res.ok or res.value is None:
                self._write(f"[خطا - {res.error.value}] {res.message}\n")
            else:
                self._print_single_task(res.value, "برداشته و تکمیل شد (Extract-Max)")
            return True
        if cmd == "SORT":
            include_done = args_str.upper() != "ACTIVE"
            self._print_task_list(
                self._manager.sort_by_deadline(include_done),
                "مرتب‌سازی بر اساس مهلت (همه)" if include_done else "مرتب‌سازی بر اساس مهلت (فعال)",
            )
            return True
        if cmd == "ADD":
            parts = [p.strip() for p in args_str.split("|")]
            if len(parts) < 4 or len(parts) > 6:
                self._write("[خطا] قالب درست: ADD <id> | <priority> | <deadline> | <title> [| <status>] [| <created_at>]\n")
                return True
            tid = parse_uint_strict(parts[0])
            prio = parse_int_strict(parts[1])
            dl = parse_timestamp(parts[2])
            if tid is None:
                self._write("[خطا - INVALID_ID] شناسه باید عدد صحیح مثبت باشد.\n")
                return True
            if prio is None:
                self._write("[خطا - INVALID_PRIORITY] اولویت باید عددی بین ۱ تا ۵ باشد.\n")
                return True
            if dl is None:
                self._write("[خطا - INVALID_TIMESTAMP] تاریخ/ساعت مهلت نامعتبر است.\n")
                return True
            st = Status.TODO
            if len(parts) >= 5 and parts[4]:
                parsed_st = parse_status(parts[4])
                if parsed_st is None:
                    self._write("[خطا - INVALID_STATUS] وضعیت نامعتبر است.\n")
                    return True
                st = parsed_st
            created_override = -1
            if len(parts) >= 6 and parts[5]:
                parsed_cr = parse_timestamp(parts[5])
                if parsed_cr is None:
                    self._write("[خطا - INVALID_TIMESTAMP] زمان ثبت نامعتبر است.\n")
                    return True
                created_override = parsed_cr
            res = self._manager.add_task(tid, parts[3], prio, dl, st, created_override)
            if not res.ok or res.value is None:
                self._write(f"[خطا - {res.error.value}] {res.message}\n")
            else:
                self._write(f"[موفق] وظیفه #{res.value.id} ثبت شد ({res.value.title}).\n")
            return True
        if cmd == "DELETE":
            tid = parse_uint_strict(args_str)
            if tid is None:
                self._write("[خطا - INVALID_ID] شناسه نامعتبر است.\n")
                return True
            res = self._manager.delete_task(tid)
            prefix = "[موفق]" if res.ok else f"[خطا - {res.error.value}]"
            self._write(f"{prefix} {res.message}\n")
            return True
        if cmd == "FIND":
            tid = parse_uint_strict(args_str)
            if tid is None:
                self._write("[خطا - INVALID_ID] شناسه نامعتبر است.\n")
                return True
            res = self._manager.find_by_id(tid)
            if not res.ok or res.value is None:
                self._write(f"[خطا - {res.error.value}] {res.message}\n")
            else:
                self._print_single_task(res.value, "یافت شد")
            return True
        if cmd == "FILTER":
            st = parse_status(args_str)
            if st is None:
                self._write("[خطا - INVALID_STATUS] وضعیت نامعتبر است.\n")
                return True
            self._print_task_list(self._manager.find_by_status(st), f"وظایف با وضعیت {status_to_persian(st)}")
            return True
        if cmd == "PRIORITY":
            if args_str.upper() == "ALL":
                self._print_task_list(self._manager.list_grouped_by_priority(), "وظایف گروه‌بندی‌شده بر اساس اولویت (5 به 1)")
                return True
            p = parse_int_strict(args_str)
            if p is None:
                self._write("[خطا - INVALID_PRIORITY] اولویت نامعتبر است.\n")
                return True
            res = self._manager.find_by_priority(p)
            if not res.ok or res.value is None:
                self._write(f"[خطا - {res.error.value}] {res.message}\n")
            else:
                self._print_task_list(res.value, f"وظایف با اولویت {p}")
            return True
        if cmd == "STATUS":
            parts = [p.strip() for p in args_str.split("|")]
            if len(parts) != 2:
                self._write("[خطا] قالب درست: STATUS <id> | <new_status>\n")
                return True
            tid = parse_uint_strict(parts[0])
            st = parse_status(parts[1])
            if tid is None:
                self._write("[خطا - INVALID_ID] شناسه نامعتبر است.\n")
                return True
            if st is None:
                self._write("[خطا - INVALID_STATUS] وضعیت نامعتبر است.\n")
                return True
            res = self._manager.change_status(tid, st)
            prefix = "[موفق]" if res.ok else f"[خطا - {res.error.value}]"
            self._write(f"{prefix} {res.message}\n")
            return True
        if cmd == "EDIT":
            parts = [p.strip() for p in args_str.split("|")]
            if len(parts) < 2:
                self._write("[خطا] قالب درست: EDIT <id> | title=<...> | priority=<1-5> | deadline=<...>\n")
                return True
            tid = parse_uint_strict(parts[0])
            if tid is None:
                self._write("[خطا - INVALID_ID] شناسه نامعتبر است.\n")
                return True
            fields = EditFields()
            for item in parts[1:]:
                if "=" not in item:
                    self._write(f"[خطا] فرمت فیلد ویرایش نامعتبر است: {item}\n")
                    return True
                key, val = item.split("=", 1)
                key_u = key.strip().upper()
                val_s = val.strip()
                if key_u == "TITLE":
                    fields.update_title = True
                    fields.title = val_s
                elif key_u == "PRIORITY":
                    p = parse_int_strict(val_s)
                    if p is None:
                        self._write("[خطا - INVALID_PRIORITY] اولویت نامعتبر است.\n")
                        return True
                    fields.update_priority = True
                    fields.priority = p
                elif key_u == "DEADLINE":
                    dl = parse_timestamp(val_s)
                    if dl is None:
                        self._write("[خطا - INVALID_TIMESTAMP] مهلت نامعتبر است.\n")
                        return True
                    fields.update_deadline = True
                    fields.deadline = dl
                else:
                    self._write(f"[خطا] فیلد ناشناخته: {key_u}\n")
                    return True
            res = self._manager.edit_task(tid, fields)
            if not res.ok or res.value is None:
                self._write(f"[خطا - {res.error.value}] {res.message}\n")
            else:
                self._print_single_task(res.value, "وظیفه پس از ویرایش")
            return True
        if cmd == "SAVE":
            res = save_to_file(self._manager, args_str)
            prefix = "[موفق]" if res.ok else f"[خطا - {res.error.value}]"
            self._write(f"{prefix} {res.message}\n")
            return True
        if cmd == "LOAD":
            res = load_from_file(self._manager, args_str)
            prefix = "[موفق]" if res.ok else f"[خطا - {res.error.value}]"
            self._write(f"{prefix} {res.message}\n")
            return True

        self._write(f"[خطا] دستور ناشناخته: {cmd} (برای راهنما HELP را بزنید)\n")
        return True

    def run_batch(self, echo_commands: bool = True) -> int:
        while True:
            line = self._read_line()
            if line is None:
                break
            if not self.execute_batch_line(line, echo_commands):
                break
        return 0


def _print_usage(out: TextIO) -> None:
    out.write(
        "TaskManagerDSA (Python Edition) v1.0.0 - سامانه مدیریت و اولویت‌بندی وظایف\n"
        "استفاده:\n"
        "  python -m task_manager_dsa                  اجرای منوی تعاملی\n"
        "  python -m task_manager_dsa --demo           بارگذاری داده‌های نمونه و ورود به منوی تعاملی\n"
        "  python -m task_manager_dsa --batch          اجرای دستورات خط‌به‌خط از ورودی استاندارد\n"
        "  python -m task_manager_dsa --script <file>  اجرای سناریوی دستوری از فایل\n"
        "  python -m task_manager_dsa --help           نمایش این راهنما\n"
        "  python -m task_manager_dsa --version        نمایش نسخه برنامه\n"
    )


def main(argv: Optional[list[str]] = None) -> int:
    _configure_utf8_streams()
    args = sys.argv[1:] if argv is None else argv

    demo_mode = False
    batch_mode = False
    script_path = ""
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("--help", "-h"):
            _print_usage(sys.stdout)
            return 0
        if arg in ("--version", "-v"):
            sys.stdout.write("TaskManagerDSA-Python 1.0.0 (Python 3.11+, Custom DSA)\n")
            return 0
        if arg == "--demo":
            demo_mode = True
        elif arg == "--batch":
            batch_mode = True
        elif arg == "--script":
            if i + 1 >= len(args):
                sys.stderr.write("[خطا] بعد از --script باید مسیر فایل وارد شود.\n")
                return 2
            i += 1
            script_path = args[i]
        else:
            sys.stderr.write(f"[خطا] آرگومان ناشناخته: {arg}\n")
            _print_usage(sys.stderr)
            return 2
        i += 1

    manager = TaskManager()
    if script_path:
        path = Path(script_path)
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            sys.stderr.write(f"[خطا] باز کردن فایل اسکریپت ناموفق بود: {script_path}\n")
            return 1
        cli = CliApp(manager, io.StringIO(content), sys.stdout)
        if demo_mode:
            cli.load_demo_data()
        return cli.run_batch(True)

    cli = CliApp(manager, sys.stdin, sys.stdout)
    if demo_mode:
        cli.load_demo_data()
    if batch_mode:
        return cli.run_batch(True)
    return cli.run_interactive()
