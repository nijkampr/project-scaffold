KIND = "case"
TITLE = "Complaints about deliveries"
TEXT = """
HB-2530 keeps getting longer. Can you get it sorted out before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "rounds: a visit goes on the round of the van that rang, a message that is sent again is one try, and breaks count all a driver drives in a day",
    "settlement-worker": "carriers: what their office sends is what a round is paid on, also after it was paid; waiting times the same",
    "ledger-service": "costs of the rounds: every shop pays for its own stops",
}
