"""A request sent twice does its work once."""
import hashlib
import json
import logging

log = logging.getLogger("idempotency")

SCHEMA = """
CREATE TABLE IF NOT EXISTS request_keys (key TEXT PRIMARY KEY, body_hash TEXT, answer TEXT, created_at INTEGER);
"""


class Conflict(Exception):
    pass


#+ 2025-06-17 idempotency: remember the answer of a request by its key
def body_hash(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def once(conn, key, body, now, work):
    row = conn.execute("SELECT body_hash, answer FROM request_keys WHERE key = ?", (key,)).fetchone()
    if row is not None:
        if row["body_hash"] != body_hash(body):
            log.warning("key reused with another body key=%s", key)
            raise Conflict(key)
        return json.loads(row["answer"])
    answer = work()
    conn.execute("INSERT INTO request_keys VALUES (?, ?, ?, ?)", (key, body_hash(body), json.dumps(answer), now))
    return answer
#-

#+ 2025-08-26 idempotency: forget keys after a day
def expire(conn, now, keep_seconds=86400):
    cursor = conn.execute("DELETE FROM request_keys WHERE created_at < ?", (now - keep_seconds,))
    return cursor.rowcount
#-
