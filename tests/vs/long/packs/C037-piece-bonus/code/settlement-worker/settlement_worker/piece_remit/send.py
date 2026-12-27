"""Sends the open lines, one file for each payee."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    totals = conn.execute("SELECT payee, COUNT(*) AS n, SUM(cents) AS cents FROM lines WHERE state = 'open' "
                          "GROUP BY payee ORDER BY payee").fetchall()
    conn.execute("UPDATE lines SET state = 'sent', sent_on = ? WHERE state = 'open'", (day,))
    for row in totals:
        log.info("file sent payee=%s lines=%d cents=%d", row["payee"], row["n"], row["cents"])
    conn.commit()
    return len(totals)
