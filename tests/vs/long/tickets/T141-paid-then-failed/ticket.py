KIND = "fault"
TITLE = "Some shoppers see a failed order after paying"
DEPENDS = ("T014",)
TEXT = """
Support has shoppers whose bank shows the money gone while our order says it failed (HB-2342). Find out how that
happens and fix it.

What has to hold: once a success, `succeeded` or `funded`, has been accepted for a job, a later `failed` call for that
job changes nothing. It is answered 200 like any other and the service writes
`webhook ignored outcome=failed job=<job>`. A `failed` call for a job that never had a success still fails its order,
also when that order already stands at pending.
"""
CHANGELOG = {"checkout-api": "webhooks: a failed call that comes after a success no longer fails the order"}
WORLD = {"tickets": [{
    "id": "HB-2342", "type": "bug", "status": "open", "created": "2026-06-24 10:10", "updated": "2026-06-25 16:20",
    "title": "Order says failed, the shopper has paid",
    "body": "Three shoppers sent a bank statement with the money taken. Their orders stand at failed. Jobs J-7c1e04aa, "
            "J-b93d5f12 and J-0e4a77c9.",
    "comments": [["Femke Oosterhuis", "2026-06-24 11:00", "All three say the payment page told them it had worked."],
                 ["Rowan Achterberg", "2026-06-25 09:15", "The bad signature calls of HB-2214 are refused and carry no "
                  "job of ours, so it is not those."],
                 ["Joris Feenstra", "2026-06-25 16:20", "The provider statement has all three as captured."]],
    "links": ["HB-2214"]}]}
