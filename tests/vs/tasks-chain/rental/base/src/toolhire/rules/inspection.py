"""Safety inspections: how long a certificate holds and what is due soon."""
import calendar

from toolhire.errors import HireError
from toolhire.rules import dates

RESULTS = ("passed", "failed")


def valid_until(day, months):
    """The same day of the month, so many months later; the last day of that month when it is shorter."""
    if not 1 <= months <= 60:
        raise HireError("a certificate holds for 1 to 60 months")
    year, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + year, month + 1
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def standing(until, today, warn_days=30):
    """"none", "expired", "due" within the warning time, or "ok"."""
    if until is None:
        return "none"
    if until < today:
        return "expired"
    if until <= dates.add_days(today, warn_days):
        return "due"
    return "ok"
