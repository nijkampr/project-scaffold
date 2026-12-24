KIND = "build"
TITLE = "Large refunds wait for a person"
DEPENDS = ("T022", "T024")
RULES = {"refund_hold": "From now on a refund above EUR 500.00 is not carried out by itself: it waits, held, for a "
                        "manual check."}
TEXT = """
A refund of a large order went through twice last month before anybody had looked at it.

""" + RULES["refund_hold"] + """

In the worker that is `refund.reverse` on a job with an amount above 50000 minor units that it would otherwise reverse,
settled or still waiting for the morning run. It leaves the status of the job as it is, places a hold on the job with
the reason `refund-check` and no date, writes `refund held job=<id>` at INFO and returns False. A job of exactly 500.00
or less is reversed as before.
"""
CHANGELOG = {"settlement-worker": "refund: above EUR 500.00 a reversal is held for a manual check"}
