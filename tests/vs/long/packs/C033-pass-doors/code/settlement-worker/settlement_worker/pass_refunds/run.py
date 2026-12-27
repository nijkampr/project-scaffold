"""The nightly run: what was paid for days a cancelled pass will not run goes back."""
import datetime as dt
import logging

log = logging.getLogger("run")


def between(one, other):
    return (dt.date.fromisoformat(other) - dt.date.fromisoformat(one)).days


def unused(row, day):
    """The share of a paid period for the days after a day."""
    days = between(row["from_day"], row["to_day"]) + 1
    left = min(days, between(day, row["to_day"]))
    return row["cents"] * max(0, left) // days


def cancel(conn, pass_id, day):
    conn.execute("INSERT OR IGNORE INTO cancels VALUES (?, ?)", (pass_id, day))
    log.info("cancel taken pass=%s day=%s", pass_id, day)


def run(conn, today):
    """A refund for every paid period after a cancel of before today. Returns [(charge, cents)]."""
    made = []
    for cancelled in conn.execute("SELECT * FROM cancels WHERE day < ? ORDER BY pass_id", (today,)).fetchall():
        rows = conn.execute("SELECT * FROM charges WHERE pass_id = ? AND to_day >= ? ORDER BY from_day, paid_on, id",
                            (cancelled["pass_id"], cancelled["day"])).fetchall()
        for row in rows:
            cents = unused(row, cancelled["day"])
            if cents and not conn.execute("SELECT 1 FROM refunds WHERE charge = ?", (row["id"],)).fetchone():
                conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, 'open', 'run')",
                             (row["id"], row["pass_id"], cents, today))
                log.info("refund made charge=%s pass=%s cents=%d", row["id"], row["pass_id"], cents)
                made.append((row["id"], cents))
    return made
