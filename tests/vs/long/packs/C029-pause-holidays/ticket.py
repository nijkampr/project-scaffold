KIND = "case"
TITLE = "Holiday pauses"
TEXT = """
HB-2690 is the list on the holiday pauses, and people are still phoning about it. Can you get it sorted before Tuesday?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "holiday pauses: the new screen's first day back is not a day away; orders for whoever is home again",
    "settlement-worker": "holiday pauses: the fee follows the delivery day, a called off pause frees no other, the basket is held as it is",
    "ledger-service": "holiday pauses: every fee that went back is booked, also for a customer who had one back before",
}
