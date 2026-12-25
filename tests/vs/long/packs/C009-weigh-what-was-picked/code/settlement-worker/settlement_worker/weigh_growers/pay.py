"""The nightly payments: every delivery of the days before, by what it weighed."""
import logging

log = logging.getLogger("pay")


def off_of(conn, row):
    """What the scale of a delivery read too much at the last check before it."""
    check = conn.execute("SELECT off_grams FROM checks WHERE bench = ? AND at <= ? ORDER BY at DESC LIMIT 1",
                         (row["scale"], row["at"])).fetchone()
    return check["off_grams"] if check else 0


def run(conn, day):
    """Pays what came in before a day and was not paid. Returns the ids of the payments."""
    rows = conn.execute("SELECT * FROM deliveries WHERE at < ? AND id NOT IN (SELECT delivery FROM payments) ORDER BY id",
                        (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            grams = row["grams"] - off_of(conn, row)
            cents = (row["price"] * grams + 500) // 1000
            ident = "GP-" + row["id"][3:]
            conn.execute("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?)", (ident, row["id"], row["grower"], grams, cents, day))
            log.info("payment made payment=%s delivery=%s grower=%s grams=%d cents=%d", ident, row["id"], row["grower"],
                     grams, cents)
            made.append(ident)
    return made
