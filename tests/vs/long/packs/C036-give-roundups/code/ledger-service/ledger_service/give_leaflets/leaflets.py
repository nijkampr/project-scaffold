"""The leaflets of the orders of a day."""
import logging

log = logging.getLogger("leaflets")


def make(conn, gifts, day):
    """A leaflet for each order with a gift that is delivered on day. Returns how many."""
    found = gifts.execute("SELECT charity FROM turns WHERE from_at <= ? ORDER BY from_at DESC LIMIT 1",
                          (day + "T23:59:59Z",)).fetchone()[0]
    rows = gifts.execute("SELECT order_no FROM gifts WHERE deliver_on = ? AND state = 'ok' ORDER BY order_no", (day,)).fetchall()
    with conn:
        many = sum(conn.execute("INSERT OR IGNORE INTO leaflets VALUES (?, ?, ?)", (row["order_no"], day, found)).rowcount
                   for row in rows)
    log.info("leaflets made day=%s charity=%s orders=%d", day, found, many)
    return many
