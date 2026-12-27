"""The night run: a charge for every fine that has none yet."""
import logging

from settlement_worker.park_recharge import store

log = logging.getLogger("charge")

COMPANY = "company"


def payer(conn, fine):
    """Who the fine is charged to."""
    return fine["driven_by"] or COMPANY


def run(conn, day, fee_cents):
    """Charges what came in before the day. Returns the ids of the charges."""
    made = []
    rows = conn.execute("SELECT * FROM fines WHERE came_on < ? AND id NOT IN (SELECT fine FROM charges) ORDER BY id",
                        (day,)).fetchall()
    for row in rows:
        carrier = payer(conn, row)
        fee = 0 if carrier == COMPANY else fee_cents
        ident = store.next_id(conn, "charges", "PC")
        conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, 'open', NULL)",
                     (ident, row["id"], carrier, row["cents"], fee, day))
        log.info("charge made charge=%s fine=%s carrier=%s cents=%d fee=%d", ident, row["id"], carrier, row["cents"], fee)
        made.append(ident)
    conn.commit()
    return made
