"""Working hours: what a shift is, when two clash, and how a week adds up."""
import re

from toolhire.errors import HireError
from toolhire.rules import dates

LONGEST = 10 * 60
BREAK_AFTER = 5 * 60 + 30
BREAK = 30


def clock(text):
    """"08:30" as minutes after midnight."""
    found = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", text.strip())
    if not found:
        raise HireError("not a time (use hours:minutes): %r" % text)
    return int(found.group(1)) * 60 + int(found.group(2))


def show_clock(minutes):
    return "%02d:%02d" % divmod(minutes, 60)


def require_sound(start, end):
    if end <= start:
        raise HireError("a shift ends after it starts")
    if end - start > LONGEST:
        raise HireError("a shift is at most %d hours" % (LONGEST // 60))


def overlap(start, end, other_start, other_end):
    """Two shifts of one day share some time. One may begin the minute the other ends."""
    return start < other_end and other_start < end


def paid_minutes(start, end):
    """A long shift has a break that is not paid."""
    length = end - start
    return length - BREAK if length > BREAK_AFTER else length


def week_of(day):
    """The Monday and the Sunday of the week a day is in."""
    monday = dates.add_days(day, -day.weekday())
    return monday, dates.add_days(monday, 6)


def show_hours(minutes):
    return "%d:%02d" % divmod(minutes, 60)
