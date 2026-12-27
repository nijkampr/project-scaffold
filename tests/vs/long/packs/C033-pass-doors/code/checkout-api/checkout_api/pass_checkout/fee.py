"""Which pass an order has, and what it pays for delivery."""


def passes_of(conn, member):
    """The passes a member can use: his own, and the one of his household."""
    return conn.execute("SELECT * FROM periods WHERE holder = ? OR pass_id IN (SELECT pass_id FROM household WHERE member = ?) "
                        "ORDER BY from_day, pass_id", (member, member)).fetchall()


def covering(conn, order):
    """The pass the order goes on, or None. A pass bought after the order was placed covers nothing before it."""
    for row in passes_of(conn, order["member"]):
        at_midnight = row["until_day"] + "T00:00:00Z"
        if row["bought_at"] <= order["placed_at"] <= at_midnight:
            return row
    return None


def fee_of(conn, order, settings):
    """(cents the order pays for delivery, the pass that made it free or None)."""
    pass_row = covering(conn, order)
    if pass_row is not None and order["goods_cents"] >= settings["minimum_cents"]:
        return 0, pass_row["pass_id"]
    return settings["fee_cents"], None
