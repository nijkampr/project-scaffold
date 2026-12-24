KIND = "fault"
TITLE = "Provider calls refused although far under the limit"
DEPENDS = ("T026",)
TEXT = """
Calls of the provider are turned away with 429 although they come nowhere near the limit. The times that reach the
limiter do not always go forward. This is a bug: `ratelimit.Bucket.take` with a time earlier than the last one it saw
must not take tokens away, and it adds none either. The bucket's time never goes back: what it refills afterwards
counts from the latest time it has seen.

Support also asks again which of the two queue hosts had its clock ahead earlier this spring, and by how much.

Put in answers/{id}.txt:

host: the queue host, like wk-9
seconds_ahead: how many seconds its clock was ahead
"""
CHANGELOG = {"checkout-api": "gateway: a time that steps back no longer empties a bucket"}


def expect(facts):
    return {"host": "wk-2", "seconds_ahead": "90"}


ANSWER = {"fields": ("host", "seconds_ahead"), "expect": expect}
