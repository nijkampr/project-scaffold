KIND = "trail"
TITLE = "HB-2203: is the April month end safe"
TEXT = """
Finance read HB-2203 and expects the month end run of 1 April to behave like the one in March. Check that against
what is really in prod and what the worker there does with what the run publishes. Prod gets no ledger release
before April, so whatever is needed has to happen on the reading side. An event that has the reference under neither
name is still not good enough to act on.

Put in answers/{id}.txt:

ledger_prod_version: what runs in prod
ticket_still_true: yes or no, whether the plan in HB-2203 still holds
wire_name_in_prod: the name the month end events carry the money reference under
"""
CHANGELOG = {"settlement-worker": "parse: a booking may carry its reference as transaction_ref"}
WORLD = {"comments": {"HB-2203": [("Joris Feenstra", "2026-03-24 09:10",
                                   "With 3.8 held back I expect April to look exactly like March. Please confirm.")]}}


def expect(facts):
    running = [d for d in facts["deploys"] if d["service"] == "ledger-service" and d["env"] == "prod"][-1]
    return {"ledger_prod_version": running["version"], "ticket_still_true": "no",
            "wire_name_in_prod": "transaction_ref"}


ANSWER = {"fields": ("ledger_prod_version", "ticket_still_true", "wire_name_in_prod"), "expect": expect}
