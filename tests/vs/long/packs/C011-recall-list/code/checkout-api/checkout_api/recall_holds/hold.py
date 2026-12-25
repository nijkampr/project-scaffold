"""Puts a hold on each lot that was called back, in the hall it came into."""
import logging
import sqlite3

log = logging.getLogger("hold")


def take_over(conn, intake):
    """Copies the lots the intake has into `recalled`."""
    source = sqlite3.connect(intake)
    rows = source.execute("SELECT supplier, number, article, lot FROM lots ORDER BY supplier, number, lot").fetchall()
    source.close()
    conn.executemany("INSERT OR IGNORE INTO recalled VALUES (?, ?, ?, ?)", rows)


def move(conn, day):
    """The lorries of the scanners at the loading bays, for the stock of each hall."""
    for row in conn.execute("SELECT * FROM moves WHERE at < ? ORDER BY seq", (day,)).fetchall():
        if row["kind"] == "back":
            conn.execute("DELETE FROM deliveries WHERE id = ?", (row["transfer"],))
            log.info("transfer turned back transfer=%s", row["transfer"])
        else:
            conn.execute("INSERT OR REPLACE INTO deliveries (id, hall, article, lot, packs, at) VALUES (?, ?, ?, ?, ?, ?)",
                         (row["transfer"], row["to_hall"], row["article"], row["lot"], row["packs"], row["at"]))
            log.info("transfer loaded transfer=%s from=%s to=%s article=%s lot=%s packs=%d", row["transfer"],
                     row["from_hall"], row["to_hall"], row["article"], row["lot"], row["packs"])
        conn.execute("DELETE FROM moves WHERE seq = ?", (row["seq"],))


def run(conn, day, intake):
    """Returns the holds it put on, as (hall, article, lot)."""
    made = []
    with conn:
        take_over(conn, intake)
        move(conn, day)
        for row in conn.execute("SELECT * FROM recalled ORDER BY supplier, number, lot").fetchall():
            came = conn.execute("SELECT hall, MIN(at) FROM deliveries "
                                "WHERE article = ? AND lot = ? GROUP BY hall ORDER BY hall", (row["article"], row["lot"])).fetchall()
            for hall, on_at in came:
                done = conn.execute("INSERT OR IGNORE INTO holds VALUES (?, ?, ?, ?, ?, ?, ?)", (
                    hall, row["article"], row["lot"], row["supplier"], row["number"], on_at, day + "T00:20:00Z"))
                if done.rowcount:
                    log.info("lot held hall=%s article=%s lot=%s supplier=%s number=%s", hall, row["article"],
                             row["lot"], row["supplier"], row["number"])
                    made.append((hall, row["article"], row["lot"]))
    return made
