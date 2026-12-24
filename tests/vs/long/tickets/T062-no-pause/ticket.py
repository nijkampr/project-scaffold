KIND = "fault"
TITLE = "The worker hammers the ledger when it is slow"
TEXT = """
The people who run the ledger say that in a slow spell the worker makes it worse: it asks again the moment an attempt
has failed. `retry.delay` exists for this and nothing calls it. This is a bug, fix it in both places where the worker
tries again: `ledger_client.request_booking(transport, request, settings, sleep=time.sleep)` and
`events.publish.send(transport, event, settings=None, sleep=time.sleep)`. After failed attempt n, and before the next
one, they call `sleep(retry.delay(n, settings))`. There is no pause after the last attempt, the one that is given up
after, and none when an attempt succeeds.
"""
CHANGELOG = {"settlement-worker": "ledger and publish: a pause between attempts"}
