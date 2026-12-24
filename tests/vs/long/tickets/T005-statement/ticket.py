KIND = "build"
TITLE = "Merchant statement from the command line"
TEXT = """
Sellers ask for their statement and somebody queries the store by hand every time. Add
`ledger statement MERCHANT`: one line per booking of that merchant, in booking order, as
`entry_id;amount_minor;balance_minor`. The amount is positive for money the seller gets and negative for money
taken back. `--opening N` starts the balance at N instead of 0.
"""
CHANGELOG = {"ledger-service": "cli: `ledger statement` prints the statement of a merchant"}
