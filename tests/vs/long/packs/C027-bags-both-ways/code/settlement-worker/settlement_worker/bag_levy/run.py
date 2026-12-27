"""The nightly filing and the return of a Monday."""
import logging

log = logging.getLogger("run")


def run(conn, day, cents):
    """Files each day before day that is not filed. cents: the levy on one bag. Returns the days it filed."""
    rows = conn.execute("SELECT bench_day AS day, SUM(bags) AS bags FROM packs WHERE bench_day < ? AND bench_day NOT IN "
                        "(SELECT day FROM days) GROUP BY bench_day ORDER BY bench_day", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO days VALUES (?, ?, ?, NULL)", (row["day"], row["bags"], row["bags"] * cents))
            log.info("day filed day=%s bags=%d cents=%d", row["day"], row["bags"], row["bags"] * cents)
    return [row["day"] for row in rows]


def send(conn, day):
    """The return to the council: what was filed or amended and not sent. Returns (bags, cents)."""
    bags = cents = 0
    with conn:
        for table, column in (("days", "day"), ("amendments", "id")):
            for row in conn.execute("SELECT * FROM %s WHERE sent_on IS NULL AND day < ?" % table, (day,)).fetchall():
                conn.execute("UPDATE %s SET sent_on = ? WHERE %s = ?" % (table, column), (day, row[column]))
                bags, cents = bags + row["bags"], cents + row["cents"]
    log.info("return sent bags=%d cents=%d", bags, cents)
    return bags, cents
