KIND = "followup"
TITLE = "Does the ledger accept a second booking for one job"
DEPENDS = ("T076",)  # both change book.write
TEXT = """
Finance asks whether one job can end up in the books twice. It can: nothing stops `book.write`, and this week prod has
jobs with two bookings. That is a bug. `book.write` must refuse a second entry for a job by raising
`book.Duplicate(job)`, and store nothing of it.

Two kinds of entry are not a second booking and still go in: a reversal, whose entry id ends in `-r`, and a part
refund, whose entry id ends in `-p` and digits, like `en-5c1-p2`. The integrity check that finds jobs booked twice
goes by the same two kinds.
"""
CHANGELOG = {"ledger-service": "book: a second booking for a job is refused"}
