KIND = "build"
TITLE = "The month end run can move to the first working day"
TEXT = """
See HB-2283: somebody has to watch the month end run when the first of a month falls on a weekend. Add
`batch.due(today, settings)`, `today` being a date, which says whether the run is due that day.

As things are it is due on the day `batch.day_of_month` says. A new ledger setting `batch.first_working_day`, off
unless switched on, changes that: when it is true the run is due on the first Monday-to-Friday of the month instead,
and on no other day.
"""
CHANGELOG = {"ledger-service": "batch: the month end run can be set to the first working day of a month"}
WORLD = {"comments": {"HB-2283": [("Sander Kuipers", "2026-06-11 14:10",
                                   "The auditors do not mind which day the entries carry. Build it behind a setting and "
                                   "leave it off until finance asks.")]}}
