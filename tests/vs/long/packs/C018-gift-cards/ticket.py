KIND = "case"
TITLE = "Gift card grumbles"
TEXT = """
HB-2580 has filled up with people who are unhappy about their gift cards, and finance has joined in. Can you sort it out?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "gift cards: a shop code means the shop card, at the checkout and for money put on; an order that is called off gives back every card",
    "settlement-worker": "gift cards: what a driver reports late still goes back; a card runs out a year after money was last put on it",
    "ledger-service": "gift card books: a card that was paid for is booked at what it holds",
}
