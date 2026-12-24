KIND = "build"
TITLE = "New merchants wait before their first settlement"
TEXT = """
Before the ledger is asked to book anything for a new shop, we want to be able to say from which day its money may
move. Add `ledger_client.first_settlement_day(first_seen, settings, job=None)`. `first_seen` is a date as
`YYYY-MM-DD`, and the result is that of `holds.new_merchant_until` with the number of days in the setting
`holds.new_merchant_days`, 3 where the settings do not have it. When a job is passed, the service writes the line
`first settlement after day=<day> job=<job>`.
"""
CHANGELOG = {"settlement-worker": "ledger: the first settlement day of a new merchant"}
WORLD = {"edits": {"HB-2320": [("Mirela Dobre", "2026-04-08 11:20", None, "2026-04-29 10:00")]}}
