"""The nightly run: a credit for each delivery that came after its window."""
import logging

from settlement_worker.wait_credits import store

log = logging.getLogger("credits")


def minutes_late(row):
    """Whole minutes from the end of the window to the arrival, below zero for one that was early."""
    end = int(row["ends"][:2]) * 60 + int(row["ends"][3:5])
    arrived = int(row["arrived"][11:13]) * 60 + int(row["arrived"][14:16])
    return (arrived - end + 720) % 1440 - 720


def run(conn, day, grace, cents):
    """Looks at the deliveries of the days before day. Returns the ids of the credits it made."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM deliveries WHERE day < ? ORDER BY drop_id", (day,)).fetchall()
        for row in rows:
            minutes = minutes_late(row)
            if minutes <= grace:
                continue
            if conn.execute("SELECT 1 FROM credits WHERE order_no = ?", (row["order_no"],)).fetchone():
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, 'open', ?, NULL, 'run')",
                         (ident, row["drop_id"], row["order_no"], row["shop"], row["day"], cents, day))
            log.info("credit made credit=%s drop=%s order=%s minutes=%d cents=%d", ident, row["drop_id"],
                     row["order_no"], minutes, cents)
            made.append(ident)
    return made
