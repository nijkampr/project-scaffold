KIND = "case"
TITLE = "Delivery hours"
TEXT = """
HB-2440 keeps filling up, people are unhappy about their delivery hours and what they paid. Can you get to the bottom of it
before Monday?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "delivery slots: one booking for an order, and the places follow an area to its new hall",
    "settlement-worker": "delivery fees: the newest change of a booking counts; a second visit makes no delivery late, for fines too",
    "ledger-service": "fee books: every amount that goes back is booked, also the second one for a booking",
}
