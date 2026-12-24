KIND = "build"
TITLE = "Close a month from the command line"
DEPENDS = ("T005",)
TEXT = """
Closing a month is still done by hand in the store. Give the person on duty two commands.

`ledger close PERIOD --by NAME` closes the month, written YYYY-MM, the way `periods.close` does, and prints
`closed PERIOD`. A month that is closed already gives `already closed` and exit status 1, and stays as it was.
`--by` may be left out: the name recorded is then `finance`, and a host can set another one in its settings.

`ledger period PERIOD` prints `open`, or `closed NAME` with the name of who closed it. A PERIOD that names no
month, like 2026-13, is a month that does not exist.
"""
CHANGELOG = {"ledger-service": "cli: `ledger close` and `ledger period` close a month and tell who closed it"}
