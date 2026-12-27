"""The night build: a row for each change the app does not have yet."""
import datetime as dt
import logging

log = logging.getLogger("build")


def run(conn, day):
    """The build in the evening of day, for what starts by the end of the day after. Returns the ids of the changes."""
    moment = day + "T22:40:00Z"
    until = (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
    with conn:
        rows = conn.execute(
            "SELECT * FROM changes WHERE state = 'ok' AND substr(starts, 1, 10) <= ? AND entered <= ? AND id NOT IN "
            "(SELECT change FROM feed) ORDER BY starts, entered, id", (until, moment)).fetchall()
        for row in rows:
            conn.execute("INSERT INTO feed VALUES (?, ?, ?, ?, ?, ?, ?)", (
                row["id"], row["sku"], row["cents"], row["multi"], row["multi_cents"], row["starts"][:10] + "T00:00:00Z", day))
            log.info("row added change=%s sku=%s cents=%d", row["id"], row["sku"], row["cents"])
    log.info("app prices built day=%s rows=%d", day, len(rows))
    return [row["id"] for row in rows]
