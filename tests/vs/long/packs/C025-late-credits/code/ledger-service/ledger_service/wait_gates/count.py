"""Takes the messages of the gates, and at night counts the minutes a van took a place."""
import datetime as dt
import logging

log = logging.getLogger("room")


def take(conn, message):
    if message["kind"] not in ("in", "out"):
        return
    with conn:
        conn.execute("INSERT INTO inbox (msg, route, hall, day, kind, at) VALUES (?, ?, ?, ?, ?, ?)", (
            message["msg"], message["route"], message["hall"], message["day"], message["kind"], message["at"]))
        log.info("gate seen msg=%s kind=%s route=%s hall=%s day=%s at=%s", message["msg"], message["kind"],
                 message["route"], message["hall"], message["day"], message["at"])


def run(conn, day):
    """Counts the days before day. Returns how many halls and days it wrote."""
    with conn:
        rows = conn.execute("SELECT hall, day, route, MIN(CASE kind WHEN 'in' THEN at END) AS came, "
                            "MAX(CASE kind WHEN 'out' THEN at END) AS went FROM inbox WHERE day < ? "
                            "GROUP BY hall, day, route", (day,)).fetchall()
        found = {}
        for row in rows:
            if row["came"] is None or row["went"] is None:
                continue
            seconds = (dt.datetime.fromisoformat(row["went"][:19]) - dt.datetime.fromisoformat(row["came"][:19]))
            vans, minutes = found.get((row["hall"], row["day"]), (0, 0))
            found[(row["hall"], row["day"])] = (vans + 1, minutes + int(seconds.total_seconds()) // 60)
        for (hall, at), (vans, minutes) in sorted(found.items()):
            conn.execute("INSERT OR REPLACE INTO room VALUES (?, ?, ?, ?)", (hall, at, vans, minutes))
            log.info("room counted hall=%s day=%s vans=%d minutes=%d", hall, at, vans, minutes)
        conn.execute("DELETE FROM inbox WHERE day < ?", (day,))
    return len(found)
