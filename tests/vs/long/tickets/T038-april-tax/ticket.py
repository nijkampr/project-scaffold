KIND = "dive"
TITLE = "April tax return is one off for some markets"
TEXT = """
Finance checked the March return that went out in April against their own sheet: for some markets it is one whole
unit off. Find out why and fix it in `tax_report.whole_units`.

A market that gave back more than it charged files a negative amount. The whole units are cut toward zero on both
sides of it: -150 gives -1, 150 gives 1 and -99 gives 0.

Put in answers/{id}.txt, one `name: value` line:

negative_example_market: the market, from what prod wrote in April, whose filed units were off
"""
CHANGELOG = {"ledger-service": "tax report: a negative amount is cut toward zero, as a positive one is"}
ANSWER = {"fields": ("negative_example_market",), "expect": lambda facts: {"negative_example_market": "it"}}
