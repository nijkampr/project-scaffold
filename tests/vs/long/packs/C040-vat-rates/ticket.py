KIND = "case"
TITLE = "Tax on receipts"
TEXT = """
HB-2800, the complaints about the tax on receipts keep coming in. Can you sort it before the quarter closes?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "tax on receipts: a new rate holds from its first day, and the counter and the phone desk read the same rates",
    "settlement-worker": "refunds: the tax is worked out from the money that goes back",
    "ledger-service": "tax books: a refund that is taken back gives the tax back to the shop; sales with no tax have their own box",
}
