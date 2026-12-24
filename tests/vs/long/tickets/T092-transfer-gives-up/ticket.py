KIND = "fault"
TITLE = "Transfer orders are given up after two days"
TEXT = """
A bug, and two merchants are already angry: bank transfer orders are given up on while the money of the shopper is
still on its way. This was settled once before, see HB-1915, and the code has moved away from that since. Find the
change that did it and put the default limit of `transfer.give_up` back to what the history of the code had it at
then, for the reason given there. An order is given up only once it is older than the limit, and a caller that
passes `limit_days` keeps getting exactly that.

Put in answers/{id}.txt:

commit: the commit that shortened the limit
"""
CHANGELOG = {"checkout-api": "transfer: an order waits a week for its money again before it is given up"}


def expect(facts):
    return {"commit": facts["commits"]["checkout-api"]["transfer: give up sooner"]}


ANSWER = {"fields": ("commit",), "expect": expect}
