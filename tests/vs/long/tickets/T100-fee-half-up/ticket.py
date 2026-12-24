KIND = "build"
TITLE = "New contracts from June round half up"
DEPENDS = ("T027",)
CHANGES = {"fee_down": "From now on a fee on a contract signed on or after 1 June 2026 is rounded half up; older "
                       "contracts and everything without a contract date are still rounded down."}
TEXT = """
Legal signed off the new merchant contract, and it rounds our fee differently. So the rounding rule changes.

""" + CHANGES["fee_down"] + """

Add `fees.for_contract(method, amount_minor, signed_on)`: the fee of `fees.fee_for`, same rates per method, rounded
by that rule. `signed_on` is the day the contract was signed as "YYYY-MM-DD", or None when there is no contract date.
`fees.fee_for` itself knows no contract and stays as it is.
"""
CHANGELOG = {"settlement-worker": "fees: the fee of a contract signed from 1 June 2026 is rounded half up"}
