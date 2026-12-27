"""A claim for each day and kind, from what the depots counted."""
import logging

from settlement_worker.deposit_scheme import store

log = logging.getLogger("claim")


def run(conn, day, rates):
    """Claims the days before day that have no claim yet. Returns the ids."""
    rows = conn.execute("SELECT day, kind, SUM(containers) AS containers FROM counts c WHERE day < ? AND NOT EXISTS "
                        "(SELECT 1 FROM claims x WHERE x.day = c.day AND x.kind = c.kind) GROUP BY day, kind "
                        "ORDER BY day, kind", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            if not row["containers"]:
                continue
            ident, cents = store.next_id(conn), row["containers"] * rates[row["kind"]]
            conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["day"], row["kind"], row["containers"], cents, day))
            log.info("claim made claim=%s day=%s kind=%s containers=%d cents=%d", ident, row["day"], row["kind"],
                     row["containers"], cents)
            made.append(ident)
    return made


def send(conn, day):
    """Sends the open claims. Returns how many."""
    with conn:
        many = conn.execute("UPDATE claims SET state = 'sent', sent_on = ? WHERE state = 'open'", (day,)).rowcount
    log.info("claims sent claims=%d", many)
    return many
