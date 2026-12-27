"""The nightly proposals: a price for each article that a rival we follow had cheaper yesterday."""
import datetime as dt
import logging

log = logging.getLogger("run")


def run(conn, day, follow):
    """The proposals of a day, from what the followed rivals showed the day before. Returns how many."""
    before = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
    marks = ", ".join("?" * len(follow))
    rows = conn.execute("SELECT o.article, MIN(o.cents) AS cents, s.cents AS ours FROM offers o JOIN shelf s USING (article) "
                        "WHERE o.day = ? AND o.rival IN (%s) AND o.off IS NULL GROUP BY o.article HAVING MIN(o.cents) < s.cents "
                        "ORDER BY o.article" % marks, [before] + list(follow)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT OR IGNORE INTO proposals VALUES (?, ?, ?)", (day, row["article"], row["cents"]))
            log.info("price proposed article=%s day=%s cents=%d", row["article"], day, row["cents"])
    log.info("run finished proposals=%d", len(rows))
    return len(rows)
