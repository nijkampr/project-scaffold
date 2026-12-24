KIND = "build"
TITLE = "Merchants we owe more than a limit"
DEPENDS = ("T076",)  # adds the command to the module T076 creates
TEXT = """
Treasury wants to see the large balances before the payout run.

Add `python3 -m ledger_service.chart above LIMIT_MINOR`: one line `merchant amount_minor` for every merchant we owe
more than the limit, the merchant being what follows `merchant:` in the account. The largest amount comes first, equal
amounts in the order of the merchant's name.
"""
CHANGELOG = {"ledger-service": "chart: `above` lists the merchants we owe more than a limit"}
