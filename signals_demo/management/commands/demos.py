"""Run every assignment demo in the terminal.

    python manage.py demos

Each section prints what it measured, so the answer is shown by the run rather
than claimed in a comment.
"""

import threading
import time

from django.core.management.base import BaseCommand
from django.db import connection, transaction

from rectangle_demo.rectangle import Rectangle
from signals_demo.models import SignalLog, SyncDemo, ThreadDemo, TransactionDemo

LINE = "=" * 72


class Command(BaseCommand):
    help = "Runs the three Django Signals demos and the Rectangle demo."

    def handle(self, *args, **options):
        self.question_1()
        self.question_2()
        self.question_3()
        self.rectangle_demo()

    # ------------------------------------------------------------------
    def heading(self, number, text):
        self.stdout.write("")
        self.stdout.write(LINE)
        self.stdout.write(f"QUESTION {number}: {text}")
        self.stdout.write(LINE)

    # ------------------------------------------------------------------
    def question_1(self):
        self.heading(1, "Are Django signals synchronous or asynchronous by default?")
        SignalLog.objects.filter(question="Q1").delete()

        self.stdout.write("Saving a SyncDemo row. Its handler sleeps for 1 second.")
        started = time.perf_counter()
        SyncDemo.objects.create(name="row from the demos command")
        elapsed = time.perf_counter() - started

        log = SignalLog.objects.filter(question="Q1").first()
        self.stdout.write(f"create() returned after {elapsed:.2f} seconds.")
        self.stdout.write(f"Handler log row already saved: {log is not None}")

        if elapsed >= 1.0 and log is not None:
            self.stdout.write(
                self.style.SUCCESS(
                    "ANSWER: synchronous. The caller waited for the handler to finish."
                )
            )
        else:
            self.stdout.write(self.style.ERROR("ANSWER: unexpected result, expected a wait."))

    # ------------------------------------------------------------------
    def question_2(self):
        self.heading(2, "Do Django signals run in the same thread as the caller?")
        SignalLog.objects.filter(question="Q2").delete()

        caller = threading.current_thread()
        caller_id = threading.get_ident()
        self.stdout.write(f"Caller thread: {caller.name} (id {caller_id})")
        ThreadDemo.objects.create(name="row from the main thread")

        log = SignalLog.objects.filter(question="Q2").first()
        self.stdout.write(f"Handler thread: {log.thread_name} (id {log.thread_id})")
        same = log.thread_id == caller_id
        self.stdout.write(f"Same thread id: {same}")

        # Second run from a different thread, to show it is not always "main".
        SignalLog.objects.filter(question="Q2").delete()
        worker_info = {}

        def worker():
            worker_info["id"] = threading.get_ident()
            worker_info["name"] = threading.current_thread().name
            ThreadDemo.objects.create(name="row from a worker thread")
            connection.close()

        thread = threading.Thread(target=worker, name="demo-worker-thread")
        thread.start()
        thread.join()

        worker_log = SignalLog.objects.filter(question="Q2").first()
        worker_name = worker_info["name"]
        worker_id = worker_info["id"]
        self.stdout.write(
            f"Called from '{worker_name}' (id {worker_id}); "
            f"handler ran on '{worker_log.thread_name}' (id {worker_log.thread_id})"
        )
        follows = worker_log.thread_id == worker_info["id"]

        if same and follows:
            self.stdout.write(
                self.style.SUCCESS(
                    "ANSWER: yes, the handler runs in whichever thread calls save()."
                )
            )
        else:
            self.stdout.write(self.style.ERROR("ANSWER: unexpected result, threads differed."))

    # ------------------------------------------------------------------
    def question_3(self):
        self.heading(3, "Do Django signals run in the same database transaction as the caller?")
        TransactionDemo.objects.all().delete()
        SignalLog.objects.filter(question="Q3").delete()

        # Run 1: nothing fails, so both rows should be there afterwards.
        with transaction.atomic():
            TransactionDemo.objects.create(name="row that is kept")
        kept_rows = TransactionDemo.objects.count()
        kept_logs = SignalLog.objects.filter(question="Q3").count()
        log = SignalLog.objects.filter(question="Q3").first()
        self.stdout.write(f"Normal save inside atomic(): {kept_rows} demo row, {kept_logs} log row")
        self.stdout.write(f"Inside the handler, connection.in_atomic_block = {log.in_atomic_block}")

        TransactionDemo.objects.all().delete()
        SignalLog.objects.filter(question="Q3").delete()

        # Run 2: the same save, then an error that rolls the transaction back.
        self.stdout.write("Now the same save, followed by an error that rolls back:")
        try:
            with transaction.atomic():
                TransactionDemo.objects.create(name="row that is rolled back")
                raise RuntimeError("deliberate error, to force a rollback")
        except RuntimeError:
            pass

        rows_after = TransactionDemo.objects.count()
        logs_after = SignalLog.objects.filter(question="Q3").count()
        self.stdout.write(f"After the rollback: {rows_after} demo row, {logs_after} log row")

        if kept_rows == 1 and kept_logs == 1 and rows_after == 0 and logs_after == 0:
            self.stdout.write(
                self.style.SUCCESS(
                    "ANSWER: yes, the handler's write was part of the caller's transaction, "
                    "so it rolled back with it."
                )
            )
        else:
            self.stdout.write(
                self.style.ERROR("ANSWER: unexpected result, a row survived the rollback.")
            )

    # ------------------------------------------------------------------
    def rectangle_demo(self):
        self.stdout.write("")
        self.stdout.write(LINE)
        self.stdout.write("CUSTOM CLASS: Rectangle(length:int, width:int)")
        self.stdout.write(LINE)

        rectangle = Rectangle(10, 5)
        self.stdout.write(f"rectangle = {rectangle!r}")
        self.stdout.write("Iterating over it:")
        for entry in rectangle:
            self.stdout.write(f"  {entry}")

        length_entry, width_entry = Rectangle(7, 3)
        self.stdout.write(f"Unpacked from Rectangle(7, 3): {length_entry}, {width_entry}")
        self.stdout.write(
            self.style.SUCCESS("ANSWER: iteration yields {'length': ...} then {'width': ...}.")
        )
