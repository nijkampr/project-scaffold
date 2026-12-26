"""The transfer to the customers, Tuesday and Friday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    rows = conn.execute("SELECT id, cents FROM credits WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        conn.executemany("UPDATE credits SET state = 'sent', sent_on = ? WHERE id = ?", [(day, r["id"]) for r in rows])
    log.info("transfer sent credits=%d cents=%d", len(rows), sum(r["cents"] for r in rows))
    return len(rows)
