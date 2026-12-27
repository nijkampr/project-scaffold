"""The nightly count: how many price tags of a rival were under ours, for the buyers."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Counts the days before that have no count yet. Returns how many rows it made."""
    rows = conn.execute("SELECT s.day, s.rival, COUNT(*) AS cheaper FROM shown s JOIN ours o USING (article) WHERE s.day < ? "
                        "AND s.cents < o.cents AND NOT EXISTS (SELECT 1 FROM counts c WHERE c.day = s.day AND c.rival = s.rival) "
                        "GROUP BY s.day, s.rival ORDER BY s.day, s.rival", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO counts VALUES (?, ?, ?)", (row["day"], row["rival"], row["cheaper"]))
            log.info("counted day=%s rival=%s cheaper=%d", row["day"], row["rival"], row["cheaper"])
    return len(rows)
