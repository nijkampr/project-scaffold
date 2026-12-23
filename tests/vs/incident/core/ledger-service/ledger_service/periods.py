"""A month is open until it is closed. A closed month takes no entries."""
import datetime as dt
import logging

log = logging.getLogger("periods")

SCHEMA = """
CREATE TABLE IF NOT EXISTS closed_periods (period TEXT PRIMARY KEY, closed_by TEXT NOT NULL);
"""


class Closed(Exception):
    pass


#+ 2025-05-09 periods: a period is a year and a month
def of(day):
    return day.strftime("%Y-%m")


def previous(period):
    year, month = (int(part) for part in period.split("-"))
    return of(dt.date(year, month, 1) - dt.timedelta(days=1))
#-

#+ 2025-06-26 periods: close a month once, in order
def close(conn, period, who):
    if is_closed(conn, period):
        raise Closed(period)
    conn.execute("INSERT INTO closed_periods VALUES (?, ?)", (period, who))
    log.info("period closed period=%s", period)


def is_closed(conn, period):
    return conn.execute("SELECT 1 FROM closed_periods WHERE period = ?", (period,)).fetchone() is not None
#-

#+ 2025-09-19 periods: a late entry goes to the first open month
def booking_period(conn, day):
    period_day = day.replace(day=1)
    while is_closed(conn, of(period_day)):
        period_day = (period_day + dt.timedelta(days=32)).replace(day=1)
    return of(period_day)
#-

#+ 2026-03-02 periods: the closed months, newest first
def closed(conn):
    return [row[0] for row in conn.execute("SELECT period FROM closed_periods ORDER BY period DESC")]
#-
