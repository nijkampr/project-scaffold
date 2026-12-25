"""Finds who may have got a lot that is on hold, and makes a warning for each."""
import logging
import sqlite3

from checkout_api.recall_notices import store

log = logging.getLogger("find")


def holds_of(path):
    source = sqlite3.connect(path)
    source.row_factory = sqlite3.Row
    rows = source.execute("SELECT * FROM holds ORDER BY since, supplier, number, hall, lot").fetchall()
    source.close()
    return rows


def run(conn, day, holds):
    """Returns the ids of the warnings it made."""
    made = []
    with conn:
        for hold in holds_of(holds):
            have = {r[0] for r in conn.execute("SELECT order_no FROM notices WHERE supplier = ? AND number = ?",
                                               (hold["supplier"], hold["number"]))}
            rows = conn.execute("SELECT p.order_no, o.placed_at FROM picks p JOIN orders o USING (order_no) WHERE "
                                "o.hall = ? AND p.article = ? AND p.picked_at >= ? AND p.picked_at < ? "
                                "ORDER BY p.order_no", (hold["hall"], hold["article"], hold["on_at"], hold["since"]))
            for row in rows.fetchall():
                if row["order_no"] in have:
                    continue
                ident = store.next_id(conn)
                conn.execute("INSERT INTO notices VALUES (?, ?, ?, ?, ?, 'recall', 'open', ?, NULL, NULL)", (
                    ident, row["order_no"], hold["supplier"], hold["number"], hold["article"], day))
                log.info("notice made notice=%s order=%s supplier=%s number=%s hall=%s placed=%s", ident,
                         row["order_no"], hold["supplier"], hold["number"], hold["hall"], row["placed_at"])
                made.append(ident)
    return made
