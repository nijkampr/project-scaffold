"""Today is the test's today. A fix may ask the machine or SQLite for the day instead of using the `now` it was handed,
and the logs end in March 2026: the classes of datetime, the calendar calls of time and SQLite's date functions answer
with the clock of the test.
install() has to run before the worker is imported, so that `from datetime import date` gets the same class."""
import datetime as dt
import os
import sqlite3
import time

_DATE, _DATETIME, _CONNECT = dt.date, dt.datetime, sqlite3.connect
_SQL = ("date", "time", "datetime", "julianday", "strftime", "unixepoch")
_STAMPS = {"current_date": "date", "current_time": "time", "current_timestamp": "datetime"}


def _now():
    return _DATETIME.fromisoformat(os.environ["VS_NOW"]) if "VS_NOW" in os.environ else _DATETIME.now(dt.timezone.utc)


def set_now(moment):
    """The moment it is from here on, for this process and those it starts."""
    os.environ["VS_NOW"] = moment.isoformat()


class _Real(type):
    """A real date is still a date to isinstance()."""

    def __instancecheck__(cls, value):
        return isinstance(value, cls.real)


class Date(_DATE, metaclass=_Real):
    real = _DATE

    @classmethod
    def today(cls):
        now = _now()
        return cls(now.year, now.month, now.day)


class DateTime(_DATETIME, metaclass=_Real):
    real = _DATETIME

    @classmethod
    def now(cls, tz=None):
        now = _now()
        now = now.astimezone(tz) if tz else now.replace(tzinfo=None)  # the hosts run on UTC
        return cls(now.year, now.month, now.day, now.hour, now.minute, now.second, now.microsecond, now.tzinfo)

    @classmethod
    def today(cls):
        return cls.now()

    @classmethod
    def utcnow(cls):
        return cls.now()


def _connect(*args, **kwargs):
    """A connection whose date functions read 'now', and a missing time, as the test's clock."""
    conn, plain = _CONNECT(*args, **kwargs), _CONNECT(":memory:", check_same_thread=False)

    def ask(name, values):
        if len(values) == (1 if name == "strftime" else 0):
            values = values + ("now",)
        said = _now().strftime("%Y-%m-%d %H:%M:%S")
        values = tuple(said if isinstance(v, str) and v.lower() == "now" else v for v in values)
        return plain.execute("SELECT %s(%s)" % (name, ", ".join("?" * len(values))), values).fetchone()[0]

    for name in _SQL:
        conn.create_function(name, -1, lambda *values, name=name: ask(name, values))
    for stamp, name in _STAMPS.items():
        conn.create_function(stamp, 0, lambda name=name: ask(name, ()))
    return conn


class _OfTheTest:
    """gmtime() or localtime() without a moment means the test's. An object and not a function, so that a class that
    keeps it, as logging does, does not take it for a method."""

    def __init__(self, real):
        self.real = real

    def __call__(self, seconds=None):
        return self.real(_now().timestamp() if seconds is None else seconds)


class _Strftime(_OfTheTest):
    def __call__(self, layout, moment=None):
        return self.real(layout, time.localtime() if moment is None else moment)


def install():
    dt.date, dt.datetime, sqlite3.connect = Date, DateTime, _connect
    time.gmtime, time.localtime = _OfTheTest(time.gmtime), _OfTheTest(time.localtime)
    time.strftime = _Strftime(time.strftime)
