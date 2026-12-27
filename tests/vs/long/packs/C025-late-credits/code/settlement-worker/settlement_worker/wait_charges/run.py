"""The nightly run: a charge for each late delivery that was the carrier's doing."""
import logging

from settlement_worker.wait_charges import store

log = logging.getLogger("charges")


def run(conn, day, grace, cents):
    """Looks at the late deliveries of the days before day. Returns the ids of the charges it made."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM lates WHERE day < ? AND carrier != 'own' AND drop_id NOT IN "
                            "(SELECT drop_id FROM charges) ORDER BY drop_id", (day,)).fetchall()
        for row in rows:
            if row["minutes"] <= grace:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, 'open', ?, NULL)",
                         (ident, row["drop_id"], row["carrier"], row["day"], cents, day))
            log.info("charge made charge=%s drop=%s carrier=%s minutes=%d cents=%d", ident, row["drop_id"],
                     row["carrier"], row["minutes"], cents)
            made.append(ident)
    return made
