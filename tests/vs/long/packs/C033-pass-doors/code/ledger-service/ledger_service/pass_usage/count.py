"""The count of a day: the free orders for delivery that day, without those called off."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    free = conn.execute("SELECT COUNT(*) FROM moves WHERE kind = 'order' AND day = ? AND order_no NOT IN "
                        "(SELECT order_no FROM moves WHERE kind = 'called_off')", (day,)).fetchone()[0]
    conn.execute("INSERT OR REPLACE INTO counts VALUES (?, ?)", (day, free))
    log.info("day counted day=%s free=%d", day, free)
    return free
