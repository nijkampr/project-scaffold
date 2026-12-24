KIND = "build"
TITLE = "Payout reserve preview"
DEPENDS = ("T002",)
TEXT = """
Finance wants those reserve numbers now. Add `worker reserve MARKET AMOUNT_MINOR [AMOUNT_MINOR ...]`: one
`amount_minor reserve_minor` line per amount, in the order given. Percentages, rounding and the floor are as
finance settled them earlier.
"""
CHANGELOG = {"settlement-worker": "cli: `worker reserve` previews the payout reserve"}
