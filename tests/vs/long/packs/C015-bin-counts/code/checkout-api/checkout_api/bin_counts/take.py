"""A count line of a handheld."""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """message: line, round, hall, bin, label (what was scanned), qty (what was keyed), at. Returns the line id, or None
    for a label nobody knows and for a line that is in already."""
    found = conn.execute("SELECT sku FROM labels WHERE code = ? AND units = 1", (message["label"],)).fetchone()
    if found is None:
        log.info("label not known line=%s label=%s", message["line"], message["label"])
        return None
    with conn:
        done = conn.execute("INSERT OR IGNORE INTO counts (line, round, hall, bin, sku, qty, at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (message["line"], message["round"], message["hall"], message["bin"], found["sku"], message["qty"],
                             message["at"]))
    if not done.rowcount:
        return None
    log.info("count line taken line=%s hall=%s bin=%s label=%s qty=%d", message["line"], message["hall"], message["bin"],
             message["label"], message["qty"])
    return message["line"]
