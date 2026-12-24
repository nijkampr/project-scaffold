KIND = "fault"
TITLE = "A held settlement was paid anyway"
DEPENDS = ("T024",)
TEXT = """
A seller was paid for an order that duty had put on hold by hand the same day. Look at prod: it was not the only one.

Holds are written down and nothing acts on them. Make both `settle.complete` and the run of `deferred.run` leave a held
job unsettled and write `settlement skipped job=<id> reason=held` at INFO; `settle.complete` then returns False. Once
the hold is released, the next booking or the next run settles the job.
"""
CHANGELOG = {"settlement-worker": "settle, deferred: a held job is not settled until the hold is released"}
