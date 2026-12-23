"""The late fee of a rental that comes back after its due day."""
from toolhire.rules import dates, money


def days_late(due, returned, closed):
    """Days after the due day up to and including the day of return, closed days left out."""
    if returned <= due:
        return 0
    return sum(1 for day in dates.each(dates.add_days(due, 1), returned) if day not in closed)


def late_fee(day_cents, late_percent, grace_days, due, returned, closed):
    late = days_late(due, returned, closed)
    if late <= grace_days:
        return 0
    return money.percent(day_cents * late, late_percent)
