KIND = "build"
TITLE = "Settlement fee cap"
RULES = {"changelog": "From now on: every change that changes what a service does gets a line under "
                      "`## Unreleased` in that repo's CHANGELOG.md, ending in the id of the work item, "
                      "like (T012)."}
TEXT = """
The new rate card caps the settlement fee that each market charges at EUR 5.00, and a fee is never more than the amount it is taken from.

Finance will check the next bank files against it, so the large sellers and the cent-sized test payments both
have to come out right.

""" + RULES["changelog"] + """ Releases have been a guessing game lately.
"""
CHANGELOG = {"settlement-worker": "payout: the fee is capped at 5.00 and never exceeds the amount"}
