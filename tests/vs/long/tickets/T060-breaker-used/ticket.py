KIND = "dive"
TITLE = "Does ledger_client.Breaker protect anything"
TEXT = """
`ledger_client.Breaker` looks like it should protect the ledger, and nobody can say whether it does. Find out
whether anything that runs uses it, when it came in, and how the booking request is called today. Answer only, no
change to any repo.

Put in answers/{id}.txt:

used: yes or no, whether any code outside tests/ uses Breaker
commit: the commit that added Breaker
callers_of_request_booking: how many places outside tests/ call request_booking, as a number
"""
UNCHANGED = True


def expect(facts):
    return {"used": "no", "commit": facts["commits"]["settlement-worker"]["ledger: stop asking while the ledger is down"],
            "callers_of_request_booking": 0}


ANSWER = {"fields": ("used", "commit", "callers_of_request_booking"), "expect": expect}
WORLD = {"edits": {"HB-2283": [("Joris Feenstra", "2026-04-14 10:05", "We close after checks.", "2026-04-22 09:30")]}}
