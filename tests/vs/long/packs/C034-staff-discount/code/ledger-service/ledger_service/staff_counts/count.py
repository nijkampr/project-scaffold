"""How many orders had something come back, a day at a time."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Counts the days before day that have no count. Returns how many it counted."""
    rows = conn.execute("SELECT substr(at, 1, 10) AS d, COUNT(DISTINCT order_no) AS n FROM returns WHERE at < ? AND "
                        "substr(at, 1, 10) NOT IN (SELECT day FROM counts) GROUP BY d ORDER BY d", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO counts VALUES (?, ?)", (row["d"], row["n"]))
            log.info("counted day=%s orders=%d", row["d"], row["n"])
    return len(rows)
