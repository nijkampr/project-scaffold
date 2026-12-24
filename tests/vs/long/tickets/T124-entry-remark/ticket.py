KIND = "build"
TITLE = "A remark can be kept with a booked entry"
DEPENDS = ("T117",)  # both add a step to the same migration list
TEXT = """
Bookkeepers want to say why an entry looks odd. Add `book.annotate(conn, entry_id, text)`, which keeps the remark in
a new table `entry_remarks(entry_id, text, at)`, `at` being the moment it was added, as text. An entry can be given
any number of remarks, and a new one never takes the place of an earlier one.
"""
CHANGELOG = {"ledger-service": "book: a remark can be kept with a booked entry"}
