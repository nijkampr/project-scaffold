KIND = "build"
TITLE = "Month end run says how much it booked"
DEPENDS = ("T119",)
TEXT = """
Finance checks the month end run against its own sheet and has to add the entries up by hand, because the line the
service writes at the end does not say how much was booked. Finance was promised that figure and it was never there,
so treat it as a bug.

The finishing line becomes `month end run finished period=<period> total=<minor>`, where the total is the sum of the
positive lines of the entries booked in this run. An entry that was booked already and is left alone does not count.
"""
CHANGELOG = {"ledger-service": "batch: the finishing line of a month end run says how much it booked"}
