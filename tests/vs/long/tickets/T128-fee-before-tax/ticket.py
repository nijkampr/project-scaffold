KIND = "trail"
TITLE = "Is the platform fee booked before or after tax"
TEXT = """
The dashboard should show what the company keeps of a platform fee, and two people in finance give two answers when
asked whether the tax sits inside the fee or comes on top of it. It has been asked before. Find what holds now.

Add `tax.net_fee(fee_minor, market, charged_back)` to the ledger: what the company keeps, in cents, of a fee booked
as `fee_minor`, with the tax worked out the way `tax.on_fee` does. For a charged back booking no tax is booked on the
fee, so nothing is taken off it. `tax.lines` stays as it is.
"""
CHANGELOG = {"ledger-service": "tax: what the company keeps of a platform fee"}
WORLD = {"tickets": [{
    "id": "HB-2338", "type": "question", "status": "closed", "created": "2026-06-08 09:30",
    "updated": "2026-06-11 16:05", "title": "Does the seller pay tax on top of the platform fee?",
    "body": "A marketplace seller asks why the statement shows one fee figure and no tax beside it.", "links": [2176],
    "comments": [
        ["Noor Haddou", "2026-06-08 14:20",
         "I told the seller it comes on top: they pay the fee and the tax over it, so we keep the whole fee."],
        ["Joris Feenstra", "2026-06-11 16:05",
         "Correction, that answer was wrong. The fee is booked gross and the tax is taken out of the fee line: the "
         "seller pays the fee figure and nothing more, and the tax is our share to hand over."]]}]}
