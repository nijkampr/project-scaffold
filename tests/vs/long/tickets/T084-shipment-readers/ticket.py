KIND = "dive"
TITLE = "Which readers depend on the names in our events"
TEXT = """
Before anybody touches the names in the events of the ledger: which repos read `txn_ref` from those events? Reading
means code that takes the value or insists that it is there; writing it does not count. Change nothing.

Put in answers/{id}.txt:

readers: repo names, comma separated
"""
UNCHANGED = True
ANSWER = {"fields": ("readers",), "expect": lambda facts: {"readers": {"settlement-worker"}}}
