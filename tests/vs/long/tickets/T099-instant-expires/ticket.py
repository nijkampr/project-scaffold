KIND = "fault"
TITLE = "Instant bank approvals expire before the shopper is back"
TEXT = """
A bug: shoppers who pay by instant bank payment go to their bank, approve, come back and are told the approval has
expired. It did not use to be that quick. Find the change that did it and make the default limit of
`instant.approval_expired` 15 minutes again. An approval is expired only once it is older than the limit, and a
caller that passes `limit_seconds` keeps getting exactly that.

Put in answers/{id}.txt:

commit: the commit that shortened the limit
"""
CHANGELOG = {"checkout-api": "instant: a shopper has a quarter of an hour to approve again"}


def expect(facts):
    return {"commit": facts["commits"]["checkout-api"]["instant: do not keep approvals waiting"]}


ANSWER = {"fields": ("commit",), "expect": expect}
