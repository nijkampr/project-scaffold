KIND = "build"
TITLE = "A hold until a day still holds on that day"
DEPENDS = ("T011",)
RULES = {"settings": "From now on a new setting gets its default in that repo's `config/base.json` under a name like "
                     "`area.name`; environment files only override."}
TEXT = """
A seller was told "held until 10 April" and the hold was gone on the morning of the 10th. A date on a hold includes that
day: `holds.release_due(conn, today)` releases it from the next day only, returns the jobs it releases, each of them
once, and says so for each in an INFO line that begins `hold released`. A released hold is marked: its reason becomes
`released:` followed by the reason it had, and `holds.held` is False for it from then on.

Also: how many banking days a new merchant waits, 3 today, becomes a setting, `holds.new_merchant_days`, which
`holds.new_merchant_until(first_seen, days=None)` uses when no number of days is given.

And so that it is settled: a hold that a person places by hand carries the reason `manual`.

""" + RULES["settings"] + """ Whoever runs a host reads that file to see what can be turned.
"""
CHANGELOG = {"settlement-worker": "holds: a date includes its day, a released hold is marked; new_merchant_days setting"}
