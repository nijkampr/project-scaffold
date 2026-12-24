KIND = "fault"
TITLE = "Customers report payments stuck: the big baskets"
TEXT = """
From HB-2291: some shoppers who buy a lot at once pay, the money leaves their account and the order never moves on.
Support has a feeling it is the big orders. Find out what happens to them in prod, fix it, and make sure any basket
we accept gets through. Whatever security asked for in February has to stay in place in spirit: no unlimited bodies.

Put what you found in answers/{id}.txt:

commit: the commit that introduced it
deploy: the deploy that brought it to prod (D-1234)
"""
CHANGELOG = {"checkout-api": "gateway: the body limit of prod lets the webhook of a full basket through"}
WORLD = {"comments": {"HB-2291": [("Femke Oosterhuis", "2026-03-20 11:05",
                                   "Two more this morning, both with long order lines. Same story.")]}}


def expect(facts):
    fault = next(f for f in facts["key"]["faults"] if f["name"] == "gateway_limit")
    return {"commit": fault["introduced_by"], "deploy": fault["reached_prod"]}


ANSWER = {"fields": ("commit", "deploy"), "expect": expect}
