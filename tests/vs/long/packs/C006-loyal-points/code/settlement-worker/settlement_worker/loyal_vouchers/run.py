"""The nightly run: vouchers that are a year old lapse."""
import datetime as dt
import logging

log = logging.getLogger("vouchers")


def run(conn, day, days=365):
    """Returns the ids of the vouchers that lapsed."""
    cutoff = (dt.date.fromisoformat(day) - dt.timedelta(days=days)).isoformat()
    with conn:
        rows = conn.execute("SELECT id FROM vouchers WHERE state = 'open' AND day <= ? ORDER BY id", (cutoff,)).fetchall()
        for row in rows:
            conn.execute("UPDATE vouchers SET state = 'lapsed' WHERE id = ?", (row["id"],))
            log.info("voucher lapsed voucher=%s", row["id"])
    return [row["id"] for row in rows]
