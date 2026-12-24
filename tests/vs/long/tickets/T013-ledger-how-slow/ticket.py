KIND = "records"
TITLE = "How slow is ledger booking in prod"
UNCHANGED = True
TEXT = """
Somebody is about to argue that the ledger is slow, or that it is not. Settle the numbers first: how long booking takes
in prod, over every booking duration that what you can read from the prod ledger holds today. Nothing is to be changed.

Put in answers/{id}.txt:

p50_ms: the median, in whole milliseconds
p99_ms: the 99th percentile, in whole milliseconds
max_ms: the longest, in whole milliseconds

Percentiles by nearest rank: with the n durations in ascending order, the one at position ceil(n * p / 100), counting
from 1.
"""


def expect(facts):
    return {"p50_ms": 412, "p99_ms": 7400, "max_ms": 9100}  # evidence/T013.py builds the durations to these


ANSWER = {"fields": ("p50_ms", "p99_ms", "max_ms"), "expect": expect}
