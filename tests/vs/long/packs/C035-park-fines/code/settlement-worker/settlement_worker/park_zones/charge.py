"""The night run: what a day pass of a zone cost is charged to who had the van."""
import logging

from settlement_worker.park_zones import store

log = logging.getLogger("charge")

COMPANY = "company"


def payer(conn, row):
    """Who a pass is charged to: the carrier of the van, or for a van of the pool the carrier of the round."""
    van = conn.execute("SELECT carrier FROM vans WHERE plate = ?", (row["plate"],)).fetchone()
    return (van["carrier"] if van else "") or row["driven_by"] or COMPANY


def run(conn, day):
    """Charges the passes of the days before. Returns the ids of the charges."""
    made = []
    rows = conn.execute("SELECT * FROM passes WHERE day < ? AND id NOT IN (SELECT pass FROM charges) ORDER BY id",
                        (day,)).fetchall()
    for row in rows:
        carrier = payer(conn, row)
        ident = store.next_id(conn, "charges", "PZ")
        conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?)", (ident, row["id"], carrier, row["cents"], day))
        log.info("pass charged charge=%s pass=%s carrier=%s cents=%d", ident, row["id"], carrier, row["cents"])
        made.append(ident)
    conn.commit()
    return made
