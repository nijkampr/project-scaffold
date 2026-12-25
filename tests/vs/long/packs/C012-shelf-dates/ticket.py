KIND = "case"
TITLE = "Freshness moans"
TEXT = """
HB-2520 keeps filling up with people moaning about how fresh things were. Can you get to the bottom of it this week?
"""
SIBLING = "same fault"
CHANGELOG = {
    "settlement-worker": "near dates: the date on the pack counts, the day the parcel was left, and each pick of a line",
    "checkout-api": "order again: a line gets the promise and the mark of the day it is ordered",
    "ledger-service": "books: every credit is booked, also the second of an order; claims: one for each truck of a note",
}
