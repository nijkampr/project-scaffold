KIND = "build"
TITLE = "Fee income of June for finance"
DEPENDS = ("T100",)
TEXT = """
Finance wants to know what June brought in. Add `income(rows)` to `settlement_worker.fees`. A row is
`(method, amount_minor, signed_on)`, one per settlement, with `signed_on` the day the merchant's contract was signed
(`YYYY-MM-DD`). It returns what we keep of all of them together, in minor units: each settlement is charged as its own
contract has it, and never more than its own amount. No volume rate goes into it.
"""
CHANGELOG = {"settlement-worker": "fees: `income` adds up what we keep of a list of settlements"}
