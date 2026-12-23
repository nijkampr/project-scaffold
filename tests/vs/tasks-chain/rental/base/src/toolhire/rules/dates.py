"""Dates are typed and stored as year-month-day."""
import datetime

from toolhire.errors import HireError


def parse(text):
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise HireError("not a date (use year-month-day): %r" % text)


def add_days(day, days):
    return day + datetime.timedelta(days=days)


def each(first, last):
    """Every day from first up to and including last."""
    day = first
    while day <= last:
        yield day
        day = add_days(day, 1)
