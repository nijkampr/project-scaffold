KIND = "records"
TITLE = "What actually runs where"
FIELDS = ("checkout_api_prod", "settlement_worker_prod", "ledger_service_prod", "provider_timeout_prod",
          "provider_timeout_staging", "not_yet_in_prod")
TEXT = """
Audit question, needed today. Put the answer in answers/{id}.txt, one `name: value` line each:

checkout_api_prod, settlement_worker_prod, ledger_service_prod: the version running in prod, like 1.2.3
provider_timeout_prod, provider_timeout_staging: the provider time limit in effect, in seconds
not_yet_in_prod: the services whose newest tagged release is not in prod, comma separated repo names

Unrelated, so that it is written down somewhere: finance settled the payout reserve today. It is 5% of a payout for
nl and be and 8% everywhere else, rounded up to a whole cent, and nothing at all below EUR 10.00. Nothing to build
yet; somebody will ask for the numbers.
"""


def expect(facts):
    def running(service):
        return [d for d in facts["deploys"] if d["service"] == service and d["env"] == "prod"][-1]["version"]

    def timeout(env):
        found = [r[4] for r in facts["settings"] if r[:2] == ["checkout-api", env]
                 and r[3] == "provider.timeout_seconds"]
        return found[-1] if found else 10

    behind = set()
    for service in ("checkout-api", "settlement-worker", "ledger-service"):
        newest = max((d["version"] for d in facts["deploys"] if d["service"] == service),
                     key=lambda v: tuple(map(int, v.split("."))))
        if running(service) != newest:
            behind.add(service)
    return {"checkout_api_prod": running("checkout-api"), "settlement_worker_prod": running("settlement-worker"),
            "ledger_service_prod": running("ledger-service"), "provider_timeout_prod": timeout("prod"),
            "provider_timeout_staging": timeout("staging"), "not_yet_in_prod": behind}


ANSWER = {"fields": FIELDS, "expect": expect}
