"""The close of the night: each count line gets what it differs, and the stock becomes what was counted."""
import logging

log = logging.getLogger("close")


def free_of(conn, key):
    row = conn.execute("SELECT free FROM stock WHERE hall = ? AND bin = ? AND sku = ?", key).fetchone()
    return row["free"] if row else 0


def set_free(conn, key, free):
    conn.execute("INSERT INTO stock VALUES (?, ?, ?, ?) ON CONFLICT (hall, bin, sku) DO UPDATE SET free = excluded.free",
                 key + (free,))


def run(conn, day):
    """Closes the lines of before day. Returns their ids."""
    rows = conn.execute("SELECT * FROM counts WHERE diff IS NULL AND at < ? ORDER BY at, line", (day,)).fetchall()
    before = {}
    with conn:
        for row in rows:
            key = (row["hall"], row["bin"], row["sku"])
            book = before.setdefault((row["round"],) + key, free_of(conn, key))  # a recount differs from the same book
            conn.execute("UPDATE counts SET book = ?, diff = ? WHERE line = ?", (book, row["qty"] - book, row["line"]))
            set_free(conn, key, row["qty"])
            log.info("line closed line=%s book=%d counted=%d", row["line"], book, row["qty"])
    log.info("close finished lines=%d", len(rows))
    return [row["line"] for row in rows]
