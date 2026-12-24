KIND = "build"
TITLE = "Settlement events should say the amount"
RULES = {"wire": "From now on a key in an event that another service reads is never renamed or removed; add a new key "
                 "beside it."}
TEXT = """
Checkout wants to show a seller the amount that was settled without asking the worker for it. Make the event say it:
`outbound.settlement_completed(job, at, amount_minor)` adds `amount_minor`, a whole number of minor units, to the body.

""" + RULES["wire"] + """ The readers are released on their own days.
"""
CHANGELOG = {"settlement-worker": "outbound: settlement.completed carries amount_minor"}
