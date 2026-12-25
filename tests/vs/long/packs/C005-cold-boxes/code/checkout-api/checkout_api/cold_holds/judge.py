"""At night: which packings of the day were too warm for too long."""
import datetime as dt
import logging

log = logging.getLogger("judge")
ALLOWED = 30  # minutes above the limit a packing may have had in all


def stamp(text):
    return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")


def warm(conn, order_no, limit):
    """(minutes above the limit, when the first of them was) for a packing."""
    hot = [row["at"] for row in conn.execute("SELECT at FROM readings WHERE order_no = ? AND temp > ? ORDER BY at",
                                             (order_no, limit))]
    if not hot:
        return 0, None
    return int((stamp(hot[-1]) - stamp(hot[0])).total_seconds()) // 60, hot[0]


def run(conn, day, limit):
    """A hold for every packing of the day that was warm too long and has none. Returns the orders."""
    made = []
    rows = conn.execute("SELECT * FROM packings WHERE day = ? AND order_no NOT IN (SELECT order_no FROM holds) "
                        "ORDER BY order_no", (day,)).fetchall()
    with conn:
        for row in rows:
            minutes, first = warm(conn, row["order_no"], limit)
            if minutes <= ALLOWED:
                continue
            conn.execute("INSERT INTO holds (order_no, box, day, minutes, hot_from, made_by) VALUES (?, ?, ?, ?, ?, 'judge')",
                         (row["order_no"], row["box"], day, minutes, first))
            made.append(row["order_no"])
            log.info("hold made order=%s box=%s minutes=%d limit=%d", row["order_no"], row["box"], minutes, limit)
    log.info("day judged day=%s packings=%d holds=%d", day, len(rows), len(made))
    return made
