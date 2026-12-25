"""The price of each line, the evening before it is delivered."""
import logging

log = logging.getLogger("price")


def agreed(conn, account, product, day):
    """The agreement for a delivery on day, or None."""
    return conn.execute("SELECT * FROM agreements WHERE account = ? AND product = ? AND from_day <= ? "
                        "ORDER BY from_day DESC LIMIT 1", (account, product, day)).fetchone()


def run(conn, day):
    """Prices what is to be delivered on day. Returns the ids of the lines."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM lines WHERE deliver_on = ? AND state = 'ordered' AND cents_each IS NULL ORDER BY id",
                            (day,)).fetchall()
        for row in rows:
            found = agreed(conn, row["account"], row["product"], day)
            if found is None:
                log.warning("no agreement line=%s account=%s product=%s", row["id"], row["account"], row["product"])
                continue
            conn.execute("UPDATE lines SET cents_each = ? WHERE id = ?", (found["cents"], row["id"]))
            log.info("line priced line=%s account=%s product=%s qty=%d agreement=%s cents=%d", row["id"], row["account"],
                     row["product"], row["qty"], found["id"], found["cents"])
            made.append(row["id"])
    return made
