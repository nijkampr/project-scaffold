"""The packs of each ingredient that the orders of a day will take."""
import datetime
import logging

log = logging.getLogger("forecast")


def recipe(conn, box, portions, sku, packs, from_day, until_day=None):
    with conn:
        conn.execute("INSERT INTO recipe VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (box, portions, sku, from_day) DO UPDATE SET "
                     "packs = excluded.packs, until_day = COALESCE(excluded.until_day, until_day)",
                     (box, portions, sku, packs, from_day, until_day))


def order(conn, ident, box, portions, day, state="ok"):
    with conn:
        conn.execute("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?)", (ident, box, portions, day, state))


def run(conn, day, days=3):
    """Writes the forecast of a day and the two after it again. The lines are written for two."""
    first = datetime.date.fromisoformat(day)
    for ahead in range(days):
        on = (first + datetime.timedelta(days=ahead)).isoformat()
        rows = conn.execute(
            "SELECT r.sku, SUM(r.packs * o.portions / 2) AS packs FROM orders o JOIN recipe r ON r.box = o.box "
            "WHERE o.day = ? AND o.state = 'ok' AND r.from_day <= ? AND (r.until_day IS NULL OR r.until_day > ?) "
            "GROUP BY r.sku ORDER BY r.sku", (on, on, on)).fetchall()
        with conn:
            conn.execute("DELETE FROM forecast WHERE day = ?", (on,))
            conn.executemany("INSERT INTO forecast VALUES (?, ?, ?)", [(on, row["sku"], row["packs"]) for row in rows])
        for row in rows:
            log.info("forecast made day=%s sku=%s packs=%d", on, row["sku"], row["packs"])
