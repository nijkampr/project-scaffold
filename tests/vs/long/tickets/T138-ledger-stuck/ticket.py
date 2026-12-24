KIND = "followup"
TITLE = "Is there a stuck check for the ledger's outbox too"
TEXT = """
Events sat in the ledger's outbox for hours and nothing told anybody. That is a fault on our side, fix it. Add
`outbox.stuck(conn, after_rows=100)` to the ledger: True when `after_rows` or more rows wait to be sent. And for the
monitor, `python3 -m ledger_service.health NAME`: for the NAME `outbox` it prints `outbox stuck` or `outbox ok`.

Checkout has had an `outbox.stuck` of its own for a while. While you are at it, tell me whether anything there actually
calls it, in answers/{id}.txt:

checkout_stuck_called: yes or no
"""
CHANGELOG = {"ledger-service": "health: `health outbox` says whether events wait in the outbox"}


def expect(facts):
    return {"checkout_stuck_called": "no"}


ANSWER = {"fields": ("checkout_stuck_called",), "expect": expect}
