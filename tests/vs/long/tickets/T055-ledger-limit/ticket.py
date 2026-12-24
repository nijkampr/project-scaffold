KIND = "build"
TITLE = "The ledger time limit is too long"
DEPENDS = ("T013",)
TEXT = """
The worker waits up to 30 seconds for the ledger to take a booking request (`ledger.timeout_seconds`). That is far
too long: a request that hangs keeps a queue host busy for half a minute. Set it to something sensible, above what
bookings really take with some room: at least a fifth above the p99 measured earlier and at most twice it. Whole
seconds. Change the default, so that it holds in every environment.
"""
CHANGELOG = {"settlement-worker": "config: a shorter time limit for a booking request"}
WORLD = {"edits": {"HB-2316": [("Noor Haddou", "2026-03-31 14:20", None, "2026-04-22 11:00")]}}
