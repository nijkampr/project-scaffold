KIND = "build"
TITLE = "Total of a merchant's jobs per status"
DEPENDS = ("T003", "T010")
RULES = {"money": "From now on money is whole minor units all the way through: no float and no `/` on an amount, and "
                  "the shares of an amount add up to it exactly."}
TEXT = """
Account managers want to see where a merchant's money is. Add `worker totals MERCHANT`: one line per job status that
merchant has, statuses in alphabetical order, each line `status amount_minor share_basis_points`. The share is the
status's part of the merchant's total in basis points, and the shares of the lines add to exactly 10000: round each
down, then hand the points left over to the largest remainders, one each, a tie going to the status that comes first
in the alphabet. For a merchant without jobs there are no status lines.

""" + RULES["money"] + """ Finance adds these columns up and sends back anything that is one off.
"""
CHANGELOG = {"settlement-worker": "cli: `worker totals MERCHANT` shows amount and share per status"}
