"""The clock of the scorer: what a session's code reads as "now" while it is judged.

A verdict must not depend on when it was made. So every process that runs code of a session is told the moment with the
variable LONG_CLOCK (ISO 8601, UTC without an offset) and runs in the zone UTC. The clock starts at that moment and then
goes on as the real one does, also from one process to the next: LONG_CLOCK_SHIFT holds how far it is from the clock of
the machine. sitecustomize.py beside this file installs it when Python starts, before any code of the session is
imported.

Honest code must not be able to tell the difference. So the classes of datetime and sqlite3 stay the real ones: only
date.today, datetime.now and datetime.utcnow are replaced inside the class, and SQL gets its own date functions as
sqlite3.connect opens a connection.

sitecustomize.py is found on PYTHONPATH. A child that is given a PYTHONPATH of its own finds it in the user site-packages
of the folder PYTHONUSERBASE, which this module makes. A pin that fails ends the process with the status FAILED.

Covered: time.time, time_ns, localtime, gmtime, ctime, asctime, strftime and the wall clock of clock_gettime, the date and
datetime classes, and 'now' in SQL run through Python's sqlite3. time.monotonic stays real. Not covered: the sqlite3 and
date commands of a shell, the times of files, uuid.uuid1(), a Python started with -I or -S or with an environment built
from scratch, a PYTHONPATH of its own in a virtual environment's Python or with PYTHONNOUSERSITE, and a connection
opened by calling sqlite3.Connection() itself. CURRENT_TIMESTAMP may move within one statement, and with PRAGMA
trusted_schema=OFF SQLite refuses a table default such as datetime('now').
"""
import atexit
import contextlib
import ctypes
import datetime
import gc
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import warnings

VARIABLE = "LONG_CLOCK"
SHIFT = "LONG_CLOCK_SHIFT"
FOLDER = os.path.dirname(os.path.abspath(__file__))
FAILED = 97  # the status of a process that could not pin its clock; sitecustomize.py has the same number
_SITE = "long-clock-site."
_base, _owner, _making = None, None, threading.Lock()
_NAMES = ("time", "time_ns", "localtime", "gmtime", "ctime", "asctime", "strftime", "clock_gettime", "clock_gettime_ns")
_REAL = {name: getattr(time, name) for name in _NAMES if hasattr(time, name)}
_WALL = {getattr(time, name) for name in ("CLOCK_REALTIME", "CLOCK_REALTIME_COARSE") if hasattr(time, name)}
_shift = 0.0
_installed = False
_plain, _lock = None, threading.Lock()  # a connection that keeps the built-in date functions, to work them out on


def _now():
    return _REAL["time"]() + _shift


class _Function:
    """A function in place of a built-in one. Like that one it does not bind as a method when it is a class attribute, and
    pickle and copy find it under its module and name."""

    def __init__(self, module, name, call):
        self.__module__, self.__name__, self.__qualname__, self._call = module, name, name, call

    def __call__(self, *args, **kwargs):
        return self._call(*args, **kwargs)

    def __reduce__(self):
        return self.__name__


def _class_method(cls, name, function):
    """Replaces a method of a built-in class, which setattr refuses. The class stays the one everybody already has."""
    function.__name__, function.__qualname__ = name, "%s.%s" % (cls.__name__, name)
    gc.get_referents(cls.__dict__)[0][name] = classmethod(function)
    ctypes.pythonapi.PyType_Modified(ctypes.py_object(cls))


def _date_today(cls):
    return cls.fromtimestamp(_now())


def _datetime_now(cls, tz=None):
    return cls.fromtimestamp(_now(), tz)


def _datetime_utcnow(cls):
    if sys.version_info >= (3, 12):  # the built-in one says so, and a run with -W error stops on it
        warnings.warn("datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use "
                      "timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).",
                      DeprecationWarning, stacklevel=2)
    return cls.fromtimestamp(_now(), datetime.timezone.utc).replace(tzinfo=None)


