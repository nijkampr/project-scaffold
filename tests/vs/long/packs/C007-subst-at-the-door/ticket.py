KIND = "case"
TITLE = "Swapped items"
TEXT = """
HB-2470 is filling up with people unhappy about swapped items. Can you sort it out before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "substitutions: the choice as it was when the line was taken; a press at the door counts once, missing packs too",
    "settlement-worker": "substitutions: the difference goes by the packs that went in; money back at the door goes by the pick",
    "ledger-service": "shortage accounts: what is picked late at night is booked as well",
}
