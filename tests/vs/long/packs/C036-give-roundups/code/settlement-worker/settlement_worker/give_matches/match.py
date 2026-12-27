"""The rows of a match: what a firm pays on top of the gifts of a month."""
import logging

log = logging.getLogger("match")


def calendar_on(gifts, day):
    """The charity of the calendar on a day."""
    return gifts.execute("SELECT charity FROM turns WHERE from_at <= ? ORDER BY from_at DESC LIMIT 1",
                         (day + "T23:59:59Z",)).fetchone()[0]


def match(conn, gifts, month, name, day):
    """Adds a row for each gift of a month that is for this charity. gifts: the store of the checkout. Returns the cents."""
    found = gifts.execute("SELECT last_day FROM months WHERE first_day = ?", (month,)).fetchone()
    rows = gifts.execute("SELECT * FROM gifts WHERE state = 'ok' AND cents > 0 AND deliver_on BETWEEN ? AND ? ORDER BY order_no",
                         (month, found["last_day"])).fetchall()
    total = 0
    with conn:
        for row in rows:
            if calendar_on(gifts, row["deliver_on"]) != name:
                continue
            total += conn.execute("INSERT OR IGNORE INTO matches VALUES (?, ?, ?, ?, ?)",
                                  (month, name, row["order_no"], row["cents"], day)).rowcount * row["cents"]
    log.info("matched month=%s charity=%s cents=%d", month, name, total)
    return total
