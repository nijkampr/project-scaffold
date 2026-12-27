KIND = "case"
TITLE = "Shelf labels and the till"
TEXT = """
HB-2700 keeps growing. Shoppers say one thing is on the shelf and another on the receipt, can you sort it out before Monday?
"""
SIBLING = "same fault"
CHANGELOG = {
    "settlement-worker": "shelf labels: a tag holds a price from its own hour, a missed message is failed and never brings an older price back; the app the same; what lanes took above the tag goes back",
    "checkout-api": "checkout: a multi-buy takes the group price, and of two prices with one start the one entered last",
    "ledger-service": "label books: a price for a shop is charged once, and what was charged twice is given back",
}
