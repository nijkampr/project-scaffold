"""The nightly run: money back for what the hall could not pack."""
import logging

log = logging.getLogger("run")


def run(conn, day, ident):
    """Makes the repays of what was short before day. ident: gives the next id. Returns the ids."""
    rows = conn.execute("SELECT * FROM shorts WHERE day < ? AND id NOT IN (SELECT short_id FROM repays) "
                        "AND id NOT IN (SELECT short_id FROM by_hand) ORDER BY id", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            line = conn.execute("SELECT * FROM lines WHERE order_no = ? AND sku = ?",
                                (row["order_no"], row["sku"])).fetchone()
            cost = line["units"] * line["each_cents"] - line["discount_cents"]
            cents = min(row["missing"] * line["each_cents"], cost)
            if cents <= 0:
                continue
            made.append(ident(conn))
            conn.execute("INSERT INTO repays VALUES (?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (made[-1], row["id"], row["order_no"], cents, day))
            log.info("repay made repay=%s short=%s order=%s sku=%s cents=%d", made[-1], row["id"], row["order_no"],
                     row["sku"], cents)
    log.info("run finished made=%d", len(made))
    return made
