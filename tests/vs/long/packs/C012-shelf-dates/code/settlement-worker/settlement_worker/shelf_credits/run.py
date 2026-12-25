"""The nightly run: a credit for every parcel that has none and is owed one."""
import logging

from settlement_worker.shelf_credits import due, store

log = logging.getLogger("run")


def run(conn, day, lines, picks):
    """Makes the credits for the parcels that were dropped before day. Returns the ids."""
    made = []
    rows = conn.execute("SELECT d.parcel, d.order_no, d.day, p.hall FROM drops d JOIN parcels p USING (parcel) "
                        "WHERE d.day < ? AND d.parcel NOT IN (SELECT parcel FROM credits) ORDER BY d.parcel",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            cents = due.due(conn, lines, picks, row["parcel"], row["day"])
            if not cents:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["order_no"], row["parcel"], row["hall"], cents, day))
            log.info("credit made credit=%s order=%s parcel=%s cents=%d", ident, row["order_no"], row["parcel"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
