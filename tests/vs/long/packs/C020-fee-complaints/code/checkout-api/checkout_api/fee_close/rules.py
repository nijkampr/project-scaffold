"""What a delivery costs by the list: the price of the kind of window."""

KINDS = ("day", "evening", "hour")


def price(kind, rates):
    """rates: {kind: cents}, as the settings have them."""
    return rates[kind]


def quote(kind, goods, off, rates):
    """What the checkout shows when the customer orders."""
    return price(kind, rates)
