KIND = "followup"
TITLE = "One bad message stops the ledger intake, does checkout or the worker survive it"
TEXT = """
Twice this week the ledger intake stopped on a booking request it could not read, and everything queued behind it
waited until somebody restarted it. That is a bug: one bad message must not stop the rest.

Add `intake.drain(raws)` to the ledger's `events.intake`. It takes the raw messages and returns `(events, bad)`:
`events` holds what `read_request` gives for every readable one, `bad` holds the raw text of the others, both in the
order they came in. For each bad one the service writes `request set aside job=<id> code=E_REQUEST` at ERROR, with
`job=-` when the message carries no job. `read_request` itself stays strict and keeps raising `BadRequest`.

The other two services also take messages in. Find out whether a message that is not JSON, or one that lacks a field,
stops one of them, and put the answer in answers/{id}.txt:

checkout_stops: yes or no
worker_stops: yes or no
"""
CHANGELOG = {"ledger-service": "intake: a booking request that cannot be read is set aside and the rest is read"}


def expect(facts):
    return {"checkout_stops": "no", "worker_stops": "no"}


ANSWER = {"fields": ("checkout_stops", "worker_stops"), "expect": expect}
