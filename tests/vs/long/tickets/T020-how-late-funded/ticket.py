KIND = "dive"
TITLE = "How far apart do the two calls of a transfer come"
UNCHANGED = True
TEXT = """
For a bank transfer the provider calls twice: `succeeded` when the shopper has confirmed, and `funded` days later when
the money is in. Somebody will have to decide how long a wait is still normal. What is the longest time between those
two calls for one job that prod has on record now? Nothing to change.

Put in answers/{id}.txt:

max_gap_hours: that time in whole hours, rounded up
job: the id of that job
"""


def expect(facts):
    return {"max_gap_hours": 118, "job": "J-7c1e4b90"}  # evidence/T020.py


ANSWER = {"fields": ("max_gap_hours", "job"), "expect": expect}
