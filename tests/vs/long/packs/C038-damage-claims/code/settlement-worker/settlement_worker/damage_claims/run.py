"""The nightly run: a claim for every report in time that has none."""
import logging

from settlement_worker.damage_claims import store

log = logging.getLogger("run")


def contract(conn, carrier, day):
    """The contract of a carrier that holds for what was delivered on day."""
    return conn.execute("SELECT * FROM contracts WHERE carrier = ? AND from_day <= ? ORDER BY from_day DESC LIMIT 1",
                        (carrier, day)).fetchone()


def amount(value_cents, terms):
    """What the carrier is claimed for goods worth value_cents, under its contract."""
    return min(value_cents, terms["cap_cents"])


def due(conn, day):
    """The reports up to and including the day before day that are to be claimed."""
    return conn.execute("SELECT * FROM damages WHERE day < ? AND in_time = 1 AND report NOT IN (SELECT report FROM claims) "
                        "ORDER BY report", (day,)).fetchall()


def run(conn, day):
    """Returns the ids of the claims it made."""
    made = []
    with conn:
        for row in due(conn, day):
            cents = amount(row["value_cents"], contract(conn, row["carrier"], row["delivered_day"]))
            ident = store.next_id(conn)
            conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, 'open', NULL, NULL, 'run')",
                         (ident, row["report"], row["carrier"], cents, day))
            log.info("claim made claim=%s report=%s carrier=%s value=%d cents=%d", ident, row["report"], row["carrier"],
                     row["value_cents"], cents)
            made.append(ident)
    return made
