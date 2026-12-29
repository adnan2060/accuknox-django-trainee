"""Three demo pages, one per question, plus a small home page.

Each page runs the demo and shows the numbers it measured, so the answer on the
page comes from the run that just happened, not from a hard-coded string.
"""

import threading
import time

from django.db import transaction
from django.shortcuts import render

from .models import SignalLog, SyncDemo, ThreadDemo, TransactionDemo


def home(request):
    return render(request, "home.html")


def sync_demo(request):
    """Question 1: time the create() call while the handler sleeps."""
    SignalLog.objects.filter(question="Q1").delete()

    started = time.perf_counter()
    SyncDemo.objects.create(name="row saved by the sync demo")
    elapsed = time.perf_counter() - started

    log = SignalLog.objects.filter(question="Q1").first()
    worked = elapsed >= 1.0 and log is not None

    context = {
        "question": "Question 1",
        "title": "Are Django signals synchronous or asynchronous by default?",
        "lines": [
            "The handler for SyncDemo sleeps for 1 second on purpose.",
            f"SyncDemo.objects.create() took {elapsed:.2f} seconds to return.",
            "The handler's log row was already saved when create() returned: "
            + ("yes" if log else "no"),
        ],
        "verdict": (
            "Synchronous. create() did not return until the handler had finished, "
            "so the caller waits for the handler."
            if worked
            else "Unexpected result: check that the handlers in signals.py are connected."
        ),
        "worked": worked,
    }
    return render(request, "demo_result.html", context)


def thread_demo(request):
    """Question 2: compare the caller's thread id with the handler's."""
    SignalLog.objects.filter(question="Q2").delete()

    caller_thread = threading.current_thread()
    caller_id = threading.get_ident()

    ThreadDemo.objects.create(name="row saved by the thread demo")

    log = SignalLog.objects.filter(question="Q2").first()
    same_thread = log is not None and log.thread_id == caller_id

    context = {
        "question": "Question 2",
        "title": "Do Django signals run in the same thread as the caller?",
        "lines": [
            f"Caller: thread '{caller_thread.name}', id {caller_id}",
            f"Handler: thread '{log.thread_name}', id {log.thread_id}" if log else "Handler: no log row",
        ],
        "verdict": (
            "Same thread. The handler ran on the same thread id as the code that saved the row."
            if same_thread
            else "Unexpected result: the handler ran on a different thread."
        ),
        "worked": same_thread,
    }
    return render(request, "demo_result.html", context)


def transaction_demo(request):
    """Question 3: save inside atomic(), force an error, and count what is left."""
    TransactionDemo.objects.all().delete()
    SignalLog.objects.filter(question="Q3").delete()

    # Run 1: a normal save, to show the handler's row does get written.
    with transaction.atomic():
        TransactionDemo.objects.create(name="row that is kept")

    kept_rows = TransactionDemo.objects.count()
    kept_logs = SignalLog.objects.filter(question="Q3").count()
    log = SignalLog.objects.filter(question="Q3").first()

    TransactionDemo.objects.all().delete()
    SignalLog.objects.filter(question="Q3").delete()

    # Run 2: the same save, but the transaction is forced to roll back.
    try:
        with transaction.atomic():
            TransactionDemo.objects.create(name="row that is rolled back")
            raise RuntimeError("deliberate error, to force a rollback")
    except RuntimeError:
        pass

    rows_after_rollback = TransactionDemo.objects.count()
    logs_after_rollback = SignalLog.objects.filter(question="Q3").count()

    worked = (
        kept_rows == 1
        and kept_logs == 1
        and rows_after_rollback == 0
        and logs_after_rollback == 0
    )

    context = {
        "question": "Question 3",
        "title": "Do Django signals run in the same database transaction as the caller?",
        "lines": [
            f"Normal save inside atomic(): {kept_rows} demo row, {kept_logs} handler log row.",
            "Inside the handler, connection.in_atomic_block was: "
            + (str(log.in_atomic_block) if log else "unknown"),
            "Then the same save followed by a deliberate error, so the transaction rolls back.",
            f"After the rollback: {rows_after_rollback} demo rows and {logs_after_rollback} handler log rows left.",
        ],
        "verdict": (
            "Same transaction. The handler's row disappeared together with the demo row, "
            "so the handler's write was part of the caller's transaction."
            if worked
            else "Unexpected result: the handler's row survived the rollback."
        ),
        "worked": worked,
    }
    return render(request, "demo_result.html", context)
