"""Events are written with the order and sent afterwards, so none is lost when the queue is away."""
import json
import logging

log = logging.getLogger("outbox")

SCHEMA = """
CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT NOT NULL, sent INTEGER DEFAULT 0,
                                   attempts INTEGER DEFAULT 0);
"""


#+ 2025-07-01 outbox: keep events until the queue took them
def put(conn, event):
    conn.execute("INSERT INTO outbox (body) VALUES (?)", (json.dumps(event, sort_keys=True),))


def waiting(conn, limit=100):
    return conn.execute("SELECT id, body, attempts FROM outbox WHERE sent = 0 ORDER BY id LIMIT ?", (limit,)).fetchall()
#-

#+ 2025-07-09 outbox: stop at the first failure so that the order of events holds
def flush(conn, transport, limit=100):
    sent = 0
    for row in waiting(conn, limit):
        try:
            transport(row["body"])
        except OSError as exc:
            conn.execute("UPDATE outbox SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
            log.warning("outbox send failed id=%d error=%s", row["id"], exc)
            break
        conn.execute("UPDATE outbox SET sent = 1 WHERE id = ?", (row["id"],))
        sent += 1
    return sent
#-

#+ 2026-01-20 outbox: say when an event is stuck at the head
def stuck(conn, after_attempts=10):
    rows = waiting(conn, 1)
    return bool(rows) and rows[0]["attempts"] >= after_attempts
#-
