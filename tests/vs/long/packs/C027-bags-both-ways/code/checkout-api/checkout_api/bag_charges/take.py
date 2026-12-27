"""What the packing benches and the checkout send."""
import logging

from checkout_api.bag_charges import store

log = logging.getLogger("take")


def take(conn, message, cents):
    """A packing list or a cancellation. cents: {kind of bag: price}. Returns the ids of the charges it made."""
    if message["type"] == "cancel":
        return cancel(conn, message)
    return packed(conn, message, cents)


def cancel(conn, message):
    """An order that is called off. It is not packed then."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO cancels VALUES (?, ?)", (message["order"], message["at"]))
    log.info("order cancelled order=%s", message["order"])
    return []


def packed(conn, message, cents):
    """A packing list: {msg, order, customer, hall, bags: {kind: how many}, at}."""
    bags = message["bags"]
    log.info("list taken msg=%s order=%s hall=%s %s", message["msg"], message["order"], message["hall"],
             " ".join("%s=%d" % pair for pair in sorted(bags.items())))
    if conn.execute("SELECT 1 FROM cancels WHERE order_no = ?", (message["order"],)).fetchone():
        log.info("list of a cancelled order msg=%s order=%s", message["msg"], message["order"])
        return []
    if conn.execute("SELECT 1 FROM seen WHERE msg = ?", (message["msg"],)).fetchone():
        return []
    made = []
    with conn:
        conn.execute("INSERT INTO seen VALUES (?)", (message["msg"],))
        for kind, count in sorted(bags.items()):
            if not count:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?, NULL)", (
                ident, message["order"], message["customer"], message["hall"], kind, count, count * cents[kind],
                message["at"][:10]))
            log.info("bags charged charge=%s order=%s kind=%s bags=%d cents=%d", ident, message["order"], kind, count,
                     count * cents[kind])
            made.append(ident)
    return made
