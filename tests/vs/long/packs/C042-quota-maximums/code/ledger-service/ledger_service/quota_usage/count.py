"""The count of a day, per hall and article."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Counts the units and the buildings of a day. Returns the number of rows written."""
    rows = conn.execute("SELECT hall, product, SUM(units) AS units, COUNT(DISTINCT postcode || ' ' || house) AS buildings "
                        "FROM facts WHERE day = ? GROUP BY hall, product ORDER BY hall, product", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT OR REPLACE INTO counts VALUES (?, ?, ?, ?, ?)",
                         (day, row["hall"], row["product"], row["units"], row["buildings"]))
            log.info("counted day=%s hall=%s product=%s units=%d buildings=%d", day, row["hall"], row["product"], row["units"],
                     row["buildings"])
    return len(rows)
