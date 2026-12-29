# AccuKnox Django Trainee Assignment

Two parts:

1. **Django Signals** - three questions, each answered with a small piece of code that proves the answer by measuring it at run time.
2. **Custom class in Python** - a `Rectangle` class you can iterate over.

Everything is one Django project. Nothing is a standalone script, as the assignment asks.

## Requirements

- Python 3.10 or newer
- Django 4.2 or newer (`requirements.txt` installs it)

## How to run it

```bash
# 1. create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. install Django
pip install -r requirements.txt

# 3. create the database tables
python manage.py migrate

# 4. run all the demos in the terminal
python manage.py demos

# 5. run the tests
python manage.py test

# 6. or look at the demos in a browser
python manage.py runserver
# then open http://127.0.0.1:8000/
```

`python manage.py demos` prints the evidence for every question in one go. The web pages at
`/demo/sync/`, `/demo/thread/` and `/demo/transaction/` run the same demos and show the numbers
they measured on that request.

## What is where

```
manage.py
config/                     project settings and urls
signals_demo/
  models.py                 four small models, one per demo plus a log table
  signals.py                the three signal handlers (this is the code for the answers)
  views.py                  the demo pages
  tests.py                  tests for the three signal answers
  management/commands/
    demos.py                `python manage.py demos`
rectangle_demo/
  rectangle.py              the Rectangle class
  tests.py                  tests for the Rectangle class
templates/                  the three HTML templates
```

## Part 1: Django Signals

### Question 1 - synchronous or asynchronous by default?

**Synchronous.** Saving a model sends the signal right there, and the caller does not continue
until every handler has finished.

Code: `signals_demo/signals.py`, the `slow_handler` function for `SyncDemo`. It sleeps for one
second on purpose.

Proof: `signals_demo/views.py`, `sync_demo`, times `SyncDemo.objects.create()`. The call takes
about 1.01 seconds, and the handler's log row is already in the database when `create()` returns.
If the signal were asynchronous, `create()` would come back in a few milliseconds and the sleep
would happen afterwards.

### Question 2 - same thread as the caller?

**Yes.** The handler runs on the thread that called `save()`.

Code: `thread_handler` for `ThreadDemo`. It records `threading.current_thread().name` and
`threading.get_ident()`.

Proof: the view compares its own thread id with the id the handler recorded - they are the same.
`python manage.py demos` also saves a row from a separate worker thread; the handler then reports
that worker thread's id, not the main thread's, which shows the handler simply follows the caller.

### Question 3 - same database transaction as the caller?

**Yes, by default.** `post_save` is sent inside whatever transaction the caller is in, on the same
database connection.

Code: `transaction_handler` for `TransactionDemo`. It writes a `SignalLog` row.

Proof: in `transaction_demo` the save happens inside `transaction.atomic()`, then a deliberate
error forces a rollback. Afterwards both rows are gone - the demo row and the handler's log row.
If the handler wrote in its own transaction, its row would have survived. The handler also records
`connection.in_atomic_block`, which is `True` during the run.

Worth knowing: this holds for the default behaviour. A handler that catches its own exceptions, or
that defers work with `transaction.on_commit()`, behaves differently, and if the caller is not in a
transaction at all then each statement commits on its own.

## Part 2: Rectangle class

`rectangle_demo/rectangle.py`:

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

```python
>>> for entry in Rectangle(10, 5):
...     print(entry)
{'length': 10}
{'width': 5}
```

`__iter__` is a generator, so the length comes first and the width second, which is the order the
assignment asks for. Non-integer values are rejected in `__init__`.

## Tests

`python manage.py test` runs 11 tests: one that the `create()` call really waits for the slow
handler, two on threads (including a worker thread), two on the transaction rollback, five on the
`Rectangle` class, and one that every demo page loads.
