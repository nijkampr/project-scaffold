"""What a number of pieces, or a weight, costs."""


def holding(conn, sku, moment):
    """The change that holds for goods at a moment: of those that have started, the one that started last."""
    return conn.execute("SELECT * FROM changes WHERE sku = ? AND state = 'ok' AND starts <= ? AND entered <= ? "
                        "ORDER BY starts DESC, entered DESC LIMIT 1", (sku, moment, moment)).fetchone()


def amount(change, qty):
    """qty: pieces, or grams for goods sold by the kilo."""
    if change["per"] == "kg":
        return (change["cents"] * qty + 500) // 1000
    return change["cents"] * qty
