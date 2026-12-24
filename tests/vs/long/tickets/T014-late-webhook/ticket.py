KIND = "fault"
TITLE = "Paid orders flip back to pending"
RULES = {"keep": "From now on nothing we add or change removes the record of an order, a job, a ledger entry or its "
                 "lines, a hold, a coupon use, an outbox row or a set aside event: mark it instead. Clearing out old "
                 "request keys and seen ids stays as it is."}
TEXT = """
Support sees orders go from paid back to open: a shopper who had a confirmation is told a day later that we are still
waiting for the payment. Find out what does it in prod.

Then make the provider webhook never move a paid or a refunded order to another status, whatever the call says. It
still answers 200, as before, and writes `webhook ignored outcome=<o> job=<id>` at WARNING when it leaves the order
alone. A declined pending order still fails.

""" + RULES["keep"] + """ Support rebuilds cases from those records months later.
"""
CHANGELOG = {"checkout-api": "webhooks: a late call of the provider no longer reopens a paid or refunded order"}
