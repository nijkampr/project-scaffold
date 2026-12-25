KIND = "case"
TITLE = "Tip complaints"
TEXT = """
HB-2480 is filling up with people unhappy about the tips, on both sides of the door. Can you sort it out before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "tips: what was tapped last counts, also when it comes in first; an order stays with the driver who brought it first",
    "settlement-worker": "tips: a payout waits until the tip can no longer change, and a card pays once for an order",
    "ledger-service": "tip statements: what was booked too late for its Monday goes on the next, for the drivers and the jars",
}
