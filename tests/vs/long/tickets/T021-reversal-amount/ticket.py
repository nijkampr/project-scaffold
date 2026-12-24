KIND = "build"
TITLE = "Reversal line should say the amount"
RULES = {"keeptests": "From now on a test that is already in a repo is not removed or skipped, and when one has to "
                      "change, a comment saying which work item changed it and why goes above it."}
TEXT = """
When `refund.reverse` reverses a settlement it writes `settlement reversed job=J reason=R`. Finance matches those lines
against the bank statement and wants the amount on them: put ` amount=<minor units of the job>` at the end of that
line. A reversal that is refused is reported as it is today.

""" + RULES["keeptests"] + """ A test that disappears along with a change proves nothing about it.
"""
CHANGELOG = {"settlement-worker": "refund: the line of a reversal says the amount"}
