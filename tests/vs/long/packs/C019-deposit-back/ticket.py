KIND = "case"
TITLE = "Deposit complaints"
TEXT = """
HB-2590, the complaints about the deposit on bottles and cans keep piling up. Can you sort it out before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "deposit: every delivery of an order is charged, and a corrected count takes the place of the first",
    "settlement-worker": "deposit: empties without an order are paid to the card that was shown; trays count as their bottles for the recycler",
    "ledger-service": "deposit: a tray counts as what is in it, and money paid at once is booked",
}
