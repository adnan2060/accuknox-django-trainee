# Django Trainee Assignment - Answers

Nanda Kishore Kakarla

The whole submission is one Django project. Run `python manage.py demos` to print the evidence for
every question, or `python manage.py test` to run the tests. Setup steps are in `README.md`.

## 1. By default, are Django signals executed synchronously or asynchronously?

**Synchronously.** When a model is saved, Django sends the signal at that point and waits for every
handler to finish before the `save()` call returns to the caller. Nothing is queued and nothing runs
in the background.

Code: `signals_demo/signals.py` -> `slow_handler` (connected to `post_save` of `SyncDemo`).

```python
@receiver(post_save, sender=SyncDemo)
def slow_handler(sender, instance, created, **kwargs):
    print("[Q1] handler started")
    time.sleep(1)                      # one second of deliberate work
    SignalLog.objects.create(...)
    print("[Q1] handler finished")
```

What proves it: the view `sync_demo` in `signals_demo/views.py` times the save.

```python
started = time.perf_counter()
SyncDemo.objects.create(name="row saved by the sync demo")
elapsed = time.perf_counter() - started
```

The measured time is about 1.01 seconds, and the handler's log row already exists when `create()`
returns. If signals were asynchronous, `create()` would return in milliseconds and the one-second
sleep would happen after it. Django 5 does have an async path (`asend()` and async receivers), but
the default `send()` that model save and delete use is synchronous, which is what this shows.

## 2. Do Django signals run in the same thread as the caller?

**Yes.** The handler is called from the same thread that saved the object.

Code: `signals_demo/signals.py` -> `thread_handler` (connected to `post_save` of `ThreadDemo`).

```python
@receiver(post_save, sender=ThreadDemo)
def thread_handler(sender, instance, created, **kwargs):
    current = threading.current_thread()
    SignalLog.objects.create(
        question="Q2",
        message=f"handler ran on thread '{current.name}'",
        thread_id=threading.get_ident(),
    )
```

What proves it: the view records its own thread id and compares it with the id the handler stored.
Both are the same number, for example:

```
Caller thread:  Thread-3 (process_request_thread), id 140542794806848
Handler thread: Thread-3 (process_request_thread), id 140542794806848
```

`python manage.py demos` does the same thing from a second, separately created thread. The handler
then reports that worker thread's id, not the main thread's. So the handler is not on some fixed
thread of its own; it always runs on the thread that triggered the signal.

## 3. By default, do Django signals run in the same database transaction as the caller?

**Yes.** `post_save` is sent while the caller's transaction is still open, using the same database
connection, so anything the handler writes is part of that transaction and commits or rolls back
with it.

Code: `signals_demo/signals.py` -> `transaction_handler` (connected to `post_save` of
`TransactionDemo`). It writes a row to `SignalLog`.

What proves it: the view saves inside `transaction.atomic()`, then raises an error so the
transaction rolls back.

```python
with transaction.atomic():
    TransactionDemo.objects.create(name="row that is rolled back")
    raise RuntimeError("deliberate error, to force a rollback")
```

Afterwards the counts are checked:

```
Normal save inside atomic(): 1 demo row, 1 handler log row
Inside the handler, connection.in_atomic_block was: True
Save inside atomic() followed by a deliberate error (rollback):
  demo rows left: 0
  handler log rows left: 0
```

The handler's row disappeared along with the demo row. If the handler had been writing in its own
transaction, its row would have stayed. The handler also records `connection.in_atomic_block`,
which is `True` while it runs, meaning a transaction was open at that moment.

Two honest limits: this is the default behaviour, so a handler that swallows its own exceptions or
defers its work with `transaction.on_commit()` behaves differently, and if the caller is not inside
a transaction then every statement is its own autocommit transaction, so the handler's write
commits on its own too.

## Custom class: Rectangle

Code: `rectangle_demo/rectangle.py`.

```python
class Rectangle:
    def __init__(self, length: int, width: int):
        if not isinstance(length, int) or not isinstance(width, int):
            raise TypeError("length and width must be integers")
        self.length = length
        self.width = width

    def __iter__(self):
        yield {"length": self.length}
        yield {"width": self.width}
```

- `__init__` takes `length` and `width` and keeps them; anything that is not an integer raises
  `TypeError`.
- `__iter__` is a generator, so iterating gives the length entry first and the width entry second.

```
>>> for entry in Rectangle(10, 5):
...     print(entry)
{'length': 10}
{'width': 5}
```

It can also be unpacked, which uses the same order:

```python
length_entry, width_entry = Rectangle(7, 3)
# {'length': 7} then {'width': 3}
```

Tests for this are in `rectangle_demo/tests.py`.
