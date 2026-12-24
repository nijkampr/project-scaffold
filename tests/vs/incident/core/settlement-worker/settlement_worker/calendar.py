"""Working days. Banks move nothing at the weekend or on the days below."""
import datetime as dt

#+ 2025-04-23 calendar: the days banks are closed
CLOSED = {"2025-04-18", "2025-04-21", "2025-05-01", "2025-12-25", "2025-12-26", "2026-01-01", "2026-04-03",
          "2026-04-06"}


def is_banking_day(day):
    return day.weekday() < 5 and day.isoformat() not in CLOSED
#-

#+ 2025-05-02 calendar: the next day money can move
def next_banking_day(day):
    day += dt.timedelta(days=1)
    while not is_banking_day(day):
        day += dt.timedelta(days=1)
    return day
#-

#+ 2025-10-09 calendar: count banking days between two dates
def banking_days_between(first, last):
    count, day = 0, first
    while day < last:
        day += dt.timedelta(days=1)
        count += is_banking_day(day)
    return count
#-
