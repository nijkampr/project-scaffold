"""Books the share of a shop in a stand-in that is dearer than what was ordered."""
import logging

from ledger_service.standin_shares import store

log = logging.getLogger("book")


def value(row):
    """What the stand-in is worth."""
    return row["sub_qty"] * row["sub_cents"]


def share(row):
    """What the shop pays: the part of the value above the list price of the packs it stands in for."""
    return max(0, value(row) - row["cents_each"] * row["short"])


def take_over(conn, pick):
    """The copy of a pick of the checkout."""
    names = [r["name"] for r in conn.execute("PRAGMA table_info(picks)")]
    with conn:
        conn.execute("INSERT OR REPLACE INTO picks (%s) VALUES (%s)" % (", ".join(names), ", ".join("?" * len(names))),
                     [pick["msg" if name == "pick" else name] for name in names])


def run(conn, day):
    """Books what was delivered up to day and has no entry yet. Returns the ids."""
    rows = conn.execute("SELECT p.* FROM picks p JOIN deliveries d USING (order_no) WHERE d.day <= ? AND p.ok = 1 "
                        "AND p.state = 'in' AND p.pick NOT IN (SELECT pick FROM entries) ORDER BY p.pick", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            cents = share(row)
            if not cents:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, NULL)", (ident, row["shop"], row["pick"], cents, day))
            log.info("entry booked entry=%s shop=%s pick=%s cents=%d", ident, row["shop"], row["pick"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
