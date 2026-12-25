"""The morning run: the lots that go cheaper from today."""
import datetime as dt
import logging

log = logging.getLogger("mark")


def run(conn, day, days, percent):
    """Marks the lots whose date is at most that many days off and that are not marked. Returns them."""
    last = (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()
    rows = conn.execute("SELECT * FROM stock WHERE bb >= ? AND bb <= ? AND lot NOT IN (SELECT lot FROM marks) "
                        "ORDER BY lot", (day, last)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO marks VALUES (?, ?, ?)", (row["lot"], day, percent))
            log.info("lot marked lot=%s hall=%s product=%s percent=%d", row["lot"], row["hall"], row["product"], percent)
    log.info("run finished marked=%d", len(rows))
    return [row["lot"] for row in rows]
