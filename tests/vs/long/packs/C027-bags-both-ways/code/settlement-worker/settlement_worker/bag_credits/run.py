"""The nightly run: a credit for every hand-in of the days before."""
import logging

from settlement_worker.bag_credits import store

log = logging.getLogger("run")


def run(conn, day, cents):
    """cents: what a cool bag is worth. Returns the ids of the credits it made."""
    made = []
    rows = conn.execute("SELECT * FROM handins WHERE done = 0 AND day < ? ORDER BY day, msg", (day,)).fetchall()
    with conn:
        for row in rows:
            n = row["cool"]
            if n:
                ident = store.next_id(conn)
                conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, 'open', ?, NULL, NULL)",
                             (ident, row["msg"], row["customer"], n * cents, day))
                log.info("credit made credit=%s msg=%s order=%s cents=%d", ident, row["msg"], row["order_no"], n * cents)
                made.append(ident)
            conn.execute("UPDATE handins SET done = 1 WHERE msg = ?", (row["msg"],))
    log.info("run finished made=%d", len(made))
    return made
