"""The transfer of a Monday: what is open goes to the bank."""
import logging

log = logging.getLogger("send")


def run(conn, day):
    with conn:
        rows = conn.execute("SELECT id, cents FROM refunds WHERE state = 'open' ORDER BY id").fetchall()
        for row in rows:
            conn.execute("UPDATE refunds SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    return rows
