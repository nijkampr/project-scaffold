KIND = "case"
TITLE = "Locker complaints"
TEXT = """
HB-2710, the list about the pickup lockers, keeps getting longer. Can you sort it out before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "lockers: a wall is told the time on its own clock, and an order is picked up when each of its boxes was opened",
    "settlement-worker": "lockers: one fee for an order that is taken back, and the free days start again where a parcel is moved to",
    "ledger-service": "lockers: a return that is called off is given back to the shop, and the odd cent of a share is the shop's",
}
