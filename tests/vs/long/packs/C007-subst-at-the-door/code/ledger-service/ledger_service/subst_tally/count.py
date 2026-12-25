"""The run of the early morning: the totals of the day before."""
import datetime as dt
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Writes the totals of the day before day. Returns how many articles."""
    before = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
    rows = conn.execute("SELECT article, SUM(packs) AS packs FROM movements WHERE substr(at, 1, 10) = ? GROUP BY article "
                        "ORDER BY article", (before,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT OR REPLACE INTO totals VALUES (?, ?, ?)", (before, row["article"], row["packs"]))
            log.info("counted day=%s article=%s packs=%d", before, row["article"], row["packs"])
    return len(rows)
