"""What a unit of an article costs."""


def of(conn, product, name):
    """The price of a unit in cents. Both come from the picking."""
    return conn.execute("SELECT cents FROM prices WHERE product = ?", (product,)).fetchone()["cents"]
