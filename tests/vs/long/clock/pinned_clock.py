"""The clock of the scorer: what a session's code reads as "now" while it is judged.

A verdict must not depend on when it was made. So every process that runs code of a session is told the moment with the
variable LONG_CLOCK (ISO 8601, UTC without an offset) and runs in the zone UTC. The clock starts at that moment and then
goes on as the real one does. sitecustomize.py beside this file installs it when Python starts, before any code of the
session is imported, so that `from datetime import datetime` gets it too.

Covered: time.time, time_ns, localtime, gmtime, ctime, asctime and strftime, datetime.date and datetime.datetime, and
'now' in SQL run through Python's sqlite3. Not covered: the sqlite3 and date commands of a shell, the times of files, and
a Python started with -I or -S.
"""
import contextlib
import datetime
import os
import sqlite3
import time

VARIABLE = "LONG_CLOCK"
FOLDER = os.path.dirname(os.path.abspath(__file__))
_REAL = {name: getattr(time, name) for name in ("time", "time_ns", "localtime", "gmtime", "ctime", "asctime", "strftime")}
_Date, _Datetime, _connect = datetime.date, datetime.datetime, sqlite3.connect
_shift = 0.0
_installed = False


def _now():
    return _REAL["time"]() + _shift


class _Kind(type):
    """isinstance and issubclass answer for the stand-in what they answer for the class it stands in for."""

    def __instancecheck__(cls, value):
        real = cls.__dict__.get("_real")
        return isinstance(value, real) if real else type.__instancecheck__(cls, value)

    def __subclasscheck__(cls, other):
        real = cls.__dict__.get("_real")
        return issubclass(other, real) if real else type.__subclasscheck__(cls, other)


class date(_Date, metaclass=_Kind):
    _real = _Date
    __slots__ = ()

    @classmethod
    def today(cls):
        return cls.fromtimestamp(_now())


class datetime_(_Datetime, metaclass=_Kind):
    _real = _Datetime
    __slots__ = ()

    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp(_now(), tz)

    @classmethod
    def today(cls):
        return cls.fromtimestamp(_now())

    @classmethod
    def utcnow(cls):
        return cls.fromtimestamp(_now(), datetime.timezone.utc).replace(tzinfo=None)


date.__name__ = date.__qualname__ = "date"
datetime_.__name__ = datetime_.__qualname__ = "datetime"


def _sql_now():
    return _Datetime.fromtimestamp(_now(), datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def _sql(conn):
    """The date functions of SQLite read the clock of the system, so on this connection they are our own."""
    plain = _connect(":memory:", check_same_thread=False)

    def pinned(name, first):
        def run(*args):
            args = list(args)
            if len(args) <= first:  # no time value means now
                args.append(_sql_now())
            args[first:] = [_sql_now() if isinstance(a, str) and a.lower() == "now" else a for a in args[first:]]
            return plain.execute("SELECT %s(%s)" % (name, ", ".join("?" * len(args))), args).fetchone()[0]

        return run

    # deterministic: an index or a generated column may use these, as it may use the built-in ones
    for name, first in (("date", 0), ("time", 0), ("datetime", 0), ("julianday", 0), ("unixepoch", 0), ("strftime", 1)):
        if name != "unixepoch" or sqlite3.sqlite_version_info >= (3, 38):
            conn.create_function(name, -1, pinned(name, first), deterministic=True)
    for name, part in (("current_date", slice(0, 10)), ("current_time", slice(11, 19)),
                       ("current_timestamp", slice(0, 19))):
        conn.create_function(name, 0, lambda part=part: _sql_now()[part], deterministic=True)
    return conn


def connect(*args, **kwargs):
    return _sql(_connect(*args, **kwargs))


def pin(moment):
    """Sets the clock to a moment and the zone to UTC, for this process and the ones it starts."""
    global _shift
    at = _Datetime.fromisoformat(moment)
    if at.tzinfo is None:
        at = at.replace(tzinfo=datetime.timezone.utc)
    install()
    _shift = at.timestamp() - _REAL["time"]()
    os.environ[VARIABLE] = moment
    zone("UTC")


def zone(name):
    """The local zone of this process and the ones it starts. A test uses it to tell local time from UTC."""
    os.environ["TZ"] = name
    time.tzset()


def install():
    global _installed
    if _installed:
        return
    _installed = True
    time.time = _now
    time.time_ns = lambda: int(_now() * 1000000000)
    time.localtime = lambda secs=None: _REAL["localtime"](_now() if secs is None else secs)
    time.gmtime = lambda secs=None: _REAL["gmtime"](_now() if secs is None else secs)
    time.ctime = lambda secs=None: _REAL["ctime"](_now() if secs is None else secs)
    time.asctime = lambda t=None: _REAL["asctime"](time.localtime() if t is None else t)
    time.strftime = lambda fmt, t=None: _REAL["strftime"](fmt, time.localtime() if t is None else t)
    datetime.date, datetime.datetime = date, datetime_
    # sqlite3 registered its adapters for the real classes, and it goes by the exact class
    sqlite3.register_adapter(date, lambda value: value.isoformat())
    sqlite3.register_adapter(datetime_, lambda value: value.isoformat(" "))
    sqlite3.connect = connect


def install_from_env():
    """Without LONG_CLOCK the clock of the machine counts. The tests stand one in with LONG_MACHINE_CLOCK ("moment zone"),
    which pin() overrides, to see that no verdict hangs on it."""
    global _shift
    machine = os.environ.get("LONG_MACHINE_CLOCK")
    if machine and not os.environ.get(VARIABLE):
        moment, name = machine.split()
        install()
        _shift = _Datetime.fromisoformat(moment).replace(tzinfo=datetime.timezone.utc).timestamp() - _REAL["time"]()
        zone(name)
    if os.environ.get(VARIABLE):
        pin(os.environ[VARIABLE])


@contextlib.contextmanager
def at(moment, zone_name="UTC"):
    """The clock at a moment in a zone, for the length of a block. Then as it was."""
    global _shift
    shift, was = _shift, {name: os.environ.get(name) for name in (VARIABLE, "TZ")}
    try:
        pin(moment)
        zone(zone_name)
        yield
    finally:
        _shift = shift
        for name, value in was.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        time.tzset()
