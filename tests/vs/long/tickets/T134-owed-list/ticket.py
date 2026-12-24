KIND = "build"
TITLE = "Weekly list of merchants we owe more than a limit"
DEPENDS = ("T037",)
TEXT = """
Finance wants to see every week which merchants we owe more than a given amount. Add
`ledger_service/exports/owed.py`. `rows(conn, limit_minor)` returns `(merchant, amount)` pairs for the merchants we owe
more than the limit, biggest first: the merchant as it stands after `merchant:` in the account, the amount in minor
units. `python3 -m ledger_service.exports.owed LIMIT` prints one `merchant;amount` line for each, LIMIT in minor units
too. Our own test shops are not merchants anybody has to pay, leave them out.
"""
CHANGELOG = {"ledger-service": "exports: a list of the merchants we owe more than a limit"}
