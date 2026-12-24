KIND = "build"
TITLE = "Tax return for June per market"
DEPENDS = ("T053",)
TEXT = """
Finance files the return for June in the first week of July: per market, the tax we booked, in whole units. Add
`return_units(found)` to `ledger_service/exports/tax_report.py`. `found` is what `per_market` returns, in minor units.
The result has the same markets, each amount in whole units and cut toward zero: 199 becomes 1 and -150 becomes -1.
"""
CHANGELOG = {"ledger-service": "tax report: `return_units` gives the whole units of the return per market"}
