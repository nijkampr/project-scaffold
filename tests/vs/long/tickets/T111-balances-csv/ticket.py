KIND = "build"
TITLE = "Balances per account as CSV"
DEPENDS = ("T005",)
TEXT = """
Finance copies balances one account at a time with `ledger balance`. Add `ledger balances`, which prints every
account that has a line in the books, one per line as `account;amount_minor`, sorted by account name, with no
heading line above them. The amount has the natural sign of the account, the same figure `ledger balance ACCOUNT`
gives: a positive amount for cash that came in and also for money we owe a merchant. An account whose lines add up
to nothing is listed with 0.
"""
CHANGELOG = {"ledger-service": "cli: `ledger balances` prints the balance of every account"}
