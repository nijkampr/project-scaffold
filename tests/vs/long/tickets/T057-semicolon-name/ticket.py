KIND = "fault"
TITLE = "A seller's bank file line breaks"
TEXT = """
Finance did not get all payout files this week: for some banks the run stopped with an error instead of writing the
file. Find out what in the input does that and fix it for every bank. Whatever a shop is called, its payout must go
out: in the name that goes into a bank file, each semicolon, carriage return and line feed becomes one space. The
rest of the line and the names without these characters stay as they are.
"""
CHANGELOG = {"settlement-worker": "payout: a semicolon or a line break in a shop name no longer breaks a bank file"}
