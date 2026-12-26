"""What the bag of a line weighed: its readings, each less what its scale read too much."""
import logging

log = logging.getLogger("weighed")


def off_of(conn, reading):
    """What the scale of a reading read too much at the last check before it."""
    check = conn.execute("SELECT off_grams FROM checks WHERE bench = ? AND at <= ? ORDER BY at DESC LIMIT 1",
                         (reading["scale"], reading["at"])).fetchone()
    return check["off_grams"] if check else 0


def grams_of(conn, line):
    total = 0
    for reading in conn.execute("SELECT * FROM readings WHERE line = ? ORDER BY msg", (line,)).fetchall():
        off = off_of(conn, reading)
        if off:
            log.info("check applied msg=%s scale=%d grams=%d off=%d", reading["msg"], reading["scale"], reading["grams"], off)
        total += reading["grams"] - off
    return total
