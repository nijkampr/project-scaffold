"""Counts the deliveries that left each hall."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Counts the days before day that have no count yet. Returns how many rows it made."""
    seen = {}
    for row in conn.execute("SELECT * FROM scans WHERE day < ? ORDER BY seq", (day,)):
        seen.setdefault((row["hall"], row["day"]), set()).add(row["booking"])
    made = 0
    with conn:
        for (hall, of), bookings in sorted(seen.items()):
            if conn.execute("SELECT 1 FROM loads WHERE hall = ? AND day = ?", (hall, of)).fetchone():
                continue
            conn.execute("INSERT INTO loads VALUES (?, ?, ?)", (hall, of, len(bookings)))
            log.info("counted hall=%s day=%s deliveries=%d", hall, of, len(bookings))
            made += 1
    return made