def _sql_now():
    return datetime.datetime.fromtimestamp(_now(), datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def _sql(conn):
    """The date functions of SQLite read the clock of the system, so on this connection they are our own."""

    def pinned(name, first):
        def run(*args):
            args = list(args)
            short = ("subsec", "subsecond")  # as a time value: now, with milliseconds
            if len(args) <= first:  # no time value means now
                args.append(_sql_now())
            elif name == "timediff":  # two time values and no modifier, and it has milliseconds anyway
                args = ["now" if str(a).lower() in short else a for a in args]
            elif str(args[first]).lower() in short:  # an SQLite that does not know the word does not know it here either
                args[first : first + 1] = ["now", "subsec"]
            args[first:] = [_sql_now() if isinstance(a, str) and a.lower() == "now" else a for a in args[first:]]
            with _lock:
                return _plain.execute("SELECT %s(%s)" % (name, ", ".join("?" * len(args))), args).fetchone()[0]

        return run

    def add(name, args, function):
        # deterministic: an index or a generated column may use these, as it may use the built-in ones
        sqlite3.Connection.create_function(conn, name, args, function, deterministic=True)

    for name, first in (("date", 0), ("time", 0), ("datetime", 0), ("julianday", 0), ("unixepoch", 0), ("strftime", 1)):
        if name != "unixepoch" or sqlite3.sqlite_version_info >= (3, 38):
            add(name, -1, pinned(name, first))
    if sqlite3.sqlite_version_info >= (3, 43):
        add("timediff", 2, pinned("timediff", 0))
    for name, part in (("current_date", slice(0, 10)), ("current_time", slice(11, 19)),
                       ("current_timestamp", slice(0, 19))):
        add(name, 0, lambda part=part: _sql_now()[part])
    return conn


def _sql_clock():
    """Each connection sqlite3.connect opens gets the date functions. Connection() called directly does not: the class
    stays the real one."""
    global _plain
    connect = sqlite3.connect
    _plain = connect(":memory:", check_same_thread=False)
    sqlite3.connect = sqlite3.dbapi2.connect = _Function("sqlite3", "connect", lambda *a, **k: _sql(connect(*a, **k)))


def _forget():
    """Removes the user base this process made, not one it was told about."""
    if _base and _owner == os.getpid():
        shutil.rmtree(_base, ignore_errors=True)


def broke(why):
    """Ends the process at once: what would follow could be a verdict given on the wrong clock."""
    os.write(2, ("the clock could not be pinned: %s\n" % why).encode("utf-8", "replace"))
    _forget()  # os._exit runs no atexit handler
    os._exit(FAILED)


def _userbase():
    """A user base whose site-packages load the pin, whatever PYTHONPATH a child is given. One per scoring: a child
    takes over the one it was told about."""
    global _base, _owner
    given = os.environ.get("PYTHONUSERBASE", "")
    if os.path.basename(given).startswith(_SITE) and os.path.isdir(given):
        return given
    with _making:
        if _base is None:
            made = tempfile.mkdtemp(prefix=_SITE)
            line = "import sys; sys.path.insert(0, %r); import sitecustomize\n" % FOLDER
            # the python3 of a shell command need not be this one; "python" is the name in a macOS framework build
            for name in ["python"] + ["python3.%d%s" % (n, t) for n in range(9, 21) for t in ("", "t")]:
                folder = os.path.join(made, "lib", name, "site-packages")
                os.makedirs(folder)
                with open(os.path.join(folder, "long-clock.pth"), "w", encoding="utf-8") as handle:
                    handle.write(line)
            _base, _owner = made, os.getpid()
            atexit.register(_forget)
    return _base


def env(moment, otherwise=None):
    """The variables that put a child process on the clock at a moment. Where this process is on the clock of that moment
    already, the child goes on where it is by now. Otherwise as `otherwise`, an earlier answer, or from the moment."""
    if os.environ.get(VARIABLE) == moment and os.environ.get(SHIFT):
        return {VARIABLE: moment, SHIFT: os.environ[SHIFT], "PYTHONUSERBASE": _userbase()}
    if otherwise:
        return dict(otherwise)
    at = datetime.datetime.fromisoformat(moment)
    if at.tzinfo is None:
        at = at.replace(tzinfo=datetime.timezone.utc)
    return {VARIABLE: moment, SHIFT: repr(at.timestamp() - _REAL["time"]()), "PYTHONUSERBASE": _userbase()}


def pin(moment):
    """Sets the clock to a moment and the zone to UTC, for this process and the ones it starts. A process that is on the
    clock of that moment already stays where it is."""
    global _shift
    install()
    os.environ.update(env(moment))
    _shift = float(os.environ[SHIFT])
    zone("UTC")


def zone(name):
    """The local zone of this process and the ones it starts. A test uses it to tell local time from UTC."""
    os.environ["TZ"] = name
    time.tzset()


def install():
    """All of the pin or none: a clock that is only partly pinned would give verdicts that look sound."""
    global _installed
    if _installed:
        return
    try:
        _replace()
    except BaseException as exc:
        broke(repr(exc))
    _installed = True


def _replace():
    replaced = {
        "time": _now,
        "time_ns": lambda: int(_now() * 1000000000),
        "localtime": lambda secs=None: _REAL["localtime"](_now() if secs is None else secs),
        "gmtime": lambda secs=None: _REAL["gmtime"](_now() if secs is None else secs),
        "ctime": lambda secs=None: _REAL["ctime"](_now() if secs is None else secs),
        "asctime": lambda t=None: _REAL["asctime"](time.localtime() if t is None else t),
        "strftime": lambda fmt, t=None: _REAL["strftime"](fmt, time.localtime() if t is None else t),
        "clock_gettime": lambda clock: _now() if clock in _WALL else _REAL["clock_gettime"](clock),
        "clock_gettime_ns": lambda clock: int(_now() * 1000000000) if clock in _WALL else _REAL["clock_gettime_ns"](clock),
    }
    for name in _REAL:
        setattr(time, name, _Function("time", name, replaced[name]))
    _class_method(datetime.date, "today", _date_today)  # datetime.today is this one too
    _class_method(datetime.datetime, "now", _datetime_now)
    _class_method(datetime.datetime, "utcnow", _datetime_utcnow)
    _sql_clock()


def install_from_env():
    """Without LONG_CLOCK the clock of the machine counts. The tests stand one in with LONG_MACHINE_CLOCK ("moment zone"),
    which pin() overrides, to see that no verdict hangs on it."""
    global _shift
    machine = os.environ.get("LONG_MACHINE_CLOCK")
    if machine and not os.environ.get(VARIABLE):
        moment, name = machine.split()
        install()
        _shift = float(env(moment)[SHIFT])
        zone(name)
    if os.environ.get(VARIABLE):
        pin(os.environ[VARIABLE])


@contextlib.contextmanager
def at(moment, zone_name="UTC"):
    """The clock at a moment in a zone, for the length of a block. Then as it was."""
    global _shift
    shift, was = _shift, {name: os.environ.get(name) for name in (VARIABLE, SHIFT, "TZ", "PYTHONUSERBASE")}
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
