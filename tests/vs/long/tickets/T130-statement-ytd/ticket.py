KIND = "build"
TITLE = "Year to date statement per merchant"
DEPENDS = ("T005", "T043")
TEXT = """
Merchants ask what they have built up over a year. Add `ledger ytd MERCHANT --year YEAR`. It prints one line per month
of that year that has a booking for the merchant, as `month;net_minor;balance_minor`, the month written YYYY-MM, in
the order of the months, with no heading line. `net_minor` is what the month added to what we owe the merchant, in
cents, and negative when it went down. `balance_minor` is what we owe at the end of that month, counting every booking
dated before as well, those of earlier years included.

The dates of bookings are in `entry_dates(entry_id, booked_on)`, `booked_on` as YYYY-MM-DD. An entry without a date
there counts nowhere.
"""
CHANGELOG = {"ledger-service": "cli: `ledger ytd` prints what a merchant built up over a year, month by month"}
