"""The nightly run: the fee for every order that went back, and the debit of a Wednesday."""
import logging

log = logging.getLogger("charge")


def next_id(conn):
    return "RC-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0]


def run(conn, day, fee_cents):
    """Returns the ids of the charges it made."""
    rows = conn.execute("SELECT * FROM backs WHERE day < ? AND stop NOT IN (SELECT stop FROM charges) ORDER BY stop",
                        (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            ident = next_id(conn)
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, 'open', NULL)",
                         (ident, row["stop"], row["order_no"], fee_cents, day))
            log.info("charged charge=%s order=%s stop=%s cents=%d", ident, row["order_no"], row["stop"], fee_cents)
            made.append(ident)
    return made


def collect(conn, day):
    """What is open is debited. Returns how many."""
    with conn:
        count = conn.execute("UPDATE charges SET state = 'collected', collected_on = ? WHERE state = 'open' AND day < ?",
                             (day, day)).rowcount
    log.info("debit sent charges=%d", count)
    return count
