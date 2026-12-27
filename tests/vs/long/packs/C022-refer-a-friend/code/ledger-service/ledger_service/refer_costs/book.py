"""The nightly run: the credit that was given goes on the marketing account."""
import logging

from ledger_service.refer_costs import entries

log = logging.getLogger("book")


def run(conn, grants, day):
    """grants: the store of the credit. A line for each grant that has none. Returns the ids of the entries."""
    have = {row["grant_id"] for row in conn.execute("SELECT grant_id FROM entries")}
    made = []
    with conn:
        for row in grants.execute("SELECT * FROM grants ORDER BY id").fetchall():
            if row["id"] in have:
                continue
            ident = entries.add(conn, row["invite"], row["id"], "cost", row["cents"], day)
            log.info("cost booked entry=%s invite=%s cents=%d", ident, row["invite"], row["cents"])
            made.append(ident)
    return made
