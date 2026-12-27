"""What the tills of the pickup points send."""
import logging

log = logging.getLogger("counter")


def take(conn, message):
    """message: {"msg", "pickup", "result": "ok" or "refused", "at"}. Returns whether it was written."""
    if conn.execute("SELECT 1 FROM pickups WHERE id = ?", (message["pickup"],)).fetchone() is None:
        log.warning("check for an unknown pickup msg=%s pickup=%s", message["msg"], message["pickup"])
        return False
    with conn:
        conn.execute("INSERT OR REPLACE INTO checks VALUES (?, ?, ?, ?)",
                     (message["pickup"], message["result"], message["at"], message["msg"]))
    log.info("check taken msg=%s pickup=%s result=%s at=%s", message["msg"], message["pickup"], message["result"],
             message["at"])
    return True


def close(conn, day):
    """A pickup of the day that was fetched without a check does not exist: the till asks first. What nobody fetched is
    refused."""
    rows = conn.execute("SELECT id FROM pickups WHERE day = ? AND id NOT IN (SELECT pickup_id FROM checks) ORDER BY id",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO checks VALUES (?, 'refused', ?, 'close')", (row["id"], day + "T22:00:00Z"))
    log.info("day closed day=%s unchecked=%d", day, len(rows))
    return [row["id"] for row in rows]
