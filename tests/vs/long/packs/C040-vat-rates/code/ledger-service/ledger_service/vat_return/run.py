"""Adds the entries of the books to the figures of the month."""
import logging

log = logging.getLogger("return")


def box_of(percent):
    """The box of the return a sale at this rate is in."""
    return "low" if percent == 9 else "high"


def add(conn, books):
    """Counts each entry of the books once, in the month of its day. books: the store of vat_books.
    Returns the number of entries."""
    row = conn.execute("SELECT value FROM position WHERE name = 'books'").fetchone()
    last = row["value"] if row else 0
    rows = books.execute("SELECT * FROM entries WHERE CAST(substr(id, 4) AS INTEGER) > ? "
                         "ORDER BY CAST(substr(id, 4) AS INTEGER)", (last,)).fetchall()
    with conn:
        for entry in rows:
            month, box = entry["day"][:7], box_of(entry["percent"])
            conn.execute("INSERT OR IGNORE INTO figures VALUES (?, ?, 0, 0)", (month, box))
            conn.execute("UPDATE figures SET cents = cents + ?, vat = vat + ? WHERE month = ? AND box = ?",
                         (entry["cents"], entry["vat"], month, box))
            log.info("entry counted entry=%s box=%s cents=%d vat=%d", entry["id"], box, entry["cents"], entry["vat"])
        if rows:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('books', ?)", (int(rows[-1]["id"][3:]),))
    log.info("run finished entries=%d", len(rows))
    return len(rows)
