"""The maximum that holds for a picking."""


def of(conn, rules, hall, product, day):
    """The maximum of an article in a hall, or None when there is none. rules: the store of the maximums."""
    row = rules.execute("SELECT units FROM limits WHERE hall = ? AND product = ?", (hall, product)).fetchone()
    return row["units"] if row else None
