"""Calendar dates, written YYYY-MM-DD.

The shop never asks the computer what day it is: every date is given by the
caller.
"""
import re
from datetime import date, timedelta

from .errors import ShopError

_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def _as_date(text):
    if not isinstance(text, str) or _DATE.match(text) is None:
        raise ShopError("not a date (YYYY-MM-DD): %r" % (text,))
    try:
        return date(int(text[:4]), int(text[5:7]), int(text[8:]))
    except ValueError:
        raise ShopError("no such date: %s" % text)


def check(text):
    """Return the text when it is a real date."""
    _as_date(text)
    return text


def add_days(text, days):
    """The date a number of days after the given one."""
    return (_as_date(text) + timedelta(days=days)).isoformat()


def days_between(start, end):
    """Whole days from start to end, negative when end is earlier."""
    return (_as_date(end) - _as_date(start)).days


def check_range(start, end):
    """Check both ends of a period and that they are in order."""
    check(start)
    check(end)
    if end < start:
        raise ShopError("period ends before it starts: %s to %s" % (start, end))
    return start, end
