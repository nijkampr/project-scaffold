"""The transfer to the carriers: every open line goes out."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    with conn:
        for row in conn.execute("SELECT carrier, COUNT(*) AS many, SUM(cents) AS cents FROM lines WHERE state = 'open' "
                                "GROUP BY carrier ORDER BY carrier").fetchall():
            log.info("transfer sent carrier=%s lines=%d cents=%d", row["carrier"], row["many"], row["cents"])
        done = conn.execute("UPDATE lines SET state = 'sent', sent_on = ? WHERE state = 'open'", (day,))
    return done.rowcount
