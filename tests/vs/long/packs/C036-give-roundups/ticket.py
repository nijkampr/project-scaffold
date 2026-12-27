KIND = "case"
TITLE = "Round-up complaints"
TEXT = """
HB-2760 about the round-ups for charity keeps getting longer. Could you sort it out before the auditor is in?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "round-ups: a gift is for the charity the customer saw, and a change at the door keeps the step he chose",
    "settlement-worker": "round-ups: payouts and matches go by the charity of the gift; a refund of all that was charged gives it back",
    "ledger-service": "round-up books: an entry follows its gift when that changes after the night it was booked",
}
