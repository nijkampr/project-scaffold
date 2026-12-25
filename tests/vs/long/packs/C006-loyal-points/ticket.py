KIND = "case"
TITLE = "The phone list"
TEXT = """
HB-2460 is still growing. Can you sort it out before somebody has to ring all of them again?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "loyalty points: every delivery of an order gives its points, and one press of the button spends once",
    "settlement-worker": "loyalty points: a return at the door takes its points when they are there; card points and paper vouchers count their year from the day we took them over",
    "ledger-service": "points books: a shop pays for what its goods gave, not for the extra of a campaign",
}
