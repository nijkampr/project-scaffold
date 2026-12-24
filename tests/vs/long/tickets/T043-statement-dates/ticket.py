KIND = "build"
TITLE = "Entries need the day they were booked"
TEXT = """
Statements by date are coming, and an entry does not say on which day it was booked.

In the ledger, keep that in a new table `entry_dates(entry_id TEXT PRIMARY KEY, booked_on TEXT)`. Add
`statements.date_entry(conn, entry_id, day)`, with the day as `YYYY-MM-DD`. The first day stored for an entry stays:
a later call for the same entry changes nothing. The entries table stays as it is.
"""
CHANGELOG = {"ledger-service": "statements: the day an entry was booked is kept"}
