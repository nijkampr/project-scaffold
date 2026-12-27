KIND = "case"
TITLE = "Bonus complaints"
TEXT = """
HB-2770 has been filling up, people in the halls are not happy about what they got. Can you sort it out?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "handhelds: a pick counts in the zone the picker was in; a door report goes to who picked the line",
    "settlement-worker": "piece bonus: the ceiling is applied after what was reported; HR contracts decide who is paid; "
                         "thank-you points to who picked the line",
    "ledger-service": "piece books: a statement has the whole week, Sunday too",
}
