"""The nightly run: a credit for each order that was at its point after its window."""
import datetime as dt
import logging

from settlement_worker.wait_points import store

log = logging.getLogger("points")


def minutes_late(row):
    """Whole minutes from the end of the window to the scan, below zero for one that was early."""
    end = dt.datetime.fromisoformat(row["day"] + "T" + row["ends"])
    return int((dt.datetime.fromisoformat(row["scanned"][:19]) - end).total_seconds()) // 60


def run(conn, day, grace, cents):
    """Looks at the orders of the days before day. Returns the ids of the credits it made."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM ready WHERE day < ? AND id NOT IN (SELECT ready FROM credits) ORDER BY id",
                            (day,)).fetchall()
        for row in rows:
            minutes = minutes_late(row)
            if minutes <= grace:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, 'open', ?)",
                         (ident, row["id"], row["order_no"], cents, day))
            log.info("point credit made credit=%s ready=%s order=%s minutes=%d cents=%d", ident, row["id"],
                     row["order_no"], minutes, cents)
            made.append(ident)
    return made
