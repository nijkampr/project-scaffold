KIND = "build"
TITLE = "The reserve move carries the month's volume"
TEXT = """
The settlement worker wants to show why an amount was kept back, so the ledger has to tell it what the month's volume
was. Add `reserve.move_event(merchant, value, volume_minor)` beside `reserve.move`. It returns the event

{"type": "reserve.moved", "event_id": "rm-<merchant>", "merchant": merchant, "amount_minor": value,
 "volume_minor": volume_minor}

and None when value is 0, as `move` then has no lines either.
"""
CHANGELOG = {"ledger-service": "reserve: a reserve move can be told as an event that carries the month's volume"}
