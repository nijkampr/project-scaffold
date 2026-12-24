KIND = "build"
TITLE = "Bookkeeper journal: tax lines rounded per line or per total"
DEPENDS = ("T053",)
TEXT = """
The bookkeeper wants the tax of one market at the foot of the journal, and asks whether it is rounded line by line or
once over the total. Add `bookkeeping.tax_total(entries, market)` to the ledger's `exports.bookkeeping`. `entries` are
entries as the journal takes them, the result is the tax of that market over them in cents, with the sign the tax
lines have (tax we owe is negative), and 0 when there is none. What to do about rounding has been settled already, so
follow that.
"""
CHANGELOG = {"ledger-service": "bookkeeping: the tax of a market over a set of entries"}
