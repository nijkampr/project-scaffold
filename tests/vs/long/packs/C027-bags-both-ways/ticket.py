KIND = "case"
TITLE = "Bag complaints"
TEXT = """
HB-2670 keeps getting longer and it is all about the bags. Can you get to the bottom of it before Monday?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "bag charges: a cancelled order owes nothing; a scan that is sent again is one hand-in",
    "settlement-worker": "bag credits: every bag a customer has had and hands back is paid; the levy goes by the day at the door; a torn bag sent again counts once",
    "ledger-service": "bag books: every bag that is not a cool bag is sold, in the books of the hall that packed it",
}
