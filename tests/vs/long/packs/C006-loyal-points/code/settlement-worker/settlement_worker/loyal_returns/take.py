"""The messages: points that were given, goods that were handed back, and a return that was no return after all."""
import logging

log = logging.getLogger("returns")


def take(conn, message):
    """message: kind "given" (order, account, points, cents, at), "return" (id, order, account, cents, how, at) or
    "withdraw" (id, at)."""
    with conn:
        if message["kind"] == "given":
            conn.execute("INSERT OR IGNORE INTO given VALUES (?, ?, ?, ?, ?)", (
                message["order"], message["account"], message["points"], message["cents"], message["at"][:10]))
            log.info("points noted order=%s account=%s points=%d cents=%d", message["order"], message["account"],
                     message["points"], message["cents"])
        elif message["kind"] == "return":
            _returned(conn, message)
        else:
            done = conn.execute("UPDATE returns SET state = 'withdrawn' WHERE id = ? AND id NOT IN (SELECT return_id FROM takes)",
                                (message["id"],)).rowcount
            log.info("return withdrawn return=%s done=%d", message["id"], done)


def _returned(conn, message):
    if conn.execute("SELECT 1 FROM returns WHERE id = ?", (message["id"],)).fetchone():
        return
    log.info("return taken return=%s order=%s account=%s cents=%d how=%s", message["id"], message["order"],
             message["account"] or "-", message["cents"], message["how"])
    state = "open"
    conn.execute("INSERT INTO returns VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
        message["id"], message["order"], message["account"], message["cents"], message["how"], state, message["at"][:10],
        message["at"]))
