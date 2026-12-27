"""A buyer sets the maximum of an article in a hall."""
import logging

log = logging.getLogger("limits")


def set_limit(conn, hall, product, units, who):
    """Sets the maximum and returns what it was before, or None."""
    if units < 1:
        raise ValueError("a maximum is at least 1, use remove to take it away")
    row = conn.execute("SELECT units FROM limits WHERE hall = ? AND product = ?", (hall, product)).fetchone()
    was = row["units"] if row else None
    with conn:
        conn.execute("INSERT OR REPLACE INTO limits VALUES (?, ?, ?, ?)", (hall, product, units, who))
    log.info("limit set hall=%s product=%s units=%d was=%s", hall, product, units, was)
    return was


def remove(conn, hall, product):
    with conn:
        conn.execute("DELETE FROM limits WHERE hall = ? AND product = ?", (hall, product))
    log.info("limit removed hall=%s product=%s", hall, product)


def of(conn, hall, product):
    """The maximum of an article in a hall, or None when there is none."""
    row = conn.execute("SELECT units FROM limits WHERE hall = ? AND product = ?", (hall, product)).fetchone()
    return row["units"] if row else None
