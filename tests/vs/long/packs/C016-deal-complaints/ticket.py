KIND = "case"
TITLE = "Complaints"
TEXT = """
HB-2560 has been filling up all week and the phone does not stop. Can you sort it out before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "deals: an order keeps the deals of the day it was placed; a code stays with its order, gifts the same",
    "settlement-worker": "deals: a buy-more line pays back what did not come; a claim goes under the hall that packed",
    "ledger-service": "deal books: the account of an order is what its last message says",
}
