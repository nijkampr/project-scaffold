"""The job at 03:20: the share of each kept hour fee that the carrier of the hall gets."""
import datetime as dt
import logging

log = logging.getLogger("pause_carriers")
SHARE = 40  # cents of a week
CARRIERS = {"utrecht": "veldhof", "tilburg": "brandts"}


def book(conn, fees, standing, today):
    halls = {row["customer"]: row["hall"] for row in standing.execute("SELECT * FROM standing")}
    have = {(row["ref"], row["kind"]) for row in conn.execute("SELECT ref, kind FROM entries")}
    credited = {row["charge"] for row in fees.execute("SELECT charge FROM credits")}
    number = conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    for row in fees.execute("SELECT * FROM charges ORDER BY id").fetchall():
        wanted = [("share", SHARE)]
        if row["state"] == "dropped" or row["id"] in credited:
            wanted.append(("back", -SHARE))
        for kind, cents in wanted:
            if (row["id"], kind) not in have:
                ident, number = "PK-%d" % (900000 + number), number + 1
                conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (ident, CARRIERS[halls[row["customer"]]], kind, row["id"], cents, today, today))
                log.info("entry booked entry=%s kind=%s ref=%s cents=%d day=%s", ident, kind, row["id"], cents, today)


def invoice(conn, today):
    """The first of a month: what each carrier has in the month before."""
    first = dt.date.fromisoformat(today).replace(day=1)
    month = (first - dt.timedelta(days=1)).strftime("%Y-%m")
    for row in conn.execute("SELECT carrier, SUM(cents) AS cents FROM entries WHERE substr(day, 1, 7) = ? "
                            "GROUP BY carrier ORDER BY carrier", (month,)).fetchall():
        ident = "PI-%s-%s" % (row["carrier"], month)
        conn.execute("INSERT OR IGNORE INTO invoices VALUES (?, ?, ?, ?, ?)", (ident, row["carrier"], month, row["cents"], today))
        log.info("invoice sent invoice=%s cents=%d", ident, row["cents"])
