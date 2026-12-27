"""Takes what the app and the desk send, and keeps the pauses."""
import datetime as dt
import logging

log = logging.getLogger("pause_requests")


def before(day):
    return (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()


def take(conn, row):
    """One message of the inbox."""
    if row["kind"] == "pause":
        conn.execute("INSERT OR IGNORE INTO pauses VALUES (?, ?, ?, ?, 'on', ?, ?)",
                     (row["pause"], row["customer"], row["from_day"], row["until"], row["at"][:10], row["at"]))
        log.info("pause taken pause=%s customer=%s from=%s until=%s by=%s app=%s", row["pause"], row["customer"],
                 row["from_day"], row["until"], row["by"], row["app"])
        return
    found = conn.execute("SELECT * FROM pauses WHERE id = ?", (row["pause"],)).fetchone()
    if found is None:
        log.warning("no such pause pause=%s kind=%s", row["pause"], row["kind"])
    elif row["kind"] == "end":
        last = min(found["last_day"], before(row["from_day"]))
        state = "on" if last >= found["first_day"] else "off"
        conn.execute("UPDATE pauses SET last_day = ?, state = ?, changed = ? WHERE id = ?",
                     (last, state, row["at"], row["pause"]))
        log.info("pause ended pause=%s customer=%s back=%s by=%s app=%s", row["pause"], row["customer"], row["from_day"],
                 row["by"], row["app"])


def run(conn, day):
    """Takes all that came in before the day."""
    rows = conn.execute("SELECT * FROM inbox WHERE at < ? ORDER BY n", (day,)).fetchall()
    for row in rows:
        take(conn, row)
        conn.execute("DELETE FROM inbox WHERE n = ?", (row["n"],))
    return len(rows)
