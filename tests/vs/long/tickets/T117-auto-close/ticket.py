KIND = "build"
TITLE = "Close the month automatically"
DEPENDS = ("T043", "T049")
TEXT = """
Nobody wants to close months by hand. Add `periods.auto_close(conn, today)`, `today` being a date, for a run once a
day. On the day of the month on which finance closes a month, it closes the month before, with `system` as the one who
closed it, records that in a new table `period_runs(period, ran_on)` with `ran_on` as YYYY-MM-DD, and returns the
period, written YYYY-MM. On any other day it does nothing and returns None. A month that is closed already is left
alone, and that gives None too.

When the ledger counts days it counts Monday to Friday only.
"""
CHANGELOG = {"ledger-service": "periods: the month before is closed on finance's closing day"}
