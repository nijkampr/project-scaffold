"""The nightly run: a claim for every order with a hold, and the claim taken back when the hold was released."""
import logging

log = logging.getLogger("run")


def carrier_of(conn, order_no, hot_from):
    """The carrier who answers for the box."""
    row = conn.execute("SELECT carrier FROM legs WHERE order_no = ? ORDER BY leg LIMIT 1", (order_no,)).fetchone()
    return row["carrier"] if row else None


def add(conn, order_no, carrier, cents, day, kind="claim"):
    row = conn.execute("SELECT MAX(CAST(substr(id, 4) AS INTEGER)) AS n FROM claims").fetchone()
    ident = "CL-%d" % ((row["n"] or 0) + 1)
    conn.execute("INSERT INTO claims (id, order_no, carrier, cents, kind, day) VALUES (?, ?, ?, ?, ?, ?)",
                 (ident, order_no, carrier, cents, kind, day))
    log.info("claim made claim=%s kind=%s order=%s carrier=%s cents=%d", ident, kind, order_no, carrier, cents)
    return ident


def take_back(conn, order_no, day):
    """An open claim is cancelled. What was sent gets a withdrawal, once."""
    conn.execute("UPDATE claims SET state = 'cancelled' WHERE order_no = ? AND state = 'open' AND kind = 'claim'", (order_no,))
    rows = conn.execute("SELECT carrier, SUM(cents) AS cents FROM claims WHERE order_no = ? AND state = 'sent' "
                        "GROUP BY carrier ORDER BY carrier", (order_no,)).fetchall()
    for row in rows:
        done = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM claims WHERE order_no = ? AND carrier = ? AND kind = "
                            "'withdrawal' AND state = 'open'", (order_no, row["carrier"])).fetchone()[0]
        if row["cents"] + done > 0:
            add(conn, order_no, row["carrier"], -(row["cents"] + done), day, "withdrawal")


def run(conn, holds, day):
    """holds: a connection to the store of the holds. Returns the ids of the claims made."""
    made = []
    rows = holds.execute("SELECT order_no, state, hot_from FROM holds WHERE day < ? ORDER BY number", (day,)).fetchall()
    with conn:
        for order_no, state, hot_from in rows:
            if state == "released":
                take_back(conn, order_no, day)
                continue
            if conn.execute("SELECT 1 FROM claims WHERE order_no = ?", (order_no,)).fetchone():
                continue
            goods = conn.execute("SELECT cents FROM goods WHERE order_no = ?", (order_no,)).fetchone()
            carrier = carrier_of(conn, order_no, hot_from)
            if goods and carrier:
                made.append(add(conn, order_no, carrier, goods["cents"], day))
    log.info("run finished made=%d", len(made))
    return made
