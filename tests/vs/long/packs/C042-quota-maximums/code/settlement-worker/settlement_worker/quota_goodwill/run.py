"""The nightly run: a voucher of 2.00 for a household that had something taken off, at most one in seven days."""
import datetime as dt
import logging

log = logging.getLogger("goodwill")
CENTS = 200


def had_one(conn, fact):
    """Whether the household got a voucher on the day of the removal or on one of the six days before it."""
    first = (dt.date.fromisoformat(fact["day"]) - dt.timedelta(days=6)).isoformat()
    return bool(conn.execute(
        "SELECT 1 FROM goodwill g JOIN facts f USING (removal) WHERE g.state = 'given' AND f.day BETWEEN ? AND ? "
        "AND f.postcode = ? AND f.house = ? AND f.addition = ?",
        (first, fact["day"], fact["postcode"], fact["house"], fact["addition"])).fetchone())


def run(conn, day):
    """Decides about each removal of the days before that nobody has decided about. Returns the removals that got one."""
    made = []
    rows = conn.execute("SELECT * FROM facts WHERE day < ? AND units > 0 AND removal NOT IN (SELECT removal FROM goodwill) "
                        "ORDER BY day, removal", (day,)).fetchall()
    with conn:
        for row in rows:
            state = "none" if had_one(conn, row) else "given"
            conn.execute("INSERT INTO goodwill VALUES (?, ?, ?, ?, ?)",
                         (row["removal"], row["order_no"], CENTS if state == "given" else 0, state, day))
            if state == "given":
                made.append(row["removal"])
                log.info("voucher given removal=%s order=%s cents=%d", row["removal"], row["order_no"], CENTS)
            else:
                log.info("no voucher removal=%s order=%s", row["removal"], row["order_no"])
    log.info("goodwill done removals=%d given=%d", len(rows), len(made))
    return made
