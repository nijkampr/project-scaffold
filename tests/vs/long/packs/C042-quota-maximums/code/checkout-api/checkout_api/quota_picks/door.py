"""Which orders are of the same household."""


def of(order):
    """The condition that picks the orders of the household of an order, and its values."""
    return "postcode = ? AND house = ? AND addition = ?", (order["postcode"], order["house"], order["addition"])
