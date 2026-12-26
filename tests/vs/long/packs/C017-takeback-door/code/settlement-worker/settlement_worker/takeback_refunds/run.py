"""The nightly run: a refund for each hand-back that has none."""
import logging

from settlement_worker.takeback_refunds import store

log = logging.getLogger("run")


def amount(line, item):
    """What that many of a line cost. A share that is no whole cent is rounded up, in the customer's favour."""
    return -(-line["cents"] * item["qty"] // line["pieces"])


def run(conn, day):
    """Returns the ids of the refunds made."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM handbacks WHERE state = 'taken' AND at < ? AND id NOT IN "
                            "(SELECT handback FROM refunds) ORDER BY at, id", (day,)).fetchall()
        for item in rows:
            line = conn.execute("SELECT * FROM lines WHERE order_no = ? AND sku = ?",
                                (item["order_no"], item["sku"])).fetchone()
            cents = amount(line, item)
            ident = store.next_id(conn, "refunds", "GR")
            conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, 'open', ?, NULL)", (
                ident, item["id"], item["order_no"], item["sku"], cents, day))
            log.info("refund made refund=%s handback=%s order=%s sku=%s cents=%d", ident, item["id"], item["order_no"],
                     item["sku"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
