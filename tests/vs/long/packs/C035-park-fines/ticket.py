KIND = "case"
TITLE = "Parking fines"
TEXT = """
HB-2750 has been filling up with complaints about the parking fines. Can you get it sorted before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "parking fines: a spare van gets a line of its own for the round; a permit counts from the town's decision",
    "settlement-worker": "parking fines: the carrier of the round pays; zone passes the same; the fourteen days run from the date on the notice",
    "ledger-service": "parking fines: a lowered fine comes down to what the town left of it",
}
