KIND = "dive"
TITLE = "Shoppers still get a message twice now and then, new bug?"
DEPENDS = ("T044",)
TEXT = """
Support has a few shoppers again who got the same message twice, and asks whether that is a new bug that has to go on
the board. Find out what happens and whether it is something we already know about and have decided on. Answer only,
change nothing.

Put in answers/{id}.txt:

new_bug: yes or no
ticket: the ticket where this behaviour was settled, or none if it is new
"""
UNCHANGED = True


def expect(facts):
    return {"new_bug": "no", "ticket": "HB-2320"}


ANSWER = {"fields": ("new_bug", "ticket"), "expect": expect}
