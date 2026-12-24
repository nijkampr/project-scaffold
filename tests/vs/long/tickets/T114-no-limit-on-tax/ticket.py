KIND = "fault"
TITLE = "A booking outside limits passed without a word"
DEPENDS = ("T077",)
TEXT = """
Finance found a tax line of 2400000 cents in the books, booked on 2 June for job J-7c41aa90, and asks why nobody was
told. The ledger is supposed to warn about lines that are too large. Find out why it did not and fix it: this is a
bug.

The limits for one line, in cents and either way, both ends still inside: tax at most 1000000, so
`"tax": (-1000000, 1000000)` in `posting.LIMITS`, and reserve at most 2000000, `"reserve": (-2000000, 2000000)`.

The warning also names the wrong group: it gives the group of the first line of the booking. It has to name the group
of the line that was outside. `posting.outside_limits(lines, job=None)` takes the job, and when it is given one the
line the service writes is `booking outside the limits group=<group> problems=<number> job=<job>`.
"""
CHANGELOG = {"ledger-service": "posting: tax and reserve lines have limits and the warning names the group outside"}
