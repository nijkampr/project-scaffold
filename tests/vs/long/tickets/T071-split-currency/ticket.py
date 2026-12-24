KIND = "build"
TITLE = "Split bookings should say the fee currency"
TEXT = """
The bookkeeping side cannot tell in which currency the fee of a split booking is. Give the event of a booking with a
fee a new key `fee_currency`, "EUR" for every booking we publish today.

Build it as `builders.booked_split_v(entry, currency="EUR")` in the ledger: it returns the whole event of a split
booking, `fee_currency` set to `currency`. `book.book_and_publish` uses it for split bookings. An event of a booking
without a fee does not get the key.
"""
CHANGELOG = {"ledger-service": "builders: the event of a split booking names the currency of the fee"}
