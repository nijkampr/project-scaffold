"""The nightly run: a charge for every broken cage that has none."""
import logging

from settlement_worker.damage_cages import store

log = logging.getLogger("run")


def contract(conn, carrier, day):
    return conn.execute("SELECT * FROM contracts WHERE carrier = ? AND from_day <= ? ORDER BY from_day DESC LIMIT 1",
                        (carrier, day)).fetchone()


def amount(value_cents, terms):
    """What the carrier is charged for a cage worth value_cents."""
    return min(value_cents, terms["cap_cents"])


def run(conn, day):
    """Returns the ids of the charges it made."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM cages WHERE day < ? AND id NOT IN (SELECT cage FROM charges) ORDER BY id",
                            (day,)).fetchall()
        for row in rows:
            cents = amount(row["value_cents"], contract(conn, row["carrier"], row["day"]))
            ident = store.next_id(conn)
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, 'open', NULL, NULL)",
                         (ident, row["id"], row["carrier"], cents, day))
            log.info("cage charged charge=%s cage=%s carrier=%s value=%d cents=%d", ident, row["id"], row["carrier"],
                     row["value_cents"], cents)
            made.append(ident)
    return made
