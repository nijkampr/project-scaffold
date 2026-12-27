"""The job at 03:10: an entry for each fee, and for each fee that was dropped or credited."""
import datetime as dt
import logging

log = logging.getLogger("pause_books")


def plus(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def add(conn, shop, kind, ref, customer, cents, day, booked, corrects=None):
    ident = "PB-%d" % (800000 + conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0])
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, shop, kind, ref, customer, cents, day, booked, corrects))
    log.info("entry booked entry=%s kind=%s ref=%s shop=%s cents=%d day=%s", ident, kind, ref, shop, cents, day)
    return ident


def book(conn, fees, standing, today):
    shops = {row["customer"]: row["shop"] for row in standing.execute("SELECT * FROM standing")}
    have = {(row["ref"], row["kind"]) for row in conn.execute("SELECT ref, kind FROM entries")}
    credited = {row["charge"] for row in fees.execute("SELECT charge FROM credits")}
    for row in fees.execute("SELECT * FROM charges ORDER BY id").fetchall():
        if (row["id"], "fee") not in have:
            add(conn, shops[row["customer"]], "fee", row["id"], row["customer"], row["cents"], today, today)
        if (row["state"] == "dropped" or row["id"] in credited) and (row["id"], "back") not in have:
            add(conn, shops[row["customer"]], "back", row["id"], row["customer"], -row["cents"], today, today)


def statement(conn, today):
    """Monday 07:00: what each shop has in the week before."""
    week = plus(today, -7)
    for row in conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                            "ORDER BY shop", (week, today)).fetchall():
        ident = "PT-%s-%s" % (row["shop"], week.replace("-", ""))
        conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], week, row["cents"], today))
        log.info("statement sent statement=%s cents=%d", ident, row["cents"])
