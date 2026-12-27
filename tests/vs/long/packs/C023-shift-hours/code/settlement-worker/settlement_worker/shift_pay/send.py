"""The transfer of a Tuesday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends every open line and meal, one sum a carrier. Returns {carrier: cents}."""
    sums = {}
    with conn:
        for table in ("lines", "meals"):
            for row in conn.execute("SELECT * FROM %s WHERE state = 'open' ORDER BY id" % table).fetchall():
                sums[row["carrier"]] = sums.get(row["carrier"], 0) + row["cents"]
                conn.execute("UPDATE %s SET state = 'sent', sent_on = ? WHERE id = ?" % table, (day, row["id"]))
    for carrier, cents in sorted(sums.items()):
        log.info("transfer sent carrier=%s cents=%d", carrier, cents)
    return sums
