KIND = "build"
TITLE = "Refunds waiting for a person, listed"
DEPENDS = ("T030", "T085")  # adds the command to the module T085 creates
TEXT = """
Support has no way to see which refunds sit waiting for somebody to look at them.

Add `python3 -m settlement_worker.ops_cli waiting-refunds`: the ids of the jobs with an open hold whose reason is
`refund-check`, one per line, sorted.
"""
CHANGELOG = {"settlement-worker": "ops: `waiting-refunds` lists the jobs whose refund waits for a check"}
