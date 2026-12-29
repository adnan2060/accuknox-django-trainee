"""Tests for the three Django Signals answers.

TransactionTestCase is used because these tests look at real transactions and
real threads, which the usual TestCase wrapper would hide.
"""

import threading
import time

from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase

from .models import SignalLog, SyncDemo, ThreadDemo, TransactionDemo


class Question1Tests(TransactionTestCase):
    def test_create_waits_for_the_handler(self):
        """If signals were async, create() would return before the 1s sleep ends."""
        SignalLog.objects.filter(question="Q1").delete()

        started = time.perf_counter()
        SyncDemo.objects.create(name="test row")
        elapsed = time.perf_counter() - started

        self.assertGreaterEqual(elapsed, 0.9)
        self.assertTrue(SignalLog.objects.filter(question="Q1").exists())


class Question2Tests(TransactionTestCase):
    def test_handler_runs_on_the_callers_thread(self):
        SignalLog.objects.filter(question="Q2").delete()

        ThreadDemo.objects.create(name="test row")

        log = SignalLog.objects.get(question="Q2")
        self.assertEqual(log.thread_id, threading.get_ident())

    def test_handler_follows_whichever_thread_calls(self):
        """Called from a worker thread, the handler must run on that thread too."""
        SignalLog.objects.filter(question="Q2").delete()

        worker_info = {}

        def worker():
            worker_info["id"] = threading.get_ident()
            worker_info["name"] = threading.current_thread().name
            ThreadDemo.objects.create(name="row saved from a worker thread")
            connection.close()

        thread = threading.Thread(target=worker, name="test-worker-thread")
        thread.start()
        thread.join()

        log = SignalLog.objects.get(question="Q2")
        self.assertEqual(log.thread_id, worker_info["id"])
        self.assertEqual(log.thread_name, worker_info["name"])
        self.assertNotEqual(log.thread_id, threading.get_ident())


class Question3Tests(TransactionTestCase):
    def test_handler_write_rolls_back_with_the_caller(self):
        try:
            with transaction.atomic():
                TransactionDemo.objects.create(name="row that must disappear")
                raise RuntimeError("deliberate error, to force a rollback")
        except RuntimeError:
            pass

        self.assertEqual(TransactionDemo.objects.count(), 0)
        self.assertEqual(SignalLog.objects.filter(question="Q3").count(), 0)

    def test_handler_write_is_kept_when_nothing_fails(self):
        with transaction.atomic():
            TransactionDemo.objects.create(name="row that is kept")

        self.assertEqual(TransactionDemo.objects.count(), 1)
        log = SignalLog.objects.get(question="Q3")
        self.assertTrue(log.in_atomic_block)


class DemoPageTests(TestCase):
    def test_every_demo_page_loads(self):
        for url in ["/", "/demo/sync/", "/demo/thread/", "/demo/transaction/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
