"""The nightly tally: what each carrier gets for the deliveries of members of a day."""
import logging

log = logging.getLogger("tally")


def run(conn, day, cents_per_drop):
    """A row for each day before this one and carrier that has none. Returns how many."""
    with conn:
        rows = conn.execute("SELECT day, carrier, COUNT(drop_id) AS many FROM drops WHERE day < ? AND (day, carrier) NOT IN "
                            "(SELECT day, carrier FROM tallies) GROUP BY day, carrier ORDER BY day, carrier", (day,)).fetchall()
        for row in rows:
            cents = row["many"] * cents_per_drop
            conn.execute("INSERT INTO tallies VALUES (?, ?, ?, ?)", (row["day"], row["carrier"], row["many"], cents))
            log.info("tallied day=%s carrier=%s drops=%d cents=%d", row["day"], row["carrier"], row["many"], cents)
    return len(rows)
