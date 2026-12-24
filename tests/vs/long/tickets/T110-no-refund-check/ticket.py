KIND = "build"
TITLE = "Finance dropped the manual check on large refunds, confirm and remove"
DEPENDS = ("T030", "T086")
WITHDRAWS = ("refund_hold",)
RETIRES = ("T030:test_f_a_large_refund_waits", "T030:test_r_refund_hold", "T086:test_r_refund_hold",
           "T089:test_r_refund_hold")
TEXT = """
Support says finance dropped the manual check on large refunds. Confirm that on HB-2336 and, if so, take it out:
`refund.reverse` and `refund.partial(conn, job, amount_minor, line_weights)` carry out a refund of any amount like any
other, without placing a hold. This ends the rule that a refund above EUR 500.00 waits. Holds as such stay: a held
job is still not to be settled, and holds that are already there, the ones of the check included, stay on file.
"""
CHANGELOG = {"settlement-worker": "refund: a refund of any amount is carried out, the manual check is gone"}
WORLD = {"tickets": [{
    "id": "HB-2336", "type": "task", "status": "open", "title": "Manual check on large refunds",
    "created": "2026-05-20 09:00", "updated": "2026-05-28 11:30", "links": [],
    "body": "Does finance still want to look at large refunds by hand before they go out?",
    "comments": [
        ["Femke Oosterhuis", "2026-05-20 09:05",
         "Shoppers with a large order wait days for their money because of the check."],
        ["Joris Feenstra", "2026-05-28 11:30",
         "Finance decided: the manual check on large refunds is dropped, from today, the provider screens them now. "
         "Refunds go out whatever the amount. What is on hold at this moment stays on file, we go through those by "
         "hand."]]}]}
