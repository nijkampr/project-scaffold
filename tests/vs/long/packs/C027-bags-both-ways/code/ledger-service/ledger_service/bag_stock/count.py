"""The shelf scanners, and the count of a night."""
import logging

log = logging.getLogger("count")


def take(conn, message):
    """message: {msg, device, scan, hall, kind, bags, day}. Says whether it is a stack that was not counted yet."""
    if conn.execute("SELECT 1 FROM moves WHERE msg = ?", (message["msg"],)).fetchone():
        return False
    log.info("stack taken msg=%s hall=%s kind=%s bags=%d", message["msg"], message["hall"], message["kind"], message["bags"])
    with conn:
        conn.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?, ?)", tuple(
            message[key] for key in ("msg", "device", "scan", "hall", "kind", "bags", "day")))
    return True


def run(conn, day):
    """Counts each day before day that has no count. Returns how many rows it made."""
    rows = conn.execute("SELECT day, hall, kind, SUM(bags) FROM moves WHERE day < ? AND day NOT IN (SELECT day FROM stock) "
                        "GROUP BY day, hall, kind", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO stock VALUES (?, ?, ?, ?)", tuple(row))
            log.info("counted day=%s hall=%s kind=%s bags=%d", *row)
    return len(rows)
