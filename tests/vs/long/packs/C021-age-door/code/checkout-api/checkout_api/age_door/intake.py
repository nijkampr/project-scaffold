"""The messages of the handhelds, and what the night does with a drop without one."""
import logging

log = logging.getLogger("intake")


def take(conn, message):
    """message: {"msg", "drop", "result": "ok" or "refused", "at", "app"}. Returns whether it was written."""
    if conn.execute("SELECT 1 FROM drops WHERE id = ?", (message["drop"],)).fetchone() is None:
        log.warning("check for an unknown drop msg=%s drop=%s", message["msg"], message["drop"])
        return False
    with conn:
        conn.execute("INSERT OR REPLACE INTO checks VALUES (?, ?, ?, ?)",
                     (message["drop"], message["result"], message["at"], message["msg"]))
    log.info("check taken msg=%s drop=%s result=%s at=%s app=%s", message["msg"], message["drop"], message["result"],
             message["at"], message["app"])
    return True


def close(conn, day):
    """A drop of the day without a check was not handed over: the goods for adults go back. Returns the drops."""
    rows = conn.execute("SELECT * FROM drops WHERE day = ? AND id NOT IN (SELECT drop_id FROM checks) ORDER BY id",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO checks VALUES (?, 'refused', ?, 'close')", (row["id"], day + "T22:00:00Z"))
            log.info("no check at the door drop=%s round=%s door=%s customer=%s result=refused", row["id"], row["round"],
                     row["door"], row["customer"])
    log.info("day closed day=%s unchecked=%d", day, len(rows))
    return [row["id"] for row in rows]
