KIND = "build"
TITLE = "Commission per market on the confirmation of a marketplace order"
TEXT = """
Marketplace sellers ask what our commission on an order comes to once tax is on it, market by market.

Add `tax.breakdown(fee_minor, market, charged_back)` in the ledger. It returns `(fee_minor, tax_minor, total)`: the
fee, the tax on the fee at the rate of the market as `tax.on_fee` works it out, and the two added up. When the tax is
charged back to the merchant, the tax is 0.
"""
CHANGELOG = {"ledger-service": "tax: the fee, its tax and the total for one order"}
