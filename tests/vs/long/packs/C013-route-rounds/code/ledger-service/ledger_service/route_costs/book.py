"""Books what the carriers are paid on the accounts of the shops."""
import logging

from ledger_service.route_costs import store

log = logging.getLogger("book")


def next_id(conn):
    return "RE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]


def add(conn, shop, kind, ref, round_id, cents, day, corrects=None):
    ident = next_id(conn)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (ident, shop, kind, ref, round_id, cents, day,
                                                                      corrects))
    return ident


def run(conn, day, price_cents=160):
    """Books each line that came in and has no entry yet: every shop of the round pays for its stops. Returns the ids."""
    rows = conn.execute("SELECT * FROM incoming WHERE ref NOT IN (SELECT ref FROM entries) ORDER BY ref").fetchall()
    made = []
    with conn:
        for row in rows:
            for load in conn.execute("SELECT * FROM loads WHERE round = ? ORDER BY shop", (row["round"],)).fetchall():
                cents = load["stops"] * price_cents
                ident = add(conn, load["shop"], "round", row["ref"], row["round"], cents, day)
                log.info("entry booked entry=%s ref=%s shop=%s cents=%d", ident, row["ref"], load["shop"], cents)
                made.append(ident)
    return made
