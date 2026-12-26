"""The nightly booking of the losses."""
import logging

log = logging.getLogger("book")


def add(conn, shop, kind, order_no, cents, day):
    row = conn.execute("SELECT MAX(CAST(substr(id, 4) AS INTEGER)) AS n FROM entries").fetchone()
    ident = "WE-%d" % ((row["n"] or 0) + 1)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)", (ident, shop, kind, order_no, cents, day))
    log.info("entry booked entry=%s kind=%s order=%s shop=%s cents=%d", ident, kind, order_no, shop, cents)
    return ident


def run(conn, holds, day):
    """holds: a connection to the store of the holds. Books each hold of the days before day that has no entry, and takes
    back what was booked for a hold that was released. Returns the ids of the entries."""
    made = []
    rows = holds.execute("SELECT order_no, state FROM holds WHERE day < ? ORDER BY number", (day,)).fetchall()
    with conn:
        for order_no, state in rows:
            goods = conn.execute("SELECT shop, cents FROM goods WHERE order_no = ?", (order_no,)).fetchone()
            if goods is None:
                continue
            seen, net = conn.execute("SELECT COUNT(*), COALESCE(SUM(cents), 0) FROM entries WHERE order_no = ?",
                                     (order_no,)).fetchone()
            if state == "held" and not seen:
                made.append(add(conn, goods["shop"], "writeoff", order_no, -goods["cents"], day))
            elif state == "released" and net:
                made.append(add(conn, goods["shop"], "correction", order_no, -net, day))
    log.info("run finished entries=%d", len(made))
    return made
