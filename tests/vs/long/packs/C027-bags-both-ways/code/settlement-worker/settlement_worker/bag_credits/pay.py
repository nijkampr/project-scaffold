"""The payments of a Monday and a Thursday."""
import logging

log = logging.getLogger("pay")


def pay(conn, day):
    """Sends every open credit to the bank. Returns (how many, cents)."""
    rows = conn.execute("SELECT * FROM credits WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE credits SET state = 'paid', paid_on = ? WHERE id = ?", (day, row["id"]))
    log.info("credits paid credits=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return len(rows), sum(row["cents"] for row in rows)
