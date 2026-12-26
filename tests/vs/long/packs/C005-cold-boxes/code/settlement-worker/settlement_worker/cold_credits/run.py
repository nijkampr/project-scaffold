"""The nightly run: a credit for every order with a hold."""
import logging

log = logging.getLogger("run")


def value(conn, order_no):
    """What the customer gets back, in cents: the cold goods of the order that left the hall."""
    row = conn.execute("SELECT SUM(sent * cents) AS total FROM lines WHERE order_no = ?", (order_no,)).fetchone()
    return row["total"] or 0


def next_id(conn):
    row = conn.execute("SELECT MAX(CAST(substr(id, 4) AS INTEGER)) AS n FROM credits").fetchone()
    return "CR-%d" % ((row["n"] or 0) + 1)


def run(conn, holds, day):
    """holds: a connection to the store of the holds. Makes the credits for holds of the days before day, and calls off the
    open ones of holds that were released. Returns the ids made."""
    made = []
    rows = holds.execute("SELECT order_no, state FROM holds WHERE day < ? ORDER BY number", (day,)).fetchall()
    with conn:
        for order_no, state in rows:
            if state == "released":
                done = conn.execute("UPDATE credits SET state = 'cancelled' WHERE order_no = ? AND state = 'open'", (order_no,))
                if done.rowcount:
                    log.info("credit called off order=%s", order_no)
                continue
            if conn.execute("SELECT 1 FROM credits WHERE order_no = ?", (order_no,)).fetchone():
                continue
            cents = value(conn, order_no)
            if not cents:
                continue
            ident = next_id(conn)
            conn.execute("INSERT INTO credits (id, order_no, cents, day) VALUES (?, ?, ?, ?)", (ident, order_no, cents, day))
            made.append(ident)
            log.info("credit made credit=%s order=%s cents=%d", ident, order_no, cents)
    log.info("run finished made=%d", len(made))
    return made
