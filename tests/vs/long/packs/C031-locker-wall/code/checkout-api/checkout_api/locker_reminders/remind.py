"""The run of the early morning: who was told a day ago or longer, and has not come."""
import logging

log = logging.getLogger("remind")


def run(conn, day):
    """Returns the parcels that were reminded."""
    rows = conn.execute(
        "SELECT parcel, MIN(at) AS first FROM puts WHERE parcel NOT IN (SELECT parcel FROM done) AND parcel NOT IN "
        "(SELECT parcel FROM reminders) GROUP BY parcel HAVING first < date(?, '-2 day') || 'T99' ORDER BY parcel",
        (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO reminders VALUES (?, ?)", (row["parcel"], day))
            log.info("reminder sent parcel=%s first=%s", row["parcel"], row["first"])
    return [row["parcel"] for row in rows]
