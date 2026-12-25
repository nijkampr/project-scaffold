KIND = "case"
TITLE = "Plan complaints"
TEXT = """
HB-2500, members keep writing about their delivery plans and finance has joined in. Can you get to the bottom of it?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "delivery plans: a second van is no second delivery, and the last tap of a member counts, whatever arrives last",
    "settlement-worker": "delivery plans: no new charge while the bank still has one; a refund is a share of the days of its period, gifts too",
    "ledger-service": "delivery plans: a period that is over has in the books what was paid",
}
