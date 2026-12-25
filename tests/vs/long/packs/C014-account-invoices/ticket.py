KIND = "case"
TITLE = "Account customers"
TEXT = """
HB-2540 has grown again, and finance closes the period next week. Can you sort it out before then?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "account orders: a delivery gets the price agreed for its day, also when the next one is entered already",
    "settlement-worker": "invoices and payments: every delivery is invoiced once, a transfer is taken once and pays what it names; cards the same",
    "ledger-service": "account books: every invoice is booked, also the second one of a month",
}
