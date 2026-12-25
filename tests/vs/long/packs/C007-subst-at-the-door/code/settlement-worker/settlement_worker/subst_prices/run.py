"""The run of the early morning: a price difference for every pick that has none yet."""
import logging

from settlement_worker.subst_prices import store

log = logging.getLogger("prices")


def difference_of(row):
    """What the customer pays on top (above zero) or gets back (below zero) for one pick."""
    if row["rule"] == "none" or not row["sub_packs"]:
        return -row["short"] * row["cents_each"]
    cents = row["sub_packs"] * row["sub_cents_each"] - row["packs"] * row["cents_each"]
    if row["rule"] == "capped":
        return min(cents, 0)
    return cents


def run(conn, day):
    """Returns the ids of the differences it made. A pick that costs what was ordered gets none."""
    made = []
    rows = conn.execute("SELECT * FROM picks WHERE id NOT IN (SELECT pick FROM differences) ORDER BY picked_at, id").fetchall()
    with conn:
        for row in rows:
            cents = difference_of(row)
            if not cents:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO differences VALUES (?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["id"], row["order_no"], cents, day))
            log.info("difference made difference=%s pick=%s order=%s cents=%d", ident, row["id"], row["order_no"], cents)
            made.append(ident)
    return made
