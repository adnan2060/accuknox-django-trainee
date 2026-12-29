"""The three signal handlers, one per question.

They are connected to post_save of their own model. Nothing here is meant to be
production code; the point is that each handler records what happened so the
answer can be proved instead of assumed.
"""

import threading
import time

from django.db import connection
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import SignalLog, SyncDemo, ThreadDemo, TransactionDemo

# How long the Question 1 handler pretends to work.
SLOW_SECONDS = 1.0


# ---------------------------------------------------------------------------
# Question 1: are signals synchronous or asynchronous by default?
# ---------------------------------------------------------------------------
@receiver(post_save, sender=SyncDemo)
def slow_handler(sender, instance, created, **kwargs):
    """Sleep for a second, then write a log row.

    If signals were asynchronous, the code that called .save() would carry on
    immediately and this sleep would happen somewhere else, later. Because the
    caller has to wait, the call takes at least SLOW_SECONDS.
    """
    print(f"[Q1] handler started, sleeping {SLOW_SECONDS}s on {threading.current_thread().name}")
    time.sleep(SLOW_SECONDS)
    SignalLog.objects.create(
        question="Q1",
        message=f"handler finished its {SLOW_SECONDS}s of work for '{instance.name}'",
        thread_name=threading.current_thread().name,
        thread_id=threading.get_ident(),
        in_atomic_block=connection.in_atomic_block,
    )
    print("[Q1] handler finished")


# ---------------------------------------------------------------------------
# Question 2: do signals run in the same thread as the caller?
# ---------------------------------------------------------------------------
@receiver(post_save, sender=ThreadDemo)
def thread_handler(sender, instance, created, **kwargs):
    """Record the thread this handler is running on."""
    current = threading.current_thread()
    SignalLog.objects.create(
        question="Q2",
        message=f"handler ran on thread '{current.name}' for '{instance.name}'",
        thread_name=current.name,
        thread_id=threading.get_ident(),
        in_atomic_block=connection.in_atomic_block,
    )


# ---------------------------------------------------------------------------
# Question 3: do signals run in the same database transaction as the caller?
# ---------------------------------------------------------------------------
@receiver(post_save, sender=TransactionDemo)
def transaction_handler(sender, instance, created, **kwargs):
    """Write a row from inside the handler.

    If the caller's transaction rolls back, this row must roll back with it.
    """
    SignalLog.objects.create(
        question="Q3",
        message=f"handler wrote this row for '{instance.name}'",
        thread_name=threading.current_thread().name,
        thread_id=threading.get_ident(),
        in_atomic_block=connection.in_atomic_block,
    )
