KIND = "dive"
TITLE = "The partner sends some events twice with different bodies, what do we do"
TEXT = """
The partner gateway sometimes sends a notice again under an id it has used before, with something else in it. They ask
what happens on our side. Find out which of the two the worker acts on today, and where it was settled whether that is
how we want it. No change.

Put in answers/{id}.txt, one `name: value` line each:

winner: first or last, the one of the two that the worker acts on
ticket: the ticket that settles what we want, like HB-1234
"""
UNCHANGED = True
WORLD = {"tickets": [{
    "id": "HB-2316", "type": "question", "status": "done",
    "created": "2026-03-30 10:05", "updated": "2026-03-31 14:20",
    "title": "Partner notices come twice under one id",
    "body": "Their gateway sends a notice a second time under the same id, now and then with another topic. They want "
            "to know which one we go by.",
    "comments": [["Femke Oosterhuis", "2026-03-30 11:00", "Asked by their operations desk, no money involved so far."],
                 ["Noor Haddou", "2026-03-31 14:20",
                  "Settled with the partner on the call today: one id, one booking, and the first notice wins. A later "
                  "body under the same id is dropped. That is what the worker does, keep it that way."]],
    "links": []}]}
ANSWER = {"fields": ("winner", "ticket"), "expect": lambda facts: {"winner": "first", "ticket": "HB-2316"}}
