"""The nightly run: the interest of a card that filled up goes on the account of the shop."""
import logging

from ledger_service.stamp_bonus import store

log = logging.getLogger("book")


def run(conn, day):
    """Books the cards that have no entry yet. Returns the ids of the entries."""
    made = []
    rows = conn.execute("SELECT * FROM incoming WHERE day < ? AND card NOT IN (SELECT card FROM entries) ORDER BY day, card",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            ident = store.next_entry(conn)
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, NULL)",
                         (ident, row["shop"], row["card"], row["cents"], row["day"]))
            log.info("bonus booked entry=%s card=%s shop=%s cents=%d day=%s", ident, row["card"], row["shop"], row["cents"],
                     row["day"])
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
