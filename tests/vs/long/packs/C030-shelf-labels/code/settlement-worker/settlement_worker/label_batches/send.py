"""The night send: a message for each price that a shop does not have yet, and for what waits in the queue."""
import logging

from settlement_worker.label_batches import store

log = logging.getLogger("send")


def post(conn, shop, change, show_from, moment, attempt=1):
    """One message to the shelf of a shop. change: a row with the price. Returns its id."""
    msg = store.next_msg(conn)
    conn.execute("INSERT INTO sends VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'sent', NULL)",
                 (msg, shop, change["sku"], change["id"], change["cents"], change["multi"], change["multi_cents"], show_from,
                  moment, attempt))
    log.info("message sent msg=%s shop=%s sku=%s change=%s cents=%d from=%s attempt=%d", msg, shop, change["sku"], change["id"],
             change["cents"], show_from, attempt)
    return msg


def holding(conn, sku, moment):
    """The change that holds for goods at a moment, or None."""
    return conn.execute("SELECT *, id FROM changes WHERE sku = ? AND state = 'ok' AND starts <= ? AND entered <= ? "
                        "ORDER BY starts DESC, entered DESC LIMIT 1", (sku, moment, moment)).fetchone()


def run(conn, day):
    """The send of the night of day, for what has started by then. Returns the ids of the messages."""
    moment = day + "T00:05:00Z"
    made = []
    with conn:
        for shop in conn.execute("SELECT shop FROM shops ORDER BY shop").fetchall():
            rows = conn.execute(
                "SELECT * FROM changes c WHERE state = 'ok' AND starts <= ? AND entered <= ? AND NOT EXISTS "
                "(SELECT 1 FROM sends s WHERE s.shop = ? AND s.change = c.id) ORDER BY starts, entered, id",
                (moment, moment, shop["shop"])).fetchall()
            made += [post(conn, shop["shop"], row, moment, moment) for row in rows]
        for row in conn.execute("SELECT * FROM queue ORDER BY shop, sku").fetchall():
            change = holding(conn, row["sku"], moment)
            if change is not None:
                made.append(post(conn, row["shop"], change, moment, moment))
            conn.execute("DELETE FROM queue WHERE shop = ? AND sku = ?", (row["shop"], row["sku"]))
    log.info("night send finished day=%s messages=%d", day, len(made))
    return made
