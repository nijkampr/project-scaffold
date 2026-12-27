"""The nightly run: what came back of a team order makes room in the budget of its shop. See docs/staff_pantry.md."""
import logging

log = logging.getLogger("run")


def run(conn, day):
    """Returns how many give-backs it made."""
    made = 0
    rows = conn.execute("SELECT r.*, o.shop FROM returns r JOIN orders o USING (order_no) WHERE r.at < ? AND r.id NOT IN "
                        "(SELECT return_id FROM givebacks) ORDER BY r.at, r.id", (day,)).fetchall()
    with conn:
        for row in rows:
            order = conn.execute("SELECT * FROM orders WHERE order_no = ?", (row["order_no"],)).fetchone()
            gone, given = conn.execute("SELECT COALESCE(SUM(r.cents), 0), COALESCE(SUM(g.cents), 0) FROM givebacks g "
                                       "JOIN returns r ON r.id = g.return_id WHERE g.order_no = ?", (row["order_no"],)).fetchone()
            cents = max(0, order["paid"] - (order["cents"] - gone - row["cents"]) - given)
            conn.execute("INSERT INTO givebacks VALUES (?, ?, ?, ?, ?)",
                         (row["id"], row["order_no"], row["shop"], cents, day))
            log.info("team return counted return=%s order=%s shop=%s cents=%d", row["id"], row["order_no"], row["shop"],
                     cents)
            made += 1
    log.info("run finished day=%s givebacks=%d", day, made)
    return made
