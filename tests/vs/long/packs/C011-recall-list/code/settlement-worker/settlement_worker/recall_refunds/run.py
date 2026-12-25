"""A refund for each warning that has none yet."""
import logging
import sqlite3

from settlement_worker.recall_refunds import store

log = logging.getLogger("run")


def warned(path):
    """The warnings that stand, in the order they were made."""
    source = sqlite3.connect(path)
    source.row_factory = sqlite3.Row
    rows = source.execute("SELECT * FROM notices WHERE kind = 'recall' AND state != 'withdrawn' "
                          "ORDER BY CAST(substr(id, 4) AS INTEGER)").fetchall()
    source.close()
    return rows


def run(conn, day, notices):
    """Returns the ids of the refunds it made."""
    made = []
    with conn:
        for row in warned(notices):
            key = (row["order_no"], row["supplier"], row["number"])
            if conn.execute("SELECT 1 FROM refunds WHERE order_no = ? AND supplier = ? AND number = ? UNION ALL "
                            "SELECT 1 FROM by_hand WHERE order_no = ? AND supplier = ? AND number = ?",
                            key + key).fetchone():
                continue
            cents = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM money WHERE order_no = ? AND article = ?",
                                 (row["order_no"], row["article"])).fetchone()[0]
            if cents <= 0:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, 'open', ?, NULL)",
                         (ident,) + key + (row["article"], cents, day))
            log.info("refund made refund=%s order=%s supplier=%s number=%s cents=%d", ident, row["order_no"],
                     row["supplier"], row["number"], cents)
            made.append(ident)
    return made
