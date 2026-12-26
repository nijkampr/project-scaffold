"""What is scanned at goods in, and putting it away."""
import logging

log = logging.getLogger("goods")


def take(conn, message):
    """message: id, hall, bin, label (what was scanned), qty (what was keyed), at."""
    found = conn.execute("SELECT sku FROM labels WHERE code = ? AND units = 1", (message["label"],)).fetchone()
    if found is None:
        log.info("label not known receipt=%s label=%s", message["id"], message["label"])
        return None
    with conn:
        conn.execute("INSERT OR IGNORE INTO receipts (id, hall, bin, sku, pieces, at) VALUES (?, ?, ?, ?, ?, ?)",
                     (message["id"], message["hall"], message["bin"], found["sku"], message["qty"], message["at"]))
    log.info("goods taken receipt=%s hall=%s bin=%s label=%s qty=%d", message["id"], message["hall"], message["bin"],
             message["label"], message["qty"])
    return message["id"]


def put(conn, day):
    """Adds what came in before day to the bins. Returns how many receipts."""
    rows = conn.execute("SELECT * FROM receipts WHERE put = 0 AND at < ? ORDER BY at, id", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO shelf VALUES (?, ?, ?, ?) ON CONFLICT (hall, bin, sku) DO UPDATE SET "
                         "pieces = pieces + excluded.pieces", (row["hall"], row["bin"], row["sku"], row["pieces"]))
            conn.execute("UPDATE receipts SET put = 1 WHERE id = ?", (row["id"],))
    log.info("put away receipts=%d", len(rows))
    return len(rows)
