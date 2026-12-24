KIND = "build"
TITLE = "Integrity should find bookings dated in a closed month"
TEXT = """
Finance closes a month and expects nothing to be dated in it afterwards. Nothing checks that.

`integrity.run` of the ledger gets a fourth check, `closed`: the ids of the entries whose date in
`entry_dates(entry_id, booked_on)`, `booked_on` as `YYYY-MM-DD`, falls in a month that is closed in `closed_periods`.
For each of them the run writes a warning that starts `finding check=closed`. An entry without a date is no finding,
and a store that has no `entry_dates` table has none. The other checks stay.
"""
CHANGELOG = {"ledger-service": "integrity: reports entries dated in a closed month"}
