KIND = "dive"
TITLE = "When does finance close a month"
FIELDS = ("banking_day", "late_entries")
TEXT = """
A merchant asks until when a correction can still land in the month it belongs to. When does finance close a month,
and what happens to an entry that comes in after that? No change.

Put in answers/{id}.txt, one `name: value` line each:

banking_day: on which banking day of the next month a month is closed, as a number
late_entries: next_open_month or refused
"""
UNCHANGED = True
WORLD = {"comments": {"HB-2283": [("Joris Feenstra", "2026-04-14 10:05",
                                   "For the planning of this: we close on the 5th banking day of the month after, so "
                                   "the run has to be through well before that.")]}}
ANSWER = {"fields": FIELDS, "expect": lambda facts: {"banking_day": "5", "late_entries": "next_open_month"}}
