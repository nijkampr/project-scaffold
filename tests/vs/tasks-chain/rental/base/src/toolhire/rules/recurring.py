"""Chores that come back: every so many days, weeks or months."""
import calendar

from toolhire.errors import HireError
from toolhire.rules import dates

EVERY = ("once", "daily", "weekly", "monthly", "yearly")


def following(day, every):
    """The next time after `day`, or None for a chore that is done once."""
    if every not in EVERY:
        raise HireError("how often: one of %s" % ", ".join(EVERY))
    if every == "once":
        return None
    if every == "daily":
        return dates.add_days(day, 1)
    if every == "weekly":
        return dates.add_days(day, 7)
    months = 1 if every == "monthly" else 12
    year, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + year, month + 1
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))
