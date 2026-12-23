"""When a part has to be ordered again, and how many."""


def is_low(on_hand, reorder_level):
    """At or below the level. A level of 0 means the part is not kept in stock."""
    return reorder_level > 0 and on_hand <= reorder_level


def to_order(on_hand, reorder_level, order_size, on_order):
    """How many to order: whole order sizes until stock and what is on the way are above the level."""
    if not is_low(on_hand + on_order, reorder_level):
        return 0
    short = reorder_level + 1 - (on_hand + on_order)
    return ((short + order_size - 1) // order_size) * order_size


def value_of(rows):
    """What the stock on the shelf cost, in cents: rows of (count, cost per piece)."""
    return sum(count * cost for count, cost in rows)
