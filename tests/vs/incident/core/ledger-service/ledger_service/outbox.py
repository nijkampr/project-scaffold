"""Events wait in the store until the queue took them."""
import json
import logging

from ledger_service.events import publish

log = logging.getLogger("outbox")

SCHEMA = """
CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT NOT NULL, sent INTEGER DEFAULT 0);
"""


#+ 2025-07-04 outbox: write the event with the entry
def put(conn, event):
    conn.execute("INSERT INTO outbox (body) VALUES (?)", (json.dumps(event, sort_keys=True),))
#-

#+ 2025-09-05 outbox: send what waits, oldest first
def flush(conn, transport):
    sent = 0
    for row in conn.execute("SELECT id, body FROM outbox WHERE sent = 0 ORDER BY id").fetchall():
        if not publish.send(transport, json.loads(row[1])):
            break
        conn.execute("UPDATE outbox SET sent = 1 WHERE id = ?", (row[0],))
        sent += 1
    return sent
#-
