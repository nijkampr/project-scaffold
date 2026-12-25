"""The statement a pickup point gets for a day."""
import logging

log = logging.getLogger("day")
CENTS = 45


def parcel_of(label):
    return label


def close(conn, day):
    """Writes the statement of every point that took in parcels that day. Returns the rows."""
    points = {}
    for row in conn.execute("SELECT point, label FROM arrivals WHERE day = ?", (day,)):
        points.setdefault(row["point"], set()).add(parcel_of(row["label"]))
    with conn:
        for point, taken in sorted(points.items()):
            conn.execute("INSERT OR REPLACE INTO statements VALUES (?, ?, ?, ?, ?)",
                         ("PS-%s-%s" % (point, day.replace("-", "")), point, day, len(taken), len(taken) * CENTS))
            log.info("day closed point=%s parcels=%d amount=%d", point, len(taken), len(taken) * CENTS)
    return conn.execute("SELECT * FROM statements WHERE day = ? ORDER BY point", (day,)).fetchall()
