KIND = "fault"
TITLE = "Nightly lock errors are back (HB-2275)"
DEPENDS = ("T015",)
TEXT = """
HB-2275: every night, events that arrive while the reconcile holds the store fail with 'database is locked'. Make the
worker handle such an event again instead of dropping it on the first try.

`consumer.handle_retrying(conn, raw, settings, received_at="", attempts=5, pause=1.0)` handles the event like
`consumer.handle` and returns what that returns. When the store is locked (`sqlite3.OperationalError`) it handles the
event again, through `reconcile.with_lock_retry`, up to `attempts` tries with `pause` seconds in between; after the
last one the error reaches the caller. `main.run` uses it for every event.
"""
CHANGELOG = {"settlement-worker": "consumer: an event that meets a locked store is handled again"}
WORLD = {"comments": {"HB-2275": [("Rowan Achterberg", "2026-05-07 09:15",
                                   "Still every night between 02:00 and 02:25. The run is as long as ever; can we "
                                   "please settle what happens to the events?")]}}
