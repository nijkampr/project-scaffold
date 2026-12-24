KIND = "build"
TITLE = "Totals per bank for finance"
TEXT = """
Finance wants to see what a payout run comes to before the files go out. Start a new module for payout commands,
`python3 -m settlement_worker.payout_cli`, with `main(argv=None, conn=None, out=sys.stdout)` that returns the exit
status, like the other command line of the worker.

`run-report [BANK:MERCHANT:AMOUNT ...]` (amounts in cents) prints one line `bank count total_minor` for each bank that
occurs, in the order of the bank names; with none given it has nothing to list.

`bank NAME` prints one line `name line_format` for one of our banks: kadebank is `fixed`, leiebank `labelled`,
noordbank `semicolon`, polderbank `comma`.
"""
CHANGELOG = {"settlement-worker": "payout_cli: totals of a run per bank, and the line format of a bank"}
WORLD = {"edits": {"HB-2318": [("Tomas Brandsma", "2026-04-02 09:40", None, "2026-04-23 10:00")]}}
