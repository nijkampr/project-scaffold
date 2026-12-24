KIND = "build"
TITLE = "Show what the company keeps of a settlement"
DEPENDS = ("T010",)
RULES = {"fee_down": "From now on a fee the company keeps is rounded down to a whole cent, in the merchant's favour."}
TEXT = """
Account managers are asked what a merchant gets out of one settlement. Add `worker fee METHOD AMOUNT_MINOR`: it prints
one line, `fee_minor net_minor`, the fee we keep and what is left for the merchant. The fee is that of `fees.capped`,
then the volume rate of `fees.with_volume_rate` for `--volume N`, the merchant's volume in minor units, 0 when it is
not given.

""" + RULES["fee_down"] + """ That is what the contracts say.
"""
CHANGELOG = {"settlement-worker": "cli: `worker fee` shows the fee and the net of an amount"}
