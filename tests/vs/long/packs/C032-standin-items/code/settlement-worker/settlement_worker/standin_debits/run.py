"""The night run: a debit for every delivered stand-in that has none."""
import logging

from settlement_worker.standin_debits import store

log = logging.getLogger("run")


def value(row):
    """What the stand-in is worth."""
    return row["sub_qty"] * row["sub_cents"]


def due(row):
    """What it costs the customer: its value, and never more than the packs it stands in for."""
    return min(value(row), row["cents_each"] * row["short"])


def take_over(conn, pick):
    """The copy of a pick of the checkout."""
    names = [r["name"] for r in conn.execute("PRAGMA table_info(lines)")]
    with conn:
        conn.execute("INSERT OR REPLACE INTO lines (%s) VALUES (%s)" % (", ".join(names), ", ".join("?" * len(names))),
                     [pick["msg" if name == "pick" else name] for name in names])


def run(conn, day):
    """Makes the debits of what was delivered up to day. Returns their ids."""
    rows = conn.execute("SELECT l.* FROM lines l JOIN deliveries d USING (order_no) WHERE d.day <= ? AND l.ok = 1 "
                        "AND l.state = 'in' AND l.pick NOT IN (SELECT pick FROM debits) ORDER BY l.pick", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            ident, cents = store.next_id(conn, "debits", "SB"), due(row)
            conn.execute("INSERT INTO debits VALUES (?, ?, ?, ?, ?, 'open', NULL)", (ident, row["pick"], row["order_no"], cents, day))
            log.info("debit made debit=%s pick=%s order=%s cents=%d", ident, row["pick"], row["order_no"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
