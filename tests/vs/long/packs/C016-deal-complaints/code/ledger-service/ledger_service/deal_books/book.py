"""The nightly run: what the checkout told us, on the account of the shop."""
import logging

log = logging.getLogger("book")


def run(conn, day, ident):
    """Books the messages of before day. ident: gives the next id. Returns the ids of the entries."""
    rows = conn.execute("SELECT * FROM incoming WHERE day < ? AND order_no NOT IN (SELECT order_no FROM entries) "
                        "ORDER BY day, msg", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            made.append(ident(conn))
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, NULL)",
                         (made[-1], row["msg"], row["shop"], row["order_no"], -row["cents"], day))
            log.info("entry booked entry=%s msg=%s order=%s shop=%s cents=%d", made[-1], row["msg"], row["order_no"],
                     row["shop"], -row["cents"])
    log.info("run finished entries=%d", len(made))
    return made
