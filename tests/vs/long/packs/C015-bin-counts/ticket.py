KIND = "case"
TITLE = "Complaints, growing"
TEXT = """
HB-2550 keeps getting longer. Can you get it sorted before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "bin counts: a case counts as its pieces, at goods in too, and what is not picked yet stays out of the stock",
    "ledger-service": "bin losses: one entry for a bin that was counted twice, at the price of the goods counted",
    "settlement-worker": "short picks: no money back for what was fetched from a second bin",
}
