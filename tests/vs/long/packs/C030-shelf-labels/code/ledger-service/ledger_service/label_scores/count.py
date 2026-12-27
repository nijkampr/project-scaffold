"""The night count of the messages of each shop."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Writes the figure of each shop for every day before day that has none."""
    rows = conn.execute("SELECT f.day, f.shop, COUNT(*) AS messages FROM feed f WHERE f.day < ? AND NOT EXISTS "
                        "(SELECT 1 FROM scores s WHERE s.day = f.day AND s.shop = f.shop) GROUP BY f.day, f.shop "
                        "ORDER BY f.day, f.shop", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO scores VALUES (?, ?, ?)", (row["day"], row["shop"], row["messages"]))
            log.info("counted shop=%s day=%s messages=%d", row["shop"], row["day"], row["messages"])
    return len(rows)
