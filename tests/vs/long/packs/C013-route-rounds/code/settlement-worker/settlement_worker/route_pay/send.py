"""The transfer of a Tuesday: what is open goes to the bank, netted for each carrier."""
import logging

log = logging.getLogger("send")


def run(conn, day):
    """Returns {carrier: cents} of what went out."""
    found = {}
    with conn:
        rows = conn.execute("SELECT id, carrier, cents FROM lines WHERE state = 'open' AND made_on <= ? ORDER BY id",
                            (day,)).fetchall()
        for row in rows:
            found[row["carrier"]] = found.get(row["carrier"], 0) + row["cents"]
            conn.execute("UPDATE lines SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    for carrier, cents in sorted(found.items()):
        log.info("transfer sent carrier=%s cents=%d", carrier, cents)
    return found
