"""The nightly run: a claim on the supplier for goods that had too few days when they came in."""
import datetime as dt
import logging

from ledger_service.shelf_claims import store

log = logging.getLogger("claim")


def run(conn, day, min_days):
    """Claims what came in up to day with fewer days left than agreed. Returns the ids."""
    made = []
    rows = conn.execute("SELECT * FROM arrivals WHERE day <= ? ORDER BY arrival", (day,)).fetchall()
    with conn:
        for row in rows:
            left = (dt.date.fromisoformat(row["bb"]) - dt.date.fromisoformat(row["day"])).days
            if left >= min_days:
                continue
            if conn.execute("SELECT 1 FROM claims WHERE note = ?", (row["note"],)).fetchone():
                continue
            ident = store.next_id(conn)
            cents = row["packs"] * row["cents_each"]
            conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?)",
                         (ident, row["arrival"], row["note"], row["supplier"], cents, day))
            log.info("claim made claim=%s arrival=%s note=%s cents=%d", ident, row["arrival"], row["note"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
