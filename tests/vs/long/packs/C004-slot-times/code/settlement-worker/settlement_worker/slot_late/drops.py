"""What the devices of the drivers say: when they were at the door."""
import logging

log = logging.getLogger("drops")


def take_in(conn):
    """Moves the messages of the list into arrivals."""
    for row in conn.execute("SELECT * FROM inbox ORDER BY seq").fetchall():
        conn.execute("INSERT OR IGNORE INTO arrivals VALUES (?, ?, ?)", (row["booking"], row["arrived"], row["msg"]))
        log.info("drop taken msg=%s booking=%s visit=%d arrived=%s", row["msg"], row["booking"], row["visit"],
                 row["arrived"])
    conn.execute("DELETE FROM inbox")
