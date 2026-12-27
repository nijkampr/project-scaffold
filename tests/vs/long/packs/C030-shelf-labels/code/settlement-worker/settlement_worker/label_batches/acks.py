"""What the gateway says about a message."""
import logging

log = logging.getLogger("acks")


def show(conn, row, moment):
    conn.execute("INSERT OR REPLACE INTO labels VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (row["shop"], row["sku"], row["msg"], row["cents"], row["multi"], row["multi_cents"],
                  max(moment, row["show_from"])))


def take(conn, message):
    """message: {"msg", "status": "shown" or "failed", "at"}. A message that fails is sent once more right away. Returns
    whether the status changed the message."""
    row = conn.execute("SELECT * FROM sends WHERE msg = ?", (message["msg"],)).fetchone()
    if row is None:
        log.warning("status for a message that is not here msg=%s", message["msg"])
        return False
    if row["state"] != "sent":
        log.info("status for a closed message msg=%s status=%s", message["msg"], message["status"])
        return False
    status = message["status"]
    with conn:
        if status == "failed" and row["attempt"] == 1:
            conn.execute("UPDATE sends SET attempt = 2 WHERE msg = ?", (row["msg"],))
            log.info("sent once more msg=%s", row["msg"])
            return True
        state = "failed" if status == "failed" else "shown"
        conn.execute("UPDATE sends SET state = ?, state_at = ? WHERE msg = ?", (state, message["at"], row["msg"]))
        if state == "shown":
            show(conn, row, message["at"])
    log.info("status taken msg=%s status=%s", message["msg"], status)
    return True
