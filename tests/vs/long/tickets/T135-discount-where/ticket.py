KIND = "dive"
TITLE = "Where does a discount change what we ask"
UNCHANGED = True
TEXT = """
Marketing asks how a discount code and free shipping play together. Before anybody answers: in which module of
checkout is the discount taken off the price of the goods, and is free shipping judged on the goods before or after
that? Nothing to change.

Put in answers/{id}.txt:

module: the dotted name of the module, like package.module
judged_on: discounted or full
"""


def expect(facts):
    return {"module": "checkout_api.pricing", "judged_on": "discounted"}


ANSWER = {"fields": ("module", "judged_on"), "expect": expect}
