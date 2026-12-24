"""The messages of the order service."""
import logging

log = logging.getLogger("inbox")


def known(conn, message):
    """Whether this one was taken before."""
    return conn.execute("SELECT 1 FROM points WHERE event = ?", (message["event"],)).fetchone() is not None


def take(conn, message):
    """message: event, order, member, points and at. Returns "taken" or "known"."""
    if known(conn, message):
        log.info("known event=%s", message["event"])
        return "known"
    number = conn.execute("SELECT COUNT(*) FROM points").fetchone()[0] + 1
    with conn:
        conn.execute("INSERT INTO points VALUES (?, ?, ?, ?, ?, ?)", ("LP-%d" % number, message["member"], message["points"],
                                                                      message["event"], message["order"], message["at"]))
    log.info("points taken event=%s member=%s points=%d", message["event"], message["member"], message["points"])
    return "taken"


def total(conn, member):
    return conn.execute("SELECT COALESCE(SUM(points), 0) FROM points WHERE member = ?", (member,)).fetchone()[0]
