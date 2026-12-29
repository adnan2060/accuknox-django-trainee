"""Models used by the three Django Signals questions.

Each question has its own tiny model, so its handler (in signals.py) is only
ever triggered by that one model and the demo is easy to follow.
"""

from django.db import models


class SyncDemo(models.Model):
    """Question 1: saving this row runs a slow handler."""

    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ThreadDemo(models.Model):
    """Question 2: saving this row logs which thread the handler ran on."""

    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class TransactionDemo(models.Model):
    """Question 3: saving this row makes the handler write a log row."""

    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class SignalLog(models.Model):
    """A row written by a signal handler.

    It records where the handler ran (thread) and whether a transaction was
    open, so the demos can show the facts instead of just claiming them.
    """

    question = models.CharField(max_length=10)
    message = models.TextField()
    thread_name = models.CharField(max_length=100, blank=True)
    thread_id = models.BigIntegerField(null=True, blank=True)
    in_atomic_block = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.question}: {self.message}"
