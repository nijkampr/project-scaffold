KIND = "fault"
TITLE = "Loyal shoppers are refused for too many attempts"
DEPENDS = ("T063",)
TEXT = """
A bug: shoppers who order often are refused at checkout with "too many attempts", although their tries are far apart,
some more than an hour. The check is meant to stop somebody hammering the page: more than the limit of attempts within
ten minutes, an attempt of exactly ten minutes ago still counting. Put the default window of
`risk.too_many_attempts` back to that, leave the limit as it is, and find the change that stretched it.

While you are there, let `risk.decide` take `job=None` as well, the job of the payment it decides on, so that the
people on duty can find the refusal that belongs to a complaint. Calls without it keep working.

Put in answers/{id}.txt:

commit: the commit that stretched the window
"""
CHANGELOG = {"checkout-api": "risk: only the attempts of the last ten minutes count, and a refusal names its job"}


def expect(facts):
    return {"commit": facts["commits"]["checkout-api"]["risk: look further back for repeated attempts"]}


ANSWER = {"fields": ("commit",), "expect": expect}
