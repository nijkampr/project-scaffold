KIND = "dive"
TITLE = "Where can an event still be lost between booking and publish"
TEXT = """
Since HB-2268 the single booking keeps its event when the queue is away. Is that the only way into the books? List the
other functions of the ledger, besides `book.book_and_publish`, that write a booking and publish its event without
looking at whether the publish worked. Change nothing for this, we want the list first.

Put in answers/{id}.txt:

functions: the functions as module.function, comma separated, like statements.render
"""
UNCHANGED = True
ANSWER = {"fields": ("functions",), "expect": lambda facts: {"functions": {"batch.run", "reverse.run"}}}
WORLD = {"edits": {"HB-2324": [("Joris Feenstra", "2026-04-23 10:15", "Second point is settled with the accountant, nothing to do.", "2026-05-07 10:00")]}}
