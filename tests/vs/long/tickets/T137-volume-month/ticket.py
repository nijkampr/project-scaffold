KIND = "build"
TITLE = "The volume rate applies from the month after"
TEXT = """
Sales has settled how the volume discount on our fee works: what a merchant did in one month sets the rate for the
next. Add `fees.rate_volume(history, month)` to the worker. `history` maps a month as `YYYY-MM` to the volume of that
month in minor units, `month` is the month being billed, written the same way. It returns the volume of the month before
`month`, and 0 when the history has nothing for that month. The fee is then `fees.with_volume_rate(fee, that)`.
"""
CHANGELOG = {"settlement-worker": "fees: `rate_volume` gives the volume that sets the rate, the month before"}
