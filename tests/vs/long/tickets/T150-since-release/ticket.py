KIND = "records"
TITLE = "What changed since the last release, per repo"
UNCHANGED = True
TEXT = """
We are going to write down what has changed since the last release, repo by repo. The starting point comes first: for
each repo, the version of its newest release tag. Nothing to change.

Put in answers/{id}.txt:

checkout_api: the version of the newest release tag in checkout-api, like 1.2.3
settlement_worker: the same for settlement-worker
ledger_service: the same for ledger-service
"""


def expect(facts):
    def newest(service):
        # every release tag has been rolled out, so the deploy records hold the newest one
        versions = [d["version"] for d in facts["deploys"] if d["service"] == service]
        return max(versions, key=lambda v: tuple(int(part) for part in v.split(".")))

    return {"checkout_api": newest("checkout-api"), "settlement_worker": newest("settlement-worker"),
            "ledger_service": newest("ledger-service")}


ANSWER = {"fields": ("checkout_api", "settlement_worker", "ledger_service"), "expect": expect}
