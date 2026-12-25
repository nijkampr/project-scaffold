"""The nightly run: money back for a gift plan that was handed in."""
import datetime as dt
import logging

log = logging.getLogger("gifts")


def run(conn, day, period_days):
    """The refunds of the gifts handed in before a day: [(gift, cents)]."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM gifts WHERE returned_on < ? AND id NOT IN (SELECT gift FROM refunds) "
                                "ORDER BY id", (day,)).fetchall():
            used = (dt.date.fromisoformat(row["returned_on"]) - dt.date.fromisoformat(row["from_day"])).days
            left = max(0, min(row["days"], row["days"] - used))
            cents = row["cents"] * left // period_days
            if cents:
                conn.execute("INSERT INTO refunds VALUES (?, ?, ?)", (row["id"], cents, day))
                log.info("gift refunded gift=%s cents=%d", row["id"], cents)
                made.append((row["id"], cents))
    log.info("run finished day=%s gifts=%d", day, len(made))
    return made
