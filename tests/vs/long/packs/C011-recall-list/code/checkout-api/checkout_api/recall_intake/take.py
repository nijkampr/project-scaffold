"""Empties the inbox: each message of a supplier becomes a recall with its lots."""
import logging

log = logging.getLogger("take")


def run(conn, day):
    """Takes the messages that came in before day. Returns how many lots are new."""
    total = 0
    rows = conn.execute("SELECT * FROM inbox WHERE at < ? ORDER BY seq", (day,)).fetchall()
    with conn:
        for row in rows:
            lots = [lot for lot in row["lots"].split(",") if lot]
            conn.execute("INSERT OR IGNORE INTO recalls VALUES (?, ?, ?, ?)",
                         (row["supplier"], row["number"], row["article"], row["at"]))
            added = 0
            for lot in lots:
                conn.execute("INSERT OR REPLACE INTO lots VALUES (?, ?, ?, ?, ?)",
                             (row["supplier"], row["number"], row["article"], lot, row["at"]))
                added += 1
            log.info("message read supplier=%s number=%s revision=%d article=%s lots=%s added=%d", row["supplier"],
                     row["number"], row["revision"], row["article"], row["lots"], added)
            total += added
            conn.execute("DELETE FROM inbox WHERE seq = ?", (row["seq"],))
    return total
