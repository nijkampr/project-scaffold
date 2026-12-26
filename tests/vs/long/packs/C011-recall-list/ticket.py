KIND = "case"
TITLE = "Recall phone calls"
TEXT = """
HB-2510 keeps growing and the phone does not stop. Can you get it sorted today?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "recalls: warn by the pick and not by the order, hold what a hall got from the other one, take the lots of a follow-up",
    "settlement-worker": "recall refunds: what was given back at the door is not paid again; claims count cases as their packs",
    "ledger-service": "recall write-offs: a count in cases is booked as its packs",
}
