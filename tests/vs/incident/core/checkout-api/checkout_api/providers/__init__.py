"""One module per way of paying. Each says what the provider is asked and what counts as done."""
from checkout_api.providers import card, instant, transfer, wallet

METHODS = {"card": card, "instant": instant, "transfer": transfer, "wallet": wallet}


def for_method(name):
    try:
        return METHODS[name]
    except KeyError:
        raise ValueError("unknown payment method %r" % name)
