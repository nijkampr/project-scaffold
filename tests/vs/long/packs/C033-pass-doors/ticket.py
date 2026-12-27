KIND = "case"
TITLE = "Complaints about free delivery"
TEXT = """
HB-2730, the list of complaints about free delivery keeps growing: customers, shops and finance. Can you sort it out?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "passes: a pass counts for an order by the day it was placed, and a pass bought in the basket gives that fee back",
    "settlement-worker": "passes: a paid button charge settles the failed renewal, and a cancel gives back every paid period",
    "ledger-service": "pass shares: a household member counts for the shop, and a called off order gets no share",
}
