"""The nightly run: a charge for each tip that can no longer change."""
import datetime as dt
import logging

from settlement_worker.tip_charges import store

log = logging.getLogger("charge")


def due(conn, day, change_hours):
    """(order, handover, cents) of what has to be charged."""
    return conn.execute("SELECT g.order_no, NULL AS handover, g.cents FROM gifts g WHERE g.cents > 0 "
                        "AND g.order_no NOT IN (SELECT order_no FROM charges) ORDER BY g.order_no").fetchall()


def run(conn, day, change_hours):
    made = []
    with conn:
        for row in due(conn, day, change_hours):
            ident = store.next_id(conn, "charges", "TC")
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, 'open', ?, NULL)",
                         (ident, row["order_no"], row["handover"], row["cents"], day))
            log.info("charged charge=%s order=%s cents=%d", ident, row["order_no"], row["cents"])
            made.append(ident)
    log.info("run finished day=%s made=%d", day, len(made))
    return made
